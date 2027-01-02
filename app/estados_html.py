"""Por estado: la entidad elegida frente al país y las 32 en orden. Lo que se elige va en la dirección, /estados?indicador=desocupacion&estado=oaxaca,
para poder compartirlo; web/js/elige.js lo cambia sin recargar."""
from html import escape
from urllib.parse import urlencode

from app import canasta, sitio, transforma as t
from app.dibujo import mayus, num

N = "\u00a0"
ARTICULO = {"Estado de México": "el Estado de México", "Ciudad de México": "la Ciudad de México"}
CORTO = dict(informalidad="informalidad", desocupacion="desocupación")


def llave(nombre):
    """Un nombre como va en la dirección: ciudad-de-mexico."""
    return canasta._llano(nombre).replace(" ", "-")


def direccion(ind, estado):
    return "/estados?" + urlencode(dict(indicador=ind, estado=llave(estado)))


def titulo(ind, estado, v, pais):
    """La tasa del estado frente a la del país, con las cifras redondeadas como se leen."""
    v, pais = round(v, 1), round(pais, 1)
    dif = round(abs(v - pais), 1)
    frente = "igual que en el país" if not dif else f"{num(dif, 1)} {'punto' if dif == 1 else 'puntos'} {'más' if v > pais else 'menos'} que en el país"
    donde = ARTICULO.get(estado, estado)
    return f"En {donde}, {num(v, 1)}{N}% de quienes trabajan son informales, {frente}" if ind == "informalidad" else f"En {donde}, la desocupación es de {num(v, 1)}{N}%, {frente}"


def lugar(valores, v):
    """Su lugar entre las 32, de mayor a menor."""
    arriba, abajo = sum(round(x, 1) > round(v, 1) for x in valores), sum(round(x, 1) < round(v, 1) for x in valores)
    return "la más alta de los 32 estados" if not arriba else "la más baja de los 32 estados" if not abajo else f"el lugar {arriba + 1} de 32, de mayor a menor"


def pagina(panel, elige={}):
    E = panel.get("estados")
    if not E:
        return sitio.marco("/estados", "Empleo por estado", "Desocupación e informalidad en las 32 entidades de México.", '<h1>Por estado</h1><p class="entrada">Los datos por estado llegan en cuanto responde el servidor.</p>', panel)
    ind = next((i for i in E["indicadores"] if i["id"] == elige.get("indicador")), E["indicadores"][0])
    k, n, q = ind["id"], len(E["periodos"]) - 1, E["periodos"][-1]
    pais, *filas = E["filas"]
    orden = sorted(filas, key=lambda f: -f[k][n])
    pedido = canasta._llano(elige.get("estado", "")).replace("-", " ")
    f = next((x for x in filas if pedido in (canasta._llano(x["nombre"]), x["clave"])), None)
    aviso = f'<p class="aviso">No encontré «{escape(elige["estado"])}». Este es el estado con la tasa más alta.</p>' if pedido and not f else ""
    f = f or orden[0]
    antes = E["periodos"].index(x) if (x := t.corre(q, 4)) in E["periodos"] else None
    v, w, d, corto = f[k][n], pais[k][n], ind["dec"], CORTO.get(k, ind["nombre"].lower())
    otro = next((i for i in E["indicadores"] if i["id"] != k), None)
    h1 = titulo(k, f["nombre"], v, w)
    relato = f"Su tasa es {lugar([x[k][n] for x in filas], v)}." + (f" Hace un año era de {num(f[k][antes], d)}{N}%." if antes is not None else "")
    if otro:
        relato += f' Su <a href="{direccion(otro["id"], f["nombre"])}" data-elige>{CORTO.get(otro["id"], otro["nombre"].lower())}</a> es de {num(f[otro["id"]][n], otro["dec"])}{N}%; la del país, de {num(pais[otro["id"]][n], otro["dec"])}{N}%.'
    serie = lambda x: dict(id=f"{k}_{x['clave']}", nombre=f"{ind['nombre']}, {x['nombre']}", unidad=ind["unidad"], dec=d, frec="T", datos=[[p, y] for p, y in zip(E["periodos"], x[k])])
    bajo, alto = min(f[k]), max(f[k])
    figura = sitio.figura(f"Desde {E['periodos'][0][:4]}, su {corto} ha estado entre {num(bajo, d)} y {num(alto, d)}{N}%", f"{ind['nombre']}, {ind['unidad']}, cada trimestre.",
                          sitio.grafica([serie(f), serie(pais)], f"{ind['nombre']} de {f['nombre']}, {num(v, d)} %, y del país, {num(w, d)} %, en el {t.periodo(q)}.", [f["nombre"], "Nacional"], alto=270),
                          f"Dato original, calculado aquí. {E['fuente']}.")
    notas = "".join(f'<p class="aviso">Aviso de INEGI: {escape(x["texto"])} <a href="{escape(x["url"])}">Ver boletín</a></p>' for x in E["notas"] if x["clave"] == f["clave"])
    tope = orden[0][k][n]

    def fila(x):
        cambio = "" if antes is None else f"<small>{num(c, 1) if (c := round(x[k][n] - x[k][antes], 1) + 0.0) <= 0 else '+' + num(c, 1)}</small>"
        return (f'<li><a href="{direccion(k, x["nombre"])}#estado" data-elige{" aria-current=" + chr(34) + "true" + chr(34) if x is f else ""}><span>{escape(x["nombre"])}</span>'
                f'<span class="riel"><i style="width:{x[k][n] / tope * 100:.1f}%"></i><u style="left:{w / tope * 100:.1f}%"></u></span><b>{num(x[k][n], d)}</b>{cambio}</a></li>')
    opciones = "".join(f'<option value="{llave(x["nombre"])}"{" selected" if x is f else ""}>{escape(x["nombre"])}</option>' for x in sorted(filas, key=lambda x: canasta._llano(x["nombre"])))
    indicadores = "".join(f'<a href="{direccion(i["id"], f["nombre"])}" data-elige{" aria-current=" + chr(34) + "true" + chr(34) if i is ind else ""}>{escape(i["nombre"])}</a>' for i in E["indicadores"])
    propia = pedido and not aviso
    descripcion = (f"{ind['nombre']} en {ARTICULO.get(f['nombre'], f['nombre'])} en el {t.periodo(q)}: {num(v, 1)}{N}%, {lugar([x[k][n] for x in filas], v)}. La del país es de {num(w, 1)}{N}%. Con su historia desde {E['periodos'][0][:4]} y datos de INEGI."
                   if propia else f"{ind['nombre']} en los 32 estados de México, {t.periodo(q)}.")
    return sitio.marco("/estados", h1, descripcion, panel=panel, hojas=["temas"], guion="elige", consulta=direccion(k, f["nombre"]).removeprefix("/estados") if propia else "", cuerpo=f'''<p class="fecha"><a href="/empleo">Empleo</a>. {mayus(t.periodo(q))}.</p>
<h1 id="estado">{escape(h1)}</h1>
<div class="relato"><p>{relato}</p></div>{aviso}
<form class="controles" action="/estados" data-elige><input type="hidden" name="indicador" value="{k}"><label class="elige">Estado <select name="estado" id="cual">{opciones}</select></label>
<div class="seg" role="group" aria-label="Indicador">{indicadores}</div><noscript><button class="boton">Ver</button></noscript></form>
<div class="par"><div>{figura}{notas}
<p class="aviso">{escape(ind["ojo"])}</p>
<dl class="lectura">{f'<div><dt>Qué mide</dt><dd>{escape(ind["mide"])}</dd></div><div><dt>Cómo se lee</dt><dd>{escape(ind["lee"])}</dd></div>'}</dl></div>
<section><h2>De {num(orden[-1][k][n], d)}{N}% en {escape(orden[-1]["nombre"])} a {num(tope, d)}{N}% en {escape(orden[0]["nombre"])}</h2>
<p class="ayuda">La línea vertical es la tasa nacional, {num(w, d)}{N}%.{" La última columna es el cambio en un año, en puntos." if antes is not None else ""}</p>
<ol class="lista de-estados">{sitio.titulos("Estado", "Tasa", *["Cambio"] * (antes is not None))}{"".join(map(fila, orden))}</ol></section></div>
<p class="cierre">Calculado aquí con <a href="{escape(E["url"])}">{escape(E["fuente"])}</a>. <a href="/api/estados?formato=csv" download="estados.csv">Descargar los 32 estados en CSV</a>.</p>''')
