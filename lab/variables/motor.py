"""Recorre, califica y sella los pronósticos del dólar, de Banxico, del PIB y del IGAE. Los modelos están en dolar.py, banxico.py, pib.py e igae.py.

    python -m lab.variables.motor    # recalcula las calificaciones; tarda cerca de un minuto

Cada tema es un módulo que dice sus objetivos y cuatro cosas: qué rondas hay, qué se sabía en cada una (`visto`), qué pasó (`observado`) y cuándo se puede
sellar (`ventanas`). Lo demás es igual para todos y está aquí. Los resultados quedan en pronosticos/: variables.json para la página, la API y el MCP;
historico_*.csv con cada pronóstico; igae_pasos.csv con lo que movió cada dato; variables.md para leerse en GitHub.
"""
import csv, io, json, math, multiprocessing
from concurrent.futures import ProcessPoolExecutor

from app import revisiones
from lab import metricas, sello, versiones
from lab.variables import banxico, boletines as primeras, datos as insumos, dolar, igae, pib

TEMAS = {"dolar": dolar, "banxico": banxico, "pib": pib, "igae": igae}
OBJETIVOS = {o: x for m in TEMAS.values() for o, x in m.OBJETIVOS.items()}
SALIDA = revisiones.RAIZ / "pronosticos"
OFICIAL = "promedio"
DEL_PANEL = ("mx_tasa_objetivo", "mx_esperada_12m", "mx_subyacente", "mx_igae_indice")


def carga(panel=None, variables=None, fotos=None, decisiones=None, boletines=None, hoy=None):
    """Todos los insumos. Cada archivo se puede dar como texto, para repetir un pronóstico con la copia de entonces."""
    series = {s["id"]: dict(s["datos"]) for s in (panel or versiones.panel())["series"] if s["id"] in DEL_PANEL}
    d = json.loads((revisiones.RAIZ / "datos" / "decisiones.json").read_text() if decisiones is None else decisiones)
    r = insumos.lee(variables) | insumos.lee_fotos(fotos) | series | dict(decisiones=d["banxico"], proximas=d["proximas"], boletines=primeras.lee(boletines))
    return r | dict(hoy=hoy or max(r["fix"]))


def otro(o):
    """Contra quién se compara además de la regla simple: la encuesta de Banxico o, en el IGAE, INEGI."""
    return o.get("contra", "encuesta")


# ---------------------------------------------------------------- cómo se mide cada error
def probable(o):
    return o["error"] == "probabilidad"


def en_su_medida(x, o):
    """La misma fila en la medida del error: puntos, o logaritmos por cien si el error es un porcentaje."""
    if o["error"] != "porcentaje":
        return x
    m = lambda v: None if v is None else 100 * math.log(v)
    return x | dict(valor=m(x["valor"]), observado=m(x["observado"]), bandas=x["bandas"] and {k: [m(v) for v in b] for k, b in x["bandas"].items()})


def rps(p, observado):
    """Calificación de probabilidades ordenadas (Epstein), de 0 a 1: la distancia media al cuadrado entre lo acumulado y lo que pasó."""
    return sum((sum(p[:k + 1]) - (observado <= k)) ** 2 for k in range(len(p) - 1)) / (len(p) - 1)


def perdida(x, o):
    if probable(o):
        return rps(x["valor"], x["observado"])
    x = en_su_medida(x, o)
    return (x["observado"] - x["valor"]) ** 2


def resumen(filas, o):
    if not probable(o):
        return metricas.resumen([en_su_medida(x, o) for x in filas])
    acierta = lambda x: x["valor"].index(max(x["valor"])) == x["observado"]
    seguras = [x for x in filas if max(x["valor"]) >= .8]
    return dict(n=len(filas), rps=round(sum(perdida(x, o) for x in filas) / len(filas), 4), aciertos=sum(map(acierta, filas)), seguras=len(seguras), aciertos_seguras=sum(map(acierta, seguras)))


# ---------------------------------------------------------------- el recorrido
def banda(valor, previas, escala, o):
    """{nivel: [baja, alta]} con los errores propios ya conocidos. `previas` son [(error, escala que había)]."""
    errores = [e / s if o["escala"] else e for e, s in previas]
    b = {str(n): metricas.banda(0, errores, n, o["ventana"], o["minimo"]) for n in metricas.NIVELES}
    if not all(b.values()):
        return None
    ancho = {n: x[1] * (escala if o["escala"] else 1) for n, x in b.items()}
    pon = (lambda w: valor * math.exp(w / 100)) if o["error"] == "porcentaje" else (lambda w: valor + w)
    return {n: [round(pon(-w), 4), round(pon(w), 4)] for n, w in ancho.items()}


def fallas(previas, escala, o):
    """El tamaño de los errores propios que usa la banda, de menor a mayor y en la escala de hoy. Con ellos la página contesta qué tan probable es pasar de un valor."""
    e = [abs(e / s * escala if o["escala"] else e) for e, s in previas][-o["ventana"]:]
    return [round(x, 3) for x in sorted(e)] if len(e) >= o["minimo"] else None


def recorre(tema, momento, datos, solo=None):
    """{(objetivo, competidor): [pronósticos]}, una fila por ronda y en orden, cada una con lo que se sabía en su corte. Con `solo` basta esa ronda si ninguna
    banda sale de las anteriores."""
    m = TEMAS[tema]
    parejas = [(o, r) for o, x in m.OBJETIVOS.items() for r, y in x["rivales"].items() if momento in x["momentos"] and momento in y.get("momentos", x["momentos"])]
    filas = {x: [] for x in parejas}
    todas = m.rondas(datos, momento)
    for ronda in [solo] if solo and all(map(probable, m.OBJETIVOS.values())) else todas:
        d = m.visto(datos, ronda, momento)
        for (objetivo, rival), previas in filas.items():
            o = OBJETIVOS[objetivo]
            v, p = o["rivales"][rival]["calcula"](d), m.periodo(ronda, o)
            if v is None:
                continue
            x = dict(objetivo=objetivo, rival=rival, momento=momento, ronda=ronda, corte=min(m.corte(datos, ronda, momento), datos["hoy"]), periodo=p, valor=[round(y, 4) for y in v] if probable(o) else round(v, 4),
                     bandas=None, observado=m.observado(datos, p))
            if not probable(o):
                errores = [(y["error"], y["escala"]) for y in previas if y["error"] is not None and y["periodo"] <= d["conocido"]]
                x |= dict(bandas=banda(v, errores, d["escala"], o), escala=d["escala"])
                y = en_su_medida(x, o)
                x["error"] = None if x["observado"] is None else y["observado"] - y["valor"]
                if ronda == todas[-1] and rival == OFICIAL:
                    x["fallas"] = fallas(errores, d["escala"], o)
            previas.append(x)
    return filas


# ---------------------------------------------------------------- las calificaciones
def _pareja(o, rival, contra, listas):
    fa, fb = listas[rival], listas[contra]
    comunes = sorted(fa.keys() & fb.keys())
    if not comunes:
        return None
    media = {k: sum(perdida(v[p], o) for p in comunes) / len(comunes) for k, v in ((rival, fa), (contra, fb))}
    dm = metricas.diebold_mariano({p[:7]: perdida(fa[p], o) - perdida(fb[p], o) for p in comunes}, o["pasos"])  # de una decisión basta el mes
    return dict(rival=rival, contra=contra, n=len(comunes), diebold_mariano=dm, menor_error=min(media, key=media.get), distinguible=bool(dm and dm["p"] < .05))


def compara(o, filas, mismos=True):
    """Califica a los competidores. `filas` es {rival: [pronósticos]}. En el historial, todos sobre los mismos periodos; en los sellados, cada uno sobre los suyos."""
    listas = {r: {x["periodo"]: x for x in v if x["observado"] is not None} for r, v in filas.items()}
    if mismos and listas:
        comunes = set.intersection(*map(set, listas.values()))
        listas = {r: {p: x for p, x in v.items() if p in comunes} for r, v in listas.items()}
    listas = {r: v for r, v in listas.items() if v}
    periodos = sorted(set().union(*listas.values()))
    if not periodos:
        return dict(n=0)
    parejas = [_pareja(o, r, contra, listas) for contra in (o["regla"], otro(o)) if contra in listas for r in listas if r != contra and not (contra == otro(o) and r == o["regla"])]
    return dict(n=len(periodos), desde=periodos[0], hasta=periodos[-1], rivales={k: resumen([v[p] for p in sorted(v)], o) for k, v in listas.items()}, comparaciones=[x for x in parejas if x])


def _parte(clave, datos):
    return recorre(*clave, datos)


def historial(datos):
    """{(tema, momento): {(objetivo, competidor): [pronósticos]}}. Ninguno depende de los demás: cada uno se calcula en su propio proceso."""
    claves = [(k, mo) for k, m in TEMAS.items() for mo in next(iter(m.OBJETIVOS.values()))["momentos"]]
    with ProcessPoolExecutor(len(claves), multiprocessing.get_context("spawn")) as procesos:
        return dict(zip(claves, procesos.map(_parte, claves, [datos] * len(claves))))


def _con_nombre(v):
    """Las probabilidades de una decisión, cada una con su resultado. Es la misma forma en que se sellan."""
    return dict(zip(banxico.RESULTADOS, v)) if isinstance(v, (list, tuple)) else v


def _vigente(m, o, momento, partes, datos):
    """El último pronóstico de cada competidor, rehecho con lo que se sabía. No está sellado: sirve mientras llega el sello de su ronda."""
    u = partes[OFICIAL][-1]
    usados = m.visto(datos, u["ronda"], momento)["insumos"]
    return dict(momento=momento, ronda=m.carpeta(u["ronda"]), periodo=u["periodo"], corte=u["corte"], observado=banxico.RESULTADOS[u["observado"]] if probable(o) and u["observado"] is not None else u["observado"],
                avance=m.avance(datos, u["periodo"]) if hasattr(m, "avance") else None, fallas=u.get("fallas"), **(dict(movio=m.movio(datos, u["ronda"], momento)) if hasattr(m, "movio") else {}),
                pronosticos=[dict(rival=v[-1]["rival"], valor=_con_nombre(v[-1]["valor"]), bandas=v[-1]["bandas"], insumos={i: dict(ultimo=usados[i][0], valor=usados[i][1]) for i in o["rivales"][r]["usa"]})
                             for r, v in partes.items() if v and v[-1]["ronda"] == u["ronda"]])


def dolar_del_dia(datos, dia=20):
    """Cuánto pierde la regla simple del dólar si solo conoce el FIX del día 20, que es más o menos cuando contestan los especialistas."""
    r = {}
    for objetivo, o in dolar.OBJETIVOS.items():
        e = []
        for ronda in dolar.rondas(datos):
            p = dolar.periodo(ronda, o)
            x = dolar.observado(datos, p)
            if x and p >= "2008" and datos["dolar_1" if o["adelante"] == 1 else "dolar_12"].get(ronda):
                antes = datos["fix"][max(k for k in datos["fix"] if k <= f"{ronda}-{dia:02d}")]
                e.append((100 * math.log(x / antes)) ** 2)
        r[objetivo] = dict(dia=dia, n=len(e), recm=round(math.sqrt(sum(e) / len(e)), 4))
    return r


def califica(datos, sellos=()):
    h, temas = historial(datos), []
    for tema, m in TEMAS.items():
        objetivos = []
        for id, o in m.OBJETIVOS.items():
            partes = {mo: {r: v for (oo, r), v in h[tema, mo].items() if oo == id} for mo in o["momentos"]}
            calificado = []
            for mo in o["momentos"]:
                for s in o["muestras"]:
                    if mo in s.get("momentos", o["momentos"]):
                        c = compara(o, {r: [x for x in v if s["dentro"](x["periodo"])] for r, v in partes[mo].items() if r not in s.get("sin", ())})
                        calificado.append(dict(momento=mo, muestra=s["id"], nombre=s["nombre"], **c))
            guardados = {mo: {r: [_desella(x) | dict(observado=m.observado(datos, x["periodo"])) for x in sellos if (x["objetivo"], x["rival"], x["momento"]) == (id, r, mo)] for r in partes[mo]} for mo in o["momentos"]}
            objetivos.append(dict(
                id=id, nombre=o["nombre"], unidad=o["unidad"], error=o["error"], adelante=o["adelante"], regla=o["regla"], contra=otro(o), momentos=o["momentos"], rivales={r: x["nombre"] for r, x in o["rivales"].items()},
                historial=calificado, vigente=[_vigente(m, o, mo, partes[mo], datos) for mo in o["momentos"]],
                sellados=[dict(momento=mo, guardados=sum(map(len, v.values())), **compara(o, v, mismos=False)) for mo, v in guardados.items()], **(dict(movio=m.resumen_movio(datos)) if hasattr(m, "resumen_movio") else {})))
        temas.append(dict(id=tema, objetivos=objetivos))
    return dict(temas=temas, dolar_del_dia_20=dolar_del_dia(datos)), h


def _desella(x):
    """Un sello guarda las probabilidades con su nombre; las cuentas las usan en orden."""
    return x | dict(valor=[x["valor"][k] for k in banxico.RESULTADOS]) if isinstance(x["valor"], dict) else x


def en_csv(tema, h):
    b, o1 = io.StringIO(), next(iter(TEMAS[tema].OBJETIVOS.values()))
    w = csv.writer(b, lineterminator="\n")
    cab = ["objetivo", "momento", "competidor", "ronda", "corte", "periodo"]
    w.writerow(cab + ([f"prob_{r}" for r in banxico.RESULTADOS] + ["observado", "rps"] if probable(o1) else ["pronostico", "banda80_baja", "banda80_alta", "observado", "error"]))
    for (t_, mo), partes in h.items():
        for (id, r), filas in partes.items() if t_ == tema else ():
            for x in filas:
                fila, v = [id, mo, r, x["ronda"], x["corte"], x["periodo"]], x["observado"]
                if probable(o1):
                    fila += [*x["valor"], *(("", "") if v is None else (banxico.RESULTADOS[v], round(perdida(x, o1), 4)))]
                else:
                    fila += [x["valor"], *(x["bandas"]["80"] if x["bandas"] else ("", "")), *(("", "") if v is None else (round(v, 4), round(x["error"], 4)))]
                w.writerow(fila)
    return b.getvalue()


# ---------------------------------------------------------------- para leerse en GitHub
def _cambio(m, rival, contra, clave):
    x = next((c for c in m["comparaciones"] if (c["rival"], c["contra"]) == (rival, contra)), None)
    if not x:
        return "—"
    n = round(100 * (m["rivales"][rival][clave] / m["rivales"][contra][clave] - 1))
    p = x["diebold_mariano"] and x["diebold_mariano"]["p"]
    s = f"{'−' if n < 0 else '+' if n else ''}{abs(n)} %" + ("" if p is None else " (p < 0.001)" if p < .001 else f" (p = {p:.2f})" if p >= .01 else f" (p = {p:.3f})")
    return f"**{s}**" if x["distinguible"] else s


def en_texto(c):
    lineas = ["# El dólar, Banxico, el PIB y el IGAE", "", "Este archivo lo escribe `python -m lab.variables.motor`; no se edita a mano. Las reglas y la ficha de cada modelo están en [lab/variables/README.md](../lab/variables/README.md).", "",
              "- **RECM**: raíz del error cuadrático medio, en % para el dólar y en puntos para el PIB y el IGAE. Menos es mejor.", "- **RPS**: la calificación de las probabilidades, de 0 a 1. Menos es mejor.",
              "- **Sesgo**: positivo si el dato salió, en promedio, más alto que lo pronosticado.", "- **Cobertura**: de cada cien datos, cuántos cayeron en la banda de 80 %. Lo ideal es 80.",
              "- **Frente a**: cuánto cambia el error respecto de ese rival. Va en negritas si es difícil atribuir la diferencia al azar (p menor que 0.05).", "",
              "Cálculo propio con datos de Banco de México, INEGI, la Reserva Federal y la OCDE.", ""]
    for tema in c["temas"]:
        for o in tema["objetivos"]:
            clave = "rps" if o["error"] == "probabilidad" else "recm"
            lineas += [f"## {o['nombre']}", ""]
            for mo, nombre in o["momentos"].items():
                lineas += [f"### {nombre}", "", "| Muestra | Competidor | Casos | " + ("RPS | Acertó lo más probable" if clave == "rps" else "RECM | Sesgo | Cobertura") + f" | Frente a la regla simple | Frente a {'INEGI' if o['contra'] == 'oportuno' else 'la encuesta'} |",
                           "|---|---|---:|" + "---:|" * (4 if clave == "rps" else 5)]
                for m in o["historial"]:
                    for r, x in m["rivales"].items() if m["momento"] == mo and m["n"] else ():
                        medio = f"{x['rps']:.3f} | {x['aciertos']} de {x['n']}" if clave == "rps" else f"{x['recm']:.3f} | {x['sesgo']:+.3f} | " + ("sin banda" if x["cobertura80"] is None else f"{x['cobertura80']:.0f} de 100")
                        lineas.append(f"| {m['nombre']} | {o['rivales'][r]} | {x['n']} | {medio} | {_cambio(m, r, o['regla'], clave)} | {_cambio(m, r, o['contra'], clave)} |")
                lineas.append("")
            lineas += ["### Sellados antes del dato", ""] + [f"- {o['momentos'][s['momento']]}: " + ("ninguno todavía." if not s["guardados"] else f"{s['guardados']}, " + (f"{s['n']} ya con su dato." if s["n"] else "a la espera del dato.")) for s in o["sellados"]] + [""]
    return "\n".join(lineas)


# ---------------------------------------------------------------- el sello
def arma(panel, ahora, codigo=None, corrida=None, **copias):
    """Los pronósticos que se pueden sellar en este momento, como {ruta: contenido}. Mismo formato que los de inflación; una decisión lleva sus tres probabilidades."""
    hoy, sellos = ahora.date().isoformat(), {}
    datos = carga(panel, hoy=hoy, **copias)
    for tema, m in TEMAS.items():
        for ronda, momento, desde in m.ventanas(datos, panel, hoy):
            usados = m.visto(datos, ronda, momento)["insumos"]
            for (objetivo, rival), filas in recorre(tema, momento, datos, ronda).items():
                if not filas or filas[-1]["ronda"] != ronda:
                    continue
                o, x = OBJETIVOS[objetivo], filas[-1]
                valor = _con_nombre(x["valor"])
                s = dict(objetivo=objetivo, rival=rival, ronda=m.carpeta(ronda), momento=momento, periodo=x["periodo"], unidad=o["unidad"], valor=valor, bandas=x["bandas"],
                         sellado=ahora.isoformat(timespec="seconds"), corte=x["corte"], dato_desde=desde[objetivo],
                         insumos={i: dict(ultimo=usados[i][0], valor=usados[i][1]) for i in o["rivales"][rival]["usa"]}, datos_del_sitio=panel["estado"]["actualizado"], codigo=codigo, corrida=corrida)
                if rival == OFICIAL and hasattr(m, "movio"):
                    s["movio"] = m.movio(datos, ronda, momento)
                sellos[sello.nombre(s)] = s
    return sellos


def main():
    datos = carga()
    c, h = califica(datos, [x for x in sello.lee() if x["objetivo"] in OBJETIVOS])
    (SALIDA / "variables.json").write_text(json.dumps(c, ensure_ascii=False, indent=1) + "\n")
    for tema in TEMAS:
        (SALIDA / f"historico_{tema}.csv").write_text(en_csv(tema, h))
    (SALIDA / "igae_pasos.csv").write_text(igae.en_csv(datos))
    (SALIDA / "variables.md").write_text(en_texto(c))
    print(en_texto(c))


if __name__ == "__main__":
    main()
