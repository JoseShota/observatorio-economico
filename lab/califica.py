"""Califica a cada competidor y deja los resultados en pronosticos/, listos para la página, la API y el MCP.

- calificaciones.json: error, sesgo, cobertura y comparación, en el historial y en los pronósticos sellados
- historico.csv: cada pronóstico del historial con su dato, para repetir el cálculo en una hoja de cálculo
- README.md: la tabla para leerse en GitHub

El historial se reconstruye hoy con lo que se sabía en cada fecha; los sellados se guardaron de verdad antes del dato. No se mezclan.

    python -m lab.califica
"""
import csv, io, json

from app import revisiones
from lab import metricas, rivales, sello, versiones

SALIDA = revisiones.RAIZ / "pronosticos"
PANDEMIA = ("2020", "2021")
MUESTRAS = {"todo": ("Desde 2005", lambda p: p >= "2005"), "sin_pandemia": ("Desde 2005, sin 2020 ni 2021", lambda p: p >= "2005" and p[:4] not in PANDEMIA),
            "desde_2020": ("Desde 2020", lambda p: p >= "2020")}


def compara(objetivo, filas):
    """Califica a los competidores sobre los mismos periodos. `filas` es {rival: [pronósticos]}."""
    listas = {r: {x["periodo"]: x for x in v if x["observado"] is not None} for r, v in filas.items()}
    comunes = sorted(set.intersection(*map(set, listas.values()))) if listas else []
    if not comunes:
        return dict(n=0)
    (a, fa), (b, fb) = listas.items()
    perdida = lambda x: (x["observado"] - x["valor"]) ** 2
    dm = metricas.diebold_mariano({p: perdida(fa[p]) - perdida(fb[p]) for p in comunes}, rivales.OBJETIVOS[objetivo]["pasos"])
    r = {k: metricas.resumen([v[p] for p in comunes]) for k, v in listas.items()}
    menor = min(r, key=lambda k: r[k]["recm"])
    return dict(n=len(comunes), desde=comunes[0], hasta=comunes[-1], rivales=r, diebold_mariano=dm, menor_error=menor, distinguible=bool(dm and dm["p"] < .05))


def historial(datos, cambios=()):
    return {o: {r: rivales.recorre(o, r, datos, cambios) for r in x["rivales"]} for o, x in rivales.OBJETIVOS.items()}


def califica(datos, cambios=(), sellos=()):
    h, objetivos = historial(datos, cambios), []
    for o, x in rivales.OBJETIVOS.items():
        guardados = {r: [s | dict(observado=datos[x["serie"]].get(s["periodo"])) for s in sellos if (s["objetivo"], s["rival"]) == (o, r)] for r in x["rivales"]}
        objetivos.append(dict(
            id=o, nombre=x["nombre"], serie=x["serie"], unidad=x["unidad"], meses_adelante=x["adelante"], rivales={r: y["nombre"] for r, y in x["rivales"].items()},
            historial=[dict(muestra=k, nombre=nombre, **compara(o, {r: [f for f in v if dentro(f["periodo"])] for r, v in h[o].items()})) for k, (nombre, dentro) in MUESTRAS.items()],
            sellados=dict(guardados=sum(map(len, guardados.values())), **compara(o, guardados))))
    return dict(hasta=max(datos["mx_inflacion_mes"]), objetivos=objetivos), h


def en_csv(h):
    b = io.StringIO()
    w = csv.writer(b, lineterminator="\n")
    w.writerow(["objetivo", "competidor", "ronda", "corte", "periodo", "pronostico", "banda80_baja", "banda80_alta", "observado", "error"])
    for o, lista in h.items():
        for r, filas in lista.items():
            for x in filas:
                w.writerow([o, r, x["ronda"], rivales.corte(x["ronda"]), x["periodo"], x["valor"], *(x["bandas"]["80"] if x["bandas"] else ("", "")),
                            *(("", "") if x["observado"] is None else (x["observado"], round(x["observado"] - x["valor"], 4)))])
    return b.getvalue()


def _frase(m, nombres):
    gana, p = nombres[m["menor_error"]].split(":")[0], m["diebold_mariano"] and m["diebold_mariano"]["p"]
    if m["distinguible"]:
        return f"{m['nombre']}: se equivoca menos «{gana}», y es difícil atribuirlo al azar (p {'< 0.001' if p < .001 else f'= {p:.3f}'})."
    return f"{m['nombre']}: el menor error es de «{gana}», pero " + ("hay muy pocos meses para compararlos." if p is None else f"la diferencia puede ser azar (p = {p:.2f}).")


def en_texto(c):
    lineas = ["# Calificaciones", "", "Este archivo lo escribe `python -m lab.califica`; no se edita a mano. Las reglas están en [lab/README.md](../lab/README.md).", "",
              f"Datos hasta {c['hasta']}. Fuentes: INPC de INEGI y encuesta de expectativas de Banco de México; los errores son cálculo propio, en puntos porcentuales.", "",
              "- **RECM**: raíz del error cuadrático medio. Castiga más los errores grandes. Menos es mejor.", "- **EAM**: error absoluto medio, el tamaño típico del error.",
              "- **Sesgo**: positivo si la inflación salió, en promedio, más alta que lo pronosticado.",
              "- **Cobertura**: de cada cien datos, cuántos cayeron dentro de la banda de 80 %. Lo ideal es 80.", ""]
    for o in c["objetivos"]:
        lineas += [f"## {o['nombre']}", "", "| Muestra | Competidor | Meses | RECM | EAM | Sesgo | Cobertura |", "|---|---|---:|---:|---:|---:|---:|"]
        for m in o["historial"]:
            for r, x in m["rivales"].items():
                cobertura = "sin banda" if x["cobertura80"] is None else f"{x['cobertura80']:.0f} de 100" + (f" ({x['n_banda']} meses)" if x["n_banda"] < x["n"] else "")
                lineas.append(f"| {m['nombre']} | {o['rivales'][r]} | {x['n']} | {x['recm']:.3f} | {x['eam']:.3f} | {x['sesgo']:+.3f} | {cobertura} |")
        s = o["sellados"]
        lineas += [""] + ["- " + _frase(m, o["rivales"]) for m in o["historial"]] + ["", f"Sellados antes del dato: {s['guardados']}. " + (
            f"Ya calificados: {s['n']} por competidor." if s["n"] else "Todavía ninguno tiene su dato.")]
        if s["n"]:
            lineas += ["", "| Competidor | Meses | RECM | EAM | Sesgo |", "|---|---:|---:|---:|---:|"]
            lineas += [f"| {o['rivales'][r]} | {x['n']} | {x['recm']:.3f} | {x['eam']:.3f} | {x['sesgo']:+.3f} |" for r, x in s["rivales"].items()]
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
