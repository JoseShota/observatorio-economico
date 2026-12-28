"""Lo que la página y la API leen de pronosticos/. Los sellos de estas pruebas son inventados y viven en una carpeta temporal."""
import json
import shutil

import pytest
from fastapi.testclient import TestClient

from app import main, panel as p, pronosticos as l

RIVALES = ["encuesta", "mismo_mes", "estacional", "componentes", "factores", "promedio"]


def _sella(carpeta, ronda, momento, rival, valor, sellado, objetivo="inflacion_mes", **mas):
    x = dict(objetivo=objetivo, rival=rival, ronda=ronda, momento=momento, periodo=ronda, valor=valor, bandas={"50": [valor - .1, valor + .1], "80": [valor - .2, valor + .2]},
             sellado=sellado, dato_desde="2099-01-07", insumos={"q_inpc": {"ultimo": "2026-11-q2", "valor": 1.0}}, corrida="https://github.com/x/y/actions/runs/1") | mas
    if momento is None:
        del x["momento"]
    d = carpeta / "sellados" / ronda
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{objetivo}--{rival}{'--antes' if momento == 'antes' else ''}.json").write_text(json.dumps(x))


@pytest.fixture
def carpeta(monkeypatch, tmp_path):
    """Las calificaciones y el historial reales, sin ningún sello."""
    for a in ("calificaciones.json", "historico.csv"):
        shutil.copy(l.CARPETA / a, tmp_path / a)
    monkeypatch.setattr(l, "CARPETA", tmp_path)
    return tmp_path


def _mes(panel=None):
    return l.consulta(panel or p.panel(), "inflacion_mes")["objetivos"][0]


def test_sin_sellos_no_inventa_un_pronostico(carpeta):
    r = l.consulta(p.panel())
    assert [o["id"] for o in r["objetivos"]] == ["inflacion_mes", "inflacion_mes_siguiente", "inflacion_12m"]
    assert all(o["sellados"] == [] and o["historial"] for o in r["objetivos"])


def test_agrupa_por_mes_y_momento_con_el_mas_nuevo_primero(carpeta):
    for r in RIVALES:
        _sella(carpeta, "2098-12", "encuesta", r, .4, "2098-12-20T00:00:00+00:00")
    for r in RIVALES[1:]:
        _sella(carpeta, "2099-01", "antes", r, .5, "2099-01-08T00:00:00+00:00")
    _sella(carpeta, "2099-01", "encuesta", "encuesta", .6, "2099-01-21T00:00:00+00:00")
    _sella(carpeta, "2099-01", "encuesta", "promedio", .7, "2099-01-22T00:00:00+00:00")
    _sella(carpeta, "2099-01", "encuesta", "sin_cambio", 4., "2099-01-21T00:00:00+00:00", objetivo="inflacion_12m")
    g = _mes()["sellados"]
    assert [(x["ronda"], x["momento"]) for x in g] == [("2099-01", "encuesta"), ("2099-01", "antes"), ("2098-12", "encuesta")]
    assert [y["rival"] for y in g[2]["pronosticos"]] == ["promedio"] + RIVALES[:-1]  # el oficial va primero
    assert g[0]["sellado"].startswith("2099-01-22") and g[0]["datos_hasta"] == "2026-11-q2"
    assert g[1]["pronosticos"][0]["archivo"].endswith("/pronosticos/sellados/2099-01/inflacion_mes--promedio--antes.json")


def test_el_dato_aparece_cuando_ya_salio(carpeta):
    panel = p.panel()
    periodo, valor = next(s for s in panel["series"] if s["id"] == "mx_inflacion_mes")["datos"][-1]
    _sella(carpeta, periodo, None, "promedio", .4, "2026-12-01T00:00:00+00:00")  # un sello sin momento es de la encuesta
    _sella(carpeta, "2099-01", "encuesta", "promedio", .4, "2099-01-21T00:00:00+00:00")
    g = _mes(panel)["sellados"]
    assert [(x["periodo"], x["momento"], x["observado"]) for x in g] == [("2099-01", "encuesta", None), (periodo, "encuesta", valor)]


def test_el_historial_reproduce_las_calificaciones():
    """El error que se publica sale de las mismas filas que la página dibuja."""
    for o in l.calificaciones()["objetivos"]:
        for h in (h for h in o["historial"] if h["muestra"] == "todo" and h["n"]):
            for r, q in h["rivales"].items():
                e = [f["error"] for f in l.historia(o["id"], h["momento"]) if f["competidor"] == r and h["desde"] <= f["periodo"] <= h["hasta"] and f["error"] is not None]
                assert len(e) == h["n"] and (sum(x * x for x in e) / len(e)) ** .5 == pytest.approx(q["recm"], abs=2e-4)


def test_api_de_los_pronosticos():
    api = TestClient(main.app)
    r = api.get("/api/pronosticos").json()
    assert r["oficial"] == "promedio" and len(r["objetivos"]) == 3 and len(api.get("/api/pronosticos?objetivo=inflacion_12m").json()["objetivos"]) == 1
    h = api.get("/api/pronosticos/historia?objetivo=inflacion_mes&momento=antes").json()["filas"]
    assert {f["competidor"] for f in h} == {"mismo_mes", "estacional", "componentes", "factores", "promedio"}
    lineas = api.get("/api/pronosticos/historia?formato=csv").text.splitlines()
    assert lineas[0].startswith("objetivo,momento,competidor,ronda") and len(lineas) > 1000
    assert [api.get(f"/api/pronosticos{x}").status_code for x in ("?objetivo=pib", "/historia?objetivo=pib", "/historia?momento=despues")] == [404, 404, 422]
    assert "/api/pronosticos" in api.get("/llms.txt").text


def test_la_pagina_no_depende_del_laboratorio():
    """Vercel no instala lo de lab/: app/ lee los archivos y nunca importa los modelos."""
    for a in l.CARPETA.parent.joinpath("app").glob("*.py"):
        assert "import lab" not in a.read_text() and "from lab" not in a.read_text(), a.name
