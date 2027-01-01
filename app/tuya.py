"""Tu inflación: cuánto más cuesta hoy lo que tú compras que hace un año, y lo mismo para los hogares de cada nivel de ingreso.

Dos cuentas con los 292 productos del INPC, juntos en rubros:

1. Lo tuyo. Si hoy gastas E pesos en un rubro y sus precios subieron v % en un año, lo mismo te costaba E / (1 + v). La suma de hoy entre la de entonces es tu inflación.
2. Por nivel de ingreso. El peso de cada rubro en el INPC se reparte entre los diez grupos de hogares como se reparte ese gasto en la ENIGH. Así, los diez juntos dan
   exactamente la inflación que publica INEGI, y lo único que cambia de un grupo a otro es en qué gasta.

Las dos usan el mismo cambio de precio para todos: no saben si alguien compra en otra tienda u otra marca.
"""
import functools, json
from html import escape

from app import canasta, controles, dibujo, indice, sitio, transforma as t
from app.dibujo import mayus, num

RUTA, NOMBRE, PREGUNTA = "/tu-inflacion", "Tu inflación", "¿Cuánto subió lo que tú compras?"
N = "\u00a0"
ANIO = "2024"


def _claves(texto):
    """«001-016 044» como la lista de claves de INEGI."""
    return [f"{i:03d}" for x in texto.split() for a, _, b in [x.partition("-")] for i in range(int(a), int(b or a) + 1)]


# Cada rubro de la ENIGH con los productos del INPC que le tocan. Los 292 están una sola vez (se comprueba en las pruebas).
RUBROS = {k: _claves(v) for k, v in dict(
    cereales="001-016", carnes="017-025", pescado="026-029", leche="030 032-041", huevo="031", aceites="042-044", tuberculo="073-074", verduras="060-072 075-081 087", frutas="045-059",
    azucar="082 085", cafe="083 096-098", especias="088 091-092 094", otros_alim="084 086 089-090 093 263-264 266-267 269", bebidas="095 099-108", ali_fuera="265 268", tabaco="109",
    vestido="110-130", calzado="133-137", alquiler="138", estim_alqu="139", pred_cons="140-141 143", agua="142", energia="144-146", cuidados="131-132 172-183", utensilios="153-155 165-171",
    enseres="147-152 156-164", salud="184-205", publico="221 223-226", foraneo="222 227", adqui_vehi="206-208", refaccion="209-212 215-220 271", combus="213-214", comunica="228 232-237",
    educacion="251 254 256-262 289", esparci="229-231 238-250 252-253", paq_turist="255 270", cuida_pers="272-286", acces_pers="287-288", otros_gas="290-292").items()}

# Los campos de la página: nombre, cómo va en una oración y qué rubros junta.
CAMPOS = dict(
    super=("Súper y mercado", "el súper y el mercado", "cereales carnes pescado leche huevo aceites tuberculo verduras frutas azucar cafe especias otros_alim bebidas"),
    fuera=("Comer fuera", "comer fuera", "ali_fuera"), renta=("Renta", "la renta", "alquiler"), servicios=("Luz, gas y agua", "la luz, el gas y el agua", "energia agua"),
    casa=("Limpieza, muebles y arreglos", "la casa", "cuidados utensilios enseres pred_cons"), transporte=("Transporte público y taxi", "el transporte público", "publico"),
    gasolina=("Gasolina", "la gasolina", "combus"), coche=("Coche: compra, taller y seguro", "el coche", "adqui_vehi refaccion"), telefono=("Teléfono e internet", "el teléfono y el internet", "comunica"),
    escuela=("Escuela y útiles", "la escuela", "educacion"), salud=("Salud", "la salud", "salud"), ropa=("Ropa y zapatos", "la ropa y los zapatos", "vestido calzado"),
    personal=("Cuidado personal", "el cuidado personal", "cuida_pers acces_pers"), paseos=("Diversión, viajes y mascotas", "la diversión y los viajes", "esparci paq_turist foraneo"),
    otros=("Cigarros, trámites y otros", "los cigarros, los trámites y otros gastos", "tabaco otros_gas"))
PERFILES = {"promedio": "Un hogar promedio", "1": "Uno del 10 % con menos ingreso", "3": "Uno del tercer grupo de diez", "5": "Uno de en medio", "8": "Uno del octavo grupo de diez", "10": "Uno del 10 % con más ingreso"}


@functools.cache
def _enigh():
    return json.loads((canasta.DATOS / "microdatos.json").read_text())["gasto"][ANIO]


# ---------------------------------------------------------------- los precios de cada rubro
def precios(periodo=None):
    """Peso y cambio en un año de cada rubro. `periodo` es una quincena o un mes; sin él, el último."""
    r = canasta.consulta(periodo)
    if r["nota"]:
        raise KeyError(f"No hay pesos para comparar {r['periodo']} con un año antes: la canasta cambió en julio de 2024.")
    filas = {f["clave"]: f for f in r["productos"]}
    return r["periodo"], r["contra"], r["inflacion"], {k: canasta.resume([filas[c] for c in claves]) for k, claves in RUBROS.items()}


def de_campos(P):
    """El cambio de precio de cada campo de la página."""
    return {k: canasta.resume([P[r] for r in rubros.split()])["variacion"] for k, (_, _, rubros) in CAMPOS.items()}


# ---------------------------------------------------------------- las dos cuentas
def cuenta(gasto, cambio):
    """`gasto` en pesos de hoy y `cambio` en %, por campo. Lo mismo hace un año, y cuánto más cuesta hoy cada cosa."""
    antes = {k: g / (1 + cambio[k] / 100) for k, g in gasto.items()}
    hoy, hace = sum(gasto.values()), sum(antes.values())
    return dict(hoy=hoy, antes=hace, inflacion=(hoy / hace - 1) * 100 if hace else None,
                partes=sorted((dict(campo=k, hoy=g, antes=antes[k], mas=g - antes[k], cambio=cambio[k]) for k, g in gasto.items() if g), key=lambda x: -x["mas"]))


def por_decil(P):
    """La inflación de cada grupo de hogares, del que menos gana al que más, con el peso de cada rubro en su gasto."""
    E = _enigh()
    w = {k: [P[k]["peso"] * x / sum(v) for x in v] for k, v in E.items()}
    total = [sum(w[k][i] for k in w) for i in range(10)]
    return dict(inflacion=[sum(w[k][i] * P[k]["variacion"] for k in w) / total[i] for i in range(10)], gasto=total,
                pesos={k: [w[k][i] / total[i] * 100 for i in range(10)] for k in w})


@functools.cache
def historia():
    """La inflación del 10 % con menos ingreso y del 10 % con más, en cada mes que se puede calcular."""
    return [dict(periodo=p, pobres=(d := por_decil(precios(p)[3])["inflacion"])[0], ricos=d[9]) for p in reversed(canasta.periodos()["anual"]["mensual"])]


def perfil(cual):
    """Pesos al mes en cada campo, según la ENIGH. Vivienda propia no entra porque nadie la paga: es una renta imaginaria."""
    E = _enigh()
    v = lambda r: sum(E[r]) / 10 if cual == "promedio" else E[r][int(cual) - 1]
    return {k: int(round(sum(v(r) for r in rubros.split()), -1)) for k, (_, _, rubros) in CAMPOS.items()}


# ---------------------------------------------------------------- lo que dice
def titulo(mia, general, propio=True):
    v, g = round(mia, 1), round(general, 1)
    quien = "Tu inflación" if propio else "La inflación de un hogar promedio"
    frente = "igual que la general" if v == g else f"{'más' if v > g else 'menos'} que la general"
    return f"{quien} es de {num(v, 1)}{N}%, {frente}"


def titulo_deciles(d):
    """Quién carga con más inflación. Menos de dos décimas entre las orillas no se cuenta como diferencia."""
    a, b = d["inflacion"][0], d["inflacion"][9]
    if abs(a - b) < .2:
        return "La inflación pega casi igual en los hogares pobres y en los ricos"
    x, y = (a, b) if a > b else (b, a)
    return f"Los precios subieron {num(x, 1)}{N}% para el 10{N}% de hogares con {'menos' if a > b else 'más'} ingreso y {num(y, 1)}{N}% para el 10{N}% con {'más' if a > b else 'menos'}"


def por_que(d, P):
    """El rubro que más separa a los dos extremos."""
    dif = {k: (d["pesos"][k][0] - d["pesos"][k][9]) * P[k]["variacion"] / 100 for k in RUBROS}
    grupos = {k: sum(dif[r] for r in rubros.split()) for k, (_, _, rubros) in CAMPOS.items()} | {"propia": dif["estim_alqu"]}
    sube = d["inflacion"][0] > d["inflacion"][9]
    k = max(grupos, key=lambda k: grupos[k] if sube else -grupos[k])
    nombre, rubros = ("la vivienda propia", ["estim_alqu"]) if k == "propia" else (CAMPOS[k][1], CAMPOS[k][2].split())
    a, b = (sum(d["pesos"][r][i] for r in rubros) for i in (0, 9))
    cambio = canasta.resume([P[r] for r in rubros])["variacion"]
    mucho = "subió" if cambio >= 0 else "bajó"
    return f"Lo que más los separa es {nombre}, que se lleva {num(a, 0)} de cada 100 pesos en los hogares con menos ingreso y {num(b, 0)} en los de más ingreso, y su precio {mucho} {num(abs(cambio), 1)}{N}%."


# ---------------------------------------------------------------- la página
def resumen(panel):
    p, _, _, P = precios()
    d = por_decil(P)
    return dict(titulo=titulo_deciles(d), cifra=f"{num(d['inflacion'][0], 1)}{N}%", nombre="Inflación del 10 % de hogares con menos ingreso", cuando=t.periodo(p), fuente="INEGI, calculado aquí")


def consulta(periodo=None):
    p, contra, general, P = precios(periodo)
    d = por_decil(P)
    return dict(periodo=p, contra=contra, inflacion=general, titulo=titulo_deciles(d), deciles=[dict(decil=i + 1, inflacion=round(d["inflacion"][i], 4), parte_del_gasto=round(d["gasto"][i], 4)) for i in range(10)],
                rubros=[dict(rubro=k, productos=len(RUBROS[k]), variacion=round(P[k]["variacion"], 4), peso_inpc=round(P[k]["peso"], 4), peso_por_decil=[round(x, 3) for x in d["pesos"][k]]) for k in RUBROS],
                campos={k: dict(nombre=CAMPOS[k][0], variacion=round(v, 4)) for k, v in de_campos(P).items()},
                fuente=f"Cálculo propio con el INPC y la ENIGH {ANIO}, INEGI", nota="Aquí todos los hogares pagan los mismos precios, y lo que cambia es en qué gastan. Los diez grupos juntos dan la inflación general.", url=indice.URL)


def pagina(panel, elige={}):
    p, contra, general, P = precios()
    k = controles.Controles(RUTA, elige)
    cual, cambio = k.opcion("perfil", "promedio", PERFILES), de_campos(P)
    base = perfil(cual)
    gasto = {c: k.numero(c, v, 0, 1000000, 0) for c, v in base.items()}
    if not sum(gasto.values()):
        gasto = {c: k.v.update({c: v}) or v for c, v in base.items()}
    propio = any(gasto[c] != base[c] for c in base)
    c, d = cuenta(gasto, cambio), por_decil(P)
    h1 = titulo(c["inflacion"], general, True) if propio else titulo(c["inflacion"], general, False) if cual == "promedio" else f"La inflación de un hogar {'del 10' + N + '% con menos ingreso' if cual == '1' else 'del 10' + N + '% con más ingreso' if cual == '10' else 'como este'} es de {num(c['inflacion'], 1)}{N}%"
    mas = c["partes"][0]
    campos = "".join(k.escribe(x, CAMPOS[x][0], antes="$", min=0, max=1000000, step=10, inputmode="numeric") for x in CAMPOS)
    perfiles = '<div class="seg" role="group" aria-label="Empezar con otro hogar">' + "".join(
        f'<a href="{RUTA}?perfil={x}" data-elige{" aria-current=" + chr(34) + "true" + chr(34) if x == cual and not propio else ""}>{escape(n)}</a>' for x, n in PERFILES.items()) + "</div>"
    tope = max(abs(x["mas"]) for x in c["partes"]) or 1
    filas = "".join(f'<li{" class=" + chr(34) + "baja" + chr(34) if x["mas"] < 0 else ""}><span>{escape(CAMPOS[x["campo"]][0])}</span><span class="riel"><i style="width:{abs(x["mas"]) / tope * 100:.1f}%"></i></span><b>{"−" if x["mas"] < -.5 else ""}${num(abs(x["mas"]), 0)}</b><small>{num(x["cambio"], 1)}{N}%</small></li>' for x in c["partes"])
    peor, mejor = max(d["inflacion"]), min(d["inflacion"])
    orilla = lambda i: "1, menos ingreso" if not i else "10, más ingreso" if i == 9 else str(i + 1)
    deciles = "".join(f'<li{" aria-current=" + chr(34) + "true" + chr(34) if i in (0, 9) else ""}><span>{orilla(i)}</span><span class="riel"><i style="width:{max(v, 0) / max(peor, general) * 100:.1f}%"></i><u style="left:{general / max(peor, general) * 100:.1f}%"></u></span><b>{num(v)}{N}%</b></li>' for i, v in enumerate(d["inflacion"]))
    H = historia()
    veces = sum(x["pobres"] > x["ricos"] for x in H)
    atras = (f"En {'todos los' if veces == len(H) else veces or 'ninguno'} {'' if veces == len(H) else f'de los '}{len(H)} meses que se pueden calcular, desde {t.periodo(H[0]['periodo'])}, la inflación de los hogares con menos ingreso fue mayor que la de quienes tienen más.")
    return sitio.marco(RUTA, h1, "Escribe en qué gastas y mira tu propia inflación, y cómo cambia entre los hogares con menos y con más ingreso.", panel=panel, hojas=["temas", "herramientas"], guion="elige", consulta=k.consulta() if propio or cual != "promedio" else "", cuerpo=f'''<p class="fecha"><a href="/herramientas">Herramientas</a>. {NOMBRE}. {mayus(t.periodo(p))}.</p>
<h1 id="tuya">{escape(h1)}</h1>
<div class="relato"><p>La general es de {num(general)}{N}%. Lo que hoy cuesta {num(c["hoy"], 0)} pesos al mes costaba {num(c["antes"], 0)} hace un año, es decir, son {num(abs(c["hoy"] - c["antes"]), 0)} pesos {"más" if c["hoy"] >= c["antes"] else "menos"}.{f" Lo que más pesa es {CAMPOS[mas['campo']][1]}, con {num(mas['mas'], 0)}." if mas["mas"] > .5 else ""}</p></div>
<p class="ayuda antes-de-mandos">Empieza con un hogar que se parezca al tuyo y luego cambia los números por lo que gastas al mes, en pesos.</p>
{perfiles}
{k.forma(f'<div class="campos">{campos}</div>', nombre="Lo que gastas al mes", boton="Calcular mi inflación")}
<div class="par"><section><h2>Cuánto más pagas al mes por lo mismo</h2><p class="ayuda">Pesos más que hace un año y cuánto subió el precio de cada rubro.</p><ul class="lista de-gastos">{sitio.titulos("Rubro", "Pesos", "Precio")}{filas}</ul></section>
<section><h2>{escape(titulo_deciles(d))}</h2><p class="ayuda">Inflación anual de los hogares, ordenados por ingreso en diez grupos del mismo tamaño. La línea vertical es la general, {num(general)}{N}%.</p>
<ol class="lista de-diez">{deciles}</ol>
<p class="explica">{escape(por_que(d, P))}</p><p class="ayuda">{atras}</p></section></div>
<section class="prosa"><h2>Cómo se hace la cuenta</h2><p>Los 292 productos del INPC se juntan en los rubros de la ENIGH, la encuesta de gasto de INEGI. Con ello, tu inflación compara lo que gastas hoy con lo que costaba lo mismo un año antes. La de cada grupo de hogares reparte el peso de cada rubro como se reparte ese gasto en la encuesta de {ANIO}, así que los diez juntos dan la inflación oficial.</p>
<p><b>Con qué tener cuidado.</b> A todos se les aplica el mismo cambio de precio, pues la cuenta no sabe en qué tienda o ciudad compras ni de qué marca. En los grupos de hogares sí entra la vivienda propia, con la renta que se pagaría por ella, como en el INPC; en tu cuenta no aparece, ya que no la pagas cada mes.</p></section>
<p class="cierre">Calculado aquí con el <a href="{indice.URL}">INPC</a> y la <a href="https://www.inegi.org.mx/programas/enigh/nc/{ANIO}/">ENIGH {ANIO}</a> de INEGI. Lo que escribes queda en la dirección de la página, así que puedes guardarla. Para programas: <a href="/api/tu-inflacion">/api/tu-inflacion</a>. <a href="{sitio.REPO}/blob/main/docs/herramientas.md">Cómo se hace la cuenta</a>.</p>''')
