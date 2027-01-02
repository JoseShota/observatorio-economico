"""Por estado: la entidad elegida frente al país y las 32 en orden. Lo que se elige va en la dirección, /estados?indicador=desocupacion&estado=oaxaca,
para poder compartirlo; web/js/elige.js lo cambia sin recargar."""
import json, math
from html import escape
from pathlib import Path
from urllib.parse import urlencode

from app import canasta, sitio, transforma as t
from app.dibujo import mayus, num

N = "\u00a0"
ARTICULO = {"Estado de México": "el Estado de México", "Ciudad de México": "la Ciudad de México"}
CORTO = dict(informalidad="la informalidad", desocupacion="la desocupación", remesas="las remesas", credito="el cambio del crédito")
BOTON = dict(informalidad="Informalidad", desocupacion="Desocupación", remesas="Remesas", credito="Crédito")
TEMA = dict(informalidad=("/empleo", "Empleo"), desocupacion=("/empleo", "Empleo"), remesas=("/exterior", "Sector externo"), credito=("/tasas", "Tasas y peso"))
DEC = dict(informalidad=1, desocupacion=1, remesas=0, credito=1)
DESCRIBE = "Informalidad, desocupación, remesas y crédito en los 32 estados de México, con su margen de error."
MAPA = Path(__file__).parent.parent / "datos" / "mapa_estados.json"  # lo dibuja docs/mapa.py
Z90, CONFIANZA_95 = 1.645, 1.96  # INEGI da sus intervalos con 90 % de confianza y prueba las diferencias con 95 %


def llave(nombre):
    """Un nombre como va en la dirección: ciudad-de-mexico."""
    return canasta._llano(nombre).replace(" ", "-")


def direccion(ind, estado):
    return "/estados?" + urlencode(dict(indicador=ind, estado=llave(estado)))


def distinto(a, ea, b, eb):
    """Si dos tasas de la encuesta se distinguen con 95 % de confianza, que es lo que pide INEGI en sus pruebas de significancia."""
    return abs(a - b) > CONFIANZA_95 * math.hypot(ea, eb)


def titulo(ind, estado, v, pais, distinta=True):
    """La cifra del estado frente a la del país, redondeadas como se leen. `distinta` es falso si la diferencia cabe en el margen de error."""
    donde = ARTICULO.get(estado, estado)
    if ind == "remesas":
        veces = v / pais
        frente = f"{num(veces, 1)} veces lo del país" if round(veces, 1) >= 1.5 else "casi lo mismo que en el país" if .95 <= veces <= 1.05 else f"{num(abs(veces - 1) * 100, 0)}{N}% {'más' if veces > 1 else 'menos'} que en el país"
        return f"{mayus(donde)} recibió {num(v, 0)} dólares de remesas por habitante en un año, {frente}"
    if ind == "credito":
        v, pais = round(v, 1) + 0.0, round(pais, 1) + 0.0
        hizo = lambda x: f"creció {num(x, 1)}{N}%" if x > 0 else f"bajó {num(-x, 1)}{N}%" if x < 0 else "no cambió"
        return f"En {donde}, el crédito a las empresas {hizo(v)} en un año, sin inflación; en el país {hizo(pais)}"
    v, pais = round(v, 1), round(pais, 1)
    dif = round(abs(v - pais), 1)
    frente = "igual que en el país" if not dif else f"{num(dif, 1)} {'punto' if dif == 1 else 'puntos'} {'más' if v > pais else 'menos'} que en el país"
    if dif and not distinta:
        return (f"En {donde}, {num(v, 1)}{N}% de quienes trabajan son informales, casi como en el país" if ind == "informalidad" else
                f"En {donde}, la desocupación es de {num(v, 1)}{N}% y no se distingue de la del país")
    if ind == "informalidad":
        return f"En {donde}, {num(v, 1)}{N}% de quienes trabajan son informales, {frente}"
    return f"En {donde}, la desocupación es de {num(v, 1)}{N}%, {frente}"


def lugar(valores, v, dec=1):
    """Su lugar entre las 32, de mayor a menor."""
    arriba, abajo = sum(round(x, dec) > round(v, dec) for x in valores), sum(round(x, dec) < round(v, dec) for x in valores)
    return "la cifra más alta de los 32 estados" if not arriba else "la cifra más baja de los 32 estados" if not abajo else f"el lugar {arriba + 1} de 32, de mayor a menor"


def lados(filas, pais, k, n):
    """{clave: "arriba", "abajo" o "igual"} frente al país. En una encuesta es igual lo que no se distingue; en lo demás, lo que se lee igual."""
    def lado(f):
        v, w = f[k][n], pais[k][n]
        if k in f["ee"]:
            igual = not distinto(v, f["ee"][k][n], w, pais["ee"][k][n])
        else:
            igual = round(v, DEC[k]) == round(w, DEC[k])
        return "igual" if igual else "arriba" if v > w else "abajo"
    return {f["clave"]: lado(f) for f in filas}


def titulo_mapa(ind, L):
    """Cuántos estados quedan de cada lado del país."""
    cuenta = {k: sum(x == k for x in L.values()) for k in ("arriba", "abajo", "igual")}
    de = lambda n: f"{n} estado{'s' * (n != 1)}"
    a, b, c = (cuenta[k] for k in ("arriba", "abajo", "igual"))
    if ind == "credito":
        return f"El crédito creció más que en el país en {de(a)} y menos en {b}"
    dice = f"{de(a)} {'están' if a != 1 else 'está'} arriba del país y {b}, abajo"
    return dice if not c else f"{dice}; {'los otros ' + str(c) + ' no se distinguen' if c > 1 else 'el otro no se distingue'}"


def sufijo(ind):
    """Lo que va pegado a una cifra dentro de una oración."""
    return f"{N}%" if ind["unidad"].startswith("%") else " dólares"


def mapa(ind, filas, pais, n, elegido, L):
    """Los 32 estados, según de qué lado del país quedan. Las mismas cifras están en la lista, así que aquí no se leen en voz alta."""
    k, dibujo, encuesta = ind["id"], json.loads(MAPA.read_text()), ind["muestra"]
    traza = lambda f: (f'<a href="{direccion(k, f["nombre"])}" data-elige tabindex="-1"><path class="{L[f["clave"]]}" d="{dibujo["estados"][f["clave"]]}"><title>{escape(f["nombre"])}: {num(f[k][n], ind["dec"])}{sufijo(ind)}</title></path></a>')
    w = num(pais[k][n], ind["dec"]) + sufijo(ind)
    clave = "".join(f'<span><i class="{c}"></i>{x}</span>' for c, x in (("arriba", "Arriba del país"), ("abajo", "Abajo"), ("igual", "No se distingue")) if c != "igual" or "igual" in L.values())
    if encuesta:
        m = sorted(Z90 * f["ee"][k][n] for f in filas)
        margen = f"Cada tasa tiene su margen de error: de {num(m[0], 1)} a {num(m[-1], 1)} puntos hacia cada lado, según el estado, con 90{N}% de confianza, calculado aquí con el método de INEGI. «No se distingue» es que la diferencia con el país cabe en el margen, con 95{N}%."
    else:
        margen = "No tiene margen de error de muestra, porque no sale de una encuesta."
    return f'''<section class="mapa"><h2>{titulo_mapa(k, L)}</h2><p class="ayuda">{ind["nombre"]}, {ind["unidad"]}. En el país, {w}.</p>
<p class="clave-mapa">{clave}</p><svg viewBox="0 0 {dibujo["ancho"]} {dibujo["alto"]}" aria-hidden="true">{"".join(traza(f) for f in filas)}<path class="elegido" d="{dibujo["estados"][elegido["clave"]]}"/></svg>
<p class="ayuda">{margen}</p></section>'''


def relato(ind, f, pais, filas, n, antes, otro=None):
    """Su lugar, su margen y de dónde viene. El título ya dijo su cifra y la del país."""
    k, d, v = ind["id"], ind["dec"], f[ind["id"]][n]
    valores = [x[k][n] for x in filas]
    if k == "remesas":
        total, todo = f["millones"][n], pais["millones"][n]
        dice = f"Es {lugar(valores, v, 0)}. En total fueron {num(total, 0)} millones de dólares, {num(total / todo * 100, 1)} de cada 100 que llegaron al país."
        if antes is not None and f[k][antes]:
            c = round((v / f[k][antes] - 1) * 100, 1)
            dice += f" Por habitante, {'son ' + num(abs(c), 1) + N + '% ' + ('más' if c > 0 else 'menos') + ' que' if c else 'es lo mismo que'} hace un año, en dólares."
        return dice
    if k == "credito":
        return (f"Es {lugar(valores, v)}. De cada 100 pesos que deben sus empresas, {num(f['vencido'][n], 1)} no se pagan a tiempo; "
                f"en el país, {num(pais['vencido'][n], 1)}.")
    ee = f["ee"][k]
    iguales = sum(not distinto(v, ee[n], x[k][n], x["ee"][k][n]) for x in filas if x is not f)
    dice = f"Es {lugar(valores, v)}, con un margen de error de {num(Z90 * ee[n], 1)} puntos hacia cada lado"
    dice += f": no se distingue de la de {str(iguales) + ' estados más' if iguales != 1 else 'otro estado'}." if iguales else ", y se distingue de todas las demás."
    if antes is not None:
        dice += f" Hace un año era de {num(f[k][antes], d)}{N}%" + (", y ese cambio no cabe en el margen." if distinto(v, ee[n], f[k][antes], ee[antes]) else ", un cambio que cabe en el margen." if round(v, d) != round(f[k][antes], d) else ".")
    if otro:
        dice += f' Su <a href="{direccion(otro["id"], f["nombre"])}" data-elige>{BOTON[otro["id"]].lower()}</a> es de {num(f[otro["id"]][n], otro["dec"])}{N}%; la del país, de {num(pais[otro["id"]][n], otro["dec"])}{N}%.'
    return dice


def pagina(panel, elige={}):
    E = panel.get("estados")
    if not E or not E["filas"][0].get("ee"):
        return sitio.marco("/estados", "Por estado", DESCRIBE, '<h1>Por estado</h1><p class="entrada">Los datos por estado llegan en cuanto responde el servidor.</p>', panel)
    pais, *filas = E["filas"]
    completo = lambda k: [n for n in range(len(E["periodos"])) if all(x[k][n] is not None for x in E["filas"])]  # Banxico e INEGI no publican el mismo día
    con_dato = [i for i in E["indicadores"] if completo(i["id"])]
    ind = next((i for i in con_dato if i["id"] == elige.get("indicador")), con_dato[0])
    k = ind["id"]
    n = completo(k)[-1]
    q = E["periodos"][n]
    orden = sorted(filas, key=lambda f: -f[k][n])
    pedido = canasta._llano(elige.get("estado", "")).replace("-", " ")
    f = next((x for x in filas if pedido in (canasta._llano(x["nombre"]), x["clave"])), None)
    aviso = f'<p class="aviso">No encontré «{escape(elige["estado"])}». Este es el estado con la cifra más alta.</p>' if pedido and not f else ""
    f = f or orden[0]
    antes = E["periodos"].index(x) if (x := t.corre(q, 4)) in E["periodos"] and x in [E["periodos"][m] for m in completo(k)] else None
    v, w, d, por, encuesta = f[k][n], pais[k][n], ind["dec"], sufijo(ind), ind["muestra"]
    h1 = titulo(k, f["nombre"], v, w, not encuesta or distinto(v, f["ee"][k][n], w, pais["ee"][k][n]))
    L = lados(filas, pais, k, n)
    serie = lambda x: dict(id=f"{k}_{x['clave']}", nombre=f"{ind['nombre']}, {x['nombre']}", unidad=ind["unidad"], dec=d, frec="T", datos=[[p, y] for p, y in zip(E["periodos"], x[k]) if y is not None])
    suyos = [y for y in f[k] if y is not None]
    figura = sitio.figura(f"Desde {E['periodos'][0][:4]}, {CORTO[k]} de {f['nombre']} {'han' if k == 'remesas' else 'ha'} estado entre {num(min(suyos), d)} y {num(max(suyos), d)}{por}", f"{ind['nombre']}, {ind['unidad']}, cada trimestre.",
                          sitio.grafica([serie(f), serie(pais)], f"{ind['nombre']} de {f['nombre']}, {num(v, d)}{por}, y del país, {num(w, d)}{por}, en el {t.periodo(q)}.", [f["nombre"], "Nacional"], alto=270),
                          f"Calculado aquí con datos originales. {ind['fuente']}.")
    notas = "".join(f'<p class="aviso">Aviso de INEGI: {escape(x["texto"])} <a href="{escape(x["url"])}">Ver boletín</a></p>' for x in E["notas"] if x["clave"] == f["clave"] and encuesta)
    bajo, tope = min(0, orden[-1][k][n]), max(orden[0][k][n], *(f[k][n] + Z90 * f["ee"][k][n] for f in filas if encuesta)) if encuesta else orden[0][k][n]
    x_ = lambda y: (y - bajo) / (tope - bajo) * 100

    def columna(x):
        """La última columna: el cambio en un año o, en el crédito, lo que no se paga a tiempo."""
        if k == "credito":
            return f"<small>{num(x['vencido'][n], 1)}</small>"
        if antes is None:
            return ""
        c = round((x[k][n] / x[k][antes] - 1) * 100 if k == "remesas" else x[k][n] - x[k][antes], 1) + 0.0
        pasa = encuesta and distinto(x[k][n], x["ee"][k][n], x[k][antes], x["ee"][k][antes])
        return f"<small{' class=pasa' if pasa else ''}>{'+' if c > 0 else ''}{num(c, 1)}</small>"

    def fila(x):
        y = x[k][n]
        ancho = Z90 * x["ee"][k][n] if encuesta else 0
        bigote = f'<s style="left:{x_(max(y - ancho, bajo)):.1f}%;width:{x_(y + ancho) - x_(max(y - ancho, bajo)):.1f}%"></s>' if encuesta else ""
        return (f'<li><a href="{direccion(k, x["nombre"])}#estado" data-elige{" aria-current=" + chr(34) + "true" + chr(34) if x is f else ""}><span>{escape(x["nombre"])}</span>'
                f'<span class="riel"><i style="left:{x_(min(y, 0)):.1f}%;width:{abs(x_(y) - x_(0)):.1f}%"></i>{bigote}<u style="left:{x_(w):.1f}%"></u></span><b>{num(y, d)}</b>{columna(x)}</a></li>')
    opciones = "".join(f'<option value="{llave(x["nombre"])}"{" selected" if x is f else ""}>{escape(x["nombre"])}</option>' for x in sorted(filas, key=lambda x: canasta._llano(x["nombre"])))
    indicadores = "".join(f'<a href="{direccion(i["id"], f["nombre"])}" data-elige{" aria-current=" + chr(34) + "true" + chr(34) if i is ind else ""}>{escape(BOTON[i["id"]])}</a>' for i in con_dato)
    propia = pedido and not aviso
    ultima = dict(credito=" La última columna es lo que no se paga a tiempo, de cada 100 pesos.", remesas=" La última columna es el cambio en un año, en %.").get(
        k, " La raya delgada es el margen de error de cada tasa. La última columna es el cambio en un año, en puntos; en negritas, el que no cabe en el margen.")
    descripcion = (f"{h1}. {t.periodo(q)[0].upper() + t.periodo(q)[1:]}, con su historia desde {E['periodos'][0][:4]}." if propia else f"{ind['nombre']} en los 32 estados de México, {t.periodo(q)}.")
    ruta_tema, tema = TEMA[k]
    return sitio.marco("/estados", h1, descripcion, panel=panel, hojas=["temas"], guion="elige", consulta=direccion(k, f["nombre"]).removeprefix("/estados") if propia else "", cuerpo=f'''<p class="fecha"><a href="{ruta_tema}">{tema}</a>. {mayus(t.periodo(q))}.</p>
<h1 id="estado">{escape(h1)}</h1>
<div class="relato"><p>{relato(ind, f, pais, filas, n, antes, next((i for i in con_dato if encuesta and i["muestra"] and i is not ind), None))}</p></div>{aviso}
<form class="controles" action="/estados" data-elige><input type="hidden" name="indicador" value="{k}"><label class="elige">Estado <select name="estado" id="cual">{opciones}</select></label>
<div class="seg" role="group" aria-label="Indicador">{indicadores}</div><noscript><button class="boton">Ver</button></noscript></form>
<div class="par"><div>{mapa(ind, filas, pais, n, f, L)}{figura}{notas}
<dl class="lectura">{"".join(f"<div><dt>{a}</dt><dd>{escape(ind[b])}</dd></div>" for a, b in (("Qué mide", "mide"), ("Cómo se lee", "lee"), ("Con qué tener cuidado", "ojo")))}</dl></div>
<section><h2>De {num(orden[-1][k][n], d)}{por if d else ""} en {escape(orden[-1]["nombre"])} a {num(orden[0][k][n], d)}{por} en {escape(orden[0]["nombre"])}</h2>
<p class="ayuda">La línea vertical es el país, {num(w, d)}{por}.{ultima if antes is not None or k == "credito" else ""}</p>
<ol class="lista de-estados">{sitio.titulos("Estado", dict(remesas="Dólares", credito="Cambio").get(k, "Tasa"), *(["Vencido"] if k == "credito" else ["Cambio"] * (antes is not None)))}{"".join(map(fila, orden))}</ol></section></div>
<p class="cierre">Calculado aquí con datos de <a href="{escape(ind["url"])}">{escape(ind["fuente"])}</a>. El mapa es del Marco Geoestadístico de INEGI. <a href="/api/estados?formato=csv" download="estados.csv">Descargar los 32 estados en CSV</a>.</p>''')
