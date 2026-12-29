"""El promedio mensual del dólar, al mes siguiente y a 12 meses. La especificación y sus razones están en README.md; se fijó antes de ver resultados.

Ningún modelo se estima: los dos propios salen del último FIX, de la diferencia de tasas y de la distancia del tipo de cambio real a su promedio.
"""
import functools, math

from app import transforma as t

INICIO, VENTANA, MINIMO = "1996-01", 180, 60  # meses del promedio del tipo de cambio real
MITAD = 36  # meses en que se corrige la mitad de la distancia
MEMORIA = .94  # peso que conserva cada día la volatilidad (RiskMetrics)
PRIMERA = "2001-01"  # la primera ronda: cinco años después de INICIO


def sin_cambio(d, h):
    return d["fix"]


def encuesta(d, h):
    return d["encuesta"][h]


def tasas(d, h):
    """El último FIX más la diferencia de tasas durante el plazo. El promedio de un mes queda a la mitad de ese mes."""
    return d["fix"] * ((1 + d["tasa_mx"] / 100) / (1 + d["tasa_eua"] / 100)) ** ((h - .5) / 12)


def poder_de_compra(d, h):
    """El tipo de cambio real recorre hacia su promedio lo que le toca en el plazo; los precios relativos no cambian."""
    q = d["real"]
    if len(q) < MINIMO:
        return None
    distancia = math.log(d["fix"]) + d["precios"] - sum(q) / len(q)
    return d["fix"] * math.exp(-distancia * (1 - .5 ** ((h - .5) / MITAD)))


def promedio(d, h):
    v = [m(d, h) for m in (tasas, poder_de_compra)]
    return None if None in v else sum(v) / len(v)


def _de(modelo, h):
    return lambda d: modelo(d, h)


def _rivales(h, usa_encuesta):
    fix, tipos, precios = "FIX", ("Tasa objetivo de Banxico", "Tasa de la Reserva Federal"), ("INPC", "IPC de Estados Unidos")
    return {k: dict(nombre=nombre, calcula=_de(f, h), usa=usa) for k, nombre, f, usa in (
        ("promedio", "Promedio de los modelos propios", promedio, (fix, *tipos, *precios)), ("encuesta", "Encuesta de Banxico, mediana", encuesta, (usa_encuesta,)),
        ("sin_cambio", "Sin cambio: el último FIX", sin_cambio, (fix,)), ("tasas", "Paridad de tasas", tasas, (fix, *tipos)), ("ppa", "Poder de compra", poder_de_compra, (fix, *precios)))}


MUESTRAS = [dict(id="todo", nombre="Desde 2008", dentro=lambda p: p >= "2008"), dict(id="sin_pandemia", nombre="Desde 2008, sin 2020 ni 2021", dentro=lambda p: p >= "2008" and p[:4] not in ("2020", "2021")),
            dict(id="desde_2020", nombre="Desde 2020", dentro=lambda p: p >= "2020")]
_comun = dict(tema="dolar", unidad="pesos por dólar", error="porcentaje", regla="sin_cambio", muestras=MUESTRAS, momentos={"encuesta": "Al terminar el mes, con la encuesta publicada"}, ventana=120, minimo=60)
OBJETIVOS = {
    "dolar_mes": _comun | dict(nombre="El dólar del mes siguiente", adelante=1, pasos=1, escala=True, rivales=_rivales(1, "Encuesta, mes siguiente")),
    "dolar_12m": _comun | dict(nombre="El dólar a 12 meses", adelante=12, pasos=12, escala=False, rivales=_rivales(12, "Encuesta, 12 meses")),
}


# ---------------------------------------------------------------- lo que se sabía
@functools.lru_cache(4)
def _series(fix, inpc, ipc):
    """Lo que no depende del corte: el FIX como lista, su promedio mensual, la volatilidad de cada día y los precios relativos."""
    fix = dict(fix)
    dias, sigma, v, antes = list(fix), {}, None, None
    for p in dias:
        if antes is not None:
            r = (100 * math.log(fix[p] / antes)) ** 2
            v = r if v is None else MEMORIA * v + (1 - MEMORIA) * r
            sigma[p] = math.sqrt(v)
        antes = fix[p]
    nivel, relativo = 0.0, {}
    ipc = dict(ipc)
    for m, x in inpc:
        nivel += math.log1p(x / 100)
        if m in ipc:
            relativo[m] = math.log(ipc[m]) - nivel
    promedio_mes, cierre = t.mensual(fix), {}
    for p in dias:
        cierre[p[:7]] = p
    return promedio_mes, cierre, sigma, relativo


def _prepara(datos):
    return _series(tuple(datos["fix"].items()), tuple(datos["inpc_mes"].items()), tuple(datos["ipc_eua"].items()))


def rondas(datos, momento="encuesta"):
    """Los meses que ya terminaron: hay un FIX posterior."""
    ultimo, m, r = max(datos["fix"])[:7], PRIMERA, []
    while m < ultimo:
        r.append(m)
        m = t.corre(m, -1)
    return r


def corte(datos, ronda, momento="encuesta"):
    return _prepara(datos)[1][ronda]


def visto(datos, ronda, momento="encuesta"):
    """Lo que se sabía al terminar el mes `ronda`. Los precios de ese mes todavía no se publicaban."""
    mes, cierre, sigma, relativo = _prepara(datos)
    dia, previos = cierre[ronda], [m for m in relativo if m < ronda]
    ultimo = max(previos)
    real = [math.log(mes[m]) + relativo[m] for m in previos if m >= max(INICIO, t.corre(ronda, VENTANA))]
    fed = max(p for p in datos["fed"] if p <= dia)
    tasa = datos["mx_tasa_objetivo"][ronda]
    return dict(conocido=ronda, fix=datos["fix"][dia], escala=sigma[dia], tasa_mx=tasa, tasa_eua=datos["fed"][fed], precios=relativo[ultimo], real=real,
                encuesta={1: datos["dolar_1"].get(ronda), 12: datos["dolar_12"].get(ronda)},
                insumos={"FIX": (dia, datos["fix"][dia]), "Tasa objetivo de Banxico": (ronda, tasa), "Tasa de la Reserva Federal": (fed, datos["fed"][fed]),
                         "INPC": (ultimo, datos["inpc_mes"][ultimo]), "IPC de Estados Unidos": (ultimo, datos["ipc_eua"][ultimo]),
                         "Encuesta, mes siguiente": (ronda, datos["dolar_1"].get(ronda)), "Encuesta, 12 meses": (ronda, datos["dolar_12"].get(ronda))})


def periodo(ronda, o):
    return t.corre(ronda, -o["adelante"])


def observado(datos, p):
    """El promedio de un mes que ya terminó."""
    return _prepara(datos)[0].get(p) if p < max(datos["fix"])[:7] else None


def avance(datos, p):
    """Lo que va de un mes que ya empezó y no termina."""
    dias = {k: v for k, v in datos["fix"].items() if k[:7] == p}
    return dict(dias=len(dias), hasta=max(dias), promedio=round(sum(dias.values()) / len(dias), 4)) if dias and p == max(datos["fix"])[:7] else None


def carpeta(ronda):
    return ronda


def ventanas(datos, panel, hoy):
    """Del día en que sale la encuesta al 10 del mes siguiente. El promedio del mes se empieza a conocer a la mitad."""
    m = t.corre(hoy[:7], 1)
    if int(hoy[8:]) > 10 or m not in rondas(datos) or m not in datos["dolar_1"] or m not in datos["dolar_12"]:
        return []
    return [(m, "encuesta", {k: f"{periodo(m, o)}-16" for k, o in OBJETIVOS.items()})]
