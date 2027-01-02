"""El tablero de salidas, las claves cortas y el buscador."""
import html, json, re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import boletin, catalogo, compartir, cotiza, dibujo, fichas, main, marca, panel as p, revisiones, sitio

RAIZ = Path(__file__).parent.parent


@pytest.fixture
def copia(monkeypatch):
    x = json.loads(revisiones.SEMILLA.read_text())
    monkeypatch.setattr(p, "_panel", x)
    monkeypatch.setattr(p, "vencido", lambda: False)
    return x


def test_cada_serie_tiene_su_clave():
    ids = {s["id"] for s in catalogo.SERIES}
    assert ids == set(fichas.CLAVES), ids ^ set(fichas.CLAVES)
    assert len(set(fichas.CLAVES.values())) == len(ids) and all(re.fullmatch("[A-Z][A-Z0-9]{1,5}", c) for c in fichas.CLAVES.values())


@pytest.mark.parametrize("q, enlace", [
    ("USDMXN", "/serie/usdmxn"), (" wti ", "/serie/petroleo_wti"), ("mx_igae", "/serie/mx_igae"), ("2", "/temas"), ("precios", "/precios"), ("huevo", "/productos?producto=huevo#producto"),
    ("Oaxaca", "/estados?indicador=informalidad&estado=oaxaca"), ("dólar", "/serie/usdmxn")])
def test_una_sola_respuesta_lleva_directo(copia, q, enlace):
    r = TestClient(main.app).get("/consulta", params=dict(q=q), follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == enlace


def test_varias_respuestas_se_ensenan(copia):
    api = TestClient(main.app)
    h = api.get("/consulta?q=salario", follow_redirects=False).text
    assert "4 resultados para «salario»" in h and "/serie/mx_salario_real" in h and "/serie/mx_minimo" in h and "noindex" in h
    assert "No encontré «zzz»" in api.get("/consulta?q=zzz").text
    assert "<script>x" not in api.get("/consulta", params=dict(q="<script>x")).text
    todas = api.get("/consulta").text
    assert all(f'href="/serie/{i}"' in todas and f">{c}</td>" in todas for i, c in fichas.CLAVES.items())


def test_el_tablero_de_salidas(copia):
    corte = dict(mx_inflacion_q="2026-12-q1", mx_inflacion="2026-11")  # la copia del sitio cambia a diario: la inflación y el dólar se fijan en un día conocido
    copia["series"] = [s | dict(datos=[o for o in s["datos"] if o[0] <= corte[s["id"]]]) if s["id"] in corte else s for s in copia["series"]]
    copia["diarios"]["usdmxn"] = dict(fecha="2026-12-28", valor=19.9152)
    h = cotiza.salidas(copia)
    renglones = dict(re.findall(r'<li><a href="/serie/(\w+)" title="[^"]+">(.*?)</a></li>', h))
    assert len(renglones) == h.count("<li>") == len(cotiza.SALIDAS)
    # cada renglón llena sus 27 fichas, con un espacio entre el nombre y la cifra
    texto = {i: html.unescape(re.sub("<.*?>", "", x)) for i, x in renglones.items()}
    assert {len(x) for x in texto.values()} == {cotiza.FICHAS} and all(re.search(r"\S <b>", x) or re.search(r"  <b>", x) for x in renglones.values())
    assert texto["mx_inflacion_q"] == "Inflación     4.68\u00a0% ▲\u00a00.88" and "mx_inflacion" not in renglones  # la quincena, porque es más nueva que el mes
    assert texto["usdmxn"].endswith("28 dic")  # el de un día lleva su fecha y no un cambio contra el promedio de un mes
    copia["diarios"] = {}
    copia["series"] = [s for s in copia["series"] if s["id"] not in ("usdmxn", "mx_inflacion_q")]
    h = cotiza.salidas(copia)
    assert "usdmxn" not in h and "/serie/mx_inflacion" in h  # sin una serie, ese dato no pasa y los demás sí


def test_el_parpado_cierra_el_ojo():
    assert len(marca.PASOS) == 4 and all({len(x) for x in p} == {36} and len(p) == 19 for p in marca.PASOS)
    ve = [sum(x.count(c) for x in p for c in "WIMJPH") for p in marca.PASOS[:3]]
    assert ve == sorted(ve, reverse=True) and len(set(ve)) == 3  # cada dibujo deja ver menos
    assert not set("".join(marca.CERRADO)) & set("WMJPH")  # cerrado no se ve nada del ojo
    # cada paso corre la tira un dibujo completo, y quien pidió menos movimiento lo ve siempre abierto
    hoja = (RAIZ / "web/css/base.css").read_text(encoding="utf-8")
    cuadros = [re.search(rf"@keyframes {n}\{{(.*?\}})\}}", hoja)[1] for n in ("parpadea", "vuelve")]
    assert cuadros[0] == cuadros[1] and cuadros[0].endswith("to{transform:none}")
    assert {int(x) for x in re.findall(r"translateX\((-?\d+)px\)", cuadros[0])} == {-36, -72, -108}
    assert "animation:none!important" in re.search(r"@media\(prefers-reduced-motion:reduce\)(.*)", hoja)[1]


def test_el_ojo_es_el_mismo_en_todas_partes():
    assert (RAIZ / "web/img/marca.svg").read_text(encoding="utf-8") == marca.icono()
    assert {len(x) for x in marca.OJO} == {36} and {len(x) for x in marca.CHICO} == {16}
    hoja = (RAIZ / "web/css/base.css").read_text(encoding="utf-8")
    color = dict(re.findall(r"--([\w-]+):(#\w+)", hoja))
    assert [marca.COLOR[x] for x in "KWHIMJBVFCL"] == [color[x] for x in ("tinta", "papel", "papel", "iris-hondo", "iris", "iris-claro", "banda", "suave", "fondo", "media", "filete")]
    pintados = dict(re.findall(r"\.o([A-Z])\b[^{]*\{fill:([^}]+)\}", hoja.replace(".oW,.oH{fill:var(--papel)}", ".oW{fill:var(--papel)}.oH{fill:var(--papel)}")))
    assert set(pintados) == set(marca.COLOR) and pintados["P"] == marca.COLOR["P"]
    assert (compartir.FONDO, compartir.SUAVE, compartir.TINTA, compartir.GRIS, compartir.BANDA, compartir.HOY, compartir.MARINO) == tuple(color[x] for x in ("fondo", "suave", "tinta", "gris", "banda", "hoy", "marino"))
    assert "light-dark" not in "".join(p.read_text(encoding="utf-8") for p in (RAIZ / "web/css").glob("*.css"))  # un solo diseño


def test_el_nombre_va_con_su_subtitulo():
    h = sitio.marco("/precios", "Precios", "Prueba.", "")
    assert f"<span>{marca.NOMBRE}<small>{marca.LEMA}</small></span>" in h and f"<b>{marca.NOMBRE}</b><br>{marca.LEMA}" in h
    assert f"<title>Precios | {marca.NOMBRE}</title>" in h and f'og:site_name" content="{marca.NOMBRE}"' in h
    assert f"<title>Boletín de {marca.NOMBRE}</title>" in boletin.rss() and main.mcp.name == main.app.title == marca.NOMBRE
    assert (RAIZ / "README.md").read_text(encoding="utf-8").startswith(f"# {marca.NOMBRE}\n\n**{marca.LEMA}**\n")
    sueltos = [p.name for p in (RAIZ / "app").glob("*.py") if p.name != "marca.py" and re.search(rf'"{marca.NOMBRE}"|{marca.LEMA}"', p.read_text(encoding="utf-8"))]
    assert not sueltos  # un solo lugar donde cambiarlo


def test_la_flecha_dice_el_cambio_que_se_ve():
    assert [dibujo.flecha(*x) for x in ((4.68, 3.8), (3.0, 3.2, 1), (2.004, 2.001))] == ["▲\u00a00.88", "▼\u00a00.2", "="]


def test_los_submenus_encienden_su_seccion():
    assert 'href="/temas" aria-current="page"' in sitio._menu("/serie/mx_igae")[0] and 'href="/precios" aria-current="page"' in sitio._menu("/precios")[1]
    assert 'href="/pronosticos" aria-current="page"' in sitio._menu("/pronosticos/dolar")[0] and 'href="/pronosticos/dolar" aria-current="page"' in sitio._menu("/pronosticos/dolar")[1]
    assert sitio._menu("/boletin")[1] == ""


def test_el_buscador_lleva_al_dato_y_no_a_su_pronostico():
    """«dólar» es la serie; los pronósticos de cada tema salen al buscar «pronóstico»."""
    panel = json.loads(revisiones.SEMILLA.read_text())
    assert [cotiza.encuentra(q, panel)[0] for q in ("dólar", "banxico", "pib", "pronósticos")] == ["/serie/usdmxn", "/serie/mx_tasa_objetivo", "/serie/mx_pib", "/pronosticos"]
    assert {x[2] for x in cotiza.encuentra("pronóstico", panel)[2]} >= {r for r, _ in sitio.PRONOSTICOS}
