"""Mi tablero: las series que cada quien quiere seguir, con sus límites, y un RSS que avisa cuando una los cruza o trae dato nuevo.

No hay cuentas ni se guarda nada en el servidor: las series y los límites van en la dirección, igual en la página que en /avisos.xml. El navegador recuerda el
último tablero con web/js/tablero.js.

    /tablero?ver=mx_inflacion_q,usdmxn&mas.mx_inflacion_q=4.5&menos.usdmxn=18
"""
from html import escape
from urllib.parse import urlencode

from app import agenda, dibujo, fichas, renglones as r, revisiones, sitio, temas, transforma as t
from app.dibujo import mayus, num

RUTA, NOMBRE, PREGUNTA = "/tablero", "Mi tablero", "¿Ya cruzó tu límite lo que vigilas?"
N = r.N
TOPE = 20
# El tablero de quien llega por primera vez: los límites son el rango de Banxico, y para lo demás no se elige por nadie.
INICIAL = dict(ver="mx_inflacion_q,mx_tasa_objetivo,usdmxn,mx_igae,mx_desempleo", **{"mas.mx_inflacion_q": "4", "menos.mx_inflacion_q": "2", "menos.mx_igae": "0"})


# ---------------------------------------------------------------- lo que viene en la dirección
def _numero(x):
    try:
        v = float(str(x).replace(",", "").replace("−", "-"))
        return v if abs(v) < 1e12 else None  # deja fuera nan e infinito
    except (TypeError, ValueError):
        return None


def lee(elige, S):
    """[(serie, mas, menos)] en el orden en que se agregaron. Lo que no existe se ignora."""
    e = elige if elige.get("ver") is not None or elige.get("agrega") else INICIAL | dict(elige)
    ids = [i for i in dict.fromkeys((e.get("ver") or "").split(",") + [e.get("agrega") or ""]) if i in S and i != e.get("quita")][:TOPE]
    return [(i, _numero(e.get(f"mas.{i}")), _numero(e.get(f"menos.{i}"))) for i in ids]


def direccion(L, ruta=RUTA):
    q = dict(ver=",".join(i for i, *_ in L))
    for i, mas, menos in L:
        q |= {k: f"{v:g}" for k, v in ((f"mas.{i}", mas), (f"menos.{i}", menos)) if v is not None}
    return ruta + "?" + urlencode(q, safe=",")


# ---------------------------------------------------------------- los límites
def cruza(v, mas, menos):
    """'mas', 'menos' o None. Igualar el límite no es cruzarlo."""
    return "mas" if mas is not None and v > mas else "menos" if menos is not None and v < menos else None


def cruces(datos, mas, menos, cuantos=12):
    """Cada vez que la serie salió de sus límites, de la más nueva a la más vieja, entre los últimos datos: [(periodo, valor, lado)]."""
    w, L = datos[-cuantos - 1:], []
    for (_, x), (p, v) in zip(w, w[1:]):
        lado = cruza(v, mas, menos)
        if lado and lado != cruza(x, mas, menos):
            L.append((p, v, lado))
    return L[::-1]


def estado(s, mas, menos, panel):
    """Dónde está la serie frente a sus límites y desde cuándo."""
    a = r.ahora(s, panel)
    lado, d = cruza(round(a["v"], r.dec(s)), mas, menos), r.dec(s)
    x = dict(serie=s, ahora=a, lado=lado, mas=mas, menos=menos)
    if lado:
        desde = None
        for p, v in reversed(a["datos"]):
            if cruza(round(v, d), mas, menos) != lado:
                break
            desde = p
        return x | dict(desde=desde or a["p"], limite=mas if lado == "mas" else menos)
    falta = [(q, k) for q, k in ((mas is not None and mas - a["v"], "mas"), (menos is not None and a["v"] - menos, "menos")) if q is not False]
    return x | (dict(falta=min(falta)[0], cerca=min(falta)[1]) if falta else {})


def _unidad(s, v=2):
    if s["unidad"].startswith("%") or s["unidad"].startswith("puntos"):
        return "punto" if v == 1 else "puntos"
    return "pesos" if s["id"] == "usdmxn" else "dólares" if s["id"] == "petroleo_wti" else "de su unidad" if s["unidad"].startswith("índice") else s["unidad"]


def frase(x):
    """El renglón que dice si ya cruzó o cuánto le falta."""
    s, d = x["serie"], r.dec(x["serie"])
    if x["lado"]:
        lim = r.cifra(x["limite"], s) if round(x["limite"], d) == x["limite"] else f"{x['limite']:g}"
        cuando = "con el último dato" if x["desde"] == x["ahora"]["p"] else "desde " + agenda._el(x["desde"])
        return f"{'Pasó' if x['lado'] == 'mas' else 'Bajó'} de {lim}, {cuando}."
    if "falta" not in x:
        return "Sin límite, solo avisa cuando sale un dato."
    u = agenda.usual(x["ahora"]["datos"], d)
    suele = f" De un dato a otro suele moverse {num(u, d)} o menos." if u else ""
    return f"Le faltan {num(x['falta'], d)} {_unidad(s)} para {'pasar de' if x['cerca'] == 'mas' else 'bajar de'} tu límite.{suele}"


def titulo(E):
    if not E:
        return "Tu tablero está vacío"
    con, fuera = [x for x in E if x["mas"] is not None or x["menos"] is not None], [x for x in E if x["lado"]]
    if not con:
        return f"Sigues {temas.cuantos(len(E))} series, todavía sin límites" if len(E) > 1 else "Sigues una serie, todavía sin límites"
    if len(fuera) == 1:
        x = fuera[0]
        return f"{mayus(fichas.FICHAS[x['serie']['id']]['texto'])} {'pasó' if x['lado'] == 'mas' else 'bajó'} de tu límite"
    return "Nada de lo que vigilas ha cruzado su límite" if not fuera else f"{mayus(temas.cuantos(len(fuera)))} de tus {temas.cuantos(len(con))} límites ya se cruzaron" if len(fuera) < len(con) else "Todo lo que vigilas ya cruzó su límite"


# ---------------------------------------------------------------- los avisos
def rss(panel, elige):
    """Un aviso por cada límite cruzado en los últimos doce datos y uno por el último dato de cada serie. No lleva fecha de publicación porque las fuentes no dan la
    hora de cada dato: el lector pone la de cuando lo vio. El `guid` no cambia, así que cada cosa avisa una sola vez."""
    S = r.series(panel)
    L, items = lee(elige, S), []
    for i, mas, menos in L:
        s, d = S[i], r.dec(S[i])
        datos = [[p, round(v, d)] for p, v in (r.ahora(s, panel)["datos"])]
        enlace, nombre = f"{revisiones.SITIO}/serie/{i}", r.corto(s)
        for p, v, lado in cruces(datos, mas, menos):
            lim = mas if lado == "mas" else menos
            items.append((f"{nombre} {'pasó' if lado == 'mas' else 'bajó'} de {lim:g}: {r.cifra(v, s)}", enlace, f"{i}-{lado}-{lim:g}-{p}", f"Fue {agenda._dato_de(p)}. Fuente: {s['fuente']}."))
        p, v = datos[-1]
        items.append((f"{nombre}: {r.cifra(v, s)}", enlace, f"{i}-dato-{p}", f"Dato de {agenda._el(p)}; antes, {r.cifra(datos[-2][1], s)}. Fuente: {s['fuente']}.".replace("de el ", "del ")))
    liga = escape(revisiones.SITIO + direccion(L)) if L else revisiones.SITIO + RUTA
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>'
            f'<title>Mi tablero, {sitio.NOMBRE}</title><link>{liga}</link><atom:link href="{escape(revisiones.SITIO + direccion(L, "/avisos.xml"))}" rel="self" type="application/rss+xml"/>'
            '<description>Los límites que cruzaron las series que sigues y sus datos nuevos.</description><language>es-mx</language>'
            + "".join(f'<item><title>{escape(a.replace(N, " "))}</title><link>{b}</link><guid isPermaLink="false">{escape(c)}</guid><description>{escape(x.replace(N, " "))}</description></item>' for a, b, c, x in items) + "</channel></rss>\n")


# ---------------------------------------------------------------- la página
def resumen(panel):
    S = r.series(panel)
    E = [estado(S[i], a, b, panel) for i, a, b in lee({}, S)]
    x = E[0]
    return dict(titulo="Tus series, tus límites y un aviso cuando se crucen", cifra=r.cifra(x["ahora"]["v"], x["serie"]), nombre=r.corto(x["serie"]), cuando=mayus(r.periodo(x["ahora"]["p"])), fuente=x["serie"]["fuente"])


def pagina(panel, elige={}):
    S = r.series(panel)
    L = lee(elige, S)
    E = [estado(S[i], a, b, panel) for i, a, b in L]
    propio = elige.get("ver") is not None or elige.get("agrega")
    opciones = "".join(f'<optgroup label="{escape(x.nombre)}">' + "".join(f'<option value="{i}">{escape(r.corto(S[i]))}</option>' for _, ids in x.grupos for i in ids if i in S and i not in [y[0] for y in L]) + "</optgroup>" for x in temas.TEMAS)

    def fila(x, orden):
        s, a = x["serie"], x["ahora"]
        i, d, sin = s["id"], r.dec(s), r.sin_regla(s, a["datos"])
        regla = r.tendencia(a["datos"], d) if sin else dibujo.regla(a["datos"], a["hoy"], [x["menos"], x["mas"]] if None not in (x["mas"], x["menos"]) and x["menos"] < x["mas"] else None, d)[0]
        w = [v for _, v in r.ventana(a["datos"])]
        caja = lambda k, n, v: f'<label>{n}<input type="number" step="any" inputmode="decimal" id="{k}.{i}" name="{k}.{i}" value="{"" if v is None else f"{v:g}"}" placeholder="{num(dibujo.cuantil(w, .9 if k == "mas" else .1), min(d, 1)).replace(",", "").replace("−", "-")}"></label>'
        quita = direccion([y for y in L if y[0] != i])
        return (f'<li class="vigila{" cruzo" if x["lado"] else ""}"><div class="que"><h2><a href="/serie/{i}">{escape(r.corto(s))}</a></h2><small>{escape(r.cuando(s, a, panel))}</small></div>'
                f'<b>{r.cifra(a["v"], s)}</b><span class="cambia">{dibujo.flecha(a["v"], a["antes"][1], d) if a["hoy"] is None else ""}</span>{regla}'
                f'<div class="limites">{caja("mas", "Si pasa de", x["mas"])}{caja("menos", "Si baja de", x["menos"])}</div><a class="quita" href="{escape(quita)}" data-elige aria-label="Quitar {escape(r.corto(s))}">Quitar</a><p>{escape(frase(x))}</p></li>')
    feed = direccion(L, "/avisos.xml")
    return sitio.marco(RUTA, titulo(E), "Elige las series que quieres vigilar, ponles un límite y recibe un aviso cuando lo crucen.", panel=panel, hojas=["temas", "herramientas"], guion="tablero", consulta=direccion(L).removeprefix(RUTA) if propio else "", indexa=not propio, cuerpo=f'''<p class="fecha"><a href="/herramientas">Herramientas</a>. {NOMBRE}. Con el último dato de cada serie.</p>
<h1 id="tablero">{escape(titulo(E))}</h1>
<div class="relato"><p>{"Este es un ejemplo. Puedes quitar lo que no te sirva, agregar lo tuyo y escribir tus límites." if not propio else "Este navegador recuerda tu tablero, y la dirección de la página lo lleva a otro lado."}</p></div>
<form class="tablero" action="{RUTA}" data-elige><input type="hidden" name="ver" value="{",".join(i for i, *_ in L)}">
<ul>{"".join(fila(x, n) for n, x in enumerate(E))}</ul>
<div class="agrega"><label class="campo"><span>Agregar una serie</span><select id="agrega" name="agrega"><option value="">Elige una</option>{opciones}</select></label><noscript><button class="boton">Actualizar</button></noscript></div></form>
<section class="recuadro avisos"><h2>Que te avise</h2><p>Copia esta dirección en un lector de RSS y te llegará un aviso cuando una serie cruce tu límite y otro cuando salga un dato nuevo. Si cambias el tablero, también cambia la dirección.</p>
<p><input type="text" readonly aria-label="Dirección de tus avisos" value="{escape(revisiones.SITIO + feed)}"></p><p class="suscribe"><a class="boton" href="https://feedly.com/i/subscription/feed/{escape(_cita(revisiones.SITIO + feed))}">Abrir en Feedly</a> <a class="boton" href="{escape(feed)}">Ver el RSS</a> <a class="boton" href="/agenda">Agenda de datos</a></p></section>
<p class="cierre">El sitio no guarda tu tablero ni pide una cuenta, pues todo va en la dirección. Lo que aparece en gris dentro de cada casilla es un límite que solo se cruza uno de cada diez meses. Los datos se revisan varias veces al día.</p>''')


def _cita(x):
    from urllib.parse import quote
    return quote(x, safe="")
