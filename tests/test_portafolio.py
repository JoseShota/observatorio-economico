"""La página de datos, la de quién lo hace y las imágenes al compartir. Los títulos que afirman algo se prueban con datos distintos a los de hoy."""
import copy, io, json, re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app import acerca, carta, compartir, datos, main, panel as p, pronosticos, renglones, revisiones

COPIA = json.loads(revisiones.SEMILLA.read_text())


@pytest.fixture
def panel():
    """La última copia del sitio, que cambia a diario: aquí ninguna prueba espera una cifra de hoy, solo que la página siga a los datos que recibe."""
    return copy.deepcopy(COPIA)


@pytest.fixture
def api(monkeypatch, panel):
    monkeypatch.setattr(p, "_panel", panel)
    monkeypatch.setattr(p, "vencido", lambda: False)
    return TestClient(main.app)


def serie(panel, id):
    return next(s for s in panel["series"] if s["id"] == id)


def pone(panel, id, valor):
    serie(panel, id)["datos"][-1][1] = valor


def fila(dia, id, periodo, antes, ahora):
    return dict(capturado=dia, serie=id, periodo=periodo, antes=antes, ahora=ahora)


# ---------------------------------------------------------------- las imágenes al compartir
@pytest.mark.parametrize("pagina", [x for x in compartir.PAGINAS if x not in ("carta", "serie")] + ["carta/2024-06-30", "serie/usdmxn", "serie/mx_pobreza"])
def test_cada_pagina_tiene_su_imagen(pagina, panel):
    png = compartir.imagen(pagina, panel)
    assert Image.open(io.BytesIO(png)).size == (1200, 630) and len(png) < 300_000  # más pesada, algunas redes no la enseñan


def test_toda_serie_tiene_imagen(panel):
    for s in panel["series"]:
        if s["datos"]:
            d = compartir.tarjeta(f"serie/{s['id']}", panel)
            assert d["titulo"] == s["nombre"] and d["cifra"].split()[0] == datos.num(renglones.ahora(s, panel)["v"], s["dec"]), s["id"]  # con el dato del día, si lo hay


def test_la_imagen_lleva_el_ultimo_dato():
    panel = json.loads((Path(__file__).parent / "panel_2026-12-28.json").read_text())
    assert compartir.tarjeta("precios", panel)["cifra"] == "4.68 %"  # INEGI, primera quincena de diciembre de 2026
    pone(panel, "mx_inflacion_q", 9.99)
    d = compartir.tarjeta("precios", panel)
    assert d["cifra"] == "9.99 %" and d["cuando"] == "Primera quincena de diciembre de 2026"


@pytest.mark.parametrize("pagina, id, valores", [
    ("tasas", "mx_tasa_objetivo", {0.5: "La tasa de Banxico está muy abajo de lo usual en diez años", 50: "La tasa de Banxico está muy arriba de lo usual en diez años"}),
    ("empleo", "mx_desempleo", {0.5: "La desocupación está muy abajo de lo usual en diez años", 50: "La desocupación está muy arriba de lo usual en diez años"}),
    ("produccion", "mx_igae", {2: "La economía produce más que hace un año", -2: "La economía produce menos que hace un año", 0.04: "La economía produce lo mismo que hace un año"}),
    ("exterior", "us_imp_mexico", {90: "Estados Unidos le compra más a México que a China o a Canadá", 1: "Cuánto le compra Estados Unidos a México, China y Canadá"}),
    ("bienestar", "mx_pobreza", {1: "La pobreza en México bajó desde", 99: "La pobreza en México subió desde"}),
])
def test_los_titulos_siguen_al_dato(pagina, id, valores, panel):
    for v, titulo in valores.items():
        pone(panel, id, v)
        assert compartir.tarjeta(pagina, panel)["titulo"].startswith(titulo)


def test_la_pobreza_sin_cambio(panel):
    pone(panel, "mx_pobreza", serie(panel, "mx_pobreza")["datos"][-2][1])
    assert compartir.tarjeta("bienestar", panel)["titulo"].startswith("La pobreza en México no cambió")


def test_el_lugar_de_mexico_en_el_mundo(panel):
    paises = [x for x in panel["comparacion"] if x["inflacion"]]
    mexico = next(x for x in paises if x["pais"] == "México")
    mexico["inflacion"]["valor"] = 99
    assert compartir.tarjeta("mundo", panel)["titulo"].startswith("México tiene la inflación más alta de")
    mexico["inflacion"]["valor"] = -99
    assert "economías tienen más inflación que México" in compartir.tarjeta("mundo", panel)["titulo"]


def con_ronda(monkeypatch, observado):
    real = pronosticos.consulta

    def otra(panel, id):
        r = copy.deepcopy(real(panel, id))
        r["objetivos"][0]["sellados"][0]["observado"] = observado
        return r
    monkeypatch.setattr(pronosticos, "consulta", otra)


def test_un_pronostico_no_se_confunde_con_un_dato(panel, monkeypatch):
    con_ronda(monkeypatch, None)
    d = compartir.tarjeta("pronosticos", panel)
    assert d["titulo"].endswith("?") and d["lugar"] == "Es nuestro pronóstico, no el dato" and d["abierta"] and 'class="abierto"' in d["regla"]
    con_ronda(monkeypatch, 0.61)
    d = compartir.tarjeta("pronosticos", panel)
    assert d["titulo"].endswith("y fue de 0.61 %") and "abierta" not in d


def test_la_carta_de_otra_fecha_lleva_lo_de_su_fecha(panel):
    hoy, antes = compartir.tarjeta("hoy", panel), compartir.tarjeta("carta/2020-06-30", panel)
    assert antes["arriba"] == "Carta del 30 de junio de 2020" and antes["cuando"].endswith("2020") and antes["titulo"] != hoy["titulo"]


def test_el_enlace_y_su_respaldo(api, panel, monkeypatch):
    assert compartir.enlace("/", panel) == "/compartir/hoy.png?v=" + re.sub(r"\D", "", panel["estado"]["actualizado"][:13])
    assert compartir.enlace("/precios") == compartir.enlace("/no-existe", panel) == compartir.GENERAL
    general = (Path(main.__file__).parent.parent / "web" / "img" / "compartir.png").read_bytes()
    buena = api.get("/compartir/precios.png")
    assert buena.headers["content-type"] == "image/png" and buena.content != general
    for mala in ("no-existe", "serie/no-existe", "carta/2020-13-45", "boletin/1999-01"):
        r = api.get(f"/compartir/{mala}.png")
        assert r.status_code == 200 and r.content == general, mala
    panel["series"] = [s for s in panel["series"] if s["id"] != "mx_pobreza"]
    assert api.get("/compartir/bienestar.png").content == general


def test_cada_pagina_anuncia_su_imagen(api):
    for ruta, imagen in {"/": "hoy", "/datos": "datos", "/acerca": "acerca", "/carta/2024-06-30": "carta/2024-06-30"}.items():
        assert re.search(rf'property="og:image" content="https://[^"]+/compartir/{imagen}\.png\?v=\d+"', api.get(ruta).text), ruta


# ---------------------------------------------------------------- la página de datos
def test_el_buscador_lleva_a_todas_las_series(panel):
    html = datos.pagina(panel)
    for s in panel["series"]:
        if s["datos"]:
            assert html.count(f'<a href="/serie/{s["id"]}">{s["nombre"]}</a><small>') == 1 and f'/api/series/{s["id"]}?formato=csv' in html, s["id"]


def test_lo_que_viene_de_los_datos_se_escapa(panel):
    serie(panel, "usdmxn").update(nombre='<b>"dólar"', avisos=["<script>"])
    html = datos.pagina(panel)
    assert '<b>"dólar"' not in html and "&lt;b&gt;&quot;dólar&quot;" in html and "<script>" not in html.split("<main")[1].split("</main>")[0]


def test_el_titulo_cuenta_las_series(panel):
    vivas = [s for s in panel["series"] if s["datos"]]
    for s in vivas:
        s["directa"] = True
    assert f"<h1>{len(vivas)} de {len(vivas)} series llegan" in datos.pagina(panel) and "se calculan aquí" not in datos.pagina(panel)
    vivas[0]["directa"], vivas[1]["directa"], vivas[2]["directa"], vivas[3]["directa"] = None, None, False, False
    html = datos.pagina(panel)
    assert f"<h1>{len(vivas) - 4} de {len(vivas)} series llegan" in html and "Dos se calculan aquí con ellas y dos son el mismo dato" in html


def test_cambios_separa_lo_nuevo_de_lo_corregido():
    dias = datos.cambios([
        fila("2027-01-07", "mx_igae", "2026-10", 1.0, 1.2), fila("2027-01-07", "mx_igae", "2026-09", 2.0, 2.1), fila("2027-01-07", "mx_igae", "2026-11", None, 1.5),
        fila("2026-12-26", "usdmxn", "2026-10", 18.0, 18.1), fila("2027-01-09", "mx_inflacion", "2026-12", None, 4.6)])
    assert [d["fecha"] for d in dias] == ["2027-01-09", "2027-01-07", "2026-12-26"]
    igae = dias[1]
    assert [(r["periodo"], r["periodos"]) for r in igae["nuevos"]] == [("2026-11", 1)] and [(r["periodo"], r["periodos"], r["ahora"]) for r in igae["corregidos"]] == [("2026-10", 2, 1.2)]
    assert dias[2]["otros"] and not dias[2]["corregidos"]


def test_la_pagina_dice_que_cambio(panel, monkeypatch):
    monkeypatch.setattr(revisiones, "lee", lambda *a: [])
    assert "Todavía no hay cambios anotados" in datos.pagina(panel) and "Todavía no se ha corregido ninguna" in acerca.pagina(panel)
    monkeypatch.setattr(revisiones, "lee", lambda *a: [fila("2027-01-09", "mx_inflacion", "2026-12", None, 4.6), fila("2027-01-08", "mx_igae", "2026-10", 1.0, 1.2), fila("2027-01-08", "ya_no_existe", "2026-10", None, 1.2)])
    html = datos.pagina(panel)
    assert "Desde el 8 de enero de 2027, el registro lleva 2 datos nuevos y una serie corregida por su fuente." in html
    assert "octubre de 2026 pasó de 1.00\u00a0% a 1.20\u00a0%." in html or "octubre de 2026 pasó de 1.0\u00a0% a 1.2\u00a0%." in html
    assert "Se detectó el 8 de enero de 2027." in acerca.pagina(panel)


def test_los_cambios_de_fuente_escritos_a_mano_existen():
    guardados = {(r["capturado"], r["serie"]) for r in revisiones.lee()}
    assert set(datos.MOTIVOS) <= guardados


def test_las_fuentes_caidas_salen_a_la_vista(panel):
    F = panel["estado"]["fuentes"]
    for f in F.values():
        f.update(ok=True, error=None, consultado=f["consultado"] or 1798720000.0)  # la copia de hoy pudo guardarse con una fuente caída
    total = len([k for k in F if k in datos.FUENTES])
    assert f"Las {total} fuentes respondieron en la última revisión" in datos.pagina(panel)
    F["bls"].update(ok=False, error="falta BLS_KEY")
    F["bea"].update(ok=False, error="límite de consultas")
    F["banxico"].update(ok=False, error="timeout")
    html = datos.pagina(panel)
    assert f"{total - 3} de {total} fuentes respondieron" in html and "Las demás fuentes" in html
    abiertas = html.split("Las demás fuentes")[0]
    assert all(x in abiertas for x in ("Le falta su clave", "Llegó a su límite de consultas del día", "No respondió, así que se usa el respaldo o la última copia")) and "BLS_KEY" not in html
    assert set(F) <= set(datos.FUENTES), "una fuente nueva necesita su nombre en FUENTES"


# ---------------------------------------------------------------- quién lo hace
def test_acerca_con_el_pronostico_abierto_y_calificado(panel, monkeypatch):
    con_ronda(monkeypatch, None)
    html = acerca.pagina(panel)
    assert "El círculo abierto es el pronóstico" in html and html.count('class="grande-dato"') == 3
    valor = round(next(x for x in pronosticos.consulta(panel, "inflacion_mes")["objetivos"][0]["sellados"][0]["pronosticos"] if x["rival"] == pronosticos.OFICIAL)["valor"], 2)
    con_ronda(monkeypatch, valor + .1)
    assert "Se equivocó por 0.10 puntos." in acerca.pagina(panel)
    con_ronda(monkeypatch, valor)
    assert "Acertó con los dos decimales." in acerca.pagina(panel)


def test_acerca_se_sostiene_si_falta_una_serie(panel):
    panel["series"] = [s for s in panel["series"] if s["id"] not in ("mx_inflacion", "mx_inflacion_q", "mx_inflacion_mes", "usdmxn")]
    html = acerca.pagina(panel)
    assert html.count('class="prueba"') == 4 and "José Bustamante" in html


def test_los_enlaces_al_repositorio_existen(panel):
    raiz = Path(main.__file__).parent.parent
    for ruta in re.findall(r"/blob/main/([\w./-]+)", datos.pagina(panel) + acerca.pagina(panel)):
        assert (raiz / ruta).exists(), ruta
