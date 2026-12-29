"""La página de la Carta. Sale escrita del servidor, sin JavaScript: se lee igual en un celular viejo, en un lector de pantalla o impresa.

Las gráficas son SVG con los colores de web/css/carta.css. El verde es siempre el último dato y nada más.
"""
import datetime as dt
from html import escape

from app import boletin, carta, fichas, lecturas, transforma as t

DIAS = "Lunes Martes Miércoles Jueves Viernes Sábado Domingo".split()
FUENTE = "https://fonts.googleapis.com/css2?family=Piazzolla:ital,opsz,wght@0,8..30,400..800;1,8..30,400..700&display=swap"
W, H = 300, 116


def _pos(p):
    """El periodo en años decimales."""
    a = int(p[:4])
    if "Q" in p:
        return a + (int(p[-1]) - .5) / 4
    if len(p) == 10 and "q" not in p:
        return a + (int(p[5:7]) - 1 + int(p[8:]) / 31) / 12
    return a + (int(p[5:7]) - 1 + (.25 if p.endswith("q1") else .75 if p.endswith("q2") else .5)) / 12


def _n(v, dec=2):
    return f"{v:,.{dec}f}".replace("-", "−")


def _corto(p):
    """Un periodo en poco espacio: dic 2026, 28 dic 2026."""
    x = t.MESES[int(p[5:7]) - 1][:3] + " " + p[:4]
    return f"{int(p[8:])} {x}" if len(p) == 10 and "q" not in p else x


def linea(datos, otra=None, refs=(), dec=2, escalon=False, dice=""):
    """Una serie en verde, otra punteada en gris si hace falta, y las líneas de referencia. Los valores van al final de cada línea."""
    todos = [v for _, v in datos] + [v for _, v in otra or []] + list(refs)
    lo, hi = min(todos), max(todos)
    m = (hi - lo or 1) * .14
    lo, hi, a, b = lo - m, hi + m, _pos(datos[0][0]), _pos(datos[-1][0])
    X, Y = lambda p: round(6 + (_pos(p) - a) / (b - a) * (W - 70), 1), lambda v: round(8 + (hi - v) / (hi - lo) * (H - 34), 1)

    def ruta(d):
        return f"M{X(d[0][0])} {Y(d[0][1])}" + "".join(f"H{X(p)}V{Y(v)}" if escalon else f"L{X(p)} {Y(v)}" for p, v in d[1:])
    s = f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{escape(dice)}">' + "".join(f'<line class="ref" x1="6" x2="{W - 64}" y1="{Y(r)}" y2="{Y(r)}"/>' for r in refs)
    y1 = Y(datos[-1][1]) + 3
    if otra:
        y2 = Y(otra[-1][1]) + 5
        if abs(y2 - y1) < 17:  # que un número no tape al otro
            y2 = y1 + (17 if y2 >= y1 else -17)
        s += f'<path class="otra" d="{ruta(otra)}"/><text class="v2" x="{X(datos[-1][0]) + 9}" y="{y2}">{_n(otra[-1][1], dec)}</text>'
    x = X(datos[-1][0])
    return s + (f'<path class="serie" d="{ruta(datos)}"/><circle class="hoy" cx="{x}" cy="{Y(datos[-1][1])}" r="5"/><text class="v1" x="{x + 9}" y="{y1}">{_n(datos[-1][1], dec)}</text>'
                f'<text class="eje" x="6" y="{H - 5}">{_corto(datos[0][0])}</text><text class="eje" x="{x}" y="{H - 5}" text-anchor="end">{_corto(datos[-1][0])}</text></svg>')


def malla(n, dice):
    """Cien puntos, uno por persona de cada cien."""
    return (f'<svg viewBox="0 0 {W} 76" role="img" aria-label="{escape(dice)}">'
            + "".join(f'<circle class="{"hoy" if i < n else "resto"}" cx="{8 + i % 20 * 13.4:.1f}" cy="{8 + i // 20 * 15}" r="5"/>' for i in range(100)) + "</svg>")


def _cuantil(v, q):
    v = sorted(v)
    i = (len(v) - 1) * q
    b = int(i)
    return v[b] + (v[min(b + 1, len(v) - 1)] - v[b]) * (i - b)


def regla(datos, hoy=None, rango=None, dec=2):
    """El último dato frente a diez años. Franja: ocho de cada diez datos. Marca: el dato anterior. Corchete: el rango contra el que se compara."""
    ultimo = datos[-1][0]
    v = [x for p, x in datos if p > str(int(ultimo[:4]) - 10) + ultimo[4:]]
    x, antes = (hoy, datos[-1][1]) if hoy is not None else (datos[-1][1], datos[-2][1])
    p10, p90 = _cuantil(v, .1), _cuantil(v, .9)
    orillas = [_cuantil(v, .02), _cuantil(v, .98), x, antes, *(rango or [])]
    lo, hi = min(orillas), max(orillas)
    m = (hi - lo or 1) * .04
    X = lambda y: round((y - lo + m) / (hi - lo + 2 * m) * 100, 1)
    lugar = "arriba de lo habitual" if x > p90 else "debajo de lo habitual" if x < p10 else "dentro de lo habitual"
    dice = f"Último dato, {_n(x, dec)}; el anterior, {_n(antes, dec)}. En ocho de cada diez datos de diez años estuvo entre {_n(p10, dec)} y {_n(p90, dec)}."
    s = f'<div class="regla" role="img" aria-label="{dice}"><i class="hilo"></i><i class="franja" style="left:{X(p10)}%;width:{X(p90) - X(p10):.1f}%"></i>'
    if rango:
        s += f'<i class="corchete" style="left:{X(rango[0])}%;width:{X(rango[1]) - X(rango[0]):.1f}%"></i>'
    if abs(X(antes) - X(x)) > 1.2:
        s += f'<i class="antes" style="left:{X(antes)}%"></i>'
    return s + f'<i class="ultimo" style="left:{X(x)}%"></i></div>', lugar


# ---------------------------------------------------------------- partes de la página
def _graficas(c, e):
    """{parte: (dibujo, pie)}. Cada una acompaña a su párrafo; si falta su serie, el párrafo va solo."""
    S, dia, q = {k: s["datos"] for k, s in e["datos"]["series"].items()}, c["fecha"], "_q" if c["quincena"] else ""
    diario = e["datos"]["diarios"].get("usdmxn")

    def desde(id, anios):
        return [o for o in S[id] if o[0] >= f"{int(dia[:4]) - anios}-01"]

    def fuente(*ids):
        return " y ".join(dict.fromkeys(e["datos"]["series"][i]["fuente"] for i in ids))

    def precios():
        i, s = desde(f"mx_inflacion{q}", 1), desde(f"mx_subyacente{q}", 1)
        return (linea(i, s, refs=(4,), dice=f"Inflación anual: {_n(i[-1][1])} % en {t.periodo(i[-1][0])}. Subyacente: {_n(s[-1][1])} %."),
                f"Inflación anual{', por quincena' if q else ''}, en %. La línea punteada es la subyacente; la gris, el límite de 4 %. {fuente(f'mx_inflacion{q}')}.")

    def banxico():
        r, u, ultima = desde("mx_tasa_objetivo", 4), desde("us_tasa_fed", 4), e["decisiones"][-1]
        if ultima["fecha"][:7] > r[-1][0]:
            r = r + [[ultima["fecha"][:7], ultima["tasa"]]]
        return (linea(r, u, escalon=True, dice=f"Tasa de Banxico: {_n(r[-1][1])} %. Tope de la tasa de la Reserva Federal: {_n(u[-1][1])} %."),
                f"Tasa de Banxico y, punteada, el tope de la Reserva Federal, en %. {fuente('mx_tasa_objetivo', 'us_tasa_fed')}.")

    def dolar():
        f = desde("usdmxn", 1) + ([[diario["fecha"], diario["valor"]]] if diario else [])
        return linea(f, dice=f"Pesos por dólar: {_n(f[-1][1])}."), f"Pesos por dólar, promedio de cada mes{' y último día' if diario else ''}. {fuente('usdmxn')}."

    def actividad():
        z = desde("mx_igae_indice", 2)
        return (linea(z, dec=1, dice=f"Nivel de actividad: {_n(z[-1][1], 1)} en {t.periodo(z[-1][0])}, con el promedio de 2018 como 100."),
                f"Nivel de actividad (IGAE), 2018 = 100. Dato desestacionalizado. {fuente('mx_igae_indice')}.")

    def empleo():
        if S.get("mx_informalidad"):
            p, v = S["mx_informalidad"][-1]
            return malla(round(v), f"{round(v)} de cada cien personas ocupadas son informales."), f"De cada cien personas ocupadas, las que son informales. {t.periodo(p).capitalize()}. {fuente('mx_informalidad')}."
        w = desde("mx_desempleo", 2)
        return linea(w, dec=1, dice=f"Desocupación: {_n(w[-1][1], 1)} %."), f"Desocupación, % de la población económicamente activa. Dato desestacionalizado. {fuente('mx_desempleo')}."

    g = {}
    for dibuja in (precios, banxico, dolar, actividad, empleo):
        try:
            g[dibuja.__name__] = dibuja()
        except (IndexError, KeyError, ZeroDivisionError):
            continue
    return g


def _reglas(c, e):
    S, q = e["datos"]["series"], "_q" if c["quincena"] else ""
    diario, filas = e["datos"]["diarios"].get("usdmxn"), []
    for id, nombre, dec, u in [(f"mx_inflacion{q}", "Inflación anual", 2, " %"), (f"mx_subyacente{q}", "Inflación subyacente", 2, " %"), ("mx_tasa_objetivo", "Tasa de Banxico", 2, " %"), ("dif_tasas", "Diferencia con la Fed", 2, " puntos"),
                               ("usdmxn", "Pesos por dólar", 2, ""), ("mx_igae", "Actividad, contra un año antes", 1, " %"), ("mx_desempleo", "Desocupación", 1, " %")]:
        datos = S[id]["datos"] if id in S else []
        if len(datos) < 60 or id == "dif_tasas" and e["fed_dudosa"]:
            continue
        hoy = diario["valor"] if id == "usdmxn" and diario else None
        dibujo, lugar = regla(datos, hoy, fichas.FICHAS[id]["rango"], dec)
        cuando = t.periodo(diario["fecha"] if hoy else datos[-1][0])
        filas.append(f'<div class="fila"><h3>{nombre}<small>{cuando}</small></h3><b>{_n(hoy if hoy else datos[-1][1], dec)}{u}</b>{dibujo}<span class="lugar">{lugar[0].upper()}{lugar[1:]}</span></div>')
    return ('<section class="medidas"><h2>Cada cifra frente a sus diez años</h2><p class="ayuda">El punto verde es el último dato y la marca negra, el anterior. La franja junta ocho de cada diez datos de la última década. '
            f'El corchete es el rango de Banxico, de 2 a 4 %.</p>{"".join(filas)}</section>')


def _lectura(x):
    apuesta = ""
    if x.get("apuesta"):
        prob, dia = f" Probabilidad: {x['probabilidad']} %." if "probabilidad" in x else "", f" Se comprueba el {t.periodo(x['comprueba'])}." if x.get("comprueba") else ""
        apuesta = f'<p class="apuesta"><b>Apuesta.</b> {escape(x["apuesta"])}{prob}{dia}</p>'
    parrafos = "".join(f"<p>{escape(p)}</p>" for p in x["lectura"].split("\n\n"))
    return f'<section class="propia"><h2>Lectura de José Bustamante</h2><p class="ayuda">{t.periodo(x["fecha"])}. Es una opinión, no un dato.</p>{parrafos}{apuesta}</section>'


def _elige_lectura(c):
    """La del día de la Carta. En la de hoy también vale una anterior, si desde entonces no ha salido ningún dato nuevo."""
    for x in lecturas.todas():
        if x["fecha"] == c["fecha"] or c["vivo"] and x["fecha"] < c["fecha"] and x["fecha"] >= max((n["fecha"] for n in c["novedades"]), default="9999"):
            return x


def pagina(panel, corte=None):
    c = carta.arma(panel, corte)
    e, cifras = c["_e"], []

    def x(texto):
        partes, fin = [], 0
        for m in boletin.ANCLA.finditer(texto):
            cifras.append((m[1], carta.describe(m[2], e)))
            partes += [escape(texto[fin:m.start()]), f'<a class="cifra" href="#c{len(cifras)}" title="{escape(cifras[-1][1])}">{escape(m[1])}</a>']
            fin = m.end()
        return "".join(partes) + escape(texto[fin:])

    def frase(f):
        return f'<em>{x(f["texto"])}</em>' if f["tipo"] == "lectura" else x(f["texto"])

    dia, titulo = dt.date.fromisoformat(c["fecha"]), carta.llano(c["titular"])
    h1, g = x(c["titular"]), _graficas(c, e)
    cuerpo = "".join(
        f'<section class="parte" id="{p["id"]}"><div class="texto"><h2>{p["titulo"]}.</h2> <p>{" ".join(frase(f) for f in p["frases"])}</p></div>'
        + (f'<figure>{g[p["id"]][0]}<figcaption>{escape(g[p["id"]][1])}</figcaption></figure>' if p["id"] in g else "") + "</section>" for p in c["partes"])
    palabras = len(" ".join(carta.llano(f["texto"]) for p in c["partes"] for f in p["frases"]).split())
    cuanto = "Lectura de un minuto" if palabras < 170 else "Lectura de dos minutos"
    aviso = "" if c["vivo"] else (f'<p class="aviso">Carta reconstruida con las mismas reglas de hoy. Usa los plazos habituales de publicación y las cifras vigentes, así que algún dato puede traer correcciones que ese día no se conocían. '
                                  '<a href="/carta">Ir a la de hoy</a></p>')
    nuevo = ""
    if c["novedades"]:
        dias = {}
        for n in c["novedades"]:
            dias.setdefault(n["fecha"], []).append(n["que"])
        nuevo = '<p class="nuevo"><b>Nuevo en la semana:</b> ' + "; ".join(f"{carta._lista(q)}, el {int(f[8:])} de {t.MESES[int(f[5:7]) - 1]}" for f, q in dias.items()) + ".</p>" if c["vivo"] else ""
    pregunta = f'<section class="pregunta"><h2>Para pensar</h2><p>{x(c["pregunta"]["texto"])}' + (f' Se sabrá el {t.periodo(c["pregunta"]["fecha"])}.' if c["pregunta"]["fecha"] else "") + "</p></section>" if c["pregunta"] else ""
    propia = _elige_lectura(c)
    anteriores, d = [], dia.replace(day=1)
    for _ in range(12):
        d = d - dt.timedelta(1)
        anteriores.append(f'<a href="/carta/{d.isoformat()}">{t.MESES[d.month - 1]} de {d.year}</a>')
        d = d.replace(day=1)
    tabla = "".join(f'<tr id="c{n}"><td>{escape(a)}</td><td>{escape(b)}</td></tr>' for n, (a, b) in enumerate(cifras, 1))
    resumen = escape(carta.llano(" ".join(f["texto"] for f in c["partes"][0]["frases"][:2])))
    enlace = f"{boletin.SITIO}/carta" + ("" if c["vivo"] else f"/{c['fecha']}")
    return f'''<!DOCTYPE html>
<html lang="es-MX">
<head>
<meta charset="utf-8">
<title>{escape(titulo)} | Observatorio económico de México</title>
<meta name="description" content="{resumen}">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<link rel="canonical" href="{enlace}">
<meta property="og:type" content="article"><meta property="og:locale" content="es_MX"><meta property="og:site_name" content="Observatorio económico de México">
<meta property="og:title" content="{escape(titulo)}"><meta property="og:description" content="{resumen}"><meta property="og:url" content="{enlace}"><meta property="og:image" content="{boletin.SITIO}/img/compartir.png"><meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="{FUENTE.replace("&", "&amp;")}">
<link rel="stylesheet" href="/css/carta.css">
</head>
<body>
<header><a class="nombre" href="/">Observatorio económico de México</a><nav aria-label="Secciones"><a href="/carta" aria-current="page">Carta</a><a href="/#hoy">Tablero</a><a href="/boletin">Boletín</a><a href="/#leer">Aprender</a><a href="/#datos">Datos</a></nav></header>
<main>
<p class="fecha">{DIAS[dia.weekday()]} {t.periodo(c["fecha"])}. {cuanto}. <em>En cursiva, lo que interpretamos nosotros.</em></p>
<h1>{h1}</h1>
{aviso}{nuevo}{cuerpo}{pregunta}{_lectura(propia) if propia else ""}{_reglas(c, e)}
<section class="pie"><details><summary>De dónde sale cada una de las {len(cifras)} cifras</summary><table><tbody>{tabla}</tbody></table></details>
<details><summary>Cómo se escribe esta Carta</summary><p>La escriben reglas, no un modelo de lenguaje. Cada oración tiene una condición fija y cada cifra se vuelve a leer de su fuente antes de publicarse; si no coincide, la oración no sale. <a href="https://github.com/JoseShota/observatorio-economico/blob/main/docs/carta.md">Las reglas y sus umbrales</a> son públicos.</p></details>
<details><summary>Cartas de otros meses</summary><p class="otras">{" ".join(anteriores)}</p></details>
<p class="prueba">Esta página está en prueba. Los datos son los mismos del <a href="/">tablero</a>.</p></section>
</main>
</body>
</html>
'''
