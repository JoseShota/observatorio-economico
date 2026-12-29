"""El teletipo, las claves cortas y el buscador."""
import json, re

import pytest
from fastapi.testclient import TestClient

from app import catalogo, cotiza, dibujo, fichas, main, panel as p, revisiones, sitio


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
    assert "2 resultados para «salario»" in h and "/serie/mx_salario_real" in h and "noindex" in h
    assert "No encontré «zzz»" in api.get("/consulta?q=zzz").text
    assert "<script>x" not in api.get("/consulta", params=dict(q="<script>x")).text
    todas = api.get("/consulta").text
    assert all(f'href="/serie/{i}"' in todas and f">{c}</td>" in todas for i, c in fichas.CLAVES.items())


def test_el_teletipo(copia):
    h = cotiza.teletipo(copia)
    assert h.count("<ul") == 2 and h.count('tabindex="-1"') == h.count("<li>") / 2 == len(cotiza.CINTA)
    assert re.search(r'/serie/mx_inflacion_q">Inflación, quincena <b>4.68\u00a0%</b> ▲\u00a00.88<', h)
    assert "28 dic</a>" in re.search(r'<li><a href="/serie/usdmxn">.*?</li>', h)[0]  # el de un día lleva su fecha y no un cambio contra el promedio de un mes
    copia["diarios"] = {}
    copia["series"] = [s for s in copia["series"] if s["id"] != "usdmxn"]
    assert "usdmxn" not in cotiza.teletipo(copia)  # sin la serie, ese dato no pasa y los demás sí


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
