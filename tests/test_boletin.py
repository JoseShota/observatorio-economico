import copy, json, xml.etree.ElementTree as ET

import pytest
from fastapi import HTTPException, Response

from app import boletin as b, main, revisiones

TODAS = b.ediciones()


@pytest.fixture
def e():
    return copy.deepcopy(b.lee("2026-12"))


# ---------------------------------------------------------------- las ediciones publicadas
def test_cada_texto_tiene_sus_datos_guardados():
    assert TODAS and TODAS == sorted((x.stem for x in b.CARPETA.glob("*.toml")), reverse=True)


@pytest.mark.parametrize("id", TODAS)
def test_las_cifras_escritas_coinciden_con_sus_datos(id):
    x = b.lee(id)
    assert b.revisa(x) == [] and x["edicion"] == id and len(x["hechos"]) == 3
    assert x["cierre"] >= id and all(v["fecha"] > x["cierre"] for v in x["vigilar"])


def test_los_calculos_reproducen_lo_publicado(e):
    """INEGI, boletín 806/26: el IGAE de octubre de 2026 creció 0.5 % en el mes y 3.1 % en el año, con índice de 109.1."""
    assert [round(b.valor(a, e), 1) for a in ("mx_igae_indice@2026-10/variacion", "mx_igae_indice@2026-10/variacion_anual", "mx_igae_indice@2026-10")] == [.5, 3.1, 109.1]


# ---------------------------------------------------------------- el revisor detecta errores
@pytest.mark.parametrize("texto, falla", [
    ("Subió a [4.69 %](mx_inflacion_q@2026-12-q1).", "da 4.68"),
    ("Subió 4.68 %.", "número sin ancla"),
    ("Subió [4.68 %](mx_inflacion_q@2027-01-q1).", "KeyError"),
    ("El jitomate aportó [0.6](inpc:0.6).", "no contiene 0.6"),
    ("El jitomate aportó [0.5](inpc:0.50).", "no contiene 0.50"),  # 0.502 no respalda a 0.50: se ancla la cifra completa
    ("Es la más alta desde [mayo de 2024](mayor_desde mx_inflacion_q@2026-12-q1).", "da segunda quincena de octubre de 2024"),
    ("Subió [4.68 % o 5 %](mx_inflacion_q@2026-12-q1).", "da 4.68"),
    ("Subió [4.68 %](mx_inflacion_q@2026-12-q1 por 2).", "no se entiende"),
])
def test_una_cifra_equivocada_no_pasa(e, texto, falla):
    e["valoracion"] = texto
    fallas = b.revisa(e)
    assert len(fallas) == 1 and falla in fallas[0]


def test_las_fechas_no_necesitan_ancla(e):
    e["valoracion"] = "La encuesta del 4 al 10 de diciembre de 2026 y la reunión del 26 y 27 de enero no ven un 2027 distinto."
    assert b.revisa(e) == []


def test_coincide_respeta_los_decimales_escritos():
    assert b.coincide("0.5 %", .4966) and b.coincide("−0.1 %", -.13) and b.coincide("1,234 pesos", 1234.4) and b.coincide("octubre de 2024", "2024-10")
    assert not b.coincide("0.49 %", .4966) and not b.coincide("0.1 %", -.13) and not b.coincide("sin número", 1)


def test_desde_se_detiene_en_un_hueco(e):
    e["datos"]["series"]["mx_igae"]["datos"] = [["2026-07", 9.0], ["2026-09", 1.0], ["2026-10", 3.0]]
    with pytest.raises(KeyError):
        b.valor("mayor_desde mx_igae@2026-10", e)


# ---------------------------------------------------------------- lo publicado no cambia, pero avisa
def test_una_correccion_de_la_fuente_se_avisa_sin_tocar_el_texto(e):
    panel = dict(series=copy.deepcopy(list(e["datos"]["series"].values())))
    assert b.correcciones(e, panel) == []
    igae = next(s for s in panel["series"] if s["id"] == "mx_igae")
    igae["datos"][-1][1] = 2.7
    c = b.correcciones(e, panel)
    assert [(x["escrito"], x["ahora"]) for x in c] == [("3.1 %", "2.7"), ("0.8 puntos", "0.4")]
    h = b.cuerpo(e, c)
    assert "Después de publicar, la fuente corrigió" in h and "decía 3.1 % y hoy es 2.7" in h and ">3.1 %</a>" in h


def test_no_se_vuelve_a_cerrar_una_edicion_por_accidente():
    antes = (b.CARPETA / "2026-12.json").read_text()
    with pytest.raises(SystemExit, match="ya existe"):
        b.cierra("2026-12")
    assert (b.CARPETA / "2026-12.json").read_text() == antes


def test_cierra_guarda_solo_si_todo_coincide(monkeypatch, tmp_path, capsys):
    texto, original = (b.CARPETA / "2026-12.toml").read_text(), json.loads((b.CARPETA / "2026-12.json").read_text())
    copia = dict(series=list(original["series"].values()), diarios=original["diarios"], estado=dict(actualizado=original["panel"]))
    (tmp_path / "panel.json").write_text(json.dumps(copia))
    monkeypatch.setattr(b, "CARPETA", tmp_path)
    monkeypatch.setattr(revisiones, "SEMILLA", tmp_path / "panel.json")
    (tmp_path / "2026-12.toml").write_text(texto.replace("[1.57 puntos]", "[1.75 puntos]"))
    with pytest.raises(SystemExit, match="1.75 puntos"):
        b.cierra("2026-12")
    assert not (tmp_path / "2026-12.json").exists()
    (tmp_path / "2026-12.toml").write_text(texto)
    b.cierra("2026-12")
    assert json.loads((tmp_path / "2026-12.json").read_text()) == original


# ---------------------------------------------------------------- página, API y RSS
def test_el_texto_se_escapa(e):
    e["valoracion"] = "<script>alert('x')</script>"
    e["datos"]["series"]["mx_igae_indice"]["nombre"] = "</script><b>"
    h = b.cuerpo(e)
    assert "<script>alert" not in h and "</script><b>" not in h and h.count("<script") == h.count("</script>") == 3


def test_rutas_del_boletin():
    r = Response()
    assert main.api_boletines(r)[0]["edicion"] == TODAS[0] and "s-maxage" in r.headers["Cache-Control"]
    una = main.api_boletin("ultima", r)
    assert una["edicion"] == TODAS[0] and all(c["origen"] and c["valor"] is not None for c in una["cifras"])
    for id in ("2020-01", "../datos/notas", ""):
        with pytest.raises(HTTPException):
            main.api_boletin(id, r)


def test_la_pagina_se_lee_sin_javascript_y_se_puede_compartir():
    h = main.pagina_boletin("2026-12").body.decode()
    assert '<link rel="canonical" href="https://observatorio-economico-nine.vercel.app/boletin/2026-12">' in h and '<meta property="og:title" content="El jitomate llevó la inflación a 4.68 %">' in h
    assert "Un solo producto explica la mitad" in h and h.count("<title>") == 1 and h.count("<h1") == 1 and h.count('class="lienzo"') == 3


def test_rss_valido():
    items = list(ET.fromstring(b.rss()).iter("item"))
    assert len(items) == len(TODAS) and items[0].findtext("link").endswith(f"/boletin/{TODAS[0]}")
    contenido = items[0].findtext("{http://purl.org/rss/1.0/modules/content/}encoded")
    assert "Valoración" in contenido and "<script" not in contenido and 'href="/' not in contenido
