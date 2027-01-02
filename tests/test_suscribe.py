"""El boletín por correo: que no se pida una dirección sin el aviso que exige la ley y que nada se envíe solo."""
import json, re

import httpx
import pytest
from fastapi.testclient import TestClient

from app import boletin, main, panel as p, privacidad, revisiones, suscribe

EDICION = "2026-12"
DATOS = dict(AVISO_DOMICILIO="Calle <de> Prueba 1", AVISO_CORREO="prueba@example.com")


@pytest.fixture
def sitio_(monkeypatch):
    for v in (*DATOS, "BUTTONDOWN_API_KEY", "BUTTONDOWN_USUARIO"):
        monkeypatch.delenv(v, raising=False)
    monkeypatch.setattr(p, "_panel", json.loads(revisiones.SEMILLA.read_text()))
    monkeypatch.setattr(p, "vencido", lambda: False)
    monkeypatch.setattr(httpx, "post", lambda *a, **k: pytest.fail("no debía llamar a Buttondown"))
    return monkeypatch


def pon(m, **x):
    for k, v in x.items():
        m.setenv(k, v)


def test_sin_los_datos_del_responsable_no_se_pide_ningun_correo(sitio_):
    api = TestClient(main.app)
    for falta in ({}, dict(AVISO_CORREO="a@example.com"), dict(AVISO_DOMICILIO="Calle 1", AVISO_CORREO=" ")):
        pon(sitio_, **falta)
        assert "buttondown" not in api.get("/boletin").text and "#suscribe" not in api.get("/").text and "Aviso de privacidad" not in api.get("/privacidad").text
        for v in falta:
            sitio_.delenv(v)


def test_el_formulario_manda_la_direccion_a_buttondown_con_su_aviso(sitio_):
    pon(sitio_, **DATOS)
    api = TestClient(main.app)
    h = api.get("/boletin").text
    forma = re.search(r'<section class="par" id="suscribe">.*?</section>', h, re.S)[0]
    assert 'action="https://buttondown.com/api/emails/embed-subscribe/ofertaymirada" method="post"' in forma and 'type="email"' in forma and 'name="email"' in forma
    # el aviso corto lleva las fracciones I a IV del artículo 15 y dónde está el completo (artículo 16)
    assert all(x in forma for x in ("José Bustamante", "Calle &lt;de&gt; Prueba 1", "tu correo solo para mandarte el boletín", "darte de baja", 'href="/privacidad"'))
    assert 'href="/boletin#suscribe"' in api.get("/").text
    pon(sitio_, BUTTONDOWN_USUARIO="otro")
    assert "embed-subscribe/otro" in suscribe.forma()


def test_el_aviso_lleva_todo_lo_que_pide_la_ley(sitio_):
    pon(sitio_, **DATOS)
    h = TestClient(main.app).get("/privacidad").text
    assert [x for x in ("Quién es responsable", "Qué datos uso", "Para qué", "Cómo limitar el uso", "Cómo ejercer tus derechos", "Si este aviso cambia") if f"<h3>{x}</h3>" not in h] == []
    assert "Calle &lt;de&gt; Prueba 1" in h and "mailto:prueba@example.com" in h and "veinte días" in h and "Buttondown, LLC" in h and privacidad.LEY in h


def test_el_correo_dice_lo_mismo_que_la_edicion(sitio_):
    e = boletin.lee(EDICION)
    asunto, texto = boletin.para_correo(e)
    assert asunto == "El jitomate llevó la inflación a 4.68 %" and boletin.llano(e["entrada"]) in texto and f"(https://www.ofertaymirada.com/boletin/{EDICION})" in texto
    assert texto.count("\n- ") == len(e["hechos"]) and "@" not in texto  # sin anclas a la vista
    assert boletin.para_correo(e | dict(puntos=["Uno [4.68 %](mx_inflacion_q@2026-12-q1).", "Dos."]))[1].count("\n- ") == 2
    r = TestClient(main.app).get(f"/api/boletin/{EDICION}/correo")
    assert r.text.splitlines()[0] == asunto and r.headers["content-type"].startswith("text/plain") and TestClient(main.app).get("/api/boletin/1999-01/correo").status_code == 404


def test_el_envio_queda_en_borrador_y_una_falla_no_detiene_nada(sitio_):
    assert suscribe.prepara("a", "b") is None  # sin clave no se llama a nadie
    pon(sitio_, BUTTONDOWN_API_KEY="clave de prueba")
    mandado = []

    def contesta(estado):
        sitio_.setattr(httpx, "post", lambda url, **k: mandado.append((url, k)) or httpx.Response(estado))
        return suscribe.prepara("Asunto", "Texto")
    assert contesta(201) == suscribe.BORRADORES and contesta(401) == ""
    assert mandado[0][0] == "https://api.buttondown.com/v1/emails" and mandado[0][1]["json"]["status"] == "draft" and mandado[0][1]["json"]["subject"] == "Asunto"

    def no_responde(*a, **k):
        raise httpx.ConnectError("sin red")
    sitio_.setattr(httpx, "post", no_responde)
    assert suscribe.prepara("a", "b") == ""


def test_la_pagina_de_privacidad_dice_como_se_cuentan_las_visitas():
    """Lo que hace el código lo comprueba visitas(), en tests/pantallas.cjs."""
    h = TestClient(main.app).get("/privacidad").text
    assert "Vercel Web Analytics" in h and privacidad.VISITAS in h and "se borra antes de contar la visita" in h
