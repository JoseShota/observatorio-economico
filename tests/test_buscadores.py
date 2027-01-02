"""Que un buscador encuentre cada página, la entienda y no se pierda en las combinaciones."""
import html, json, re
from xml.etree import ElementTree

import pytest
from fastapi.testclient import TestClient

from app import acerca, bolsillo, boletin, buscadores as b, canasta, main, paginas, panel as p, revisiones, serie_html, sitio

UNA_DE_CADA = ["/", "/precios", "/bolsillo", "/bolsillo?cuenta=renta", "/serie/mx_pib", "/serie/mx_sorpresa", "/boletin/", "/estados?", "/sectores?sector=", "/productos?producto="]


@pytest.fixture(scope="module")
def copia():
    """La última copia del sitio. Cambia a diario: aquí solo se prueba lo que debe cumplirse con cualquier dato."""
    return json.loads(revisiones.SEMILLA.read_text())


@pytest.fixture(scope="module")
def mapa(copia):
    return {u.removeprefix(sitio.SITIO): d for u, d in re.findall(r"<url><loc>([^<]+)</loc>(?:<lastmod>([^<]+)</lastmod>)?", html.unescape(b.mapa(copia)))}


@pytest.fixture
def cliente(monkeypatch, copia):
    monkeypatch.setattr(p, "_panel", copia)
    monkeypatch.setattr(p, "vencido", lambda: False)
    return TestClient(main.app)


def deja(ruta, quien="*"):
    """Si robots.txt permite una dirección, como lo lee Google: gana la regla más larga y, si empatan, la que permite."""
    grupos = [g.splitlines() for g in re.sub("#.*\n", "", b.robots()).strip().split("\n\n")]
    suyo = next(g for g in grupos if f"User-agent: {quien}" in g)
    reglas = [x.split(": ", 1) for x in suyo if x.startswith(("Allow: ", "Disallow: "))]
    casa = [(len(r), q == "Allow") for q, r in reglas if re.match(re.escape(r).replace(r"\*", ".*").replace(r"\$", "$"), ruta)]
    return max(casa, default=(0, True))[1]


def fichas(pagina):
    return [json.loads(x) for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>', pagina)]


# ---------------------------------------------------------------- qué se recorre
def test_el_mapa_trae_todo_lo_que_se_puede_buscar(mapa, copia):
    assert set(paginas.RUTAS) - {"/autor"} <= set(mapa) and "/autor" not in mapa and not any(x.startswith("/carta/") for x in mapa)
    assert {f"/serie/{s['id']}" for s in copia["series"] if s["datos"]} | {f"/boletin/{i}" for i in boletin.ediciones()} <= set(mapa)
    assert sum(x.startswith("/productos?") for x in mapa) == len(canasta.catalogo()) and sum(x.startswith("/sectores?") for x in mapa) == 20
    assert sum(x.startswith("/estados?") for x in mapa) == 32 * len(copia["estados"]["indicadores"]) and len(mapa) < 50000  # el tope de un mapa
    ElementTree.fromstring(b.mapa(copia))


def test_las_fechas_del_mapa_son_de_cuando_algo_cambio(mapa, copia):
    registro = {r["capturado"] for r in revisiones.lee()}
    assert all(d in registro for x, d in mapa.items() if d and not x.startswith("/boletin/")) and mapa["/"] == max(registro)
    assert not mapa["/bolsillo"]  # no sabemos cuándo cambió, así que no se dice


def test_lo_que_esta_en_el_mapa_se_puede_recorrer(mapa):
    assert [x for x in mapa if not deja(x)] == []


def test_las_combinaciones_de_supuestos_se_cierran_menos_para_las_redes():
    for x in ("/camino?ritmo=3", "/bolsillo?cuenta=renta&renta=9000", "/tablero?dolar=20", "/productos?periodo=mes&producto=014", "/productos?producto=014&periodo=mes", "/consulta?q=pib"):
        assert not deja(x) and deja(x, "WhatsApp") and deja(x, "LinkedInBot"), x
    assert deja("/camino") and deja("/serie/mx_pib") and deja("/llms.txt") and deja("/api/series")


@pytest.mark.parametrize("tipo", UNA_DE_CADA)
def test_cada_direccion_del_mapa_abre_y_es_la_principal(tipo, mapa, cliente):
    ruta = tipo if tipo in mapa else [x for x in mapa if x.startswith(tipo)][-1]
    r = cliente.get(ruta, follow_redirects=False)
    principal = html.unescape(re.search(r'rel="canonical" href="([^"]+)"', r.text)[1])
    assert r.status_code == 200 and "noindex" not in r.text and principal.rstrip("/") == (sitio.SITIO + ruta).rstrip("/")


def test_cada_calculadora_dice_lo_que_hace(copia):
    dicen = [re.search(r'name="description" content="([^"]+)"', bolsillo.pagina(copia, dict(cuenta=c)))[1] for c in bolsillo.CUENTAS]
    assert all(x.startswith("Calculadora de ") and len(x) < 160 for x in dicen) and len(set(dicen)) == 4
    assert 'href="https://www.ofertaymirada.com/bolsillo?cuenta=renta&amp;renta=9000' in bolsillo.pagina(copia, dict(cuenta="renta", renta="9000"))  # al compartir se conserva lo que se escribió


# ---------------------------------------------------------------- de qué trata cada página
def test_la_ficha_de_una_serie_dice_quien_la_produce(copia):
    S = {s["id"]: s for s in copia["series"]}
    x, = fichas(serie_html.pagina("mx_pib", copia))
    assert x["@type"] == "Dataset" and x["creator"]["name"] == S["mx_pib"]["fuente"] and x["isBasedOn"] == S["mx_pib"]["url"] and x["spatialCoverage"] == "México"
    assert 50 <= len(x["description"]) <= 5000 and re.fullmatch(r"\d{4}-\d\d/\d{4}-\d\d", x["temporalCoverage"])  # lo que pide Google
    assert fichas(b.de_serie(S["mx_tasa_real"]))[0]["creator"]["name"] == "José Bustamante"  # la calculamos aquí
    for s in S.values():
        if s["datos"]:
            b.de_serie(s)


def test_el_titulo_de_una_serie_trae_su_cifra_con_unidad(copia):
    titulos = {s["id"]: html.unescape(re.search("<title>(.*?)</title>", serie_html.pagina(s["id"], copia))[1]) for s in copia["series"] if len(s["datos"]) > 1}
    for i, x in titulos.items():
        assert ":" not in x or re.search(r": [−\d.,]+(\s%| (puntos|millones|miles|pesos|dólares))", x), x
    assert ":" not in titulos["mx_confianza"] and "%" in titulos["mx_inflacion"] and " del PIB en " in titulos["mx_deuda"]


def test_el_inicio_el_autor_y_el_boletin_dicen_lo_que_son(copia, cliente):
    sitio_, = fichas(cliente.get("/").text)
    assert sitio_["@type"] == "WebSite" and sitio_["name"] == "Oferta y Mirada" and sitio_["url"] == sitio.SITIO + "/"
    assert fichas(acerca.pagina(copia))[0]["mainEntity"]["name"] == "José Bustamante"
    i = boletin.ediciones()[0]
    nota, = fichas(cliente.get(f"/boletin/{i}").text)
    assert nota["@type"] == "Article" and nota["datePublished"] == str(boletin.lee(i)["cierre"]) and nota["url"].endswith(i)


def test_una_ficha_no_cierra_su_etiqueta():
    assert "</script><b>" not in b._ficha(name="</script><b>") and fichas(b._ficha(name="</script><b>"))[0]["name"] == "</script><b>"


# ---------------------------------------------------------------- cómo contesta el sitio
def test_preguntar_si_existe_contesta_igual_que_abrir(cliente):
    for ruta in ("/", "/precios", "/robots.txt", "/sitemap.xml", "/api/series", "/img/marca.svg", "/no-existe"):
        abre, pregunta = cliente.get(ruta), cliente.head(ruta)
        assert pregunta.status_code == abre.status_code and pregunta.headers["content-type"] == abre.headers["content-type"] and not pregunta.content, ruta


def test_la_diagonal_de_mas_no_pierde_a_nadie(cliente):
    a = lambda ruta: (r := cliente.get(ruta, follow_redirects=False), r.status_code, r.headers.get("location"))[1:]
    assert a("/precios/") == (308, "/precios") and a("/estados/?estado=oaxaca") == (308, "/estados?estado=oaxaca")
    assert a("https://testserver//otro.com/") == (308, "/otro.com") and a("/no-existe") == (404, None)  # nunca manda a otro sitio


def test_los_iconos_son_los_que_entiende_google(cliente):
    from PIL import Image
    from io import BytesIO
    for ruta, lado in (("/favicon.ico", 48), ("/img/marca.png", 192), ("/apple-touch-icon.png", 180)):
        assert Image.open(BytesIO(cliente.get(ruta).content)).size == (lado, lado), ruta
    assert 'href="/img/marca.png"' in cliente.get("/").text
