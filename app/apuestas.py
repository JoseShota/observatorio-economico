"""Una apuesta: algo que se dice de un dato antes de que salga, con su probabilidad, y que se califica solo cuando el dato sale.

    mx_inflacion@2027-01 > 4.5      la inflación anual de enero de 2027 será mayor que 4.5 %

Se compara con la cifra como se publicó la primera vez y con los decimales que se leen en la página. `habitual` dice qué tan seguido pasó algo así en los
últimos diez años: es el rival a vencer. Las cuentas y sus límites están en docs/cuaderno.md.
"""
import datetime as dt, re

from app import carta, decisiones, fichas, renglones as r, revisiones, serie_html, transforma as t
from app.dibujo import mayus, num

SIGNOS = {">": "mayor que", "<": "menor que", "=": "igual a"}
JUNTA = "mx_tasa_objetivo"  # la única que tiene fecha de decisión: su plazo es una junta y no un mes
# Sobre qué se puede apostar: el nombre dentro de la oración, y la unidad si no es por ciento. Va por tema, en el orden en que se elige.
GRUPOS = [
    ("Precios", dict(mx_inflacion=("la inflación anual del mes", ""), mx_inflacion_q=("la inflación anual de la quincena", ""), mx_subyacente=("la inflación subyacente anual del mes", ""),
                     mx_subyacente_q=("la inflación subyacente anual de la quincena", ""), mx_inflacion_mes=("el cambio de los precios en el mes", ""), mx_esperada_12m=("la inflación que los especialistas esperan a doce meses", ""))),
    ("Tasas y peso", {JUNTA: ("la tasa de Banxico", ""), "usdmxn": ("el promedio del dólar en el mes", " pesos"), "mx_cetes28": ("la tasa de Cetes a 28 días", "")}),
    ("Producción", dict(mx_igae=("el cambio anual de la economía (IGAE)", ""), mx_pib=("el cambio anual del PIB", ""), mx_industria=("el cambio anual de la industria", ""), mx_manufactura=("el cambio anual de las fábricas", ""),
                        mx_inversion=("el cambio anual de la inversión", ""), mx_consumo=("el cambio anual del consumo", ""), mx_menudeo=("el cambio anual de las ventas al menudeo", ""), mx_confianza=("la confianza del consumidor", " puntos"))),
    ("Empleo", dict(mx_desempleo=("la desocupación", ""), mx_immex=("el cambio anual del empleo exportador (IMMEX)", ""))),
    ("Sector externo", dict(mx_balanza=("el saldo de la balanza comercial", " millones de dólares"), mx_remesas_mes=("el total de remesas del mes", " millones de dólares"), petroleo_wti=("el precio promedio del petróleo WTI", " dólares")))]
SERIES = {k: v for _, g in GRUPOS for k, v in g.items()}
QUINCENAL = dict(mx_inflacion="mx_inflacion_q", mx_subyacente="mx_subyacente_q")
DE_TEMPORADA = {"mx_inflacion_mes", "mx_remesas_mes"}  # cambian con el mes del año: se comparan solo con el mismo mes de otros años
ANIOS, MINIMO = 10, 8
REGLA = re.compile(r"([a-z0-9_]+)@(\d{4}(?:-Q[1-4]|-\d{2}(?:-q[12])?)) ([<>=]) (-?\d+(?:\.\d+)?)")


def lee(regla):
    """La regla escrita en un archivo, en sus partes."""
    m = REGLA.fullmatch(regla.strip().strip("`"))
    if not m or m[1] not in SERIES:
        raise ValueError(f"no entiendo la regla «{regla}»")
    return dict(serie=m[1], periodo=m[2], signo=m[3], umbral=float(m[4]))


def escribe(a):
    return f"{a['serie']}@{a['periodo']} {a['signo']} {a['umbral']:g}" if abs(a["umbral"]) < 1e5 else f"{a['serie']}@{a['periodo']} {a['signo']} {a['umbral']:.0f}"


def unidad(id):
    return SERIES[id][1] or r.N + "%"


def cifra(v, s):
    return num(round(v, r.dec(s)) + 0.0, r.dec(s)) + unidad(s["id"])


def cuando(a, sale=None):
    """El plazo dentro de la oración."""
    if a["serie"] == JUNTA:
        return f"después de la decisión del {t.periodo(sale)}" if sale else f"al cierre de {t.periodo(a['periodo'])}"
    p = t.periodo(a["periodo"])
    return f"en la {p}" if "q" in a["periodo"] else f"en el {p}" if "Q" in a["periodo"] else f"en {p}"


def texto(a, s, sale=None):
    return f"{mayus(SERIES[a['serie']][0])} será {SIGNOS[a['signo']]} {cifra(a['umbral'], s)} {cuando(a, sale)}."


# ---------------------------------------------------------------- cuándo se sabrá
def _juntas():
    return {x["fecha"][:7]: x["fecha"] for x in decisiones.guardado()["proximas"] if x["nombre"] == "Decisión de Banxico"} | {x["fecha"][:7]: x["fecha"] for x in decisiones.guardado()["banxico"]}


def sale(id, p, panel):
    """El día en que se conocerá el dato: el del calendario oficial si ya está, y si no, el plazo con que suele salir."""
    if id == JUNTA:
        return dt.date.fromisoformat(_juntas()[p])
    f = fichas.FICHAS[id]
    dia = carta.fin(p) + dt.timedelta(max(f["tarda"], 1))
    s = r.series(panel).get(id)
    if s and p == t.corre(s["datos"][-1][0], -1) and (oficial := serie_html.siguiente(id, panel)) and abs((dt.date.fromisoformat(oficial) - dia).days) < 20:
        return dt.date.fromisoformat(oficial)
    return dia


def plazos(id, panel, hoy=None):
    """Los periodos sobre los que todavía se puede apostar, del más cercano al más lejano: [(periodo, día en que se sabrá)]."""
    hoy, s = hoy or carta.hoy(), r.series(panel).get(id)
    if not s:
        return []
    if id == JUNTA:
        return [(p, d) for p, x in sorted(_juntas().items()) for d in [dt.date.fromisoformat(x)] if d > hoy][:3]
    p = s["datos"][-1][0]
    if fichas.FICHAS[id]["resume"]:  # el promedio de un mes que ya empezó casi se conoce: se apuesta sobre uno que no ha empezado
        p = max(p, hoy.isoformat()[:7])
    return [(q, max(sale(id, q, panel), hoy + dt.timedelta(1))) for q in (t.corre(p, -i) for i in range(1, 3 if s["frec"] == "T" else 7))]


# ---------------------------------------------------------------- qué tan seguido pasa
def _meses(a, b):
    """De un periodo a otro, cuántos pasos hay."""
    paso = (lambda p: int(p[:4]) * 4 + int(p[-1])) if "Q" in a else (lambda p: (int(p[:4]) * 12 + int(p[5:7])) * 2 + int(p[-1])) if "q" in a else (lambda p: int(p[:4]) * 12 + int(p[5:7]))
    return paso(b) - paso(a)


def _caminos(id, p, panel):
    """Valores que habría tenido el dato si de aquí a `p` cambiara como en cada tramo igual de largo de los últimos diez años."""
    S = r.series(panel)
    s = S[id]
    if id == JUNTA:
        H = decisiones.historia(panel.get("decisiones"))
        n = sum(H[-1]["fecha"] < x <= _juntas()[p] for x in _juntas().values())
        cambios = [x["cambio"] / 100 for x in H if x["fecha"] > str(int(H[-1]["fecha"][:4]) - ANIOS) + H[-1]["fecha"][4:]]
        return [H[-1]["tasa"] + sum(cambios[i:i + n]) for i in range(len(cambios) - n + 1)] if n else []
    d = dict(map(tuple, s["datos"]))
    if id == "mx_inflacion_mes":  # un cambio mensual no depende del nivel de hoy: se mira qué pasó en ese mes de cada año
        return [d[q] for q in (t.corre(p, 12 * i) for i in range(1, ANIOS + 1)) if q in d]
    q = S.get(QUINCENAL.get(id))
    if q and carta.fin(q["datos"][-1][0]) > carta.fin(s["datos"][-1][0]):  # ya hay una quincena del mes que falta: se parte de ella
        u, v = q["datos"][-1]
        k = _meses(u[:7], p)
        return [v + d[m] - x for y, x in q["datos"] if y[-2:] == u[-2:] and y < u and _meses(y, u) <= ANIOS * 24 for m in [t.corre(y[:7], -k)] if m in d]
    a = r.ahora(s, panel)
    desde, v = (a["p"][:7], a["v"]) if a["hoy"] is not None else (a["datos"][-1][0], a["datos"][-1][1])
    d, k = dict(map(tuple, a["datos"])), _meses(desde, p)
    ciclo = 4 if "Q" in p else 24 if "q" in p else 12
    pares = [(x, d[z]) for y, x in d.items() for z in [t.corre(y, -k)] if z in d and _meses(z, desde) < ANIOS * ciclo and (id not in DE_TEMPORADA or z[5:] == p[5:])]
    if not s["unidad"].startswith("%") and min(d.values()) > 0:  # un precio o un monto cambia en proporción
        return [v * z / x for x, z in pares]
    return [v + z - x for x, z in pares]


def acierta(v, a, dec):
    v, u = round(v, dec), round(a["umbral"], dec)
    return v > u if a["signo"] == ">" else v < u if a["signo"] == "<" else v == u


def habitual(a, panel):
    """De cada cien veces, cuántas se habría cumplido con cambios como los de los últimos diez años. Nunca da 0 ni 100: que algo no haya pasado no lo hace imposible.
    None si hay menos de ocho casos."""
    S = r.series(panel)
    casos = _caminos(a["serie"], a["periodo"], panel)
    if len(casos) < MINIMO:
        return None
    return dict(de_cien=round(100 * (sum(acierta(v, a, r.dec(S[a["serie"]])) for v in casos) + 1) / (len(casos) + 2)), casos=len(casos))


# ---------------------------------------------------------------- calificar
def observado(id, p, panel, hoy=None):
    """La cifra con que se califica: la primera que publicó la fuente. None si todavía no se conoce."""
    hoy = hoy or carta.hoy()
    if id == JUNTA:
        return next((x["tasa"] for x in decisiones.historia(panel.get("decisiones")) if x["fecha"][:7] == p), None)
    if carta.fin(p) >= hoy:
        return None
    primera = next((x["ahora"] for x in revisiones.lee(id) if x["periodo"] == p and x["antes"] is None), None)
    s = r.series(panel).get(id)
    return primera if primera is not None else dict(map(tuple, s["datos"])).get(p) if s else None


def tarde(a, fecha):
    """¿Se escribió cuando el dato ya se conocía? Entonces no cuenta."""
    if a["serie"] == JUNTA:
        return fecha >= _juntas().get(a["periodo"], "9999")
    primera = next((x["capturado"] for x in revisiones.lee(a["serie"]) if x["periodo"] == a["periodo"] and x["antes"] is None), "9999")
    return fecha >= primera


def califica(a, panel, fecha=None, hoy=None):
    """Cómo va una apuesta: abierta, cumplida, fallida o tarde, con el dato si ya salió."""
    s = r.series(panel)[a["serie"]]
    v = observado(a["serie"], a["periodo"], panel, hoy)
    if fecha and tarde(a, fecha):
        return dict(estado="tarde", valor=v, cifra=None if v is None else cifra(v, s))
    if v is None:
        return dict(estado="abierta", valor=None, cifra=None)
    return dict(estado="cumplida" if acierta(v, a, r.dec(s)) else "fallida", valor=round(v, r.dec(s)), cifra=cifra(v, s))


def brier(probabilidad, paso):
    """El error al cuadrado de una probabilidad: 0 es perfecto y 0.25 es lo que saca quien siempre dice 50 %."""
    return (probabilidad / 100 - paso) ** 2


GRUPOS_DE_CONFIANZA = [(0, 20), (20, 40), (40, 60), (60, 80), (80, 101)]


def marcador(lista):
    """El resumen de varias apuestas ya calificadas: dict(probabilidad, paso, habitual o None). `rival` es el puntaje de decir siempre lo que suele pasar, con las mismas apuestas."""
    if not lista:
        return None
    media = lambda x: sum(x) / len(x) if x else None
    con = [x for x in lista if x["habitual"] is not None]
    return dict(total=len(lista), cumplidas=sum(x["paso"] for x in lista), puntaje=media([brier(x["probabilidad"], x["paso"]) for x in lista]),
                contra=dict(total=len(con), puntaje=media([brier(x["probabilidad"], x["paso"]) for x in con]), rival=media([brier(x["habitual"], x["paso"]) for x in con])) if con else None,
                grupos=[dict(de=a, a=min(b, 100), total=len(g), cumplidas=sum(x["paso"] for x in g)) for a, b in GRUPOS_DE_CONFIANZA for g in [[x for x in lista if a <= x["probabilidad"] < b]] if g])
