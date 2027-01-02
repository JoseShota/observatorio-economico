"""Los pronósticos del dólar, de la próxima decisión de Banxico, del PIB y del IGAE, listos para la página, la API y el MCP.

Aquí no se calcula ningún modelo: se lee lo que guarda GitHub Actions en pronosticos/ (lo escriben lab/sello.py y lab/variables/motor.py). Cada pronóstico
es de una de dos clases. Uno sellado se guardó antes del dato y no cambia. Uno reconstruido se rehízo con lo que se sabía en su fecha; solo se enseña
mientras no hay sello de esa ronda, y siempre se dice cuál es.
"""
import bisect, csv, functools, json, math

from app import pronosticos as lab

OFICIAL, RESULTADOS = lab.OFICIAL, ("baja", "igual", "alza")
REGLAS = f"{lab.REPOSITORIO}/blob/main/lab/variables/README.md"
TEMA = {"dolar_mes": "dolar", "dolar_12m": "dolar", "decision": "banxico", "pib_trimestre": "pib", "igae_mes": "igae"}
NOTA = {"dolar": "Promedio mensual del tipo de cambio FIX, en pesos por dólar. Cálculo propio con datos de Banco de México, INEGI, la Reserva Federal y la OCDE. El error (recm) va en %.",
        "banxico": "Probabilidad de que la tasa objetivo baje, se quede igual o suba en la próxima decisión. Cálculo propio con datos de Banco de México, INEGI y la Reserva Federal. "
                   "El error es el RPS, de 0 (perfecto) a 1.",
        "pib": "Cambio del PIB frente al trimestre anterior, con ajuste estacional, en la primera cifra que publica INEGI. Cálculo propio con datos de INEGI y las ediciones de la OCDE. El error (recm) va en puntos.",
        "igae": "Cambio del IGAE frente al mes anterior, con ajuste estacional, en la primera cifra que publica INEGI. Cálculo propio con los boletines de INEGI y las ediciones de la OCDE. El error (recm) va en puntos. "
                "En `reconstruidos`, `movio` dice cuánto cambió el pronóstico con cada dato."}


@functools.lru_cache(1)
def _lee(carpeta):
    return json.loads((carpeta / "variables.json").read_text())


def _objetivos():
    return {o["id"]: o | dict(tema=x["id"]) for x in _lee(lab.CARPETA)["temas"] for o in x["objetivos"]}


@functools.lru_cache(8)
def _filas(carpeta, objetivo):
    with (carpeta / f"historico_{TEMA[objetivo]}.csv").open() as fh:
        return [r for r in csv.DictReader(fh) if r["objetivo"] == objetivo]


def historia(objetivo, momento="encuesta"):
    """Cada pronóstico del historial reconstruido, junto al dato: una fila por competidor y periodo."""
    filas = [{k: v if k in ("competidor", "ronda", "corte", "periodo") or v in RESULTADOS else lab._numero(v) for k, v in r.items() if k not in ("objetivo", "momento")}
             for r in _filas(lab.CARPETA, objetivo) if r["momento"] == momento]
    if not filas:
        raise KeyError(f"No hay historial de '{objetivo}' en el momento '{momento}'.")
    return filas


def _uno(o):
    """Un objetivo con sus sellos, del más nuevo al más viejo, y su último pronóstico reconstruido de cada momento."""
    dato = {f["periodo"]: f["observado"] for mo in o["momentos"] for f in historia(o["id"], mo)}
    momentos = list(o["momentos"])
    reconstruidos = [v | dict(pronosticos=[p | dict(nombre=o["rivales"][p["rival"]]) for p in v["pronosticos"]]) for v in o["vigente"]]
    return {k: v for k, v in o.items() if k not in ("sellados", "vigente")} | dict(
        calificacion_sellados=o["sellados"], sellados=lab.rondas(o, dato, lambda x: (x["periodo"], momentos.index(x["momento"]))), reconstruidos=reconstruidos)


def consulta(objetivo=None, tema=None):
    """Lo sellado, lo reconstruido y las calificaciones de cada objetivo."""
    o = [_uno(x) for id, x in _objetivos().items() if objetivo in (None, id) and tema in (None, x["tema"])]
    if not o:
        raise KeyError(f"No existe el objetivo '{objetivo or tema}'.")
    return dict(oficial=OFICIAL, reglas=REGLAS, notas={x["tema"]: NOTA[x["tema"]] for x in o},
                nota="Los sellados se guardaron antes del dato. Los reconstruidos se rehicieron con lo que se sabía en su corte y no cuentan como sellados.", objetivos=o)


def actual(o):
    """La apuesta que se enseña: la más nueva de las que esperan su dato y, si no hay, la última que ya lo tiene. Un sello manda sobre la misma ronda reconstruida."""
    sellados = [g for g in o["sellados"] if any(p["rival"] == OFICIAL for p in g["pronosticos"])]
    ya, momentos = {(g["periodo"], g["momento"]) for g in sellados}, list(o["momentos"])
    todas = sellados + [v for v in o["reconstruidos"] if (v["periodo"], v["momento"]) not in ya]
    return max(todas, key=lambda g: (g["observado"] is None, g["periodo"], momentos.index(g["momento"])))


def de(g, rival=OFICIAL):
    return next((p for p in g["pronosticos"] if p["rival"] == rival), None)


def cien(p):
    """Las probabilidades en por ciento, redondeadas de modo que sumen cien."""
    piso = {k: int(100 * x + 1e-9) for k, x in p.items()}
    faltan = 100 - sum(piso.values())
    return piso | {k: piso[k] + 1 for k in sorted(p, key=lambda k: piso[k] - 100 * p[k])[:faltan]}


def arriba_de(x, punto, fallas, porcentaje):
    """De cada cien casos, en cuántos el dato quedaría arriba de `x`, si nos equivocamos tanto como antes y es igual de fácil fallar para cada lado. Es la misma
    cuenta que la banda: en su orilla de arriba da diez."""
    d = 100 * math.log(x / punto) if porcentaje else x - punto
    lejos = 50 * (len(fallas) - bisect.bisect_right(fallas, abs(d))) / len(fallas)
    return lejos if d >= 0 else 100 - lejos


# ---------------------------------------------------------------- todos los objetivos juntos, para la API y el MCP
def responde(panel, objetivo=None):
    """Los de inflación; con `objetivo`, cualquiera. Sin él, `otros` dice cuáles más hay."""
    if objetivo in TEMA:
        return consulta(objetivo)
    otros = {id: o["nombre"] for id, o in _objetivos().items()}
    try:
        return lab.consulta(panel, objetivo) | (dict(otros=otros) if objetivo is None else {})
    except KeyError as e:
        raise KeyError(f"{e.args[0].removesuffix('.')}, {', '.join(otros)}.") from None


def toda_historia(objetivo, momento):
    return historia(objetivo, momento) if objetivo in TEMA else lab.historia(objetivo, momento)


def dia_20():
    """El error de la regla simple del dólar con el FIX del día 20, que es más o menos cuando contestan los especialistas. No compite; mide cuánto pesa la fecha."""
    return _lee(lab.CARPETA).get("dolar_del_dia_20")
