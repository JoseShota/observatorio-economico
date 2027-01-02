"""El boletín por aprobar: que solo se publique lo que el autor leyó, con sus cifras revisadas, y que nada más pueda entrar por ahí."""
import datetime as dt, json, tomllib

import pytest
from fastapi.testclient import TestClient

from app import autor_html, boletin, borrador as b, carta, github, main
from tests.github_falso import GitHub, borrador

CLAVE = "una clave larga de prueba"
EDICION = "2027-01"


@pytest.fixture
def hub(monkeypatch):
    """Un borrador bueno en el pull request 7."""
    h = GitHub({}, {7: dict(rama="claude/boletin", archivos=borrador())})
    monkeypatch.setattr(github, "pide", h.pide)
    monkeypatch.setattr(b.time, "sleep", lambda s: None)
    return h


def guardado(h):
    return tomllib.loads(h.ramas["main"][f"boletin/{EDICION}.toml"])


# ---------------------------------------------------------------- las palabras
def test_cualquier_texto_se_puede_cambiar_sin_tocar_lo_demas():
    for archivo in [borrador()[f"boletin/{EDICION}.toml"], *(a.read_text() for a in boletin.CARPETA.glob("*.toml"))]:
        antes = tomllib.loads(archivo)
        filas = b.textos(antes)
        assert len(filas) > 40 and len({x["ruta"] for x in filas}) == len(filas) and filas[0]["ruta"] == "valoracion"
        for x in filas:
            nuevo = 'Dijo «esto» y "aquello" \\ con ñ.'
            despues = tomllib.loads(b.corrige(archivo, {x["ruta"]: nuevo}))
            cambiados = {y["ruta"]: y["texto"] for y in b.textos(despues) if y not in filas}
            assert cambiados == {x["ruta"]: nuevo}, x["ruta"]
        assert b.corrige(archivo, {x["ruta"]: x["texto"] for x in filas}) == archivo


def test_un_texto_no_puede_romper_el_archivo():
    archivo = borrador()[f"boletin/{EDICION}.toml"]
    malo = 'Hola"\n[documentos.otro]\ncita = "\x00\x7f1'
    e = tomllib.loads(b.corrige(archivo, dict(valoracion=malo)))
    assert e["valoracion"] == 'Hola" [documentos.otro] cita = " 1' and "otro" not in e["documentos"]
    for cambios in (dict(valoracion=" \n "), dict(cierre="2030-01-01"), {"documentos.inpc.cita": "9.99"}, {"hechos.9.texto": "x"}):
        with pytest.raises(ValueError):
            b.corrige(archivo, cambios)


# ---------------------------------------------------------------- cuál es el borrador
def test_solo_cuenta_un_pull_request_que_agrega_una_edicion_y_nada_mas(hub):
    assert b.pendiente()["numero"] == 7
    bueno = borrador()
    otra = {k.replace(EDICION, "2027-02"): v for k, v in bueno.items()}
    hub.pulls[3] = dict(rama="otra", archivos=otra)
    hub.ramas["otra"] = otra
    assert b.pendiente()["edicion"] == EDICION  # primero la más vieja
    del hub.pulls[3]
    for x in (dict(archivos=bueno | {"app/main.py": "import os"}), dict(archivos={f"boletin/{EDICION}.toml": "x"}), dict(copia=2), dict(archivos={"boletin/../app/x.toml": "x", "boletin/../app/x.json": "x"})):
        hub.pulls[7] = dict(rama="claude/boletin", archivos=bueno) | x
        assert b.pendiente() is None and b.muestra() is None
    hub.pulls[7] = dict(rama="claude/boletin", archivos=bueno)
    hub.ramas["main"] |= bueno
    assert b.pendiente() is None  # una edición publicada no se reemplaza


# ---------------------------------------------------------------- aprobar
def test_aprobar_publica_lo_que_se_leyo(hub):
    x = b.muestra()
    assert x["nombre"] == "enero de 2027" and "Valoración" in x["html"] and x["textos"][0]["texto"] == guardado_en(hub)["valoracion"]
    assert b.aprueba(EDICION, x["version"], {})["enlace"].endswith("/commit/abc") and guardado(hub)["edicion"] == EDICION
    assert not [p for p in hub.pedidos if p[1].startswith("contents/") and p[0] == "PUT"]  # sin cambios no se escribe nada en el borrador
    metodo, ruta, cuerpo = hub.pedidos[-1]
    assert (metodo, ruta) == ("PUT", "pulls/7/merge") and cuerpo["sha"] == x["version"] and cuerpo["merge_method"] == "squash" and cuerpo["commit_title"] == "Boletín de enero de 2027 (#7)"
    assert b.muestra() is None


def test_al_aprobar_queda_listo_su_correo(hub, monkeypatch):
    """El correo se prepara con las palabras ya corregidas y solo si la edición de verdad se publicó."""
    correos = []
    monkeypatch.setattr(b.suscribe, "prepara", lambda asunto, texto: correos.append((asunto, texto, "main" in hub.ramas and bool(hub.ramas["main"]))) or "https://buttondown.com/emails")
    v = b.muestra()["version"]
    with pytest.raises(ValueError):
        b.aprueba(EDICION, "otra", {})
    assert not correos
    assert b.aprueba(EDICION, v, dict(titulo="Otro título"))["correo"] == "https://buttondown.com/emails"
    assert [(a, ya) for a, _, ya in correos] == [("Otro título", True)] and f"/boletin/{EDICION})" in correos[0][1]


def guardado_en(h):
    return tomllib.loads(h.ramas["claude/boletin"][f"boletin/{EDICION}.toml"])


def test_aprobar_con_cambios_los_guarda_antes(hub):
    v, hub.tropiezos = b.muestra()["version"], 2  # GitHub tarda en revisar un borrador recién cambiado
    b.aprueba(EDICION, v, dict(valoracion="Mi opinión.", titulo="Otro título"))
    assert guardado(hub)["valoracion"] == "Mi opinión." and guardado(hub)["titulo"] == "Otro título"
    escrito = [p for p in hub.pedidos if p[0] == "PUT"]
    assert [p[1] for p in escrito] == [f"contents/boletin/{EDICION}.toml"] + ["pulls/7/merge"] * 3 and escrito[0][2]["branch"] == "claude/boletin"


def test_si_github_no_deja_se_dice_y_nada_se_pierde(hub):
    v, hub.tropiezos = b.muestra()["version"], 99
    with pytest.raises(github.NoSePudo, match="ya quedaron en el borrador"):
        b.aprueba(EDICION, v, dict(valoracion="Mi opinión."))
    assert f"boletin/{EDICION}.toml" not in hub.ramas["main"] and b.muestra()["textos"][0]["texto"] == "Mi opinión."
    hub.tropiezos = 0
    b.aprueba(EDICION, b.muestra()["version"], {})
    assert guardado(hub)["valoracion"] == "Mi opinión."


def test_no_se_publica_lo_que_no_se_leyo_ni_una_cifra_equivocada(hub):
    v = b.muestra()["version"]
    for cambios, dice in ((dict(valoracion="Subirá a 5 %."), "número sin ancla"), (dict(titulo="Llegó a [4.69 %](mx_inflacion_q@2026-12-q1)"), "da 4.68"), ({"puntos.0": "palabra " * 25}, "25 palabras")):
        for haz in (b.prueba, b.aprueba):
            with pytest.raises(ValueError, match=dice):
                haz(EDICION, v, cambios)
    hub.ramas["claude/boletin"][f"boletin/{EDICION}.toml"] += "# otra cosa\n"
    with pytest.raises(ValueError, match="cambió mientras lo leías"):
        b.aprueba(EDICION, v, {})
    with pytest.raises(ValueError, match="ya no está por aprobar"):
        b.aprueba("2027-02", v, {})
    assert not hub.ramas["main"] and not [p for p in hub.pedidos if p[0] == "PUT"]


# ---------------------------------------------------------------- la página
def test_solo_el_autor_ve_y_aprueba(hub, monkeypatch):
    api = TestClient(main.app)
    monkeypatch.setattr(main.time, "sleep", lambda s: None)
    monkeypatch.delenv("CUADERNO_CLAVE", raising=False)
    cuerpo = dict(edicion=EDICION, version=b.muestra()["version"], cambios=dict(valoracion="Mi opinión."))
    assert api.get("/api/cuaderno/boletin").json() == dict(pendiente=None, falta=True)
    monkeypatch.setenv("CUADERNO_CLAVE", CLAVE)
    monkeypatch.setenv("CUADERNO_GITHUB", "x")
    manda = lambda que, **h: api.post(f"/api/cuaderno/boletin/{que}", json=cuerpo, headers=h)
    assert [api.get("/api/cuaderno/boletin").status_code, manda("prueba").status_code, manda("aprueba").status_code] == [401] * 3
    api.post("/api/cuaderno/entra", json=dict(clave=CLAVE))
    assert manda("aprueba", **{"sec-fetch-site": "cross-site"}).status_code == 403 and not hub.ramas["main"]
    x = api.get("/api/cuaderno/boletin")
    assert x.headers["cache-control"] == "no-store" and x.json()["pendiente"]["edicion"] == EDICION
    assert "Mi opinión." in manda("prueba").json()["html"] and not hub.ramas["main"]
    malo = api.post("/api/cuaderno/boletin/prueba", json=cuerpo | dict(cambios=dict(valoracion="Subirá a 5 %.")))
    assert malo.status_code == 422 and "sin ancla" in malo.json()["detail"][0]
    assert api.post("/api/cuaderno/boletin/aprueba", json=cuerpo | dict(cambios=dict(valoracion="x" * 3001))).status_code == 422
    assert manda("aprueba").json()["enlace"].startswith("https://github.com/") and guardado(hub)["valoracion"] == "Mi opinión."


def test_la_mesa_dice_si_algo_dejo_de_actualizarse(monkeypatch):
    dia = dt.date.fromisoformat(autor_html._guardado()["datos"])
    va = lambda dias: monkeypatch.setattr(carta, "hoy", lambda: dia + dt.timedelta(dias)) or autor_html.corre_solo()[0][2]
    assert "algo falló" not in va(0) and "algo falló" not in va(2) and "Lleva 3 días sin renovarse" in va(3)
    assert len(autor_html.corre_solo()) == 4 and all(x[2] != "Todavía nada" for x in autor_html.corre_solo())
