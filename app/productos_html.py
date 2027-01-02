"""Por producto: qué empujó la inflación y qué la frenó, y el detalle de cualquiera de los 292 productos del INPC. Las cuentas son de app/canasta.py.

Lo que se elige va en la dirección, /productos?producto=jitomate&periodo=2026-11, para poder compartirlo. web/js/elige.js lo cambia sin recargar y
web/js/productos.js filtra y ordena la tabla.
"""
from html import escape
from urllib.parse import urlencode

from app import canasta, renglones as r, sitio, transforma as t
from app.dibujo import mayus, num

N = "\u00a0"
CANASTAS = [("inpc", "Todo"), ("consumo_minimo", "Consumo mínimo"), ("canasta_basica", "Canasta básica")]


def llave(producto):
    return canasta._llano(producto).replace(" ", "-")


def puntos(v):
    """Una incidencia en una oración: dos decimales, o tres si es tan chica que con dos no se vería."""
    v = abs(v)
    return num(v, 2 if v >= .1 else 3)


def cambio(v, d=1):
    """Un cambio con su signo, sin +0.0."""
    v = round(v, d) + 0.0
    return ("+" if v > 0 else "") + num(v, d)


def corto(f):
    return f["producto"].split(",")[0]


def encuentra(texto, filas):
    """Los productos que coinciden con lo que se escribió, del que más mueve la inflación al que menos. Un nombre completo o una clave gana solo."""
    q = canasta._llano(texto.replace("-", " "))
    exactos = [f for f in filas if q in (f["clave"], canasta._llano(f["producto"]))]
    return exactos or sorted((f for f in filas if q and q in canasta._llano(f["producto"])), key=lambda f: -abs(f["incidencia"]))


def titulo_producto(f, total):
    """Cuánto movió un producto la inflación general, con las cifras que se ven."""
    x, v = canasta.textos()[f["clave"]], f["incidencia"]
    varios = x.startswith(("los ", "las "))
    if abs(v) < .0005:
        return f"{mayus(x)} no {'movieron' if varios else 'movió'} la inflación"
    if v < 0:
        return f"{mayus(x)} le {'restaron' if varios else 'restó'} {puntos(v)} puntos a la inflación"
    return f"{mayus(x)} {'ponen' if varios else 'pone'} {puntos(v)} de los {num(total)} puntos de la inflación" if v < total else f"{mayus(x)} {'empujaron' if varios else 'empujó'} la inflación {puntos(v)} puntos"


def resumen_producto(f, periodo):
    """Lo que sale de un producto debajo de su título en un buscador: cuánto cambió su precio, cuánto pesa y qué hay en la página."""
    x, v = canasta.textos()[f["clave"]], round(f["variacion"], 1) + 0.0
    varios = x.startswith(("los ", "las "))
    cambio = f"{('subieron' if varios else 'subió') if v > 0 else 'bajaron' if varios else 'bajó'} {num(abs(v), 1)}{N}% en un año" if v else f"{'cuestan' if varios else 'cuesta'} lo mismo que hace un año"
    return f"{mayus(x)} {cambio}, hasta {'la ' if 'q' in periodo else ''}{t.periodo(periodo)}, y {'pesan' if varios else 'pesa'} {num(f['peso'], 2)}{N}% del gasto de los hogares. Su historia desde 2015, con datos de INEGI."


def titulo_grupos(grupos):
    """Cuánto viene de la subyacente y cuánto de lo demás."""
    sub, no = (round(sum(g["incidencia"] for g in grupos if g["subyacente"] is x), 2) + 0.0 for x in (True, False))
    if sub > 0 and no > 0:
        return f"La inflación subyacente pone {num(sub)} de los {num(sub + no)} puntos"
    hace = lambda v: f"{'suma' if v > 0 else 'resta'} {num(abs(v))} puntos" if v else "no mueve nada"
    return f"La inflación subyacente {hace(sub)}; lo demás {hace(no)}"


def titulo_historia(datos):
    lo, hi = min(v for _, v in datos), max(v for _, v in datos)
    return f"De {datos[0][0][:4]} a {t.periodo(datos[-1][0])}, su cambio en un año fue de {num(round(lo, 1) + 0.0, 1)} a {num(round(hi, 1) + 0.0, 1)}{N}%"


def relato(R):
    """Cuánto subieron los precios, cuántos productos subieron y cuánto pesan los extremos."""
    L, v = R["productos"], round(R["inflacion"], 2) + 0.0
    sube, baja = sum(round(f["variacion"], 2) > 0 for f in L), sum(round(f["variacion"], 2) < 0 for f in L)
    arriba, abajo = sum(f["incidencia"] for f in L[:10] if f["incidencia"] > 0), sum(f["incidencia"] for f in L[-10:] if f["incidencia"] < 0)
    contra = "en un año" if R["horizonte"] == "anual" else "en la quincena" if "q" in R["periodo"] else "en el mes"
    dice = f"Los precios {f'subieron {num(v)}' if v > 0 else f'bajaron {num(-v)}'}{N}% {contra}." if v else f"Los precios quedaron igual {contra}."
    if R["canasta"]["id"] != "inpc":
        x = R["canasta"]["incidencia"]
        dice += f" Estos {len(L)} productos {'pusieron' if x > 0 else 'restaron'} {num(abs(x))} puntos."
    igual = len(L) - sube - baja
    dice += f" {'Subió' if sube == 1 else 'Subieron'} {num(sube, 0)} {'producto' if sube == 1 else 'productos'}, {'bajó' if baja == 1 else 'bajaron'} {baja}" + (f" y {igual} {'quedó' if igual == 1 else 'quedaron'} igual." if igual else ".")
    return dice + f" Los diez que más empujan suman {puntos(arriba)} puntos" + (f" y los diez que más frenan restan {puntos(abajo)}." if abajo else ".")


def barra(v, lo, ancho):
    """Una barra a los dos lados del cero."""
    return f'<span class="riel"><i style="left:{(min(v, 0) - lo) / ancho * 100:.1f}%;width:{abs(v) / ancho * 100:.1f}%"></i></span>'


def pagina(panel, elige={}):
    avisos = []
    horizonte = elige.get("horizonte") if elige.get("horizonte") in ("anual", "periodo") else "anual"
    cual = elige.get("canasta") if elige.get("canasta") in canasta.CANASTAS else "inpc"
    todos = canasta.periodos()
    admite = lambda h: todos[h]["quincenal"] + todos[h]["mensual"]
    p = elige.get("periodo") or ""
    if p and p not in admite(horizonte):
        avisos.append(f"No hay incidencias para «{p}». Este es el último periodo.")
        p = ""
    R = canasta.consulta(p or None, horizonte, cual)
    L, G, C, hoy, anual = R["productos"], R["componentes"], R["canasta"], R["periodo"], horizonte == "anual"
    quincena = "q" in hoy
    contra = (f"contra {'la misma quincena' if quincena else 'el mismo mes'} de {R['contra'][:4]}" if anual else f"contra {'la quincena' if quincena else 'el mes'} anterior")

    # el producto: lo que se pidió o, si no se pidió nada, el que más movió la inflación
    pedido, elegido, otros = elige.get("producto", "").strip(), None, []
    nota = ""
    if pedido:
        hallados = encuentra(pedido, L)
        if hallados:
            elegido, *otros = hallados
        elif encuentra(pedido, todas := canasta.consulta(p or None, horizonte)["productos"]):
            nota = f"{encuentra(pedido, todas)[0]['producto']} no está en la {C['nombre'].lower()}. Este es el que más la mueve."
        else:
            nota = f"No encontré «{pedido}» entre los {len(L)} productos. Este es el que más mueve la inflación."
    f = elegido or max(L, key=lambda x: abs(x["incidencia"]))

    def direccion(**cambia):
        """La misma página con otra cosa elegida. Lo que va por omisión no se escribe."""
        x = dict(producto=llave(f["producto"]) if elegido else "", periodo=p, horizonte=horizonte, canasta=cual) | cambia
        if x["periodo"] not in admite(x["horizonte"]):
            x["periodo"] = ""
        x = {k: v for k, v in x.items() if v and v not in ("anual", "inpc")}
        return escape("/productos" + ("?" + urlencode(x) if x else ""))

    def esconde(*fuera):
        x = dict(producto=llave(f["producto"]) if elegido else "", periodo=p, horizonte="" if anual else horizonte, canasta="" if cual == "inpc" else cual)
        return "".join(f'<input type="hidden" name="{k}" value="{escape(v)}">' for k, v in x.items() if v and k not in fuera)
    actual = lambda x: ' aria-current="true"' if x else ""
    boton = lambda texto, es, **x: f'<a href="{direccion(**x)}" data-elige{actual(es)}>{texto}</a>'
    opciones = "".join(f'<optgroup label="{n}">' + "".join(f'<option value="{q}"{" selected" if q == hoy else ""}>{mayus(r.periodo(q))}</option>' for q in todos[horizonte][k]) + "</optgroup>"
                       for n, k in (("Quincenas", "quincenal"), ("Meses", "mensual")))
    controles = f'''<div class="controles"><form action="/productos" data-elige="#producto">{esconde("producto")}<label class="elige">Buscar <input type="search" name="producto" id="busca" list="nombres" placeholder="tortilla, gasolina, renta" autocomplete="off"></label><button class="boton">Ver</button></form>
<form action="/productos" data-elige>{esconde("periodo")}<label class="elige">Periodo <select name="periodo" id="periodo">{opciones}</select></label><noscript><button class="boton">Ver</button></noscript></form>
<div class="seg" role="group" aria-label="Contra qué se compara">{boton("En un año", anual, horizonte="anual")}{boton("En la quincena" if quincena else "En el mes", not anual, horizonte="periodo")}</div>
<div class="seg" role="group" aria-label="Canasta">{"".join(boton(n, i == cual, canasta=i, producto="") for i, n in CANASTAS)}</div>
<datalist id="nombres">{"".join(f'<option value="{escape(x)}"></option>' for x in sorted((f["producto"] for f in L), key=canasta._llano))}</datalist></div>'''

    # los que más mueven
    suben, bajan = [x for x in L if x["incidencia"] > 0][:10], [x for x in reversed(L) if x["incidencia"] < 0][:10]
    tope = max(abs(x["incidencia"]) for x in suben + bajan)
    fila = lambda x: (f'<li><a href="{direccion(producto=llave(x["producto"]))}#producto" data-elige{actual(x is f)}><span>{escape(corto(x))}</span><span class="riel"><i '
                      f'style="width:{abs(x["incidencia"]) / tope * 100:.1f}%"></i></span><b>{cambio(x["incidencia"], 3)}</b><small>{cambio(x["variacion"])}{N}%</small></a></li>')
    lista = lambda titulo, dice, filas: f'<section><h2>{titulo}</h2><p class="medida">{dice}, y su cambio de precio.</p><ol class="lista de-productos">{sitio.titulos("Producto", "Puntos", "Precio")}{"".join(map(fila, filas))}</ol></section>' if filas else ""

    # el producto elegido
    g = next(x for x in G if x["id"] == f["componente"])
    v, w = f["variacion"], round(f["variacion"], 1)
    cuenta = (f"Su precio {'subió' if w > 0 else 'bajó'} {num(abs(w), 1)}{N}% {contra}." if w else f"Su precio casi no cambió {contra}.")
    cuenta += f" Pesaba {num(f['peso'])}{N}% del gasto de los hogares, así que {'sumó' if f['incidencia'] >= 0 else 'restó'} {num(abs(f['incidencia']), 3)} puntos a la inflación general"
    cuenta += f", {num(f['parte'], 1)}{N}% del total." if f["parte"] is not None and f["incidencia"] > 0 else "."
    datos = [[x["periodo"], x["variacion_anual"]] for x in canasta.historia(f["clave"])["datos"] if x["variacion_anual"] is not None]
    general = r.series(panel).get("mx_inflacion")
    if len(datos) > 12:
        s = [dict(id=f["clave"], nombre=f["producto"], unidad="% anual", dec=1, frec="M", datos=datos)]
        if general:
            s.append(general | dict(dec=1, datos=[o for o in general["datos"] if datos[0][0] <= o[0] <= datos[-1][0]]))
        figura = sitio.figura(titulo_historia(datos), f"Cambio de precio en un año, %, cada mes hasta {r.periodo(datos[-1][0])}.",
                              sitio.grafica(s, f"Cambio en un año del precio de {f['producto']}, {num(datos[-1][1], 1)} % en {t.periodo(datos[-1][0])}, junto a la inflación general.",
                                            [corto(f), "Inflación general"][:len(s)], alto=280, refs=[dict(v=0, t="")]), "Dato original. INEGI, INPC.", 3)
    else:
        figura = '<p class="aviso">Lleva poco tiempo en la canasta, por lo que todavía no hay historia que comparar.</p>'
    parecidos = f'<p class="ayuda">También coinciden: {", ".join(f"""<a href="{direccion(producto=llave(x["producto"]))}#producto" data-elige>{escape(x["producto"])}</a>""" for x in otros[:8])}{f" y {len(otros) - 8} más, en la tabla" if len(otros) > 8 else ""}.</p>' if otros else ""
    producto = f'''<section id="producto" class="ancla">{f'<p class="aviso">{escape(nota)}</p>' if nota else ""}<h2>{escape(titulo_producto(f, R["inflacion"]))}</h2>{parecidos}
<div class="par"><div>{figura}</div><dl class="lectura"><div><dt>La cuenta</dt><dd>{escape(cuenta)}</dd></div><div><dt>Su grupo</dt><dd>{escape(g["nombre"])}, {"dentro" if g["subyacente"] else "fuera"} de la inflación subyacente.</dd></div>
<div><dt>Con qué tener cuidado</dt><dd>{escape(g["ojo"])}</dd></div><div><dt>Sus datos</dt><dd><a href="/api/canasta/{f["clave"]}?formato=csv" download="{f["clave"]}.csv">Descargar su historia en CSV</a></dd></div></dl></div></section>'''

    # los grupos
    lo, hi = min(0, *(x["incidencia"] for x in G)), max(0, *(x["incidencia"] for x in G))
    grupo = lambda x: f'<li><span>{escape(x["nombre"])}</span>{barra(x["incidencia"], lo, hi - lo or 1)}<b>{cambio(x["incidencia"], 2)}</b></li>'
    parte = lambda n, es: f'<h3>{n}</h3><ol class="lista de-grupos">{"".join(grupo(x) for x in G if x["subyacente"] is es)}</ol>'
    grupos = f'''<section><h2>{titulo_grupos(G)}</h2><p class="medida">Puntos que aporta cada grupo de productos a la inflación general.</p>
<div class="par iguales"><div>{parte("Subyacente", True)}</div><div>{parte("No subyacente: lo más volátil y lo que fija un gobierno", False)}</div></div></section>'''

    # la tabla
    con_parte = L[0]["parte"] is not None
    nombre = {x["id"]: x["nombre"] for x in G}
    renglon = lambda x: (f'<tr data-g="{x["componente"]}" data-v="{x["incidencia"]},{x["variacion"]},{x["peso"]},{x["parte"] or 0}"><th scope="row"><a href="{direccion(producto=llave(x["producto"]))}#producto" data-elige>{escape(x["producto"])}</a>'
                         f'<small>{escape(nombre[x["componente"]])}</small></th><td><b>{cambio(x["incidencia"], 3)}</b></td><td>{cambio(x["variacion"])}</td><td>{num(x["peso"])}</td>' + (f'<td>{num(round(x["parte"], 1) + 0.0, 1)}</td>' if con_parte else "") + "</tr>")
    resumen = f"Los {len(L)} productos suman {num(C['incidencia'])} puntos." + (f" Es la inflación general, {num(R['inflacion'])}{N}%." if cual == "inpc" else f" La inflación general fue de {num(R['inflacion'])}{N}%.")
    tabla = f'''<section id="todos"><h2>Los {len(L)} productos, uno por uno</h2><p class="medida">Puntos que aportan a la inflación general, cambio de precio {contra}{", peso en el gasto y qué parte de la inflación explican" if con_parte else " y peso en el gasto"}.</p>
<div class="controles" id="filtros" hidden><label class="elige">Filtrar <input type="search" id="filtra" placeholder="leche, transporte"></label><label class="elige">Grupo <select id="grupo"><option value="">Todos</option>{"".join(f'<option value="{x["id"]}">{escape(x["nombre"])}</option>' for x in G)}</select></label></div>
<div class="datos ancha productos" tabindex="0" role="region" aria-label="Tabla de productos"><table><thead><tr><th scope="col">Producto</th><th scope="col" aria-sort="descending">Puntos</th><th scope="col">Cambio, %</th><th scope="col">Peso, %</th>{'<th scope="col">Parte, %</th>' if con_parte else ""}</tr></thead><tbody>{"".join(map(renglon, L))}</tbody></table></div>
<p class="medida" id="suma" role="status" data-inflacion="{R["inflacion"]}">{resumen}</p>
<p class="descarga"><a class="boton" href="/api/canasta?{escape(urlencode(dict(horizonte=horizonte, canasta=cual, periodo=hoy, formato="csv")))}" download="inflacion_por_producto_{hoy}.csv">Descargar CSV</a></p></section>'''

    return sitio.marco("/productos", titulo_producto(f, R["inflacion"]) if elegido else R["titulo"], resumen_producto(f, hoy) if elegido and anual else f"Cuánto pesa, cuánto cambió y cuánto aporta a la inflación cada uno de los {len(canasta.catalogo())} productos del INPC. {mayus(t.periodo(hoy))}.", panel=panel, hojas=["temas"], guion="productos", consulta=f"?producto={llave(f['producto'])}" if elegido else "",
                       cuerpo=f'''<p class="fecha"><a href="/precios">Precios</a>. {mayus(t.periodo(hoy))}, {contra}.</p>
<h1>{escape(R["titulo"])}</h1>
<div class="relato"><p>{escape(relato(R))}</p></div>{"".join(f'<p class="aviso">{escape(x)}</p>' for x in avisos)}
{controles}
<div class="par iguales">{lista("Lo que más empuja", "Puntos que suma a la inflación general", suben)}{lista("Lo que más frena", "Puntos que le resta", bajan)}</div>
<p class="ayuda origen-canasta">{escape(C["origen"])}</p>
{producto}
{grupos}
{tabla}
<section><h2>Cómo leer estos puntos</h2><dl class="lectura en-tres"><div><dt>Qué miden</dt><dd>Cuánto de la inflación viene de cada producto, que se obtiene al multiplicar su peso en el gasto por lo que cambió su precio. La suma de los {len(canasta.catalogo())} da la inflación general.</dd></div>
<div><dt>Cómo se leen</dt><dd>Lo que pesa mucho mueve la inflación aunque suba poco, mientras que lo que pesa poco necesita subir mucho. Por ello conviene mirar los puntos y no solo el cambio de precio.</dd></div>
<div><dt>Con qué tener cuidado</dt><dd>Los pesos salen del gasto promedio de los hogares en 2022, así que una familia que paga renta o que gasta más en comida vive otra inflación.</dd></div></dl>
<details><summary>De dónde sale y cómo se comprobó</summary><p class="ayuda">Calculado aquí con los índices y ponderadores del <a href="{escape(R["url"])}">INPC de INEGI</a> y su <a href="{escape(R["metodo"])}">método oficial</a>. INEGI publica en cada boletín los 20 productos que más empujan y más frenan, así que se compararon los de seis boletines y todos coinciden.
El grupo de cada producto se dedujo de sus documentos y se comprobó contra los índices oficiales de cada grupo. En la canasta de consumo mínimo hay dos productos que se dedujeron de la misma forma, los complementos de vestir y otros servicios relacionados con la vivienda.</p></details></section>''')
