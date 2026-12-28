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
from lab.inflacion import bosque, bvar, factores, modelos

INSUMOS = ("mx_inflacion_mes", "mx_inflacion", "mx_esperada_mes", "mx_esperada_mes_siguiente", "mx_esperada_12m")
# Lo que solo usan los modelos propios: los índices del INPC por quincena, y el tipo de cambio y la tasa objetivo por mes.
QUINCENALES = (modelos.GENERAL, *modelos.USA, bvar.SUBYACENTE, factores.CLASES)
MENSUALES = (bvar.CAMBIO, bvar.TASA)


def encuesta_mes(d, m):
    return d["mx_esperada_mes"].get(m)


def mismo_mes(d, m):
    previos = [d["mx_inflacion_mes"].get(t.corre(m, 12 * k)) for k in range(1, 6)]
    return None if None in previos else sum(previos) / 5


def encuesta_siguiente(d, m):
    return d["mx_esperada_mes_siguiente"].get(m)


def mismo_mes_siguiente(d, m):
    return mismo_mes(d, t.corre(m, -1))


def encuesta_12m(d, m):
    return d["mx_esperada_12m"].get(m)


def sin_cambio(d, m):
    return d["mx_inflacion"].get(t.corre(m, 1))


MOMENTOS = {"antes": "Antes de la primera quincena", "encuesta": "Con la encuesta ya publicada"}
SIEMPRE, CON_ENCUESTA = ("antes", "encuesta"), ("encuesta",)


NOMBRES = {"estacional": ("Estacional", (modelos.GENERAL,)), "componentes": ("Por componentes", (modelos.GENERAL, *modelos.USA)), "factores": ("Factores", factores.USA),
           "bosque": ("Bosque aleatorio", bosque.USA), "bvar": ("VAR bayesiano", bvar.USA)}


def propios(**calcula):
    """Los modelos propios de un objetivo y su promedio simple, que es el pronóstico oficial."""
    r = {k: dict(nombre=NOMBRES[k][0], calcula=f, usa=NOMBRES[k][1], momentos=SIEMPRE) for k, f in calcula.items()}
    todos = tuple(dict.fromkeys(s for x in r.values() for s in x["usa"]))
    return r | {"promedio": dict(nombre="Promedio de los modelos propios", calcula=modelos.promedio(*calcula.values()), usa=todos, momentos=SIEMPRE)}


# `adelante`: meses entre la ronda y el mes pronosticado. `pasos`: meses entre el último INPC conocido y el pronosticado.
# `regla`: el rival más simple, contra el que se mide a los demás.
OBJETIVOS = {
    "inflacion_mes": dict(nombre="Inflación del mes en curso", serie="mx_inflacion_mes", unidad="% mensual", adelante=0, pasos=1, regla="mismo_mes", rivales={
        "encuesta": dict(nombre="Encuesta de Banxico, mediana", calcula=encuesta_mes, usa="mx_esperada_mes", momentos=CON_ENCUESTA),
        "mismo_mes": dict(nombre="Promedio del mismo mes en los cinco años previos", calcula=mismo_mes, usa="mx_inflacion_mes", momentos=SIEMPRE),
        **propios(estacional=modelos.estacional_mes, componentes=modelos.componentes_mes, factores=factores.mes)}),
    "inflacion_mes_siguiente": dict(nombre="Inflación del mes siguiente", serie="mx_inflacion_mes", unidad="% mensual", adelante=1, pasos=2, regla="mismo_mes", rivales={
        "encuesta": dict(nombre="Encuesta de Banxico, mediana", calcula=encuesta_siguiente, usa="mx_esperada_mes_siguiente", momentos=CON_ENCUESTA),
        "mismo_mes": dict(nombre="Promedio del mismo mes en los cinco años previos", calcula=mismo_mes_siguiente, usa="mx_inflacion_mes", momentos=SIEMPRE),
        **propios(estacional=modelos.estacional_siguiente, componentes=modelos.componentes_siguiente, factores=factores.siguiente)}),
    "inflacion_12m": dict(nombre="Inflación anual a 12 meses", serie="mx_inflacion", unidad="% anual", adelante=12, pasos=13, regla="sin_cambio", rivales={
        "encuesta": dict(nombre="Encuesta de Banxico, mediana", calcula=encuesta_12m, usa="mx_esperada_12m", momentos=CON_ENCUESTA),
        "sin_cambio": dict(nombre="Sin cambio: la última inflación anual conocida", calcula=sin_cambio, usa="mx_inflacion", momentos=SIEMPRE),
        **propios(estacional=modelos.estacional_12m, componentes=modelos.componentes_12m, factores=factores.anual, bosque=bosque.anual, bvar=bvar.anual)}),
}


def corte(ronda, momento="encuesta"):
    """Día en que lo de cada momento ya es público, a más tardar: el INPC del mes anterior, el 10; la encuesta, el 5 del mes siguiente."""
    return f"{ronda}-10" if momento == "antes" else f"{t.corre(ronda, -1)}-05"


def quincena(ronda, momento="encuesta"):
    """La última quincena que se conoce en cada momento. La encuesta de diciembre sale antes que la primera quincena de ese mes."""
    return f"{ronda}-q1" if momento == "encuesta" and ronda[5:] != "12" else f"{t.corre(ronda, 1)}-q2"


def visto(datos, cambios, ronda, momento, ahora=False):
    """Lo que conoce un competidor. `ahora` toma las series del sitio como están en este momento; las de los modelos propios se cortan siempre
    y, si la copia guardada no llega a la quincena que toca, no se ofrecen: un modelo propio no pronostica con datos atrasados."""
    d = dict(datos) if ahora else {s: versiones.conocido(s, corte(ronda, momento), datos, cambios)[0] for s in (*INSUMOS, *MENSUALES)}
    q = quincena(ronda, momento)
    for s in MENSUALES:  # hasta el mes de esa quincena: cuando se sella, ya terminó
        d[s] = {p: v for p, v in d[s].items() if p <= q[:7]}
        if q[:7] not in d[s]:
            del d[s]
    for s in QUINCENALES:
        d.pop(s, None)
        if q in datos.get(s, ()):
            d[s] = dict(itertools.islice(datos[s].items(), bisect.bisect(list(datos[s]), q)))  # vienen en orden
    return d


def compiten(momento):
    """Las parejas (objetivo, competidor) de cada momento."""
    return [(o, r) for o, x in OBJETIVOS.items() for r, y in x["rivales"].items() if momento in y["momentos"]]


def recorre_varios(parejas, datos, cambios=(), ahora=None, momento="encuesta"):
    """{(objetivo, competidor): todos sus pronósticos}, uno por ronda y en orden, cada uno con lo que se sabía en su corte.
    `ahora` es una ronda que se arma con los datos tal como están en este momento: así se hace el pronóstico que se va a sellar."""
    filas = {x: [] for x in parejas}
    for m in sorted({*datos["mx_inflacion"], ahora or min(datos["mx_inflacion"])}):  # los meses con INPC ya cerraron; `ahora` sigue abierto
        d = visto(datos, cambios, m, momento, m == ahora)
        for (objetivo, rival), previas in filas.items():
            o = OBJETIVOS[objetivo]
            v = o["rivales"][rival]["calcula"](d, m)
            if v is None:
                continue
            # La banda sale de los errores propios que ya se conocían en el corte.
            errores = [d[o["serie"]][x["periodo"]] - x["valor"] for x in previas if x["periodo"] in d[o["serie"]]]
            b = {str(n): metricas.banda(v, errores, n) for n in metricas.NIVELES}
            previas.append(dict(objetivo=objetivo, rival=rival, ronda=m, periodo=t.corre(m, -o["adelante"]), valor=round(v, 4), bandas=b if all(b.values()) else None))
    return {(o, r): [x | dict(observado=datos[OBJETIVOS[o]["serie"]].get(x["periodo"])) for x in v] for (o, r), v in filas.items()}


def recorre(objetivo, rival, datos, cambios=(), ahora=None, momento="encuesta"):
    """Lo mismo para un solo competidor."""
    return recorre_varios([(objetivo, rival)], datos, cambios, ahora, momento)[objetivo, rival]
