"""Los pronósticos sellados y sus calificaciones, listos para la página, la API y el MCP.

Aquí no se calcula ningún pronóstico: se leen los archivos que guarda GitHub Actions en pronosticos/ (los escriben lab/sello.py y
lab/califica.py). Solo se agrega el dato observado, si ya se publicó.
"""
import csv, json
from pathlib import Path

CARPETA = Path(__file__).parent.parent / "pronosticos"
REPOSITORIO = "https://github.com/JoseShota/observatorio-economico"
REGLAS, MODELOS = f"{REPOSITORIO}/blob/main/lab/README.md", f"{REPOSITORIO}/blob/main/lab/inflacion/README.md"
OFICIAL = "promedio"  # el competidor que el observatorio presenta como su pronóstico


def calificaciones():
    return json.loads((CARPETA / "calificaciones.json").read_text())


def _orden(momentos):
    """Del sello más viejo al más nuevo: por mes y, dentro del mes, por momento."""
    return lambda x: (x["ronda"], momentos.index(x["momento"]))


def rondas(objetivo, observado, orden):
    """Los sellos de un objetivo, juntos por mes y momento, del más nuevo al más viejo. `observado` es {periodo: valor}.
    `promedia` son los modelos que entraron en el pronóstico oficial: uno que se selló después no lo cambia. La fecha del grupo es la del oficial."""
    grupos = {}
    for a in sorted((CARPETA / "sellados").glob("*/*.json")):
        x = dict(momento="encuesta") | json.loads(a.read_text())  # los primeros sellos no traían el momento
        if x["objetivo"] != objetivo["id"]:
            continue
        g = grupos.setdefault((x["ronda"], x["momento"]), dict(ronda=x["ronda"], momento=x["momento"], periodo=x["periodo"], sellado=x["sellado"], dato_desde=x["dato_desde"],
                                                               observado=observado.get(x["periodo"]), datos_hasta=None, pronosticos=[]))
        if x["rival"] == OFICIAL:
            g["datos_hasta"] = x["insumos"].get("q_inpc", {}).get("ultimo")  # la última quincena que conocía
            g |= {k: x[k] for k in ("movio",) if k in x}  # el IGAE dice además cuánto lo movió cada dato
        g["pronosticos"].append(dict(rival=x["rival"], nombre=objetivo["rivales"].get(x["rival"], x["rival"]), valor=x["valor"], bandas=x["bandas"], sellado=x["sellado"], insumos=x["insumos"],
                                     archivo=f"{REPOSITORIO}/blob/main/pronosticos/sellados/{a.parent.name}/{a.name}", corrida=x["corrida"]))
    lista = list(objetivo["rivales"])
    for g in grupos.values():
        oficial = next((x["sellado"] for x in g["pronosticos"] if x["rival"] == OFICIAL), None)
        g["sellado"] = oficial or max(x["sellado"] for x in g["pronosticos"])
        g["promedia"] = [r for r in lista if r not in (OFICIAL, objetivo.get("contra", "encuesta"), objetivo["regla"]) and any(x["rival"] == r and x["sellado"] <= (oficial or "") for x in g["pronosticos"])]
        g["pronosticos"].sort(key=lambda x: (x["rival"] != OFICIAL, lista.index(x["rival"]) if x["rival"] in lista else len(lista)))
    return sorted(grupos.values(), key=orden, reverse=True)


def consulta(panel, objetivo=None):
    """Lo sellado y las calificaciones de cada objetivo. `sellados` va del más nuevo al más viejo: el primero es el pronóstico vigente."""
    c = calificaciones()
    if objetivo and objetivo not in [o["id"] for o in c["objetivos"]]:
        raise KeyError(f"No existe el objetivo '{objetivo}'. Opciones: {', '.join(o['id'] for o in c['objetivos'])}.")
    series, salida = {s["id"]: dict(s["datos"]) for s in panel["series"]}, []
    for o in c["objetivos"]:
        if objetivo in (None, o["id"]):
            momentos = {s["momento"]: s["nombre"] for s in o["sellados"]}
            salida.append({k: v for k, v in o.items() if k != "sellados"} | dict(momentos=momentos, calificacion_sellados=o["sellados"],
                                                                             sellados=rondas(o, series.get(o["serie"], {}), _orden(list(momentos)))))
    return dict(hasta=c["hasta"], oficial=OFICIAL, reglas=REGLAS, modelos=MODELOS,
                nota="Pronósticos de cálculo propio con el INPC de INEGI. La banda de 80 % es el intervalo que habría contenido ocho de cada diez errores pasados. "
                     "El historial se reconstruyó con lo que se sabía en cada fecha; los sellados se guardaron antes del dato.", objetivos=salida)


def _numero(x):
    return float(x) if x else None


def historia(objetivo, momento="encuesta"):
    """Cada pronóstico del historial reconstruido, junto al dato: una fila por competidor y mes."""
    with (CARPETA / "historico.csv").open() as fh:
        filas = [r for r in csv.DictReader(fh) if (r["objetivo"], r["momento"]) == (objetivo, momento)]
    if not filas:
        raise KeyError(f"No hay historial de '{objetivo}' en el momento '{momento}'.")
    return [{k: r[k] for k in ("competidor", "ronda", "corte", "periodo")} | {k: _numero(r[k]) for k in ("pronostico", "banda80_baja", "banda80_alta", "observado", "error")} for r in filas]
