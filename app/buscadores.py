"""Lo que leen los buscadores y las redes: qué direcciones hay, cuáles no vale la pena recorrer y de qué trata cada página.

    robots()          /robots.txt: qué se puede recorrer
    mapa(panel)       /sitemap.xml: las direcciones que queremos que salgan en un buscador
    de_inicio(), del_autor(), de_serie(s), de_boletin(r)   lo que es cada página, escrito para un programa con el vocabulario de schema.org

Cada página que deja elegir algo tiene miles de combinaciones y casi todas dicen lo mismo. Un buscador que las siguiera gastaría en ellas el tiempo de
servidor gratuito de cada mes, y al pasarse Vercel puede pausar el sitio. Por eso se le cierran, salvo las que contestan una pregunta distinta: un estado, un producto, un sector y cada calculadora.
"""
from html import escape

from app import fichas, revisiones, sitio, transforma as t

AUTOR = {"@type": "Person", "@id": sitio.SITIO + "/acerca#autor", "name": "José Bustamante", "jobTitle": "Economista", "url": sitio.SITIO + "/acerca", "sameAs": ["https://github.com/JoseShota"]}
# Leen un enlace una sola vez, para enseñar su título y su imagen. Si se les cierra una dirección, al compartirla sale vacía.
REDES = ["Twitterbot", "facebookexternalhit", "LinkedInBot", "WhatsApp", "TelegramBot", "Slackbot", "Discordbot", "Pinterestbot"]
SUPUESTOS = ["/camino", "/cruza", "/junta", "/que-pasa-si", "/calor", "/parecidos", "/tu-inflacion", "/bolsillo", "/tablero", "/avisos.xml", "/consulta", "/pronosticos/dolar"]
VARIANTES = ["periodo", "horizonte", "canasta"]  # el mismo producto o el mismo sector, en otra fecha o de otra manera
PAISES = dict(MX="México", US="Estados Unidos", MUNDO="Mundo")


# ---------------------------------------------------------------- qué se recorre
def _calculadoras():
    from app import bolsillo
    return [r for r in map(bolsillo.direccion, bolsillo.CUENTAS) if r != bolsillo.RUTA]


def robots():
    return "\n".join(["# Las redes leen cualquier enlace, para enseñar su título y su imagen.", *(f"User-agent: {x}" for x in REDES), "Disallow:", "",
                      "# Los demás, todo menos las miles de combinaciones de supuestos de una misma página.", "User-agent: *",
                      *(f"Allow: {x}$" for x in _calculadoras()), *(f"Disallow: {x}?" for x in SUPUESTOS), *(f"Disallow: /*{x}=" for x in VARIANTES), "", f"Sitemap: {sitio.SITIO}/sitemap.xml", ""])


def _direcciones(panel):
    """Cada dirección y el día en que cambió por última vez, o None si no lo sabemos con certeza: un buscador deja de creer en una fecha que no se cumple."""
    from app import boletin, canasta, estados_html, lecturas, paginas, productos_html, temas  # todas usan el marco, que a su vez las junta
    cambio = {}
    for r in revisiones.lee():
        cambio[r["serie"]] = max(r["capturado"], cambio.get(r["serie"], ""))
    series = [s["id"] for s in panel["series"] if s["datos"]]
    de_tema = {x.ruta: max((cambio[i] for _, ids in x.grupos for i in ids if i in cambio), default=None) for x in temas.TEMAS}
    yield "/", max(cambio.values(), default=None)
    yield from ((r, de_tema.get(r)) for r in paginas.RUTAS if r != "/autor")
    yield from ((r, None) for r in _calculadoras())
    yield from ((f"/serie/{i}", cambio.get(i)) for i in series)
    yield from ((f"/boletin/{i}", str(boletin.lee(i)["cierre"])) for i in boletin.ediciones())
    yield from ((f"/cuaderno/{x['fecha']}", None) for x in lecturas.todas())
    if E := panel.get("estados"):
        yield from ((estados_html.direccion(i["id"], f["nombre"]), None) for f in E["filas"][1:] for i in E["indicadores"])
    yield from ((f"/sectores?sector={x['id']}", None) for x in (panel.get("sectores") or dict(filas=[]))["filas"] if x["grupo"])
    yield from ((f"/productos?producto={productos_html.llave(x['producto'])}", None) for x in canasta.catalogo().values())


def mapa(panel):
    filas = "".join(f"<url><loc>{escape(sitio.SITIO + r)}</loc>{f'<lastmod>{d}</lastmod>' if d else ''}</url>\n" for r, d in _direcciones(panel))
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{filas}</urlset>\n'


# ---------------------------------------------------------------- de qué trata cada página
def _ficha(**x):
    """Va en el encabezado de la página. No se ve: la leen los buscadores."""
    return f'<script type="application/ld+json">{sitio.json_seguro({"@context": "https://schema.org"} | x)}</script>\n'


def de_inicio():
    """Con esto Google sabe que el sitio se llama Oferta y Mirada, y no como su dirección."""
    return _ficha(**{"@type": "WebSite"}, name=sitio.NOMBRE, alternateName=[sitio.LEMA, "ofertaymirada.com"], url=sitio.SITIO + "/", inLanguage="es-MX", description=f"{sitio.LEMA}, con cifras oficiales que se actualizan solas.", author=AUTOR)


def del_autor():
    return _ficha(**{"@type": "ProfilePage"}, url=sitio.SITIO + "/acerca", inLanguage="es-MX", mainEntity=AUTOR | dict(alumniOf={"@type": "CollegeOrUniversity", "name": "Centro de Investigación y Docencia Económicas", "alternateName": "CIDE"}))


def de_boletin(r):
    """`r` es el resumen de una edición."""
    return _ficha(**{"@type": "Article"}, headline=r["titulo"], description=r["entrada"], datePublished=str(r["cierre"]), url=r["enlace"], inLanguage="es-MX", author=AUTOR, publisher=AUTOR, image=f"{sitio.SITIO}/compartir/boletin/{r['edicion']}.png")


def _mes(p, fin=False):
    """Un periodo como fecha: el tercer trimestre de 2026 va de 2026-07 a 2026-09."""
    return f"{p[:4]}-{int(p[-1]) * 3 - (0 if fin else 2):02d}" if "Q" in p else p[:7]


def de_serie(s):
    """Una serie es un conjunto de datos, y así la encuentra quien la busca en Google Dataset Search. Dice quién la produce y de dónde se descarga."""
    propia, ruta = s["directa"] is None, f"{sitio.SITIO}/serie/{s['id']}"
    baja = lambda formato, tipo: {"@type": "DataDownload", "encodingFormat": tipo, "contentUrl": f"{sitio.SITIO}/api/series/{s['id']}?formato={formato}"}
    return _ficha(**{"@type": "Dataset"}, name=s["nombre"], alternateName=fichas.CLAVES[s["id"]], description=" ".join((s["mide"], s["lee"], s["ojo"])), url=ruta, inLanguage="es-MX", isAccessibleForFree=True,
                  creator=AUTOR if propia else {"@type": "Organization", "name": s["fuente"]}, isBasedOn=s["url"], spatialCoverage=PAISES[s["pais"]], variableMeasured=f"{s['nombre']}, {s['unidad']}",
                  measurementTechnique=fichas.clase(s["id"]), temporalCoverage=f"{_mes(s['datos'][0][0])}/{_mes(s['datos'][-1][0], True)}", includedInDataCatalog={"@type": "DataCatalog", "name": sitio.NOMBRE, "url": sitio.SITIO + "/datos"},
                  distribution=[baja("csv", "text/csv"), baja("json", "application/json")])
