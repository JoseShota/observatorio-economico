"""La imagen que sale al compartir un enlace: la cifra del día de esa página sobre su regla de diez años.

Se dibuja cuando alguien la pide, con los mismos datos y la misma regla que la página, y Vercel la guarda diez minutos en su red. No hay imágenes diarias en el
repositorio ni un navegador en el servidor: solo Pillow y las dos letras de app/letra/.

    enlace("/precios", panel)     su dirección; lleva la hora de los datos para que las redes no enseñen una vieja. La de siempre si la página no tiene propia
    tarjeta("precios", panel)     qué dice: título, cifra, periodo, fuente y regla. Sin dibujar, para poder probarlo
    imagen("precios", panel)      el PNG de 1200 por 630

Un título que afirma algo se escribe con una condición, igual que en las páginas.
"""
import datetime as dt, functools, io, re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from app import canasta, dibujo, fichas, pronosticos, transforma as t
from app.dibujo import mayus, num

ANCHO, ALTO, MARGEN, DOBLE = 1200, 630, 72, 2  # se dibuja al doble y se reduce: así las orillas salen lisas
FONDO, TINTA, GRIS, LINEA, BANDA, HOY = "#ffffff", "#15201a", "#52605a", "#c8d1cc", "#d5e3db", "#00754a"  # los de web/css/base.css en claro
NOMBRE = "Observatorio económico de México"
USUAL = {"inusualmente alto": "muy arriba de lo usual en diez años", "alto": "arriba de lo usual en diez años", "normal": "en su nivel usual de diez años",
         "bajo": "abajo de lo usual en diez años", "inusualmente bajo": "muy abajo de lo usual en diez años"}
UNIDAD = {"% anual": "Cambio en un año", "% mensual": "Cambio en el mes", "%": "Tasa de interés anual"}
ORDEN, NUMEROS = ["", "segunda ", "tercera "], "cero una dos tres cuatro cinco seis siete ocho nueve diez".split()
GENERAL = "/img/compartir.png"  # la que no lleva cifra: sale si la página no tiene una propia o si algo falla al dibujar


def enlace(ruta, panel=None):
    pagina = ruta.strip("/") or "hoy"
    if not panel or pagina.split("/")[0] not in PAGINAS:
        return GENERAL
    return f"/compartir/{pagina}.png?v=" + re.sub(r"\D", "", panel["estado"]["actualizado"][:13])


# ---------------------------------------------------------------- qué dice cada imagen
def _dato(series, id, nombre, dec=None, nuevo=None, pronostico=None):
    """Una cifra con su regla. `nuevo` es (periodo, valor) de un dato más reciente que la serie, como la quincena o el dólar del día."""
    s, rango = series[id], fichas.FICHAS[id]["rango"]
    datos, dec = s["datos"], s["dec"] if dec is None else dec
    p, x = nuevo or datos[-1]
    a, antes = datos[-1] if nuevo else datos[-2]
    escribe = lambda v: num(v, dec) + (" %" if s["unidad"].startswith("%") else "")
    r = dict(nombre=nombre, cifra=escribe(x), cuando=mayus(t.periodo(p)), fuente=s["fuente"], antes=f"{escribe(antes)} en {t.periodo(a)}", igual=num(x, dec) == num(antes, dec))
    if id in fichas.CRECEN or s["frec"] == "A" or int(datos[-1][0][:4]) - int(datos[0][0][:4]) < 5:
        return r | dict(regla=None, lugar=None)
    regla, lugar = dibujo.regla(datos, nuevo and x, rango, dec, pronostico)
    return r | dict(regla=regla, lugar=lugar if rango else USUAL[lugar])


def _inflacion(series, **k):
    """La inflación anual, con la quincena si es más nueva que el mes."""
    q, m = series.get("mx_inflacion_q"), series["mx_inflacion"]["datos"][-1]
    nuevo = q["datos"][-1] if q and q["datos"] and dibujo.pos(q["datos"][-1][0]) > dibujo.pos(m[0]) else None
    return _dato(series, "mx_inflacion", "Inflación, cambio en un año", nuevo=nuevo, **k)


def _al_dia(series, panel, id, nombre, dec=None):
    """Una serie con su dato del día si lo hay, igual que en su página: entonces el promedio del mes en curso no cuenta como el anterior."""
    from app import renglones  # usa la Carta, y la Carta usa el marco
    a = renglones.ahora(series[id], panel)
    return _dato(series | {id: series[id] | dict(datos=a["datos"])}, id, nombre, dec, a["hoy"] is not None and (a["p"], a["v"]) or None)


def _dolar(series, panel):
    return _al_dia(series, panel, "usdmxn", "Pesos por dólar" + ("" if panel["diarios"].get("usdmxn") else ", promedio del mes"), 2)


def _banxico(series):
    return _dato(series, "mx_tasa_objetivo", "Tasa de Banxico")


def _puntos(d, puntos, letreros):
    """Varios lugares en una misma línea: el que importa en verde y los demás en gris. `letreros` son los que llevan su nombre."""
    return d | dict(regla=None, lugar=None, puntos=puntos, letreros=letreros)


def _inicio(p, panel, series):
    from app import carta  # usa el marco de las páginas, y el marco usa este módulo
    fecha = p.split("/")[1] if "/" in p else None
    c = carta.arma(panel, fecha and dt.date.fromisoformat(fecha))
    vivo = c["_e"]["datos"]
    series = {k: series.get(k, {}) | s for k, s in vivo["series"].items()}  # con lo que se sabía ese día
    d = {"precios": lambda: _inflacion(series), "banxico": lambda: _banxico(series), "dolar": lambda: _dolar(series, vivo),
         "actividad": lambda: _dato(series, "mx_igae", "Actividad económica, cambio en un año", 1), "empleo": lambda: _dato(series, "mx_desempleo", "Desocupación", 1)}[c["tema"]]()
    return d | dict(titulo=carta.llano(c["titular"]), arriba=f"Carta del {t.periodo(fecha)}" if fecha else "")


def _temas(p, panel, series):
    filas = [_inflacion(series), _banxico(series), _dolar(series, panel), _dato(series, "mx_igae", "Actividad, cambio en un año", 1)]
    return dict(titulo="La economía de México, tema por tema", filas=filas)


def _precios(p, panel, series):
    d = _inflacion(series)
    return d | dict(titulo=f"La inflación está {d['lugar']}", lugar=None)


def _tasas(p, panel, series):
    d = _banxico(series)
    return d | dict(titulo=f"La tasa de Banxico está {d['lugar']}", lugar=None)


def _produccion(p, panel, series):
    v = round(series["mx_igae"]["datos"][-1][1], 1)
    return _dato(series, "mx_igae", "Actividad económica, cambio en un año", 1) | dict(
        titulo="La economía produce más que hace un año" if v > 0 else "La economía produce menos que hace un año" if v < 0 else "La economía produce lo mismo que hace un año")


def _empleo(p, panel, series):
    d = _dato(series, "mx_desempleo", "de quienes trabajan o buscan trabajo", 1)
    return d | dict(titulo=f"La desocupación está {d['lugar']}", lugar=None)


def _exterior(p, panel, series):
    v = {n: series[f"us_imp_{i}"]["datos"][-1][1] for i, n in (("mexico", "México"), ("china", "China"), ("canada", "Canadá"))}
    primero = v["México"] > max(v["China"], v["Canadá"])
    return _puntos(_dato(series, "us_imp_mexico", "de lo que importa Estados Unidos viene de México", 1), v, list(v)) | dict(
        titulo="Estados Unidos le compra más a México que a China o a Canadá" if primero else "Cuánto le compra Estados Unidos a México, China y Canadá")


def _bienestar(p, panel, series):
    d = series["mx_pobreza"]["datos"]
    (a, antes), (_, hoy) = d[-2], d[-1]
    verbo = "bajó" if round(hoy, 1) < round(antes, 1) else "subió" if round(hoy, 1) > round(antes, 1) else "no cambió"
    return _dato(series, "mx_pobreza", "de la población vive en pobreza", 1) | dict(titulo=f"La pobreza en México {verbo} desde {a}")


def _mundo(p, panel, series):
    v = {x["pais"]: x["inflacion"]["valor"] for x in panel["comparacion"] if x["inflacion"]}
    n = 1 + sum(round(x, 2) > round(v["México"], 2) for x in v.values())
    cuantas = NUMEROS[len(v)]
    titulo = f"México tiene la {ORDEN[n - 1]}inflación más alta de {cuantas} economías" if n <= len(ORDEN) else f"{mayus(NUMEROS[n - 1])} de {cuantas} economías tienen más inflación que México"
    otros = [k for k in v if k != "México"]
    return _puntos(_dato(series, "mx_inflacion", "Inflación en México, cambio en un año"), v, ["México", max(otros, key=v.get), min(otros, key=v.get)]) | dict(titulo=titulo)


def _estados(p, panel, series):
    e = panel["estados"]
    v = {x["nombre"]: x["informalidad"][-1] for x in e["filas"] if x["informalidad"][-1] is not None}
    pais, otros = v.pop("Nacional"), dict(v)
    alto, bajo = max(otros, key=otros.get), min(otros, key=otros.get)
    d = dict(nombre="del empleo en el país es informal", cifra=f"{num(pais, 1)} %", cuando=mayus(t.periodo(e["periodos"][-1])), fuente="INEGI, microdatos de la ENOE")
    return _puntos(d, {"País": pais} | otros, ["País", alto, bajo]) | dict(titulo=f"El empleo informal va de {num(otros[bajo], 0)} % en {bajo} a {num(otros[alto], 0)} % en {alto}")


def _productos(p, panel, series):
    return _inflacion(series) | dict(titulo=canasta.consulta()["titulo"])


def _pronosticos(p, panel, series):
    """La apuesta más reciente sobre la inflación del mes: abierta, con su círculo vacío, o ya calificada. El dólar, Banxico y el PIB tienen la suya."""
    if "/" in p:
        from app import variables_html  # igual que la Carta
        return variables_html.tarjeta("/" + p, panel)
    ronda = pronosticos.consulta(panel, "inflacion_mes")["objetivos"][0]["sellados"][0]
    x = next(x for x in ronda["pronosticos"] if x["rival"] == pronosticos.OFICIAL)
    cuando, nombre = t.periodo(ronda["periodo"]), "Inflación del mes"
    if ronda["observado"] is not None:
        return _dato(series, "mx_inflacion_mes", nombre, 2) | dict(titulo=f"Esperábamos {num(x['valor'])} % de inflación en {cuando} y fue de {num(ronda['observado'])} %")
    d = _dato(series, "mx_inflacion_mes", nombre, 2, pronostico=x["valor"])
    return d | dict(titulo=f"¿Cuánto subieron los precios en {cuando}?", cifra=f"{num(x['valor'])} %", abierta=True, lugar="Es nuestro pronóstico, no el dato",
                    nombre=f"Entre {num(x['bandas']['80'][0])} y {num(x['bandas']['80'][1])} %, ocho de cada diez veces", cuando=f"Se sabrá el {t.periodo(ronda['dato_desde'])}", fuente="")


def _boletin(p, panel, series):
    from app import boletin  # igual que la Carta
    edicion = p.split("/")[1] if "/" in p else boletin.ediciones()[0]
    e = boletin.lee(edicion)  # con los datos como estaban al cierre
    return _inflacion(e["datos"]["series"]) | dict(titulo=boletin.resumen(edicion)["titulo"], arriba=f"Boletín de {t.periodo(edicion)}")


def _aprender(p, panel, series):
    """La pieza que explica la página, con su mismo título; en los ejemplos, el salto de 2021 que los encabeza."""
    from app import aprender  # igual que la Carta
    T, pieza = aprender.Todo(panel), p.split("/")[1] if "/" in p else None
    if pieza == "ejemplos":
        titulo, salto, fuente = aprender.salto(T)
        return dict(titulo=titulo, cifra=f"{num(salto, 1)} %", nombre="Actividad económica, cambio en un año", cuando="Mayo de 2021", fuente=fuente, abierta=True, regla=None, lugar=None)
    D = T.piezas[pieza or T.hoy]
    nombre = {"dolar": "Pesos por dólar", "petroleo": "Dólares por barril"}.get(D.id, D.z["nombre"] + (", cambio en un año" if D.z["anual"] else ""))
    d = _inflacion(series) if D.id == "inflacion" else _al_dia(series, panel, D.z["serie"], nombre, D.dec)
    return d | dict(titulo=aprender.titulo(D))


def _datos(p, panel, series):
    fuentes = panel["estado"].get("fuentes", {})
    return dict(titulo="De dónde sale cada cifra y qué cambió", cifra=str(len(series)), nombre="Series de la economía mexicana y de sus socios", abierta=True,
                cuando=f"{len(fuentes)} fuentes oficiales" if fuentes else "", fuente=f"revisadas el {t.periodo(panel['estado']['actualizado'][:10])}", regla=None, lugar=None)


def _acerca(p, panel, series):
    return dict(titulo="Quién lo hace y cómo se comprueba", firma=["José Bustamante, economista por el CIDE", "Datos oficiales, código abierto y pronósticos guardados antes del dato"])


def _serie(p, panel, series):
    s = series[p.split("/")[1]]
    u = s["unidad"]
    return _al_dia(series, panel, s["id"], UNIDAD.get(u) or (u[2:] if u.startswith("% ") else mayus(u))) | dict(titulo=s["nombre"])


PAGINAS = dict(hoy=_inicio, carta=_inicio, temas=_temas, precios=_precios, tasas=_tasas, produccion=_produccion, empleo=_empleo, exterior=_exterior, bienestar=_bienestar, mundo=_mundo,
               estados=_estados, productos=_productos, pronosticos=_pronosticos, boletin=_boletin, aprender=_aprender, datos=_datos, acerca=_acerca, serie=_serie)


def tarjeta(pagina, panel):
    """Lo que dice la imagen de una página. KeyError si la página no existe."""
    return PAGINAS[pagina.split("/")[0]](pagina, panel, {s["id"]: s for s in panel["series"] if s["datos"]})


# ---------------------------------------------------------------- el dibujo
@functools.cache
def _letra(tam, gruesa=False):
    return ImageFont.truetype(Path(__file__).parent / "letra" / f"Piazzolla-{'ExtraBold' if gruesa else 'Medium'}.ttf", tam * DOBLE)


class Lienzo:
    """Medidas en píxeles de la imagen final; por dentro todo va al doble."""

    def __init__(self):
        self.im = Image.new("RGB", (ANCHO * DOBLE, ALTO * DOBLE), FONDO)
        self.d = ImageDraw.Draw(self.im)

    def caja(self, x, y, w, h, color):
        self.d.rectangle([round(v * DOBLE) for v in (x, y, x + w, y + h)], fill=color)

    def punto(self, x, y, r, color, borde=FONDO, orla=5):
        for radio, c in ((r + orla, borde), (r, color)):
            self.d.ellipse([round(v * DOBLE) for v in (x - radio, y - radio, x + radio, y + radio)], fill=c)

    def ancho(self, texto, tam, gruesa=False):
        return _letra(tam, gruesa).getlength(texto) / DOBLE

    def texto(self, x, y, texto, tam, color=TINTA, gruesa=False, ancla="ls"):
        """`y` es el renglón donde se apoyan las letras."""
        self.d.text((round(x * DOBLE), round(y * DOBLE)), texto, font=_letra(tam, gruesa), fill=color, anchor=ancla)

    def cabe(self, texto, ancho, tams, gruesa=False):
        """El tamaño más grande con el que un renglón cabe a lo ancho."""
        return next((x for x in tams if self.ancho(texto, x, gruesa) <= ancho), tams[-1])

    def png(self):
        b = io.BytesIO()
        self.im.resize((ANCHO, ALTO), Image.LANCZOS).save(b, "PNG", optimize=True)
        return b.getvalue()


def _parte(z, texto, ancho, tam):
    """El texto en renglones parejos: los menos que se pueda y, con esos, lo más angosto."""
    def en(limite):
        filas = [""]
        for palabra in texto.split(" "):
            junto = f"{filas[-1]} {palabra}".strip()
            filas = filas[:-1] + [junto] if z.ancho(junto, tam, True) <= limite or not filas[-1] else filas + [palabra]
        return filas
    filas = en(ancho)
    for limite in range(int(ancho), 0, -24):
        if len(en(limite)) > len(filas) or max(z.ancho(f, tam, True) for f in en(limite)) > limite:
            break
        parejas = en(limite)
    return parejas


def _marca(z, x, y, k=1.0):
    z.caja(x, y - 1, 47 * k, 2.5, TINTA)
    z.caja(x + 9 * k, y - 6.5 * k, 21 * k, 13 * k, TINTA)
    z.punto(x + 33 * k, y, 7 * k, HOY, orla=2.5 * k)


def _regla(z, html, x, y, w, k=1.0):
    """La misma regla de la página, leída de `dibujo.regla`: así la imagen y la página no pueden decir cosas distintas. Devuelve dónde quedó cada pieza."""
    sitio = {c: (x + float(a) / 100 * w, float(b or 0) / 100 * w) for c, a, b in re.findall(r'<i class="(\w+)" style="left:([\d.-]+)%(?:;width:([\d.]+)%)?"', html)}
    z.caja(x, y - 1, w, 2.5, LINEA)
    a, b = sitio["franja"]
    z.caja(a, y - 17 * k, b, 34 * k, BANDA)
    if "corchete" in sitio:
        a, b = sitio["corchete"]
        for caja in ((a, y + 27 * k, b, 3), (a, y + 17 * k, 3, 12 * k), (a + b - 3, y + 17 * k, 3, 12 * k)):
            z.caja(*caja, TINTA)
    if "antes" in sitio:
        z.caja(sitio["antes"][0] - 3 * k, y - 25 * k, 6 * k, 50 * k, TINTA)
    if "abierto" in sitio:
        z.punto(sitio["abierto"][0], y, 24 * k, HOY)
        z.punto(sitio["abierto"][0], y, 17 * k, FONDO, orla=0)
    else:
        z.punto(sitio["ultimo"][0], y, 24 * k, HOY)
    return sitio


def _linea_de_puntos(z, d, y):
    v, destacado = d["puntos"], d["letreros"][0]
    lo, hi = min(v.values()), max(v.values())
    X = lambda n: MARGEN + 26 + (v[n] - lo) / (hi - lo or 1) * (ANCHO - 2 * MARGEN - 52)
    z.caja(MARGEN, y - 1, ANCHO - 2 * MARGEN, 2.5, LINEA)
    for n in sorted(v, key=v.get):
        if n != destacado:
            z.punto(X(n), y, 11, GRIS, orla=2)
    z.punto(X(destacado), y, 24, HOY)
    ocupado = []
    for n in d["letreros"]:
        texto = f"{n}, {num(v[n], 1)} %" if n != destacado else n
        w = z.ancho(texto, 27, n == destacado)
        x = min(max(X(n) - w / 2, MARGEN), ANCHO - MARGEN - w)
        if all(x > b + 14 or x + w < a - 14 for a, b in ocupado):  # si dos nombres se enciman, se queda el primero
            z.texto(x, y + 62, texto, 27, TINTA if n == destacado else GRIS, n == destacado)
            ocupado.append((x, x + w))


def dibuja(d):
    z, w = Lienzo(), ANCHO - 2 * MARGEN
    _marca(z, MARGEN, 62)
    z.texto(MARGEN + 58, 72, NOMBRE, 30, gruesa=True)
    z.texto(ANCHO - MARGEN, 72, d.get("arriba", ""), 28, GRIS, ancla="rs")
    tam = next((x for x in (64, 58, 52, 46) if len(_parte(z, d["titulo"], w, x)) <= (1 if "filas" in d else 2)), 42)
    for i, fila in enumerate(_parte(z, d["titulo"], w, tam)):
        z.texto(MARGEN, 122 + tam * (.86 + i * 1.08), fila, tam, gruesa=True)
    if "filas" in d:
        for i, f in enumerate(d["filas"]):
            y = 276 + i * 88
            z.caja(MARGEN, y - 44, w, 1.5, LINEA)
            z.texto(MARGEN, y + 10, f["nombre"], 29)
            z.texto(690, y + 14, f["cifra"], 42, HOY, True, "rs")
            _regla(z, f["regla"], 740, y, ANCHO - MARGEN - 740, .62)
        return z.png()
    if "firma" in d:
        _marca(z, MARGEN, 370, 7.4)
        z.texto(MARGEN, 520, d["firma"][0], 34, gruesa=True)
        z.texto(MARGEN, 566, d["firma"][1], z.cabe(d["firma"][1], w, (29, 27, 25)), GRIS)
        return z.png()
    # la cifra a la izquierda y, junto a ella, qué es, de cuándo y de quién
    base = 414 if d.get("puntos") or d.get("regla") or d.get("antes") else 470
    z.texto(MARGEN - 4, base, d["cifra"], 150, TINTA if d.get("abierta") else HOY, True)
    x = MARGEN + z.ancho(d["cifra"], 150, True) + 36
    ancho = ANCHO - MARGEN - x
    lineas = ([(mayus(d["lugar"]), 34, TINTA, True)] if d["lugar"] else []) + [(d["nombre"], 31, TINTA, not d["lugar"]), (", ".join(v for v in (d["cuando"], d["fuente"]) if v), 28, GRIS, False)]
    for i, (texto, tam, color, gruesa) in enumerate(lineas):
        z.texto(x, base - 44 * (len(lineas) - 1 - i) - 4, texto, z.cabe(texto, ancho, range(tam, 19, -1), gruesa), color, gruesa)
    if d.get("puntos"):
        _linea_de_puntos(z, d, 488)
    elif d.get("regla"):
        regla = _regla(z, d["regla"], MARGEN, 492, w)
        marca = "igual que el dato anterior" if d["igual"] else f"{'la marca negra es el anterior' if 'antes' in regla else 'antes'}, {d['antes']}"  # si casi no cambió, el punto tapa la marca
        pie = "El círculo abierto es el pronóstico; la marca negra, el último dato." if d.get("abierta") else f"Franja: ocho de cada diez datos en diez años; {marca}."
        z.texto(MARGEN, 580, pie, z.cabe(pie, w, range(27, 19, -1)), GRIS)
    elif d.get("antes"):
        z.caja(MARGEN, 470, w, 2.5, LINEA)
        z.texto(MARGEN, 524, f"Antes, {d['antes']}.", 31, GRIS)
    return z.png()


def imagen(pagina, panel):
    return dibuja(tarjeta(pagina, panel))
