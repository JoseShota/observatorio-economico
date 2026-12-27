"""Qué se pronostica y quién compite. La lista se fija antes de ver resultados; agregar un competidor se anota en lab/README.md.

Una ronda es un mes de la encuesta de Banxico. Su corte es el día 5 del mes siguiente: la encuesta ya se publicó y el INPC de ese mes, no.
Cada competidor es una función `(conocido, ronda) -> valor`. `conocido` trae {serie: {periodo: valor}} solo con lo publicado hasta el corte,
así que no hay manera de que use un dato futuro. Si le falta un dato devuelve None y ese mes se queda sin pronóstico.
"""
from app import transforma as t
from lab import metricas, versiones

INSUMOS = ("mx_inflacion_mes", "mx_inflacion", "mx_esperada_mes", "mx_esperada_12m")


def encuesta_mes(d, m):
    return d["mx_esperada_mes"].get(m)


def mismo_mes(d, m):
    previos = [d["mx_inflacion_mes"].get(t.corre(m, 12 * k)) for k in range(1, 6)]
    return None if None in previos else sum(previos) / 5


def encuesta_12m(d, m):
    return d["mx_esperada_12m"].get(m)


def sin_cambio(d, m):
    return d["mx_inflacion"].get(t.corre(m, 1))


# `adelante`: meses entre la ronda y el mes pronosticado. `pasos`: meses entre el último INPC conocido y el pronosticado.
OBJETIVOS = {
    "inflacion_mes": dict(nombre="Inflación del mes en curso", serie="mx_inflacion_mes", unidad="% mensual", adelante=0, pasos=1, rivales={
        "encuesta": dict(nombre="Encuesta de Banxico, mediana", calcula=encuesta_mes, usa="mx_esperada_mes"),
        "mismo_mes": dict(nombre="Promedio del mismo mes en los cinco años previos", calcula=mismo_mes, usa="mx_inflacion_mes")}),
    "inflacion_12m": dict(nombre="Inflación anual a 12 meses", serie="mx_inflacion", unidad="% anual", adelante=12, pasos=13, rivales={
        "encuesta": dict(nombre="Encuesta de Banxico, mediana", calcula=encuesta_12m, usa="mx_esperada_12m"),
        "sin_cambio": dict(nombre="Sin cambio: la última inflación anual conocida", calcula=sin_cambio, usa="mx_inflacion")}),
}


def corte(ronda):
    return f"{t.corre(ronda, -1)}-05"


def recorre(objetivo, rival, datos, cambios=(), ahora=None):
    """Todos los pronósticos de un competidor, uno por ronda y en orden, cada uno con lo que se sabía en su corte.
    `ahora` es una ronda que se arma con los datos tal como están en este momento: así se hace el pronóstico que se va a sellar."""
    o = OBJETIVOS[objetivo]
    filas = []
    for m in sorted(datos["mx_esperada_mes"]):
        if m != ahora and m not in datos["mx_inflacion"]:  # la ronda sigue abierta: aún no llega a su corte
            continue
        d = datos if m == ahora else {s: versiones.conocido(s, corte(m), datos, cambios)[0] for s in INSUMOS}
        v = o["rivales"][rival]["calcula"](d, m)
        if v is None:
            continue
        # La banda sale de los errores propios que ya se conocían en el corte.
        errores = [d[o["serie"]][x["periodo"]] - x["valor"] for x in filas if x["periodo"] in d[o["serie"]]]
        b = {str(n): metricas.banda(v, errores, n) for n in metricas.NIVELES}
        filas.append(dict(objetivo=objetivo, rival=rival, ronda=m, periodo=t.corre(m, -o["adelante"]), valor=round(v, 4), bandas=b if all(b.values()) else None))
    return [x | dict(observado=datos[o["serie"]].get(x["periodo"])) for x in filas]
