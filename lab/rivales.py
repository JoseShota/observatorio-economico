"""Qué se pronostica y quién compite. La lista se fija antes de ver resultados; agregar un competidor se anota en lab/README.md.

Una ronda es un mes, y en cada una se pronostica en dos momentos, porque no es lo mismo saber que no saber la primera quincena:
- `antes`: ya salió el INPC del mes anterior y falta la primera quincena. Aquí la encuesta de Banxico todavía no compite.
- `encuesta`: ya se publicó la encuesta y falta el INPC del mes.

Cada competidor es una función `(conocido, ronda) -> valor`. `conocido` trae {serie: {periodo: valor}} solo con lo publicado hasta el corte,
así que no hay manera de que use un dato futuro. Si le falta un dato devuelve None y ese mes se queda sin pronóstico.
Los modelos propios están en lab/inflacion/.
"""
import bisect, itertools

from app import transforma as t
from lab import metricas, versiones
from lab.inflacion import modelos

INSUMOS = ("mx_inflacion_mes", "mx_inflacion", "mx_esperada_mes", "mx_esperada_12m")
QUINCENALES = (modelos.GENERAL, *modelos.USA)  # el INPC y sus subcomponentes, para los modelos propios


def encuesta_mes(d, m):
    return d["mx_esperada_mes"].get(m)


def mismo_mes(d, m):
    previos = [d["mx_inflacion_mes"].get(t.corre(m, 12 * k)) for k in range(1, 6)]
    return None if None in previos else sum(previos) / 5


def encuesta_12m(d, m):
    return d["mx_esperada_12m"].get(m)


def sin_cambio(d, m):
    return d["mx_inflacion"].get(t.corre(m, 1))


MOMENTOS = {"antes": "Antes de la primera quincena", "encuesta": "Con la encuesta ya publicada"}
SIEMPRE, CON_ENCUESTA = ("antes", "encuesta"), ("encuesta",)


def propios(estacional, componentes):
    todos = (modelos.GENERAL, *modelos.USA)
    return {"estacional": dict(nombre="Estacional", calcula=estacional, usa=modelos.GENERAL, momentos=SIEMPRE),
            "componentes": dict(nombre="Por componentes", calcula=componentes, usa=todos, momentos=SIEMPRE),
            "promedio": dict(nombre="Promedio de los modelos propios", calcula=modelos.promedio(estacional, componentes), usa=todos, momentos=SIEMPRE)}


# `adelante`: meses entre la ronda y el mes pronosticado. `pasos`: meses entre el último INPC conocido y el pronosticado.
# `regla`: el rival más simple, contra el que se mide a los demás.
OBJETIVOS = {
    "inflacion_mes": dict(nombre="Inflación del mes en curso", serie="mx_inflacion_mes", unidad="% mensual", adelante=0, pasos=1, regla="mismo_mes", rivales={
        "encuesta": dict(nombre="Encuesta de Banxico, mediana", calcula=encuesta_mes, usa="mx_esperada_mes", momentos=CON_ENCUESTA),
        "mismo_mes": dict(nombre="Promedio del mismo mes en los cinco años previos", calcula=mismo_mes, usa="mx_inflacion_mes", momentos=SIEMPRE),
        **propios(modelos.estacional_mes, modelos.componentes_mes)}),
    "inflacion_12m": dict(nombre="Inflación anual a 12 meses", serie="mx_inflacion", unidad="% anual", adelante=12, pasos=13, regla="sin_cambio", rivales={
        "encuesta": dict(nombre="Encuesta de Banxico, mediana", calcula=encuesta_12m, usa="mx_esperada_12m", momentos=CON_ENCUESTA),
        "sin_cambio": dict(nombre="Sin cambio: la última inflación anual conocida", calcula=sin_cambio, usa="mx_inflacion", momentos=SIEMPRE),
        **propios(modelos.estacional_12m, modelos.componentes_12m)}),
}


def corte(ronda, momento="encuesta"):
    """Día en que lo de cada momento ya es público, a más tardar: el INPC del mes anterior, el 10; la encuesta, el 5 del mes siguiente."""
    return f"{ronda}-10" if momento == "antes" else f"{t.corre(ronda, -1)}-05"


def quincena(ronda, momento="encuesta"):
    """La última quincena que se conoce en cada momento. La encuesta de diciembre sale antes que la primera quincena de ese mes."""
    return f"{ronda}-q1" if momento == "encuesta" and ronda[5:] != "12" else f"{t.corre(ronda, 1)}-q2"


def visto(datos, cambios, ronda, momento, ahora=False):
    """Lo que conoce un competidor. `ahora` toma las series del sitio como están en este momento; las quincenales se cortan siempre
    y, si la copia guardada no llega a la quincena que toca, no se ofrecen: un modelo propio no pronostica con datos atrasados."""
    d = dict(datos) if ahora else {s: versiones.conocido(s, corte(ronda, momento), datos, cambios)[0] for s in INSUMOS}
    q = quincena(ronda, momento)
    for s in QUINCENALES:
        d.pop(s, None)
        if q in datos.get(s, ()):
            d[s] = dict(itertools.islice(datos[s].items(), bisect.bisect(list(datos[s]), q)))  # vienen en orden
    return d


def recorre(objetivo, rival, datos, cambios=(), ahora=None, momento="encuesta"):
    """Todos los pronósticos de un competidor, uno por ronda y en orden, cada uno con lo que se sabía en su corte.
    `ahora` es una ronda que se arma con los datos tal como están en este momento: así se hace el pronóstico que se va a sellar."""
    o = OBJETIVOS[objetivo]
    filas = []
    for m in sorted({*datos["mx_inflacion"], ahora or min(datos["mx_inflacion"])}):  # los meses con INPC ya cerraron; `ahora` sigue abierto
        d = visto(datos, cambios, m, momento, m == ahora)
        v = o["rivales"][rival]["calcula"](d, m)
        if v is None:
            continue
        # La banda sale de los errores propios que ya se conocían en el corte.
        errores = [d[o["serie"]][x["periodo"]] - x["valor"] for x in filas if x["periodo"] in d[o["serie"]]]
        b = {str(n): metricas.banda(v, errores, n) for n in metricas.NIVELES}
        filas.append(dict(objetivo=objetivo, rival=rival, ronda=m, periodo=t.corre(m, -o["adelante"]), valor=round(v, 4), bandas=b if all(b.values()) else None))
    return [x | dict(observado=datos[o["serie"]].get(x["periodo"])) for x in filas]
