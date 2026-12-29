"""El crecimiento del PIB en el trimestre en curso, en su primera cifra. La especificación y sus razones están en README.md; se fijó antes de ver resultados.

Cada modelo recibe una foto de los datos como se veían en su fecha (datos/pib_fotos.json), con todo en cambio porcentual contra el periodo anterior.
"""
import numpy as np

from app import transforma as t
from lab.variables import datos as insumos

TRIMESTRES, MINIMO, REZAGOS = 40, 20, 4
MESES, REZAGOS_MES = 120, 6
LEJOS = 6  # rangos intercuartílicos: más allá, el dato no entra en la estimación


def atipicos(x):
    """Qué renglones tienen algún dato demasiado lejos de la mediana de su columna."""
    bajo, centro, alto = np.percentile(x, (25, 50, 75), axis=0)
    return (np.abs(x - centro) > LEJOS * (alto - bajo)).any(axis=1)


def inercia(y, ventana, maximo, pasos):
    """Sigue una serie `pasos` periodos con sus propios rezagos. El BIC escoge cuántos, sobre la misma muestra para todos los candidatos."""
    n = min(ventana, len(y) - maximo)
    x = np.column_stack([y[len(y) - n - i:len(y) - i] for i in range(maximo + 1)])  # la primera columna es el dato; las demás, sus rezagos
    x = x[~atipicos(x)]
    mejor = None
    for p in range(maximo + 1):
        a = np.column_stack([np.ones(len(x)), x[:, 1:p + 1]])
        b = np.linalg.lstsq(a, x[:, 0], rcond=None)[0]
        bic = len(x) * np.log(max(((x[:, 0] - a @ b) ** 2).mean(), 1e-12)) + (p + 1) * np.log(len(x))
        if mejor is None or bic < mejor[0] - 1e-9:
            mejor = bic, b
    b, y = mejor[1], list(y)
    for _ in range(pasos):
        y.append(b[0] + sum(c * y[-1 - i] for i, c in enumerate(b[1:])))
    return y[len(y) - pasos:]


def por_trimestre(cambios, trimestre):
    """{trimestre: cambio del promedio trimestral}, con los meses que faltan hasta el final de `trimestre` completados con la inercia de la serie."""
    fin, ultimo = insumos.mes_final(trimestre), max(cambios)
    faltan, p = 0, ultimo
    while p < fin:
        p, faltan = t.corre(p, -1), faltan + 1
    todos = dict(cambios)
    if faltan:
        for i, v in enumerate(inercia(np.array(list(cambios.values())), MESES, REZAGOS_MES, faltan), 1):
            todos[t.corre(ultimo, -i)] = v
    nivel, suma, cuantos = 1.0, {}, {}
    for m, v in todos.items():
        nivel *= 1 + v / 100
        q = insumos.trimestre_de(m)
        suma[q], cuantos[q] = suma.get(q, 0) + nivel, cuantos.get(q, 0) + 1
    completos = {q: s / 3 for q, s in suma.items() if cuantos[q] == 3 and q <= trimestre}
    return t.variacion(completos, 1)


def _regla(d):
    y = list(d["pib"].values())[-TRIMESTRES:]
    return sum(y) / len(y)


def _inercia(d):
    q, pasos = max(d["pib"]), 0
    while q < d["trimestre"]:
        q, pasos = t.corre(q, -1), pasos + 1
    return float(inercia(np.array(list(d["pib"].values())), TRIMESTRES, REZAGOS, pasos)[-1])


def ecuacion(d, series):
    """El PIB contra el cambio de cada serie en el mismo trimestre."""
    x = [por_trimestre(d[s], d["trimestre"]) for s in series]
    comunes = [q for q in d["pib"] if all(q in s for s in x)][-TRIMESTRES:]
    if len(comunes) < MINIMO:
        return None
    m = np.array([[d["pib"][q], *(s[q] for s in x)] for q in comunes])
    m = m[~atipicos(m)]
    b = np.linalg.lstsq(np.column_stack([np.ones(len(m)), m[:, 1:]]), m[:, 0], rcond=None)[0]
    return float(b[0] + sum(c * s[d["trimestre"]] for c, s in zip(b[1:], x)))


def _puente(d):
    return ecuacion(d, ("industria", "menudeo"))


def _eua(d):
    return ecuacion(d, ("eua",))


def _promedio(d):
    v = [m(d) for m in (_inercia, _puente, _eua)]
    return None if None in v else sum(v) / len(v)


P, I, M, E, S = "PIB", "Actividad industrial", "Ventas al menudeo", "Producción industrial de Estados Unidos", "Encuesta de Banxico"
MUESTRAS = [dict(id="todo", nombre="Desde 2014", dentro=lambda p: p >= "2014-Q2"), dict(id="sin_pandemia", nombre="Desde 2014, sin 2020 ni 2021", dentro=lambda p: p >= "2014-Q2" and p[:4] not in ("2020", "2021")),
            dict(id="desde_2022", nombre="Desde 2022", dentro=lambda p: p >= "2022")]
OBJETIVOS = {"pib_trimestre": dict(
    tema="pib", nombre="El PIB del trimestre en curso", unidad="% trimestral", error="puntos", regla="normal", muestras=MUESTRAS, adelante=0, pasos=1, escala=False, ventana=40, minimo=20,
    momentos={"antes": "Al empezar el trimestre", "encuesta": "Al cerrar el trimestre"},
    rivales={k: dict(nombre=nombre, calcula=f, usa=usa) for k, nombre, f, usa in (
        ("promedio", "Promedio de los modelos propios", _promedio, (P, I, M, E)), ("encuesta", "Encuesta de Banxico, mediana", lambda d: d["encuesta"], (S,)),
        ("normal", "Lo normal: el promedio de diez años", _regla, (P,)), ("inercia", "Inercia", _inercia, (P,)), ("puente", "Puente", _puente, (P, I, M)), ("eua", "Estados Unidos", _eua, (P, E)))})}


# ---------------------------------------------------------------- lo que se sabía
def rondas(datos, momento):
    return sorted(k[:7] for k in datos["fotos"] if k.endswith("-" + momento))


def corte(datos, ronda, momento):
    return f"{insumos.mes_del_corte(ronda, momento)}-05"


def visto(datos, ronda, momento):
    f = datos["fotos"][f"{ronda}-{momento}"]
    d = {k: insumos.abre(f[k]) for k in insumos.EDICIONES}
    pregunta = t.corre(insumos.mes_final(ronda), 2 if momento == "antes" else 0)
    encuesta = datos["pib_trimestre"].get(pregunta)
    return d | dict(conocido=max(d["pib"]), trimestre=ronda, encuesta=encuesta, escala=1, origen=f["origen"],
                    insumos={n: (max(d[k]), d[k][max(d[k])]) for n, k in ((P, "pib"), (I, "industria"), (M, "menudeo"), (E, "eua"))} | {S: (pregunta, encuesta)})


def periodo(ronda, o):
    return ronda


def observado(datos, p):
    x = datos["primera"].get(p)
    return x and x["valor"]


def carpeta(ronda):
    return insumos.mes_final(ronda)


def ventanas(datos, panel, hoy):
    """Mientras exista la foto y falte la primera cifra. INEGI anuncia el día; si el calendario todavía no lo trae, no antes del 28 del mes que sigue al trimestre."""
    abiertas = []
    for momento in ("antes", "encuesta"):
        for q in rondas(datos, momento):
            if q < insumos.EN_VIVO or q in datos["primera"]:
                continue
            mes = t.corre(insumos.mes_final(q), -1)
            sale = next((x["fecha"] for x in panel["calendario"] or [] if x["fecha"][:7] == mes and "PIB, estimación oportuna" in x["nombres"]), None)
            if momento == "encuesta" and not sale and hoy[:7] >= mes:
                continue  # sin fecha oficial no se puede asegurar que el sello sea anterior al dato
            limite = sale or f"{mes}-28"
            tarde = momento == "antes" and hoy[:7] > insumos.mes_del_corte(q, momento)
            if hoy < limite and not tarde:
                abiertas.append((q, momento, {"pib_trimestre": limite}))
    return abiertas
