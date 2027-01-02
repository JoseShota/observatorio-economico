"""Las once series de la etapa «Las series que faltan», la curva de tasas y quién compra lo que se produce: que cada cuenta dé lo que publica el organismo y que cada título cambie con los datos.

tests/sie_2027-01-02.json es una copia textual de lo que daban ese día el SIE de Banxico y los archivos abiertos de INEGI; tests/panel_2027-01-02.json, el panel completo del mismo día.
"""
import copy, json, re
from html import unescape
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import catalogo as c, curva_html, demanda_html, fuentes as f, main, panel as p, renglones as r, serie_html, temas, transforma as t

AQUI = Path(__file__).parent
CRUDO = json.loads((AQUI / "sie_2027-01-02.json").read_text())
NUEVAS = ["mx_esperada_4a", "mx_implicita", "mx_cetes364", "mx_udi10", "mx_tcr", "mx_efectivo", "mx_demanda", "mx_minimo", "mx_minimo_real", "mx_viajeros", "petroleo_mexico"]


@pytest.fixture(scope="module")
def copia():
    return json.loads((AQUI / "panel_2027-01-02.json").read_text())


@pytest.fixture(autouse=True)
def sin_red(monkeypatch):
    monkeypatch.setattr(f, "banxico", CRUDO["sie"].__getitem__)
    monkeypatch.setattr(f, "banxico_varias", lambda series: {s: CRUDO["sie"][s] for s in series})
    monkeypatch.setattr(f, "inegi", CRUDO["inegi"].__getitem__)


@pytest.fixture
def api(monkeypatch, copia):
    monkeypatch.setattr(p, "_panel", copia)
    monkeypatch.setattr(p, "vencido", lambda: False)
    return TestClient(main.app)


def llano(x):
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", x)).replace(r.N, " ").split())


def serie(id):
    """La serie como la calcula el catálogo, con el primero de sus orígenes."""
    return next(s for s in c.SERIES if s["id"] == id)["origenes"][0]["leer"]()


# ---------------------------------------------------------------- las series, contra lo publicado
def test_la_demanda_total():
    """INEGI, boletín 800/26 del 18 de diciembre de 2026, cuadro 1: la oferta y la demanda crecieron 9.4 % en un año en el tercer trimestre, desestacionalizado."""
    assert round(serie("mx_demanda")["2026-Q3"], 1) == 9.4


def test_lo_que_gastan_los_viajeros():
    """INEGI, Encuestas de Viajeros Internacionales, 14 de diciembre de 2026: 2,622.3 millones de dólares en octubre, 7.7 % más que un año antes."""
    d = serie("mx_viajeros")
    assert round(d["2026-10"], 1) == 2622.3 and round((d["2026-10"] / d["2025-10"] - 1) * 100, 1) == 7.7


def test_el_dinero_en_efectivo():
    """Banxico, Agregados monetarios y actividad financiera, 30 de noviembre de 2026: los billetes y monedas en poder del público crecieron 3.8 % real en un año en septiembre y 3.5 % en octubre."""
    d = serie("mx_efectivo")
    assert [round(d[q], 1) for q in ("2026-09", "2026-10")] == [3.8, 3.5]


def test_el_salario_minimo():
    """Diario Oficial de la Federación, 21 de diciembre de 2026: 348.12 pesos en 2027, 10.5 % más que en 2026. El índice real de Banxico, contra el mismo salario entre la inflación de INEGI."""
    d = serie("mx_minimo")
    assert d["2026-11"] == 315.04 and round(d["2026-11"] * 1.105, 2) == 348.12
    a = t.deflacta({"2026-11": (d["2026-11"] / d["2025-11"] - 1) * 100}, CRUDO["inegi"]["INPCA_M_O"])
    assert serie("mx_minimo_real")["2026-11"] == pytest.approx(a["2026-11"], abs=.02)


def test_las_tasas_de_las_subastas():
    """Banxico, resultados de las subastas de diciembre de 2026. La del mes es su promedio, y un mes sin colocación no es una tasa de cero."""
    assert round(serie("mx_cetes364")["2026-12"], 3) == 6.955 and [serie(x)["2026-12"] for x in ("mx_bono10", "mx_udi10")] == [9.14, 4.52]
    assert round(c.DERIVADAS["mx_implicita"](dict(mx_bono10=serie("mx_bono10"), mx_udi10=serie("mx_udi10")))["2026-12"], 2) == 4.62
    assert c.sin_ceros({"2009-01-02": 0.0, "2009-01-09": 7.5}) == {"2009-01-09": 7.5}


def test_el_ultimo_dato_de_la_copia_es_el_de_banxico(copia):
    S = {s["id"]: dict(map(tuple, s["datos"])) for s in copia["series"]}
    for id in NUEVAS:
        if id not in c.DERIVADAS:
            d = serie(id)
            q = max(S[id])
            assert q == max(q for q in d if d[q] is not None) and S[id][q] == pytest.approx(d[q], abs=.0001), id
    assert S["mx_implicita"]["2026-12"] == 4.62 and S["mx_esperada_4a"]["2026-12"] == 3.8 and round(S["mx_tcr"]["2026-10"], 1) == 72.1


# ---------------------------------------------------------------- quién compra lo que se produce
def test_los_puntos_de_cada_quien_son_los_de_inegi():
    """INEGI, boletín 800/26, cuadro 3: contribuciones al crecimiento del PIB, tercer trimestre de 2026, cifras originales."""
    R = demanda_html.cuenta(c.demanda(), "2026-Q3")
    P = {x["id"]: x["puntos"] for x in R["partes"]}
    assert [round(x, 1) for x in (P["hogares"], P["gobierno"], P["privada"] + P["publica"], R["exportaciones"], R["importaciones"], R["pib"])] == [1.6, .3, 1.4, 11.1, -11.0, 3.3]


def test_los_puntos_suman_el_pib_en_todos_los_trimestres(copia):
    X = copia["demanda"]
    assert X["periodos"][0] == "2000-Q1" and len(X["periodos"]) == 107
    for q in X["periodos"][4:]:
        R = demanda_html.cuenta(X, q)
        assert sum(x["puntos"] for x in R["partes"]) == pytest.approx(R["pib"], abs=.002) and sum(x["peso"] for x in R["partes"]) == pytest.approx(100, abs=.002), q
    for q in ("2000-Q4", "2030-Q1", "hola"):
        with pytest.raises(KeyError):
            demanda_html.cuenta(X, q)


def quien(pib, **puntos):
    """Un trimestre de mentira, solo para probar el título."""
    textos = {i: (x, g) for i, _, x, _, _, g, _ in demanda_html.PARTES}
    return dict(pib=pib, partes=sorted((dict(id=i, texto=textos[i][0], grupo=textos[i][1], puntos=v) for i, v in puntos.items()), key=lambda x: -x["puntos"]))


@pytest.mark.parametrize("R, dice", [
    (quien(3.3, hogares=1.59, privada=.98, exterior=.15), "De los 3.3 puntos que creció el PIB, 1.6 vienen del consumo de los hogares"),
    (quien(3.3, hogares=.5, privada=1.9, resto=2.5), "De los 3.3 puntos que creció el PIB, 1.9 vienen de la inversión de empresas y hogares"),
    (quien(.5, hogares=1.8, exterior=-1.3), "El consumo de los hogares le suma 1.8 puntos al PIB, y lo demás lo frena"),
    (quien(-18.6, hogares=-14.3, privada=-4.4, gobierno=.1), "De los 18.6 puntos que cayó el PIB, 14.3 vienen del consumo de los hogares"),
    (quien(-.4, hogares=1.2, privada=-1.6), "La inversión de empresas y hogares le resta 1.6 puntos al PIB, y lo demás lo sostiene"),
    (quien(.02, hogares=1, privada=-1), "El PIB es igual al de hace un año, pues unos compraron más y otros menos"),
    (quien(.3, hogares=-.2, privada=.01, resto=.5), "El PIB creció 0.3 % en un año")])
def test_el_titulo_dice_de_quien_viene(R, dice):
    assert llano(demanda_html.titulo(R)) == dice


def test_todos_los_trimestres_tienen_su_titulo(copia):
    X = copia["demanda"]
    for q in X["periodos"][4:]:
        R = demanda_html.cuenta(X, q)
        h = llano(demanda_html.titulo(R) + " " + demanda_html.exterior(R))
        assert not re.search(r"-0\.0|− ?0\.0\b|None|nan|de el |  ", h), (q, h)
    h = llano(demanda_html.resumen(copia))
    assert "las exportaciones le sumaron 11.1 puntos al PIB y las importaciones le restaron 11.0 puntos" in h and "Consumo de los hogares +1.59 74.6 %" in h
    assert demanda_html.resumen(copia).count('class="resta"') == sum(x["puntos"] < 0 for x in demanda_html.cuenta(X)["partes"]) == 1


# ---------------------------------------------------------------- la curva de tasas
def test_la_curva_de_hoy(copia):
    """Banxico, última subasta de cada plazo, por su fecha de liquidación."""
    R = curva_html.cuenta(copia["curva"])
    assert R["periodo"] == "2026-12" and [x["tasa"] for x in R["plazos"]] == [6.5, 6.56, 6.73, 7.03, 8.04, 8.71, 9.14, 9.83, 9.83] and {x["mes"] for x in R["plazos"]} == {"2026-12"}
    C = c.curva()  # con lo que da el SIE sale lo mismo que en la copia
    assert [(x["id"], x["dia"], x["datos"][-1]) for x in C["filas"]] == [(x["id"], x["dia"], x["datos"][-1]) for x in copia["curva"]["filas"]]
    with pytest.raises(KeyError):
        curva_html.cuenta(copia["curva"], "1999-01")


def test_un_plazo_sin_subasta_reciente_no_entra(copia):
    """La última subasta cuenta hasta dos meses; después, ese plazo no sale en lugar de repetir un dato viejo."""
    C = copy.deepcopy(copia["curva"])
    largo = next(x for x in C["filas"] if x["id"] == "bono30")
    largo["datos"] = [x for x in largo["datos"] if x[0] <= "2026-10"]
    assert next(x for x in curva_html.cuenta(C)["plazos"] if x["id"] == "bono30")["mes"] == "2026-10"
    largo["datos"] = [x for x in largo["datos"] if x[0] <= "2026-09"]
    assert "bono30" not in {x["id"] for x in curva_html.cuenta(C)["plazos"]}


def test_que_siguio_a_cada_distancia(copia):
    """La página cuenta cuántas veces bajó la tasa de Banxico después de cada distancia, de enero de 2008 a diciembre de 2025."""
    tasa = dict(map(tuple, next(s for s in copia["series"] if s["id"] == "mx_tasa_objetivo")["datos"]))
    casos, q = {k: [] for k in curva_html.VECES}, "2008-01"
    while q <= "2025-12":
        _, caso = curva_html.distancia(curva_html.cuenta(copia["curva"], q), tasa[q])
        casos[caso].append(tasa[t.corre(q, -12)] < tasa[q])
        q = t.corre(q, -1)
    assert {k: (len(v), sum(v)) for k, v in casos.items()} == curva_html.VECES


def curva(copia, **tasas):
    R = copy.deepcopy(curva_html.cuenta(copia["curva"]))
    for x in R["plazos"]:
        x["tasa"] = tasas.get(x["id"], x["tasa"])
    return R


@pytest.mark.parametrize("anio, dice, sigue", [
    (7.03, "Prestarle un año al gobierno paga 0.78 puntos más que la tasa de Banxico: el mercado no espera que baje", "en 53 meses, y en 5 de ellos"),
    (6.75, "paga 0.50 puntos más que la tasa de Banxico: el mercado no espera que baje", "en 53 meses"),
    (6.74, "paga 0.49 puntos más que la tasa de Banxico, una distancia común", "hasta medio punto más que la tasa de Banxico en 122 meses, y en 59 de ellos"),
    (6.25, "paga lo mismo que la tasa de Banxico", "en 122 meses"),
    (5.25, "paga 1.00 punto menos que la tasa de Banxico: el mercado espera que baje", "pagó menos que la tasa de Banxico en 41 meses, y en 34 de ellos")])
def test_el_titulo_de_la_curva(copia, anio, dice, sigue):
    R = curva(copia, cetes364=anio)
    assert dice in llano(curva_html.titulo(R, 6.25)) and sigue in llano(curva_html.historia(curva_html.distancia(R, 6.25)[1]))


def test_lo_que_dice_de_los_plazos_largos(copia):
    assert llano(curva_html.relato(curva(copia))) == "A diez años paga 9.14 %, 2.58 puntos más que a tres meses. Un año antes, la distancia era de 1.96."
    assert "0.56 puntos menos que a tres meses. Es raro" in llano(curva_html.relato(curva(copia, bono10=6.0)))
    assert "lo mismo que a tres meses." in llano(curva_html.relato(curva(copia, bono10=6.56)))


def test_todos_los_meses_tienen_su_curva(copia):
    for q in curva_html.meses(copia["curva"]):
        R = curva_html.cuenta(copia["curva"], q)
        if {"cetes91", "cetes364", "bono10"} <= {x["id"] for x in R["plazos"]}:
            h = llano(curva_html.titulo(R, 7) + curva_html.relato(R)) + curva_html.grafica(copia["curva"], R, 7)
            assert not re.search(r"None|\bnan\b|-0\.00", h), q


# ---------------------------------------------------------------- dónde salen
def test_cada_una_sale_en_su_tema_y_tiene_su_pagina(api):
    grupos = {i: x.ruta for x in temas.TEMAS for _, ids in x.grupos for i in ids}
    paginas = {x: api.get(x).text for x in {grupos[i] for i in NUEVAS}}
    for id in NUEVAS:
        assert f'href="/serie/{id}"' in paginas[grupos[id]], id
        assert api.get(f"/serie/{id}").status_code == 200, id
    assert llano(paginas["/tasas"]).count("Prestarle un año al gobierno") == 1 and llano(paginas["/produccion"]).count("vienen del consumo de los hogares") == 1


def test_sin_datos_no_salen_y_lo_demas_sigue(monkeypatch, copia):
    def sin_clave(*_):
        raise f.SinClave("falta")
    monkeypatch.setattr(f, "banxico_varias", sin_clave)
    assert c.curva() is None and c.demanda() is None
    monkeypatch.setattr(p, "_panel", copia | dict(curva=None, demanda=None))
    monkeypatch.setattr(p, "vencido", lambda: False)
    api = TestClient(main.app)
    assert 'class="plazos"' not in api.get("/tasas").text and "Quién compra" not in api.get("/produccion").text
    assert api.get("/api/curva").status_code == api.get("/api/demanda").status_code == 404


def test_la_api_y_el_conector(api):
    r1, r2 = api.get("/api/curva").json(), api.get("/api/demanda?periodo=2026-Q3").json()
    assert r1["periodo"] == "2026-12" and len(r1["plazos"]) == 9 and r2["pib"] == pytest.approx(3.3, abs=.05) and len(r2["partes"]) == 6
    x = api.get("/api/curva?formato=csv").text.splitlines()
    assert len(x) == 10 and "tasa" in x[0] and len(api.get("/api/demanda?formato=csv").text.splitlines()) == 7
    assert api.get("/api/curva?periodo=1999-01").status_code == api.get("/api/demanda?periodo=1999-Q1").status_code == 404
    import asyncio
    nombres = {y.name for y in asyncio.run(main.mcp.list_tools())}
    assert {"demanda", "curva_de_tasas"} <= nombres
    for y in ("/api/curva", "/api/demanda"):
        assert y in api.get("/llms.txt").text and y in (AQUI.parent / "docs/api.md").read_text()


def test_cada_umbral_esta_escrito():
    """docs/temas.md dice los mismos cortes que el código."""
    guia = (AQUI.parent / "docs/temas.md").read_text()
    assert (curva_html.MUCHO, curva_html.ESPERA) == (.5, 2)
    for y in ("medio punto o más arriba", "hasta dos meses", *(f"{n} meses, y en {b}" for n, b in curva_html.VECES.values())):
        assert y in guia, y
