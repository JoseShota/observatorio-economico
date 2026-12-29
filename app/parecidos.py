"""Los meses que más se parecen a hoy y qué pasó después de cada uno.

Cada mes es un punto con seis números (inflación, subyacente, tasa de Banxico, tasa real, actividad y dólar), medidos en desviaciones de su propia historia. La
distancia entre dos meses es la raíz del promedio de las diferencias al cuadrado. Se toman los cinco más cercanos, separados por lo menos seis meses entre sí y
con un año completo después.

La página dice también si esto ha servido para anticipar: repite la búsqueda en cada mes pasado, solo con lo que ya había ocurrido, y compara su error con el de
suponer que nada cambia. Las variables y las reglas se fijaron antes de ver ese resultado.
"""
import math
from html import escape

from app import controles, dibujo, estadistica as e, renglones as r, sitio, temas, transforma as t
from app.dibujo import mayus, num

RUTA, NOMBRE, PREGUNTA = "/parecidos", "Los meses más parecidos a hoy", "¿Cuándo estuvo así la economía y qué siguió?"
N = r.N
CUANTOS, LEJOS, DESPUES, PRUEBA = 5, 6, 12, "2012-01"
# clave: (serie, nombre, ¿se mide por su cambio en un año?)
VARIABLES = dict(
    inflacion=("mx_inflacion", "Inflación", False), subyacente=("mx_subyacente", "Subyacente", False), tasa=("mx_tasa_objetivo", "Tasa de Banxico", False), real=("mx_tasa_real_ex", "Tasa real esperada", False),
    actividad=("mx_igae", "Actividad", False), dolar=("usdmxn", "Dólar, cambio en un año", True), desocupacion=("mx_desempleo", "Desocupación", False), fed=("us_tasa_fed", "Tasa de la Fed", False),
    eua=("us_inflacion", "Inflación de Estados Unidos", False), petroleo=("petroleo_wti", "Petróleo, cambio en un año", True))
USUAL = ("inflacion", "subyacente", "tasa", "real", "actividad", "dolar")
SIGUE = dict(inflacion="la inflación", tasa="la tasa de Banxico", actividad="el crecimiento de la economía", dolar="el dólar")  # lo que se mira después


# ---------------------------------------------------------------- los datos
def _tabla(panel):
    """Cada variable por mes. El dólar y el petróleo entran por su cambio en un año; el precio queda aparte para contar qué siguió."""
    S = r.series(panel)
    D = {k: dict(map(tuple, S[id]["datos"])) for k, (id, _, _) in VARIABLES.items() if id in S}
    precio = dict(D["dolar"])
    for k, (_, _, cambio) in VARIABLES.items():
        if cambio and k in D:
            D[k] = t.variacion(D[k], 12)
    return D, precio


def busca(D, cuales, hasta=None):
    """`hasta`: el mes desde el que se busca. Sin él, hoy, con el último dato de cada variable. Devuelve [(distancia, mes)] de los más parecidos y todas las distancias."""
    meses = sorted(set.intersection(*(set(D[k]) for k in cuales)))
    if hasta:
        meses = [p for p in meses if p <= hasta]
    hoy = [D[k][hasta] if hasta else D[k][max(D[k])] for k in cuales]
    fin = hasta or max(max(D[k]) for k in cuales)
    ms = [(e.media(v), e.desviacion(v) or 1) for v in ([D[k][p] for p in meses] for k in cuales)]
    z = [(x - m) / s for x, (m, s) in zip(hoy, ms)]
    tope = t.corre(fin, DESPUES)
    d = sorted((math.sqrt(sum(((D[k][p] - m) / s - y) ** 2 for k, (m, s), y in zip(cuales, ms, z)) / len(cuales)), p) for p in meses if p <= tope)
    L = []
    for x in d:
        if all(abs(_n(x[1]) - _n(y[1])) >= LEJOS for y in L):
            L.append(x)
        if len(L) == CUANTOS:
            break
    return dict(hoy=dict(zip(cuales, hoy)), cerca=L, todas=d, meses=meses, fin=fin)


def _n(p):
    return int(p[:4]) * 12 + int(p[5:7])


def despues(D, precio, k, p, n=DESPUES):
    """Cuánto había cambiado `k`, n meses después de `p`: puntos, o por ciento en el dólar."""
    q = t.corre(p, -n)
    if k == "dolar":
        return (precio[q] / precio[p] - 1) * 100 if q in precio and p in precio else None
    return D[k][q] - D[k][p] if q in D[k] and p in D[k] else None


def prueba(D, precio, cuales):
    """El error de usar los parecidos y el de suponer que nada cambia, desde 2012 y a un año. En cada mes solo se usa lo que ya había pasado."""
    meses, E = sorted(set.intersection(*(set(D[k]) for k in cuales))), {k: [] for k in SIGUE}
    for p in meses:
        if p < PRUEBA or p > t.corre(max(meses), DESPUES):
            continue
        L = busca(D, cuales, p)["cerca"]
        if len(L) < CUANTOS:
            continue
        for k in SIGUE:
            fue, antes = despues(D, precio, k, p), [despues(D, precio, k, q) for _, q in L]
            if fue is not None and None not in antes:
                E[k].append((fue - e.media(antes), fue))
    rec = lambda v: math.sqrt(sum(x * x for x in v) / len(v))
    return {k: dict(meses=len(v), parecidos=rec([a for a, _ in v]), igual=rec([b for _, b in v])) for k, v in E.items() if len(v) >= 36}


def raro(D, cuales, x):
    """¿Hoy está más lejos de todo lo anterior que nueve de cada diez meses?"""
    meses, m = x["meses"], [(e.media(v), e.desviacion(v) or 1) for v in ([D[k][p] for p in x["meses"]] for k in cuales)]
    Z = [[(D[k][p] - a) / b for k, (a, b) in zip(cuales, m)] for p in meses]
    cercas = [min(sum((a - b) ** 2 for a, b in zip(Z[i], Z[j])) for j in range(len(Z)) if abs(i - j) >= DESPUES) for i in range(0, len(Z), 3)]
    return x["cerca"][0][0] > math.sqrt(dibujo.cuantil(cercas, .9) / len(cuales))


# ---------------------------------------------------------------- lo que dice
def titulo(x, es_raro):
    return (f"Hoy no se parece mucho a ningún otro mes, aunque el más cercano es {t.periodo(x['cerca'][0][1])}" if es_raro else
            f"El mes que más se parece a hoy es {t.periodo(x['cerca'][0][1])}")


def _rumbo(k, v, cero):
    sube, baja = sum(x > cero for x in v), sum(x < -cero for x in v)
    n = lambda x: "en todas" if x == len(v) else "en una" if x == 1 else f"en {temas.CARDINAL[x]}"
    return f"{SIGUE[k]} " + (f"subió {n(sube)} y bajó {n(baja)}" if sube and baja else f"subió {n(sube)}" if sube else f"bajó {n(baja)}" if baja else "quedó casi igual")


def frase(C):
    """Qué pasó un año después, contado. `C` es {variable: [cambios]}. Una décima de inflación o medio paso de la tasa no cuentan como cambio."""
    return f"En el año que siguió a esas {temas.CARDINAL[len(C['inflacion'])]} fechas, {_rumbo('inflacion', C['inflacion'], .1)}; {_rumbo('tasa', C['tasa'], .125)}."


def titulo_despues(k, v):
    """Hacia dónde fue la mayoría. Cuatro de cinco es una mayoría; tres de cinco puede ser una moneda al aire."""
    sube, baja, q = sum(x > 0 for x in v), sum(x < 0 for x in v), mayus(SIGUE[k])
    return f"{q} subió en {sube} de {len(v)}" if sube >= .8 * len(v) else f"{q} bajó en {baja} de {len(v)}" if baja >= .8 * len(v) else f"{q} no tomó un solo rumbo"


def titulo_prueba(E):
    """Ganar es fallar por lo menos 5 % menos; «por poco», si en ninguna llega a 20 %."""
    mejor = [SIGUE[k] for k, x in E.items() if x["parecidos"] < x["igual"] * .95]
    if not mejor:
        return "Como pronóstico, no le gana a suponer que nada cambia"
    poco = " por poco" if all(x["parecidos"] > x["igual"] * .8 for x in E.values()) else ""
    return f"Como pronóstico, le gana{poco} a suponer que nada cambia{'' if len(mejor) == len(E) else ' en ' + _lista(mejor)}"


# ---------------------------------------------------------------- los dibujos
def abanico(D, precio, k, meses):
    """Qué hizo `k` en los doce meses que siguieron a cada fecha. La línea gruesa es el promedio."""
    L = [[despues(D, precio, k, p, n) for n in range(DESPUES + 1)] for p in meses]
    L = [v for v in L if None not in v]
    m = [e.media(c) for c in zip(*L)]
    todos = [x for v in L for x in v]
    lo, hi = min(todos + [0]), max(todos + [0])
    aire = (hi - lo or 1) * .1
    lo, hi = lo - aire, hi + aire
    X, Y = lambda n: round(n / DESPUES * 100, 2), lambda v: round((hi - v) / (hi - lo) * 100, 2)
    ruta = lambda v: "M" + "L".join(f"{X(n)} {Y(x)}" for n, x in enumerate(v))
    ticks, d = dibujo.marcas(lo, hi)
    dice = f"En promedio, {num(m[-1], 1)} {'%' if k == 'dolar' else 'puntos'} doce meses después."
    return (f'<div class="lienzo" role="img" aria-label="{escape(dice)}" style="--alto:220px"><div>' + "".join(f'<i class="raya{" fuerte" if not v else ""}" style="top:{Y(v)}%"></i><span class="y" style="top:{Y(v)}%">{"+" if v > 0 else ""}{num(v, d)}</span>' for v in ticks)
            + "".join(f'<span class="x" style="left:{X(n)}%">{n}</span>' for n in (3, 6, 9)) + f'<span class="x orilla" style="left:100%">12 meses</span>'
            + f'<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">{"".join(f"<path class={chr(34)}dijo{chr(34)} d={chr(34)}{ruta(v)}{chr(34)}/>" for v in L)}<path class="t0 media" d="{ruta(m)}"/></svg></div></div>')


# ---------------------------------------------------------------- la página
def resumen(panel):
    D, precio = _tabla(panel)
    x = busca(D, USUAL)
    C = {k: [despues(D, precio, k, p) for _, p in x["cerca"]] for k in ("inflacion", "tasa")}
    return dict(titulo=titulo(x, raro(D, USUAL, x)), cifra=mayus(dibujo.corto(x["cerca"][0][1])), nombre="El mes más parecido a hoy", cuando=t.periodo(x["fin"]), nota=frase(C), fuente="calculado aquí con datos de INEGI y Banxico")


def consulta(panel, variables=None):
    cuales = tuple(k for k in VARIABLES if k in variables.split(",")) if variables else USUAL
    if len(cuales) < 2:
        raise KeyError(f"Hacen falta dos variables o más de: {', '.join(VARIABLES)}.")
    D, precio = _tabla(panel)
    x = busca(D, cuales)
    return dict(titulo=titulo(x, raro(D, cuales, x)), variables=list(cuales), hoy={k: round(v, 2) for k, v in x["hoy"].items()}, desde=x["meses"][0],
                parecidos=[dict(periodo=p, distancia=round(d, 3), valores={k: round(D[k][p], 2) for k in cuales}, un_anio_despues={k: round(despues(D, precio, k, p), 2) for k in SIGUE if despues(D, precio, k, p) is not None}) for d, p in x["cerca"]],
                prueba={k: dict(meses=v["meses"], error_con_parecidos=round(v["parecidos"], 2), error_si_nada_cambia=round(v["igual"], 2)) for k, v in prueba(D, precio, cuales).items()},
                nota="La distancia va en desviaciones por variable. Que un mes se parezca a hoy no quiere decir que se repita lo que siguió.", fuente="Cálculo propio con datos de INEGI, Banxico y la Reserva Federal")


def pagina(panel, elige={}):
    D, precio = _tabla(panel)
    k = controles.Controles(RUTA, elige)
    propias = "elegidas" in elige
    cuales = tuple(v for v in VARIABLES if v in D and (elige.get(v) == "1" if propias else v in USUAL))
    pocas = len(cuales) < 2
    if pocas:
        cuales = USUAL
    if propias and not pocas:
        k.v |= {"elegidas": "1"} | {v: "1" for v in cuales}
    x = busca(D, cuales)
    cerca, es_raro = [p for _, p in x["cerca"]], raro(D, cuales, x)
    C = {v: [despues(D, precio, v, p) for p in cerca] for v in SIGUE}
    E = prueba(D, precio, cuales)
    h1 = titulo(x, es_raro)
    dec = lambda v: 1 if VARIABLES[v][2] or v in ("actividad", "desocupacion") else 2
    cabeza = "".join(f"<th>{a}<br>{b}</th>" for a, b in (dibujo.corto(p).split() for p in cerca))
    filas = "".join(f'<tr><th scope="row">{escape(VARIABLES[v][1])}</th><td class="es-hoy"><b>{num(x["hoy"][v], dec(v))}</b></td>{"".join(f"<td>{num(D[v][p], dec(v))}</td>" for p in cerca)}</tr>' for v in cuales)
    signo = lambda v, d=1: "·" if v is None else f"{'+' if round(v, d) > 0 else ''}{num(v, d)}"
    luego = "".join(f'<tr><th scope="row">{mayus(SIGUE[v])}{", en %" if v == "dolar" else ", en puntos"}</th>{"".join(f"<td>{signo(c)}</td>" for c in C[v])}<td><b>{signo(e.media(C[v]))}</b></td></tr>' for v in SIGUE)
    error = "".join(f'<tr><th scope="row">{mayus(SIGUE[v])}{", en %" if v == "dolar" else ", en puntos"}</th><td>{num(q["parecidos"], 1)}</td><td>{num(q["igual"], 1)}</td></tr>' for v, q in E.items())
    palomitas = "".join(f'<label class="palomita"><input type="checkbox" id="{v}" name="{v}" value="1"{" checked" if v in cuales else ""}> {escape(VARIABLES[v][1])}</label>' for v in VARIABLES if v in D)
    viejos = {v: max(D[v]) for v in cuales if max(D[v]) < x["fin"]}
    atras = "" if not viejos else " Se usa el último dato de cada una: " + ", ".join(f"{VARIABLES[v][1].lower().replace('banxico', 'Banxico')}, {dibujo.corto(p)}" for v, p in viejos.items()) + "."
    dos = [v for v in ("inflacion", "tasa")]
    return sitio.marco(RUTA, h1, "Los cinco meses que más se parecen a hoy en inflación, tasas, actividad y dólar, y qué pasó en el año que siguió a cada uno.", panel=panel, hojas=["temas", "herramientas"], guion="elige", consulta=k.consulta() if propias else "", cuerpo=f'''<p class="fecha"><a href="/herramientas">Herramientas</a>. {NOMBRE}. Desde {t.periodo(x["meses"][0])}.</p>
<h1 id="parecidos">{escape(h1)}</h1>
<div class="relato"><p>Le siguen {_lista([t.periodo(p) for p in cerca[1:]])}. {frase(C)} <em>Que un mes se parezca no quiere decir que la historia se repita.</em></p></div>
{'<p class="aviso">Hacen falta dos variables o más. Estas son las de siempre.</p>' if pocas else ""}
{k.forma('<input type="hidden" name="elegidas" value="1">', palomitas, nombre="Qué se compara", boton="Buscar")}
<section><h2>Hoy y los cinco más parecidos</h2><p class="ayuda">Las cifras van en % y los meses, del más parecido al menos parecido.{escape(atras)}</p>
<table class="cuenta apretada"><thead><tr><th></th><th>Hoy</th>{cabeza}</tr></thead><tbody>{filas}</tbody></table></section>
<div class="par">{"".join(f'<section><h2>{escape(titulo_despues(v, C[v]))}</h2><p class="medida">Cambio, en puntos, en los doce meses siguientes. Cada línea es una fecha y la gruesa es el promedio.</p>{abanico(D, precio, v, cerca)}</section>' for v in dos)}</div>
<section><h2>Un año después</h2><p class="ayuda">Lo que había cambiado cada variable doce meses después.</p>
<table class="cuenta apretada"><thead><tr><th></th>{cabeza}<th>Prom.</th></tr></thead><tbody>{luego}</tbody></table></section>
<section><h2>{escape(titulo_prueba(E))}</h2><p class="ayuda">Para saber si sirve, se repitió la búsqueda en cada mes desde {t.periodo(PRUEBA)}, solo con lo que ya había pasado. La cifra es el tamaño típico de la falla a un año, así que mientras menor, mejor.</p>
<table class="cuenta angosta"><thead><tr><th></th><th>Con los parecidos</th><th>Si nada cambia</th></tr></thead><tbody>{error}</tbody></table>
<p class="ayuda">Los que llevan fecha y calificación están en <a href="/pronosticos">Pronósticos</a>.</p></section>
<p class="cierre">Calculado aquí con datos de INEGI, Banxico y la Reserva Federal, como se conocen hoy, y cada variable cuenta lo mismo. Para programas: <a href="/api/parecidos">/api/parecidos</a>. <a href="{sitio.REPO}/blob/main/docs/herramientas.md">Cómo se hace la cuenta</a>.</p>''')


def _lista(xs):
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " y " + xs[-1]
