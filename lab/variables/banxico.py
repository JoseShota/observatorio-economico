"""La próxima decisión de Banxico: probabilidad de que la tasa objetivo baje, se quede igual o suba. La especificación y sus razones están en README.md;
se fijó antes de ver resultados.

Un pronóstico son tres probabilidades en ese orden. Cada modelo se vuelve a estimar en cada reunión con todas las decisiones anteriores.
"""
import datetime as dt, itertools

import numpy as np
from scipy import optimize
from scipy.special import expit
from sklearn.ensemble import RandomForestClassifier

from app import transforma as t
from lab.variables import datos as insumos

RESULTADOS = ("baja", "igual", "alza")
MINIMO = 40  # decisiones conocidas para el primer pronóstico
VISPERA = 5  # días antes de la decisión
ENTRE = 75  # si entre dos decisiones pasan más días, falta una en la lista
ECONOMIA, MERCADO = ("ultima", "esperada", "subyacente", "tasa_real", "fed"), ("ultima", "cetes91", "cetes28")
METAS = 3.0


# ---------------------------------------------------------------- los modelos
def _corta(theta, z):
    """Las tres probabilidades de un logit ordenado con cortes theta1 < theta2, para cada valor del índice z."""
    a, b = expit(theta[0] - z), expit(theta[0] + np.exp(theta[1]) - z)
    return np.stack([a, b - a, 1 - b], -1)


def logit_ordenado(x, y, nuevo):
    """Probabilidades de cada resultado para `nuevo`. `y` vale 0, 1 o 2. Variables estandarizadas y previa normal de varianza uno en cada coeficiente."""
    centro, escala = x.mean(0), x.std(0)
    escala = np.where(escala > 1e-9, escala, np.inf)  # una variable que no ha cambiado no dice nada
    x, nuevo, n = (x - centro) / escala, (nuevo - centro) / escala, np.arange(len(y))

    def costo(p):
        z = x @ p[2:]
        a, b = p[0], p[0] + np.exp(p[1])
        fa, fb = expit(a - z), expit(b - z)
        prob = np.maximum(np.stack([fa, fb - fa, 1 - fb])[y, n], 1e-300)
        da, db = fa * (1 - fa), fb * (1 - fb)
        # Derivadas de la probabilidad de lo que pasó respecto de cada corte; respecto del índice es menos la suma de las dos.
        ga, gb = np.where(y == 0, da, np.where(y == 1, -da, 0)) / prob, np.where(y == 1, db, np.where(y == 2, -db, 0)) / prob
        grad = np.concatenate([[(ga + gb).sum(), gb.sum() * np.exp(p[1])], -(ga + gb) @ x])
        return -np.log(prob).sum() + p[2:] @ p[2:] / 2, -grad + np.concatenate([[0, 0], p[2:]])

    baja, alza = np.mean(y == 0), np.mean(y == 2)
    logit = lambda v: np.log(v / (1 - v))
    a, b = logit(np.clip(baja, .02, .9)), logit(np.clip(1 - alza, .1, .98))
    inicio = np.concatenate([[a, np.log(max(b - a, .1))], np.zeros(x.shape[1])])
    r = optimize.minimize(costo, inicio, jac=True, method="L-BFGS-B", options=dict(ftol=1e-14, gtol=1e-8, maxiter=2000))
    return tuple(float(v) for v in _corta(r.x[:2], nuevo @ r.x[2:]))


def _logit(variables):
    def calcula(d):
        x, y, nuevo = d["matriz"](variables)
        return logit_ordenado(x, y, nuevo)
    return calcula


economia, mercado = _logit(ECONOMIA), _logit(MERCADO)


def bosque(d):
    x, y, nuevo = d["matriz"](tuple(dict.fromkeys(ECONOMIA + MERCADO)))
    m = RandomForestClassifier(500, max_features=1 / 3, min_samples_leaf=5, random_state=0).fit(x, y)
    p = dict(zip(m.classes_, m.predict_proba(nuevo[None])[0]))
    return tuple(float(p.get(k, 0)) for k in range(3))


def otras_veces(d):
    """Qué siguió a las decisiones iguales a la última, más una de cada una."""
    y = d["resultados"]
    cuenta = [1 + sum(a == y[-1] and b == k for a, b in itertools.pairwise(y)) for k in range(3)]
    return tuple(c / sum(cuenta) for c in cuenta)


def encuesta(d):
    return d["encuesta"]


def _recuerda(nombre, modelo):
    """Cada modelo se usa dos veces, solo y en el promedio: se calcula una."""
    def calcula(d):
        if nombre not in d["hechos"]:
            d["hechos"][nombre] = modelo(d)
        return d["hechos"][nombre]
    return calcula


_propios = {k: _recuerda(k, m) for k, m in dict(economia=economia, mercado=mercado, bosque=bosque).items()}


def promedio(d):
    return tuple(float(v) for v in np.mean([m(d) for m in _propios.values()], axis=0))


U, X, SU, B, FED, C1, C3, EN = ("Última decisión", "Inflación esperada a 12 meses", "Inflación subyacente", "Tasa objetivo de Banxico", "Tasa de la Reserva Federal", "Cetes a 28 días", "Cetes a 91 días",
                                "Encuesta de Banxico, baja / igual / alza")
SIEMPRE, CON_ENCUESTA = ("antes", "encuesta"), ("encuesta",)
MUESTRAS = [dict(id="todo", nombre="Todas las decisiones", dentro=lambda p: True, sin=("encuesta",)),
            dict(id="sin_pandemia", nombre="Sin 2020 ni 2021", dentro=lambda p: p[:4] not in ("2020", "2021"), sin=("encuesta",)),
            dict(id="desde_2020", nombre="Desde 2020", dentro=lambda p: p >= "2020", sin=("encuesta",)),
            dict(id="con_encuesta", nombre="Solo cuando también opinó la encuesta", dentro=lambda p: True, momentos=("encuesta",))]
OBJETIVOS = {"decision": dict(
    tema="banxico", nombre="La próxima decisión de Banxico", unidad="probabilidad", error="probabilidad", regla="otras_veces", muestras=MUESTRAS, adelante=0, pasos=1, escala=False,
    momentos={"antes": "Al terminar la reunión anterior", "encuesta": "En la víspera"},
    rivales={k: dict(nombre=nombre, calcula=f, usa=usa, momentos=momentos) for k, nombre, f, usa, momentos in (
        ("promedio", "Promedio de los modelos propios", promedio, (U, X, SU, B, FED, C1, C3), SIEMPRE), ("encuesta", "Encuesta de Banxico", encuesta, (EN,), CON_ENCUESTA),
        ("otras_veces", "Lo que siguió otras veces", otras_veces, (U,), SIEMPRE), ("economia", "Economía", _propios["economia"], (U, X, SU, B, FED), SIEMPRE),
        ("mercado", "Mercado", _propios["mercado"], (U, B, C1, C3), SIEMPRE), ("bosque", "Bosque aleatorio", _propios["bosque"], (U, X, SU, B, FED, C1, C3), SIEMPRE))})}


# ---------------------------------------------------------------- lo que se sabía
def signo(cambio):
    """0 si bajó, 1 si quedó igual, 2 si subió."""
    return 1 + (cambio > 0) - (cambio < 0)


def _ultimo(d, dia):
    p = max(x for x in d if x <= dia)
    return p, d[p]


def _mensual(d, dia, publica):
    """El último mes que ya se había publicado, a más tardar el día `publica` del mes siguiente."""
    p = max(x for x in d if f"{t.corre(x, -1)}-{publica:02d}" <= dia)
    return p, d[p]


def proxima(datos):
    """La siguiente decisión del calendario, si la lista de las anteriores está completa."""
    ultima = datos["decisiones"][-1]["fecha"]
    f = next((x["fecha"] for x in datos["proximas"] if x["nombre"] == "Decisión de Banxico" and x["fecha"] > ultima), None)
    return f if f and (dt.date.fromisoformat(f) - dt.date.fromisoformat(ultima)).days <= ENTRE else None


def _fechas(datos):
    f = [x["fecha"] for x in datos["decisiones"]]
    return f + ([proxima(datos)] if proxima(datos) else [])


def corte(datos, ronda, momento):
    """El día de la decisión anterior, o cinco días antes de esta."""
    f = _fechas(datos)
    return f[f.index(ronda) - 1] if momento == "antes" else (dt.date.fromisoformat(ronda) - dt.timedelta(VISPERA)).isoformat()


def rondas(datos, momento):
    """Las decisiones con al menos MINIMO antes, y la próxima si ya llegó su corte."""
    return [f for f in _fechas(datos)[MINIMO:] if corte(datos, f, momento) <= datos["hoy"]]


def variables(datos, i, momento):
    """Lo que se sabía antes de la decisión número `i`: ({variable: valor}, {insumo: (periodo, valor)})."""
    dia, previa = corte(datos, _fechas(datos)[i], momento), datos["decisiones"][i - 1]
    pe, esperada = _mensual(datos["mx_esperada_12m"], dia, 5)
    ps, subyacente = _mensual(datos["mx_subyacente"], dia, 10)
    pf, fed = _ultimo(datos["fed"], dia)
    (p1, c28), (p3, c91) = _ultimo(datos["cetes28"], dia), _ultimo(datos["cetes91"], dia)
    v = dict(ultima=signo(previa["cambio"]) - 1, esperada=esperada - METAS, subyacente=subyacente - datos["mx_subyacente"][t.corre(ps, 3)], tasa_real=previa["tasa"] - esperada,
             fed=fed - _ultimo(datos["fed"], previa["fecha"])[1], cetes91=c91 - c28, cetes28=c28 - previa["tasa"])
    return v, {U: (previa["fecha"], previa["cambio"]), X: (pe, esperada), SU: (ps, subyacente), B: (previa["fecha"], previa["tasa"]), FED: (pf, fed), C1: (p1, c28), C3: (p3, c91)}


def _encuesta(datos, ronda, previa, dia):
    """Los especialistas que esperan la tasa abajo, igual o arriba al cierre del trimestre de la reunión. Solo si contestaron después de la decisión anterior:
    las respuestas se reciben en la segunda mitad de cada mes."""
    meses = [m for m in datos["tasa_igual_1"] if f"{t.corre(m, -1)}-05" <= dia and f"{m}-15" > previa]
    if not meses:
        return None, None
    m = max(meses)
    q, r = insumos.trimestre_de(m), insumos.trimestre_de(ronda[:7])
    k = 0 if q == r else 1 if t.corre(r, 1) == q else None
    v = [datos[f"tasa_{x}_{k}"].get(m) for x in RESULTADOS] if k is not None else [None]
    return m, None if None in v or not sum(v) else tuple(x / sum(v) for x in v)


def visto(datos, ronda, momento):
    i = _fechas(datos).index(ronda)
    v, usa = variables(datos, i, momento)
    previas, y = _previas(datos, momento)
    y = y[:i]

    def matriz(cuales):
        return np.array([[previas[j][c] for c in cuales] for j in range(1, i)], float), np.array(y[1:i]), np.array([v[c] for c in cuales], float)

    m, e = _encuesta(datos, ronda, datos["decisiones"][i - 1]["fecha"], corte(datos, ronda, momento))
    return dict(conocido=datos["decisiones"][i - 1]["fecha"], hechos={}, resultados=y, matriz=matriz, encuesta=e, escala=1, insumos=usa | {EN: (m, e and [round(100 * x) for x in e])})


def _previas(datos, momento):
    """Las variables y el resultado de cada decisión pasada, con el mismo momento."""
    guardadas = datos.setdefault("_previas", {})
    if momento not in guardadas:
        n = len(datos["decisiones"])
        guardadas[momento] = {i: variables(datos, i, momento)[0] for i in range(1, n)}, [signo(x["cambio"]) for x in datos["decisiones"]]
    return guardadas[momento]


def periodo(ronda, o):
    return ronda


def observado(datos, p):
    return next((signo(x["cambio"]) for x in datos["decisiones"] if x["fecha"] == p), None)


def carpeta(ronda):
    return ronda[:7]


def ventanas(datos, panel, hoy):
    """Desde el día siguiente a una decisión hasta seis días antes de la próxima, y luego en los cinco días anteriores."""
    f = proxima(datos)
    if not f or not datos["decisiones"][-1]["fecha"] < hoy < f:
        return []
    return [(f, "encuesta" if hoy >= corte(datos, f, "encuesta") else "antes", {"decision": f})]
