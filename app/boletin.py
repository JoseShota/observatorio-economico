"""Boletín mensual con cifras ancladas.

Cada edición son dos archivos en boletin/: AAAA-MM.toml, el texto, y AAAA-MM.json, los datos como estaban al cierre.
En el texto cada número lleva al lado de dónde sale: `[4.68 %](mx_inflacion_q@2026-12-q1)`. Si lo escrito no coincide
con los datos, o si hay un número suelto, la edición no se cierra y las pruebas fallan. Una edición publicada no cambia:
si la fuente corrige después una cifra, la página lo avisa. Las reglas para escribir una están en boletin/README.md.

    python -m app.boletin 2027-01             # revisa el texto y guarda los datos del cierre
    python -m app.boletin 2027-01 --rehacer   # lo mismo, con los datos de hoy
"""
import datetime as dt, email.utils, functools, json, re, sys, tomllib
from html import escape

from app import buscadores, dibujo, fichas, revisiones, sitio, suscribe, transforma as t
from app.dibujo import mayus, num

CARPETA = revisiones.RAIZ / "boletin"
N = "\u00a0"  # espacio que no se corta entre la cifra y el signo
SITIO = revisiones.SITIO
GUID = "https://observatorio-economico-nine.vercel.app/boletin/"  # con lo que el RSS reconoce cada edición: es la primera dirección del sitio y no cambia, porque si cambiara saldrían todas como nuevas
MESES, periodo = t.MESES, t.periodo
LETRA = dict(enumerate("dos tres cuatro cinco seis siete ocho nueve diez".split(), 2))
PREGUNTAS = [("encaja", "¿Dónde encaja?"), ("alto", "¿Es alto o es bajo?"), ("cambio", "¿Es el nivel o es el cambio?"), ("rumbo", "¿Hacia dónde va?"), ("real", "¿Es nominal o es real?")]
ANCLA = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
NUMERO = re.compile(r"[-−]?\d[\d,]*(?:\.\d+)?")
PUNTOS, PALABRAS = 6, 25  # al abrir: hasta seis puntos, cada uno de menos de 25 palabras, como los pide la oficina de estadística británica
OBLIGA = "2027-01"  # desde esta edición no se cierra una sin `puntos` ni `no_sabemos`; la de diciembre de 2026 es anterior al formato
# Lo único que puede llevar dígitos sin ancla: días, rangos de días y años.
FECHA = re.compile(rf"\b\d{{1,2}}(?: (?:al|y) \d{{1,2}})? de (?:{'|'.join(MESES)})\b|\b(?:19|20)\d\d\b")


# ---------------------------------------------------------------- anclas
def _termino(x, e):
    """`serie@periodo`, `serie@periodo/transformacion` o `documento:valor`."""
    if "@" not in x:
        doc, v = x.split(":")
        if not re.search(rf"(?<![\d.,]){re.escape(v)}(?![\d,]|\.\d)", e["documentos"][doc]["cita"]):
            raise ValueError(f"la cita de '{doc}' no contiene {v}")
        return float(v.replace(",", ""))
    id, p = x.split("@")
    p, _, transformacion = p.partition("/")
    if re.fullmatch(r"\d{4}-\d\d-\d\d", p):  # un día: solo existe el último dato diario que se tenía al cierre
        d = e["datos"]["diarios"][id]
        if d["fecha"] != p:
            raise KeyError(x)
        return d["valor"]
    return t.aplica(dict(e["datos"]["series"][id]["datos"]), transformacion)[p]


def valor(ancla, e):
    """Número o periodo que respalda a una cifra escrita."""
    match ancla.split():
        case [x]:
            return _termino(x, e)
        case [a, "-", b]:
            return _termino(a, e) - _termino(b, e)
        case [a, "contra", b]:
            return (_termino(a, e) / _termino(b, e) - 1) * 100
        case ["maximo", id]:
            datos = dict(e["datos"]["series"][id]["datos"])
            return max(datos, key=datos.get)
        case ["mayor_desde" | "menor_desde" as cual, x]:  # la última vez que estuvo igual o más arriba (o abajo)
            id, p = x.split("@")
            datos, q = dict(e["datos"]["series"][id]["datos"]), t.corre(p, 1)
            while datos[q] < datos[p] if cual == "mayor_desde" else datos[q] > datos[p]:  # un hueco detiene la búsqueda con KeyError
                q = t.corre(q, 1)
            return q
    raise ValueError(f"no se entiende el ancla '{ancla}'")


def coincide(escrito, v):
    """¿Lo escrito es ese valor, con los decimales con que se escribió?"""
    if isinstance(v, str):
        return escrito == periodo(v)
    n = NUMERO.findall(escrito)
    if len(n) != 1:
        return False
    n = n[0].replace(",", "").replace("−", "-")
    return abs(float(n) - v) <= .5 * 10 ** -len(n.partition(".")[2]) + 1e-9


def describe(ancla, e):
    """De dónde sale una cifra, en palabras."""
    def nombra(x):
        if "@" not in x:
            return e["documentos"][x.split(":")[0]]["nombre"]
        id, p = x.split("@")
        p, _, tr = p.partition("/")
        s = e["datos"]["series"][id]
        como = dict(variacion=", cambio contra el periodo anterior", variacion_anual=", cambio contra un año antes").get(tr, "")
        return f"{s['nombre']}{como}, {periodo(p)} ({s['fuente']})"
    match ancla.split():
        case [x]:
            return nombra(x)
        case [a, "-", b]:
            return f"Resta: {nombra(a)}, menos {nombra(b)}"
        case [a, "contra", b]:
            return f"Cambio porcentual: {nombra(a)}, contra {nombra(b)}"
        case ["maximo", id]:
            s = e["datos"]["series"][id]
            return f"Máximo de {s['nombre']} desde {periodo(s['datos'][0][0])} ({s['fuente']})"
        case [cual, x]:
            return f"Última vez que estuvo igual o más {'arriba' if cual == 'mayor_desde' else 'abajo'}: {nombra(x)}"


# ---------------------------------------------------------------- lectura y revisión
def _textos(x):
    """Todos los textos que ve el lector, en el orden del archivo."""
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for k, v in x.items():
            if k not in ("documentos", "datos", "edicion", "cierre", "grafica", "fecha"):
                yield from _textos(v)
        if "nota" in x.get("grafica", {}):
            yield x["grafica"]["nota"]
    elif isinstance(x, list):
        for v in x:
            yield from _textos(v)


def anclas(e):
    return [m.groups() for texto in _textos(e) for m in ANCLA.finditer(texto)]


def revisa(e):
    """Lo que impide publicar: cifras que no coinciden con sus datos y números sin ancla."""
    fallas = []
    for escrito, ancla in anclas(e):
        try:
            v = valor(ancla, e)
            if not coincide(escrito, v):
                fallas.append(f"dice '{escrito}' y {ancla} da {periodo(v) if isinstance(v, str) else round(v, 4)}")
        except (KeyError, ValueError) as x:
            fallas.append(f"'{escrito}' ({ancla}): {type(x).__name__}: {x}")
    for texto in _textos(e):
        if re.search(r"\d", FECHA.sub("", ANCLA.sub("", texto))):
            fallas.append(f"número sin ancla en '{texto}'")
    puntos = e.get("puntos", [])
    if len(puntos) > PUNTOS:
        fallas.append(f"{len(puntos)} puntos: caben {PUNTOS}")
    fallas += [f"un punto de {n} palabras, y debe tener menos de {PALABRAS}: '{llano(x)}'" for x in puntos for n in [len(llano(x).split())] if n >= PALABRAS]
    if e["edicion"] >= OBLIGA:
        fallas += [f"falta `{k}`" for k in ("puntos", "no_sabemos") if not e.get(k)]
    return fallas


def correcciones(e, panel):
    """Cifras de una edición publicada que ya no coinciden con los datos de hoy."""
    hoy, filas = e | dict(datos=dict(series={s["id"]: s for s in panel["series"]}, diarios={})), {}
    for escrito, ancla in anclas(e):
        try:
            v = valor(ancla, hoy)
        except KeyError:  # los datos diarios no se guardan y una serie puede dejar de publicarse
            continue
        if not coincide(escrito, v):
            decimales = len(NUMERO.findall(escrito)[0].partition(".")[2]) if not isinstance(v, str) else 0
            filas[ancla] = dict(escrito=escrito, ahora=periodo(v) if isinstance(v, str) else f"{v:,.{decimales}f}", descripcion=describe(ancla, e))
    return list(filas.values())


def ediciones():
    """De la más nueva a la más vieja; solo las que ya tienen sus datos guardados."""
    return sorted((x.stem for x in CARPETA.glob("*.json")), reverse=True)


@functools.cache
def lee(id):
    if id not in ediciones():
        raise KeyError(f"No existe la edición '{id}'.")
    return tomllib.loads((CARPETA / f"{id}.toml").read_text()) | dict(datos=json.loads((CARPETA / f"{id}.json").read_text()))


def cierra(id, rehacer=False):
    """Revisa el texto contra la copia del panel y, si todo coincide, guarda los datos que usa."""
    destino, panel = CARPETA / f"{id}.json", json.loads(revisiones.SEMILLA.read_text())
    if destino.exists() and not rehacer:
        sys.exit(f"{destino.name} ya existe. Una edición publicada no se cambia; si todavía es un borrador, usa --rehacer.")
    e = tomllib.loads((CARPETA / f"{id}.toml").read_text())
    usa = set(re.findall(r"(\w+)@", " ".join(a for _, a in anclas(e)))) | {a.split()[1] for _, a in anclas(e) if a.startswith("maximo")}
    usa |= {i for h in e["hechos"] for i in h["grafica"]["series"]}
    series = {s["id"]: {k: s[k] for k in ("id", "nombre", "unidad", "dec", "frec", "fuente", "clave", "url", "datos")} for s in panel["series"] if s["id"] in usa}
    e["datos"] = dict(panel=panel["estado"]["actualizado"], diarios={k: v for k, v in panel["diarios"].items() if k in usa}, series=series)
    for escrito, ancla in anclas(e):
        try:
            v = valor(ancla, e)
        except (KeyError, ValueError):
            v = "?"
        print(f"{escrito:34s}{v if isinstance(v, str) else round(v, 4)!s:14s}{ancla}")
    fallas = revisa(e)
    if fallas:
        sys.exit("\nNo se cierra la edición:\n  " + "\n  ".join(fallas))
    filas = ",\n".join(f'"{k}":' + json.dumps(series[k], ensure_ascii=False, separators=(",", ":")) for k in sorted(series))
    destino.write_text(f'{{"panel":"{e["datos"]["panel"]}",\n"diarios":{json.dumps(e["datos"]["diarios"])},\n"series":{{\n{filas}\n}}}}\n')
    print(f"\n{len(anclas(e))} cifras ancladas. Datos guardados en boletin/{destino.name}")


# ---------------------------------------------------------------- lo que ve el lector
def llano(texto):
    return ANCLA.sub(r"\1", texto)


def minutos(e):
    """Cuánto toma leerla, a 200 palabras por minuto."""
    n = max(1, round(sum(len(llano(x).split()) for x in _textos(e)) / 200))
    return "un minuto" if n == 1 else f"{LETRA.get(n, n)} minutos"


def cuerpo(e, vigente=(), rss=False):
    """HTML de una edición. Todo texto pasa por escape() y se arma en el orden en que se lee: así las cifras quedan numeradas.
    En RSS van solo las palabras, sin gráficas, índice ni tabla de cifras."""
    cifras, series = [], e["datos"]["series"]

    def x(texto):
        partes, fin = [], 0
        for m in ANCLA.finditer(texto):
            cifras.append((m[1], describe(m[2], e)))
            partes += [escape(texto[fin:m.start()]), escape(m[1]) if rss else
                       f'<a class="cifra" href="/boletin/{e["edicion"]}#c{len(cifras)}" title="{escape(cifras[-1][1])}">{escape(m[1])}</a>']
            fin = m.end()
        return "".join(partes) + escape(texto[fin:])

    def renglon(n, h):
        """Un tema en el índice: su título y la cifra de su gráfica, con su regla si tiene historia para eso."""
        s = series[h["grafica"]["series"][0]]
        u = f"{N}%" if s["unidad"].startswith("%") else f"{N}puntos" if s["unidad"].startswith("puntos") else ""
        que = s["nombre"].removesuffix(", México") + ("" if u else ", " + s["unidad"].removeprefix("índice, ").replace(" ", N))
        return dibujo.renglon(llano(h["titulo"]), f'{que}. {mayus(periodo(s["datos"][-1][0]))}.', num(s["datos"][-1][1], s["dec"]) + u, s["datos"], dec=s["dec"],
                              rango=fichas.FICHAS.get(s["id"], {}).get("rango"), enlace=f"#tema-{n}", nivel=s["id"] in fichas.CRECEN)

    def grafica(g, alto):
        if rss:
            return ""
        s = [series[i] for i in g["series"]]
        s = [y | dict(datos=[o for o in y["datos"] if o[0] >= g["desde"]]) for y in s]
        dice = "; ".join(f'{y["nombre"]}: {y["datos"][-1][1]} en {periodo(y["datos"][-1][0])}' for y in s) + "."
        return f'<figure class="lamina"><p class="medida">{x(g["nota"])}</p>{sitio.grafica(s, dice, g["corto"], alto, refs=g["refs"])}</figure>'

    def hecho(n, h):
        puntos = [("La sorpresa.", "sorpresa"), ("Para Banxico.", "banxico")]
        con_titulo = lambda l: "".join(f"<p><b>{a}</b> {x(h[k])}</p>" for a, k in l)
        # las cinco preguntas del primer tema, que es la noticia del mes, salen abiertas; en los demás las abre quien las quiera
        abre, cierra = ("", "") if rss else (f'<details class="cinco"{" open" if n == 1 else ""}><summary>Las cinco preguntas</summary>', "</details>")
        return (f'<section class="tema" id="tema-{n}"><h2>{x(h["titulo"])}</h2><div class="relato"><p>{x(h["texto"])}</p></div>{grafica(h["grafica"], 330 if n == 1 else 290)}'
                f'<div class="implica">{con_titulo(puntos)}</div>{abre}<div class="preguntas">{con_titulo([(b, a) for a, b in PREGUNTAS])}</div>{cierra}</section>')

    esp, con = e["esperado"], e["concepto"]
    h = [f'<p class="fecha">Boletín de {periodo(e["edicion"])}. Datos al {periodo(e["cierre"])}. Lectura de {minutos(e)}.{"" if rss else " Cada cifra lleva a su origen."}</p><h1>{x(e["titulo"])}</h1><p class="entrada">{x(e["entrada"])}</p>']
    if vigente:
        h.append('<div class="aviso">Después de que se publicó esta edición, la fuente corrigió algunas cifras: ' + "; ".join(f'{escape(c["descripcion"])}, decía {escape(c["escrito"])} y hoy es {escape(c["ahora"])}' for c in vigente) + ".</div>")
    if e.get("puntos"):
        h.append('<ul class="puntos">' + "".join(f"<li>{x(y)}</li>" for y in e["puntos"]) + "</ul>")
    elif not rss:
        h.append(f'<nav class="indice renglones" aria-label="Los temas de esta edición">{"".join(renglon(n, y) for n, y in enumerate(e["hechos"], 1))}</nav>')
    h += [hecho(n, y) for n, y in enumerate(e["hechos"], 1)]
    h.append(f'<section class="par"><div><h2>Qué cambió en lo esperado</h2><p>{x(esp["texto"])}</p></div><div><table><thead><tr><th>Mediana de la encuesta</th>'
             f'<th>{escape(esp["columnas"][0])}</th><th>{escape(esp["columnas"][1])}</th></tr></thead><tbody>'
             + "".join(f"<tr><td>{x(a)}</td><td>{x(b)}</td><td><b>{x(c)}</b></td></tr>" for a, b, c in esp["filas"]) + f'</tbody></table><p class="ayuda">{x(esp["nota"])}</p></div></section>')
    h.append(f'<section class="par"><div><h2>{x(con["titulo"])}</h2></div><div><p>{x(con["texto"])}</p><p class="ayuda"><a href="/aprender">Más en Aprender</a></p></div></section>')
    h.append(f'<section class="par opinion"><div><h2>Valoración</h2><p class="ayuda">Lo anterior son hechos, mientras que este párrafo es una opinión.</p></div><div><p>{x(e["valoracion"])}</p></div></section>')
    if e.get("no_sabemos"):
        h.append('<section class="par"><div><h2>Lo que no sabemos</h2></div><div>' + "".join(f"<p>{x(y)}</p>" for y in e["no_sabemos"]) + "</div></section>")
    h.append('<section class="par"><div><h2>Qué vigilar</h2></div><dl class="fechas">'
             + "".join(f'<div><dt>{int(v["fecha"][8:])} {MESES[int(v["fecha"][5:7]) - 1][:3]}</dt><dd>{x(v["texto"])}</dd></div>' for v in e["vigilar"]) + "</dl></section>")
    documentos = "".join(f'<li>{escape(d["referencia"])} <a href="{escape(d["url"])}">Ver documento</a></li>' for d in e["documentos"].values())
    propias = ". ".join(sorted({f'{s["fuente"]}, {s["clave"]}' for s in series.values()}))
    fuentes = f"<ul>{documentos}<li>Series del observatorio: {escape(propias)}.</li></ul>"
    if rss:
        return "".join(h) + f"<section><h2>Fuentes</h2>{fuentes}</section>"
    tabla = "".join(f'<tr id="c{n}"><td>{escape(c)}</td><td>{escape(d)}</td></tr>' for n, (c, d) in enumerate(cifras, 1))
    h.append(f'<section class="pie"><details><summary>Fuentes: {len(e["documentos"])} documentos y {len(series)} series</summary>{fuentes}</details>'
             f'<details id="cifras"><summary>De dónde sale cada una de las {len(cifras)} cifras</summary><table class="texto-tabla"><tbody>{tabla}</tbody></table>'
             f'<p>Los datos del cierre están guardados en <a href="/api/boletin/{e["edicion"]}">/api/boletin/{e["edicion"]}</a>.</p></details></section>')
    return "".join(h)


@functools.cache
def articulo(id):
    return cuerpo(lee(id), correcciones(lee(id), json.loads(revisiones.SEMILLA.read_text())))


def resumen(id):
    e = lee(id)
    return dict(edicion=id, titulo=llano(e["titulo"]), entrada=llano(e["entrada"]), cierre=e["cierre"], enlace=f"{SITIO}/boletin/{id}")


def consulta(id):
    """Una edición para programas: el texto ya armado, cada cifra con su origen y los datos del cierre."""
    e = lee(id)
    return resumen(id) | dict(html=articulo(id), cifras=[dict(escrito=a, ancla=b, valor=valor(b, e), origen=describe(b, e)) for a, b in anclas(e)],
                              correcciones=correcciones(e, json.loads(revisiones.SEMILLA.read_text())), documentos=e["documentos"], datos=e["datos"])


def para_correo(e):
    """(asunto, texto) del correo que anuncia una edición, en Markdown: lo principal y el enlace para leerla completa. Sus palabras son las de la edición."""
    lista = e.get("puntos") or [h["titulo"] for h in e["hechos"]]
    return llano(e["titulo"]), (f"{llano(e['entrada'])}\n\n" + "\n".join(f"- {llano(x)}" for x in lista)
                                + f"\n\n[Leer el boletín completo]({SITIO}/boletin/{e['edicion']})\n\nCon datos al {periodo(e['cierre'])}. En la página, cada cifra lleva a su origen.\n")


def pagina(id, panel=None):
    """La edición y, abajo, el archivo. Se lee sin JavaScript; con él, las gráficas se recorren y cada cifra lleva a su origen y de regreso."""
    r = resumen(id)
    otras = "".join(f'<li><a href="/boletin/{i}">{mayus(periodo(i))}</a>. {escape(resumen(i)["titulo"])}</li>' for i in ediciones() if i != id)
    return sitio.marco(f"/boletin/{id}", r["titulo"], r["entrada"], f'''<article data-edicion="{id}">{articulo(id)}</article>
{suscribe.forma()}
<section class="par archivo"><div><h2>Otras ediciones</h2></div><div>{f"<ul>{otras}</ul>" if otras else "<p>Esta es la primera.</p>"}<p class="ayuda">Sale una al mes. Una edición publicada no se cambia, así que si una fuente corrige después una cifra, aquí se avisa. <a href="/boletin.xml">Suscribirse por RSS</a></p></div></section>''',
                       panel, hojas=["boletin"], guion="boletin", tipo="article", cabeza=buscadores.de_boletin(r))


def rss():
    def item(id):
        r, e = resumen(id), lee(id)
        fecha = email.utils.format_datetime(dt.datetime.fromisoformat(e["cierre"]).replace(hour=18, tzinfo=dt.timezone.utc))  # mediodía en el centro de México
        return (f'<item><title>{escape(r["titulo"])}</title><link>{r["enlace"]}</link><guid isPermaLink="false">{GUID}{id}</guid><pubDate>{fecha}</pubDate><description>{escape(r["entrada"])}</description>'
                f'<content:encoded>{escape(cuerpo(e, rss=True).replace('href="/', f'href="{SITIO}/'))}</content:encoded></item>')
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel>'
            f'<title>Boletín de {sitio.NOMBRE}</title><link>{SITIO}/boletin</link><atom:link href="{SITIO}/boletin.xml" rel="self" type="application/rss+xml"/>'
            '<description>Una edición al mes con tres hechos de la economía mexicana, y cada cifra anclada a su fuente.</description><language>es-mx</language>'
            + "".join(item(i) for i in ediciones()) + "</channel></rss>\n")


if __name__ == "__main__":
    if len(sys.argv) < 2 or not re.fullmatch(r"\d{4}-\d{2}", sys.argv[1]):
        sys.exit("Uso: python -m app.boletin AAAA-MM [--rehacer]")
    cierra(sys.argv[1], "--rehacer" in sys.argv)
