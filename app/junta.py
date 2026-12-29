"""La Junta: qué tasa pediría una regla sencilla y qué tasa tiene Banxico.

La regla es la de John Taylor (1993): tasa = neutral + inflación + a × (inflación − meta) + b × brecha. Todo lo que hay que suponer se elige en la página, y el
cuadro de abajo enseña cuánto cambia la respuesta con otros supuestos. No es un pronóstico de lo que hará la Junta de Gobierno ni una recomendación.

La brecha es cuánto se aparta el IGAE desestacionalizado de su tendencia, con el filtro de Hodrick y Prescott. Ninguna tasa baja de cero.
"""
import functools, math
from html import escape

from app import carta, controles, decisiones, dibujo, estadistica as e, glosario, indice, renglones as r, sitio, transforma as t
from app.dibujo import mayus, num, pos

RUTA, NOMBRE, PREGUNTA = "/junta", "La Junta", "¿Qué tasa pediría una regla y cuál tiene Banxico?"
N = r.N
META, DESDE = 3.0, "2008-02"  # el primer anuncio con la tasa a un día como objetivo
CERCA = .25  # un paso de Banxico: menos que eso es «casi igual»
MEDIDAS = dict(general="Inflación general", subyacente="Subyacente", esperada="Esperada a un año")
DICE = dict(general="la inflación general", subyacente="la inflación subyacente", esperada="la inflación esperada a un año")
SERIES = dict(general=("mx_inflacion", "mx_inflacion_q"), subyacente=("mx_subyacente", "mx_subyacente_q"), esperada=("mx_esperada_12m", None))
REGLAS = {"0.5-0.5": "Taylor, 1993", "0.5-1.0": "Más peso a la actividad, 1999", "0.5-0.0": "Solo inflación"}


# ---------------------------------------------------------------- los datos
def brecha(datos):
    """Cuánto se aparta la actividad de su tendencia, en %, por mes."""
    y = [100 * math.log(v) for _, v in datos]
    return {p: a - b for (p, _), a, b in zip(datos, y, e.tendencia(y))}


@functools.lru_cache(maxsize=4)
def _revision(datos):
    y, final, difs = [100 * math.log(v) for _, v in datos], brecha(datos), []
    for n in range(96, len(y)):  # ocho años para que la tendencia tenga de dónde salir
        if pos(datos[-1][0]) - pos(datos[n - 1][0]) >= 3:  # la de los últimos tres años todavía se mueve
            difs.append(abs(y[n - 1] - e.tendencia(y[:n])[-1] - final[datos[n - 1][0]]))
    return e.media(difs) if difs else None


def revision(datos):
    """Cuánto cambia en promedio la brecha entre la que se calcula al momento y la que se calcula años después."""
    return _revision(tuple(map(tuple, datos)))


def medida(S, cual):
    """La inflación de cada mes y, si ya salió, la de la última quincena en su mes."""
    mes, quincena = SERIES[cual]
    d = dict(map(tuple, S[mes]["datos"]))
    if quincena in S and (u := S[quincena]["datos"][-1])[0][:7] > max(d):
        return d | {u[0][:7]: u[1]}, u[0]
    return d, max(d)


# ---------------------------------------------------------------- la regla
def tasa(inflacion, brecha_, neutral, a=.5, b=.5):
    return max(0.0, neutral + inflacion + a * (inflacion - META) + b * brecha_)


def historia(infl, G, neutral, a, b):
    """La tasa de la regla en cada mes con inflación; después del último IGAE se usa la última brecha."""
    ultima = max(G)
    return {p: tasa(v, G[min(p, ultima)], neutral, a, b) for p, v in infl.items() if p >= DESDE and min(p, ultima) in G}


def cuadro(S, G, rango, a, b):
    """La regla con cada medida de inflación y con la tasa neutral baja, media y alta de Banxico."""
    g = G[max(G)]
    return [dict(medida=k, inflacion=v, tasas=[tasa(v, g, n, a, b) for n in rango]) for k in MEDIDAS for d, _ in [medida(S, k)] for v in [d[max(d)]]]


def inflacion_que_cuadra(actual, g, neutral, a, b):
    """Con qué inflación la regla daría la tasa que hay."""
    return (actual - neutral + a * META - b * g) / (1 + a)


# ---------------------------------------------------------------- lo que dice
def titulo(regla, actual):
    d = round(regla - actual, 2)
    return (f"Una regla sencilla pide una tasa de {num(regla, 1)}{N}%, casi la de Banxico" if abs(d) <= CERCA else
            f"Una regla sencilla pide una tasa de {num(regla, 1)}{N}%, y Banxico la tiene en {num(actual)}{N}%")


def titulo_historia(d):
    """`d` es la distancia [[periodo, Banxico menos la regla]]."""
    v = d[-1][1]
    if abs(v) <= CERCA:
        return "Banxico y la regla están hoy casi en el mismo lugar"
    antes = r.desde(d, v > 0)
    lejos = antes is None or pos(d[-1][0]) - pos(antes) > 1
    cola = f", lo más desde {t.periodo(antes)}" if antes and lejos else f", lo más desde que hay datos, en {t.periodo(d[0][0])}" if lejos else ""
    return f"Banxico está {num(abs(v), 1)} puntos {'arriba' if v > 0 else 'abajo'} de la regla{cola}"


def titulo_cuadro(C, actual):
    todas = [x for f in C for x in f["tasas"]]
    mas, menos = sum(x > actual + CERCA for x in todas), sum(x < actual - CERCA for x in todas)
    if mas == len(todas) or menos == len(todas):
        return f"Con cualquiera de estos supuestos la regla pide una tasa {'mayor' if mas else 'menor'}"
    if max(mas, menos) >= 6:
        return f"En {max(mas, menos)} de {len(todas)} combinaciones la regla pide una tasa {'mayor' if mas > menos else 'menor'}"
    return "La respuesta depende de lo que supongas"


def _nombres(v):
    return " y ".join(f"{x['nombres'][0] if len(x['nombres']) == 1 else ', '.join(x['nombres'][:-1]) + ' y ' + x['nombres'][-1]}, {num(x['tasa'])}{N}%" for x in v["contra"])


def titulo_votos(L):
    """Quién ha votado distinto, si alguien lo hizo la mitad de las veces o más."""
    con = [x for x in L if x.get("votos")]
    distintos, total = {}, sum(not x["votos"]["unanimidad"] for x in con)
    for x in con:
        for c in x["votos"].get("contra", []):
            for n in c["nombres"]:
                distintos[n] = distintos.get(n, 0) + 1
    if not total:
        return f"Las últimas {len(con)} decisiones fueron unánimes"
    quien, cuantas = max(distintos.items(), key=lambda x: x[1])
    if cuantas * 2 >= len(con):
        return f"{quien} votó distinto en {cuantas} de las últimas {len(con)} decisiones"
    return f"{total} de las últimas {len(con)} decisiones {'fue dividida' if total == 1 else 'fueron divididas'}"


# ---------------------------------------------------------------- la página
def cuenta(panel, cual="general", neutral=None, a=.5, b=.5):
    """Todo lo que hace falta para escribir la página o contestar la API."""
    S = r.series(panel)
    corte = carta.hoy().isoformat()
    rango = decisiones.neutral(corte)
    medio = round((rango["de"] + rango["a"]) / 2, 2)
    neutral = medio if neutral is None else neutral
    G, (infl, cuando) = brecha(S["mx_igae_indice"]["datos"]), medida(S, cual)
    H = historia(infl, G, neutral, a, b)
    juntas = decisiones.historia((panel.get("decisiones") or {}).get("banxico") if isinstance(panel.get("decisiones"), dict) else ())
    actual, banxico = juntas[-1]["tasa"], dict(map(tuple, S["mx_tasa_objetivo"]["datos"]))
    p, g = max(infl), G[max(G)]
    return dict(S=S, rango=rango, neutral=neutral, medio=medio, G=G, infl=infl[p], cuando=cuando, H=H, juntas=juntas, actual=actual, banxico={q: v for q, v in banxico.items() if q >= DESDE}, g=g, g_mes=max(G),
                regla=tasa(infl[p], g, neutral, a, b), cuadro=cuadro(S, G, (rango["de"], medio, rango["a"]), a, b), cuadra=inflacion_que_cuadra(actual, g, neutral, a, b))


def resumen(panel):
    c = cuenta(panel)
    todas = [x for f in c["cuadro"] for x in f["tasas"]]
    return dict(titulo=titulo(c["regla"], c["actual"]), cifra=f"{num(c['regla'], 1)}{N}%", nombre="Tasa que pide la regla de Taylor", cuando=t.periodo(c["cuando"]),
                nota=f"Con otros supuestos, de {num(min(todas), 1)} a {num(max(todas), 1)}{N}%.", fuente="calculado aquí con datos de INEGI y Banxico")


def consulta(panel, inflacion="general", neutral=None, peso_inflacion=.5, peso_actividad=.5):
    if inflacion not in MEDIDAS:
        raise KeyError(f"`inflacion` puede ser {', '.join(MEDIDAS)}.")
    if not all(-10 <= x <= 10 for x in (neutral or 0, peso_inflacion, peso_actividad)):
        raise ValueError("`neutral` y los dos pesos van de −10 a 10.")
    c = cuenta(panel, inflacion, neutral, peso_inflacion, peso_actividad)
    return dict(titulo=titulo(c["regla"], c["actual"]), tasa_de_la_regla=round(c["regla"], 2), tasa_de_banxico=c["actual"], inflacion=dict(medida=inflacion, valor=round(c["infl"], 2), periodo=c["cuando"]),
                brecha=dict(valor=round(c["g"], 2), periodo=c["g_mes"], nota="IGAE desestacionalizado contra su tendencia de Hodrick y Prescott, en %"), neutral_real=c["neutral"], neutral_de_banxico=c["rango"], meta=META,
                pesos=dict(inflacion=peso_inflacion, actividad=peso_actividad), con_otros_supuestos=[dict(inflacion=f["medida"], neutral_baja=round(f["tasas"][0], 2), neutral_media=round(f["tasas"][1], 2), neutral_alta=round(f["tasas"][2], 2)) for f in c["cuadro"]],
                historia=[dict(periodo=p, regla=round(v, 2), banxico=c["banxico"].get(p)) for p, v in c["H"].items()],
                nota="Es una cuenta con la regla de Taylor (1993). No pronostica lo que hará Banxico ni recomienda nada.", fuente="Cálculo propio con datos de INEGI y Banxico")


def _figura(c):
    linea = lambda id, n, d: dict(id=id, nombre=n, unidad="%", dec=2, frec="M", datos=[[p, round(v, 2)] for p, v in d.items()])
    B, H = c["banxico"], c["H"]
    fin = max(set(B) & set(H))
    d = [[p, round(B[p] - H[p], 2)] for p in H if p in B]
    ceros = [p for p, v in H.items() if v == 0]
    nota = (f" La cuenta da cero o menos en {len(ceros)} meses, entre {t.periodo(ceros[0])} y {t.periodo(ceros[-1])}, y ahí se dibuja cero." if len(ceros) > 1 else "")
    return sitio.figura(titulo_historia(d), "Tasa de interés anual, en %. La regla, con la inflación y la brecha de cada mes y los supuestos de arriba.",
                        sitio.grafica([linea("banxico", "Tasa de Banxico", {p: v for p, v in B.items() if p <= fin}), linea("regla", "Lo que pide la regla", {p: v for p, v in H.items() if p <= fin})],
                                      f"Tasa de Banxico, hoy en {num(c['actual'])} %. La regla, hoy en {num(c['regla'])} %.", ["Banxico", "La regla"], alto=310, anios=10, rangos=True),
                        f"Calculado aquí con el IGAE desestacionalizado y la inflación de INEGI y la tasa de Banxico. La historia usa los datos como se conocen hoy, que no siempre son los que tuvo la Junta.{nota}")


def _cuenta(c, a, b):
    g, x = c["g"], c["infl"]
    fila = lambda n, ayuda, v, signo="": f'<tr><th scope="row">{n}<small>{ayuda}</small></th><td>{signo}{num(abs(v) if signo else v)}</td></tr>'
    s = lambda v: "−" if round(v, 2) < 0 else "+"
    lado = lambda v, si, no: si if v >= 0 else no
    i, act = a * (x - META), b * g
    piso = "" if c["neutral"] + x + i + act > 0 else "<small>La cuenta da menos de cero, aunque aquí ninguna tasa baja de ahí.</small>"
    return (f'<table class="cuenta suma"><thead><tr><th>Qué suma</th><th>Puntos</th></tr></thead><tbody>'
            + fila("Tasa neutral, sin inflación", f"Banxico la ubica entre {num(c['rango']['de'], 1)} y {num(c['rango']['a'], 1)}{N}%.", c["neutral"])
            + fila(mayus(DICE[c["medida"]]).replace("La inflación", "Inflación"), f"{mayus(t.periodo(c['cuando']))}.", x, "+")
            + fila("Por estar lejos de la meta", f"{num(a, 1)} por {num(abs(x - META))} puntos {lado(x - META, 'arriba', 'abajo')} de 3{N}%.", i, s(i))
            + fila("Por cómo va la actividad", f"{num(b, 1)} por {num(abs(g))}{N}% {lado(g, 'arriba', 'abajo')} de su tendencia, en {t.periodo(c['g_mes'])}.", act, s(act))
            + f'</tbody><tfoot><tr><th scope="row">Lo que pide la regla{piso}</th><td><b>{num(c["regla"])}{N}%</b></td></tr></tfoot></table>')


def _votos(L):
    filas = ""
    for x in reversed(L):
        v = x.get("votos")
        voto = "sin publicar" if not v else "unánime" if v["unanimidad"] else f'{v["favor"]} a {sum(len(y["nombres"]) for y in v["contra"])}<small>{escape(_nombres(v))}</small>'
        cambio = "sin cambio" if not x["cambio"] else f'{"subió" if x["cambio"] > 0 else "bajó"} {num(abs(x["cambio"]) / 100)}'
        filas += f'<tr><th scope="row"><a href="{escape(x["url"])}">{dibujo.corto(x["fecha"])}</a></th><td>{cambio}</td><td><b>{num(x["tasa"])}{N}%</b></td><td class="voto">{voto}</td></tr>'
    return f'<table class="cuenta votos"><thead><tr><th>Anuncio</th><th>Decisión</th><th>Tasa</th><th>Votación</th></tr></thead><tbody>{filas}</tbody></table>'


def pagina(panel, elige={}):
    k = controles.Controles(RUTA, elige)
    base = cuenta(panel)
    cual, neutral = k.opcion("inflacion", "general", MEDIDAS), k.numero("neutral", base["medio"], 0, 6)
    a, b = k.numero("a", .5, 0, 2), k.numero("b", .5, 0, 2)
    c = cuenta(panel, cual, neutral, a, b) | dict(medida=cual)
    h1, todas = titulo(c["regla"], c["actual"]), [x for f in c["cuadro"] for x in f["tasas"]]
    prox = next((x["fecha"] for x in decisiones.guardado()["proximas"] if x["nombre"] == "Decisión de Banxico" and x["fecha"] >= carta.hoy().isoformat()), None)
    reglas = '<div class="seg" role="group" aria-label="Reglas conocidas">' + "".join(
        f'<a href="{escape(k.liga(a=x[:3], b=x[4:]))}" data-elige{" aria-current=" + chr(34) + "true" + chr(34) if (float(x[:3]), float(x[4:])) == (a, b) else ""}>{escape(n)}</a>' for x, n in REGLAS.items()) + "</div>"
    celda = lambda f, n, x: (f'<td{" class=" + chr(34) + "mayor" + chr(34) if x > c["actual"] + CERCA else ""}><a href="{escape(k.liga(inflacion=f["medida"], neutral=n))}" data-elige{" aria-current=" + chr(34) + "true" + chr(34) if f["medida"] == cual and round(n, 1) == round(neutral, 1) else ""}>{num(x, 1)}</a></td>')
    cols = (c["rango"]["de"], c["medio"], c["rango"]["a"])
    filas = "".join(f'<tr><th scope="row">{MEDIDAS[f["medida"]]}<small>{num(f["inflacion"])}{N}%</small></th>{"".join(celda(f, n, x) for n, x in zip(cols, f["tasas"]))}</tr>' for f in c["cuadro"])
    L, rev = c["juntas"][-8:], revision(c["S"]["mx_igae_indice"]["datos"])
    cuadra = c["cuadra"]
    vuelta = (f"Para que esta regla diera la tasa que hay, {DICE[cual]} tendría que ser de {num(cuadra, 1)}{N}%." if abs(c["regla"] - c["actual"]) > CERCA else "")
    return sitio.marco(RUTA, h1, "La regla de Taylor con los datos de México, para elegir tus supuestos y comparar la tasa que pide con la de Banxico.", panel=panel, hojas=["temas", "herramientas"], guion="elige", consulta=k.consulta(), cuerpo=f'''<p class="fecha"><a href="/herramientas">Herramientas</a>. {NOMBRE}. Es una cuenta y no un pronóstico ni una recomendación.</p>
<h1 id="junta">{escape(h1)}</h1>
<div class="relato"><p>Con otros supuestos razonables, la regla va de {num(min(todas), 1)} a {num(max(todas), 1)}{N}%. {vuelta}{f" La próxima decisión es el {t.periodo(prox)}." if prox else ""}</p></div>
{k.forma(k.botones("inflacion", "Inflación que usa la regla", MEDIDAS), k.desliza("neutral", "Tasa neutral, sin inflación", 0, 6, .1, f"{N}%"),
         k.desliza("a", "Peso de la inflación", 0, 2, .1), k.desliza("b", "Peso de la actividad", 0, 2, .1), reglas, nombre="Tus supuestos")}
{_figura(c)}
<div class="par"><section><h2>De dónde sale {num(c["regla"], 1)}{N}%</h2>
<p class="ayuda">La regla de John Taylor parte de la {glosario.liga("neutral", "tasa neutral")}, le suma la inflación y agrega algo más cuando los precios o la actividad van arriba de lo normal.</p>
{_cuenta(c, a, b)}</section>
<section><h2>{escape(titulo_cuadro(c["cuadro"], c["actual"]))}</h2>
<p class="ayuda">Tasa que pide la regla, en %, según la inflación que se mire y la tasa neutral. En negritas, las que quedan más de un cuarto de punto arriba de la de hoy, {num(c["actual"])}{N}%.</p>
<table class="cuenta cruce"><thead><tr><th>Inflación</th>{"".join(f"<th>Neutral {num(n, 1)}</th>" for n in cols)}</tr></thead><tbody>{filas}</tbody></table>
<p class="ayuda">La actividad también se mueve, pues la brecha que se calcula al momento cambia {num(rev, 1)} puntos en promedio cuando pasan los años y hay más datos.</p></section></div>
<section><h2>{escape(titulo_votos(L))}</h2><p class="ayuda">Las últimas {len(L)} decisiones de política monetaria. Si la votación se dividió, debajo dice quién votó distinto y por qué tasa.</p>{_votos(L)}</section>
<section class="prosa"><h2>Con qué tener cuidado</h2><p>La regla solo mira la inflación y la actividad, mientras que la Junta de Gobierno también toma en cuenta el tipo de cambio, lo que hace la Reserva Federal y hacia dónde van los precios. Por ello, que Banxico esté lejos de la regla no significa que se equivoque, aunque sí sirve para preguntarse qué está viendo que la regla no ve.</p></section>
<p class="cierre">Calculado aquí con datos de INEGI y Banxico. El rango de la tasa neutral sale del <a href="{escape(c["rango"]["url"])}">{escape(c["rango"]["fuente"].removeprefix("Banxico, "))}</a>. Para programas: <a href="/api/junta">/api/junta</a>. <a href="{sitio.REPO}/blob/main/docs/herramientas.md">Cómo se hace la cuenta</a>.</p>''')
