"""Califica a cada competidor y deja los resultados en pronosticos/, listos para la página, la API y el MCP.

- calificaciones.json: error, sesgo, cobertura y comparación, en el historial y en los pronósticos sellados
- historico.csv: cada pronóstico del historial con su dato, para repetir el cálculo en una hoja de cálculo
- README.md: la tabla para leerse en GitHub

El historial se reconstruye hoy con lo que se sabía en cada fecha; los sellados se guardaron de verdad antes del dato. No se mezclan.

    python -m lab.califica
"""
import csv, functools, io, json, multiprocessing
from concurrent.futures import ProcessPoolExecutor

from app import revisiones
from lab import metricas, rivales, sello, versiones

SALIDA = revisiones.RAIZ / "pronosticos"
PANDEMIA = ("2020", "2021")
MUESTRAS = {"todo": ("Desde 2005", lambda p: p >= "2005"), "sin_pandemia": ("Desde 2005, sin 2020 ni 2021", lambda p: p >= "2005" and p[:4] not in PANDEMIA),
            "desde_2020": ("Desde 2020", lambda p: p >= "2020")}


def _pareja(objetivo, rival, contra, listas):
    """Un competidor frente a otro, en los meses que tienen los dos."""
    fa, fb = listas[rival], listas[contra]
    comunes = sorted(fa.keys() & fb.keys())
    if not comunes:
        return None
    recm = {k: metricas.resumen([v[p] for p in comunes])["recm"] for k, v in ((rival, fa), (contra, fb))}
    perdida = lambda x: (x["observado"] - x["valor"]) ** 2
    dm = metricas.diebold_mariano({p: perdida(fa[p]) - perdida(fb[p]) for p in comunes}, rivales.OBJETIVOS[objetivo]["pasos"])
    return dict(rival=rival, contra=contra, n=len(comunes), diebold_mariano=dm, menor_error=min(recm, key=recm.get), distinguible=bool(dm and dm["p"] < .05))


def compara(objetivo, filas, mismos_meses=True):
    """Califica a los competidores. `filas` es {rival: [pronósticos]}. En el historial todos se miden sobre los mismos meses; en los sellados,
    cada uno sobre los suyos, porque no todos empezaron a la vez, y las comparaciones usan solo los meses en común."""
    regla = rivales.OBJETIVOS[objetivo]["regla"]
    listas = {r: {x["periodo"]: x for x in v if x["observado"] is not None} for r, v in filas.items()}
    if mismos_meses and listas:
        comunes = set.intersection(*map(set, listas.values()))
        listas = {r: {p: x for p, x in v.items() if p in comunes} for r, v in listas.items()}
    listas = {r: v for r, v in listas.items() if v}
    meses = sorted(set().union(*listas.values()))
    if not meses:
        return dict(n=0)
    parejas = [_pareja(objetivo, r, contra, listas) for contra in (regla, "encuesta") if contra in listas
               for r in listas if r != contra and not (contra == "encuesta" and r == regla)]
    return dict(n=len(meses), desde=meses[0], hasta=meses[-1], rivales={k: metricas.resumen([v[p] for p in sorted(v)]) for k, v in listas.items()},
                comparaciones=[x for x in parejas if x])


def _un_momento(datos, cambios, momento):
    return rivales.recorre_varios(rivales.compiten(momento), datos, cambios, momento=momento)


def historial(datos, cambios=()):
    """{objetivo: {momento: {rival: [pronósticos]}}}. Los momentos no dependen uno del otro: cada uno se calcula en su propio proceso."""
    with ProcessPoolExecutor(len(rivales.MOMENTOS), multiprocessing.get_context("spawn")) as procesos:
        partes = dict(zip(rivales.MOMENTOS, procesos.map(functools.partial(_un_momento, datos, cambios), rivales.MOMENTOS)))
    return {o: {k: {r: v for (de, r), v in partes[k].items() if de == o} for k in rivales.MOMENTOS} for o in rivales.OBJETIVOS}


def califica(datos, cambios=(), sellos=()):
    h, objetivos = historial(datos, cambios), []
    for o, x in rivales.OBJETIVOS.items():
        guardados = {k: {r: [s | dict(observado=datos[x["serie"]].get(s["periodo"])) for s in sellos if (s["objetivo"], s["rival"], s["momento"]) == (o, r, k)]
                         for r, y in x["rivales"].items() if k in y["momentos"]} for k in rivales.MOMENTOS}
        objetivos.append(dict(
            id=o, nombre=x["nombre"], serie=x["serie"], unidad=x["unidad"], meses_adelante=x["adelante"], regla=x["regla"],
            rivales={r: y["nombre"] for r, y in x["rivales"].items()},
            historial=[dict(momento=k, muestra=m, nombre=nombre, **compara(o, {r: [f for f in v if dentro(f["periodo"])] for r, v in h[o][k].items()}))
                       for k in rivales.MOMENTOS for m, (nombre, dentro) in MUESTRAS.items()],
            sellados=[dict(momento=k, nombre=rivales.MOMENTOS[k], guardados=sum(map(len, v.values())), **compara(o, v, mismos_meses=False)) for k, v in guardados.items()]))
    return dict(hasta=max(datos["mx_inflacion_mes"]), objetivos=objetivos), h


def en_csv(h):
    b = io.StringIO()
    w = csv.writer(b, lineterminator="\n")
    w.writerow(["objetivo", "momento", "competidor", "ronda", "corte", "periodo", "pronostico", "banda80_baja", "banda80_alta", "observado", "error"])
    for o, momentos in h.items():
        for k, lista in momentos.items():
            for r, filas in lista.items():
                for x in filas:
                    w.writerow([o, k, r, x["ronda"], rivales.corte(x["ronda"], k), x["periodo"], x["valor"], *(x["bandas"]["80"] if x["bandas"] else ("", "")),
                                *(("", "") if x["observado"] is None else (x["observado"], round(x["observado"] - x["valor"], 4)))])
    return b.getvalue()


def _frente_a(m, rival, contra):
    """«−28 % (p < 0.001)»: cuánto cambia el error al usar a este competidor y no al otro."""
    x = next((c for c in m["comparaciones"] if (c["rival"], c["contra"]) == (rival, contra)), None)
    if not x:
        return "—"
    cambio = round(100 * (m["rivales"][rival]["recm"] / m["rivales"][contra]["recm"] - 1))
    p = x["diebold_mariano"] and x["diebold_mariano"]["p"]
    texto = f"{'−' if cambio < 0 else '+' if cambio else ''}{abs(cambio)} %" + ("" if p is None else " (p < 0.001)" if p < .001 else f" (p = {p:.2f})" if p >= .01 else f" (p = {p:.3f})")
    return f"**{texto}**" if x["distinguible"] else texto


def _tabla(o, bloques):
    """`bloques`: [(muestra, calificación)]."""
    encuesta = any("encuesta" in m["rivales"] for _, m in bloques)
    cab = ["Muestra", "Competidor", "Meses", "RECM", "EAM", "Sesgo", "Cobertura", "Frente a la regla simple"] + ["Frente a la encuesta"] * encuesta
    lineas = ["| " + " | ".join(cab) + " |", "|---|---|---:|---:|---:|---:|---:|---:|" + "---:|" * encuesta]
    for nombre, m in bloques:
        for r, x in m["rivales"].items():
            cobertura = "sin banda" if x["cobertura80"] is None else f"{x['cobertura80']:.0f} de 100" + (f" ({x['n_banda']} meses)" if x["n_banda"] < x["n"] else "")
            fila = [nombre, o["rivales"][r], x["n"], f"{x['recm']:.3f}", f"{x['eam']:.3f}", f"{x['sesgo']:+.3f}", cobertura, _frente_a(m, r, o["regla"])]
            lineas.append("| " + " | ".join(map(str, fila + [_frente_a(m, r, "encuesta")] * encuesta)) + " |")
    return lineas


def en_texto(c):
    lineas = ["# Calificaciones", "", "Este archivo lo escribe `python -m lab.califica`; no se edita a mano. Las reglas están en [lab/README.md](../lab/README.md) y los modelos propios, en [lab/inflacion/README.md](../lab/inflacion/README.md).", "",
              f"Datos hasta {c['hasta']}. Fuentes: INPC de INEGI y encuesta de expectativas de Banco de México; los pronósticos propios y los errores son cálculo propio, en puntos porcentuales.", "",
              "- **RECM**: raíz del error cuadrático medio. Castiga más los errores grandes. Menos es mejor.", "- **EAM**: error absoluto medio, el tamaño típico del error.",
              "- **Sesgo**: positivo si la inflación salió, en promedio, más alta que lo pronosticado.",
              "- **Cobertura**: de cada cien datos, cuántos cayeron dentro de la banda de 80 %. Lo ideal es 80.",
              "- **Frente a**: cuánto cambia la RECM respecto de ese rival. Con signo menos, se equivoca menos. Va en negritas si es difícil atribuir la diferencia al azar (p menor que 0.05).", ""]
    for o in c["objetivos"]:
        lineas += [f"## {o['nombre']}", ""]
        for k, nombre in rivales.MOMENTOS.items():
            lineas += [f"### {nombre}", ""] + _tabla(o, [(m["nombre"], m) for m in o["historial"] if m["momento"] == k and m["n"]]) + [""]
        lineas += ["### Sellados antes del dato", ""]
        lineas += [f"- {s['nombre']}: " + ("ninguno todavía." if not s["guardados"] else f"{s['guardados']}, " + (f"con {s['n']} {'mes ya calificado' if s['n'] == 1 else 'meses ya calificados'}." if s["n"] else "a la espera del dato.")) for s in o["sellados"]]
        if any(s["n"] for s in o["sellados"]):
            lineas += [""] + _tabla(o, [(s["nombre"], s) for s in o["sellados"] if s["n"]])
        lineas.append("")
    return "\n".join(lineas)


def main():
    c, h = califica(versiones.series(), revisiones.lee(), sello.lee())
    SALIDA.mkdir(exist_ok=True)
    (SALIDA / "calificaciones.json").write_text(json.dumps(c, ensure_ascii=False, indent=1) + "\n")
    (SALIDA / "historico.csv").write_text(en_csv(h))
    (SALIDA / "README.md").write_text(en_texto(c))
    print(en_texto(c))


if __name__ == "__main__":
    main()
