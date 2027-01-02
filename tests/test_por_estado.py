"""Los datos por estado: el margen de error de la ENOE contra el que publica INEGI, las remesas y el crédito contra sus totales, y las reglas de la página y su mapa."""
import csv, json, re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import catalogo as c, estados_html, main, microdatos, panel as p, por_estado as x, transforma as t

N, AQUI = "\u00a0", Path(__file__).parent
QUE = ("desocupacion", "informalidad")


FOTO = json.loads((AQUI / "estados_2027-01-02.json").read_text())  # datos/estados.json ese día, desde 2022. No se actualiza: Banxico corrige los tres últimos trimestres
PANEL = {s["id"]: dict(s["datos"]) for s in json.loads((AQUI / "panel_2027-01-02.json").read_text())["series"]}


@pytest.fixture(scope="module")
def E():
    with pytest.MonkeyPatch.context() as m:
        m.setattr(c.f, "por_estado", lambda: json.loads(json.dumps(FOTO)))
        return c.estados(PANEL["mx_inflacion"])


@pytest.fixture
def api(monkeypatch, E):
    monkeypatch.setattr(p, "_panel", p.copia() | dict(estados=E))
    monkeypatch.setattr(p, "vencido", lambda: False)
    return TestClient(main.app)


llano = lambda h: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", h)).replace(N, " ")


def inegi():
    with (AQUI / "enoe_errores.csv").open() as fh:
        return {r["clave"]: r for r in csv.DictReader(fh)}


# ---------------------------------------------------------------- el margen de error
def test_el_error_de_muestreo_es_el_que_publica_inegi():
    """INEGI, ENOE, tabulados de indicadores estratégicos con precisión estadística, tercer trimestre de 2026: el error estándar de las dos tasas en los 32 estados y el país.
    Donde un estrato quedó con una sola unidad, INEGI no dice con cuál lo junta: ahí la diferencia es de una centésima de punto, cuando mucho."""
    r, suyo = json.loads((AQUI.parent / "datos" / "microdatos.json").read_text())["enoe"]["2026-Q3"], inegi()
    dif = [abs(v[f"ee_{k}"] - float(suyo[e][f"ee_{k}"])) for e, v in [("00", r), *r["estados"].items()] for k in QUE]
    assert len(dif) == 66 and max(dif) < .0125 and sum(d < .0006 for d in dif) >= 45


def test_que_cambios_son_de_verdad_segun_inegi():
    """INEGI, pruebas de diferencias estadísticamente significativas, tercer trimestre de 2026 contra el de 2025: 1 si subió, −1 si bajó y 0 si no se sabe.
    Coinciden 61 de 62. En la informalidad de Baja California INEGI no ve un cambio y aquí sí, por poco: −2.21 errores estándar cuando el límite es 1.96."""
    r, distintos = json.loads((AQUI.parent / "datos" / "microdatos.json").read_text())["enoe"], []
    n = 0
    for e, suyo in inegi().items():
        for k in QUE:
            if suyo[f"cambio_{k}"] == "":
                continue
            a, b = r["2026-Q3"]["estados"][e], r["2025-Q3"]["estados"][e]
            cambia = estados_html.distinto(a[k], a[f"ee_{k}"], b[k], b[f"ee_{k}"]) * (1 if a[k] > b[k] else -1)
            n += 1
            if cambia != int(suyo[f"cambio_{k}"]):
                distintos.append((e, k))
    assert n >= 62 and distintos == [("02", "informalidad")]


def test_la_cuenta_del_error_a_mano():
    """Dos estratos. En el primero, dos unidades de 10 personas con 1 y 3 desocupados; en el segundo, otras dos con 2 cada una: la tasa es 20 % y solo varía el primero."""
    u = lambda des: dict(dict.fromkeys(microdatos.CUENTAS, 0), des=des, pea=10)
    U = {(("09", "1"), "a"): u(1), (("09", "1"), "b"): u(3), (("09", "2"), "a"): u(2), (("09", "2"), "b"): u(2)}
    # z = (1 − 0.2·10)/40 = −0.025 y 0.025; varianza = 2/1 · (0.025² + 0.025²)
    assert microdatos.error(U, "des", "pea") == pytest.approx((2 * 2 * .025 ** 2) ** .5 * 100)
    solo = U | {(("09", "3"), "a"): u(2)}  # el estrato 3 tiene una sola unidad: se junta con el 2 y no se pierde
    assert microdatos.error(solo, "des", "pea") == pytest.approx((2 * 2 * .02 ** 2) ** .5 * 100)
    assert microdatos.error({k: v for k, v in U.items() if k[1] == "a" and k[0][1] == "1"}, "des", "pea") == 0


# ---------------------------------------------------------------- remesas y crédito
def test_el_cuadro_de_remesas_se_lee_completo():
    """Copia textual del cuadro CE100 de Banxico, tercer trimestre de 2026."""
    texto = (AQUI / "ce100_2026-Q3.txt").read_text()
    R = x.remesas(x.renglones(texto))
    assert len(R) == 33 and R["15"][1]["2026-Q3"] and R["09"][1]["2026-Q3"] and list(R["00"][1]) == ["2026-Q1", "2026-Q2", "2026-Q3"]
    assert sum(d["2026-Q3"] for e, (_, d) in R.items() if e != "00") == pytest.approx(R["00"][1]["2026-Q3"], abs=.001)
    with pytest.raises(x.NoCuadra):
        x.remesas(x.renglones(texto.replace("Zacatecas", "Zona Norte")))
    with pytest.raises(x.NoCuadra):
        x.remesas(x.renglones("la página cambió"))


def test_los_estados_suman_las_remesas_del_pais():
    """Los tres meses de la serie SE27803 de Banxico, en la copia del 2 de enero de 2027, son el trimestre del cuadro por estado."""
    meses = PANEL["mx_remesas_mes"]
    suma = lambda q: sum(meses[f"{q[:4]}-{3 * int(q[-1]) - n:02d}"] for n in range(3))
    b = FOTO["remesas"]
    for q in ("2024-Q4", "2025-Q3", "2026-Q3"):
        assert sum(b[f"{e:02d}"][q] for e in range(1, 33)) == pytest.approx(b["00"][q], abs=.5) and b["00"][q] == pytest.approx(suma(q), rel=.002), q


def test_el_credito_de_los_estados_crece_como_el_del_pais(E):
    """La suma de los 32 creció 5.4 % en el tercer trimestre de 2026 y la serie nacional de Banxico, que sale de otro cuadro (CF835), lo mismo en septiembre."""
    nacional, pais = PANEL["mx_credito_empresas"], E["filas"][0]
    n = E["periodos"].index("2026-Q3")
    assert pais["nombre"] == "Nacional" and pais["credito"][n] == pytest.approx(nacional["2026-09"], abs=.15)


def test_antes_de_guardar_se_revisa():
    x.revisa(x.guardado())
    d = FOTO
    x.revisa(d)
    for cambia in (lambda b: b["remesas"]["14"].update({"2026-Q3": 1.0}), lambda b: b["credito"]["14"].pop("2024-Q1"), lambda b: b["vencido"]["14"].update({"2026-Q3": 9e9})):
        b = json.loads(json.dumps(d))
        cambia(b)
        with pytest.raises(x.NoCuadra):
            x.revisa(b)


def test_las_columnas_por_estado(E):
    """Remesas entre habitantes, hecha de nuevo: cuatro trimestres de Banxico entre la población de la ENOE."""
    n, b = E["periodos"].index("2026-Q3"), FOTO
    zacatecas = next(f for f in E["filas"] if f["nombre"] == "Zacatecas")
    personas = json.loads((AQUI.parent / "datos" / "microdatos.json").read_text())["enoe"]["2026-Q3"]["estados"]["32"]["personas"]
    suma = sum(b["remesas"]["32"][q] for q in ("2025-Q4", "2026-Q1", "2026-Q2", "2026-Q3"))
    assert zacatecas["millones"][n] == pytest.approx(suma, abs=.06) and zacatecas["remesas"][n] == pytest.approx(suma * 1e6 / personas, abs=.06)
    assert zacatecas["vencido"][n] == pytest.approx(b["vencido"]["32"]["2026-Q3"] / b["credito"]["32"]["2026-Q3"] * 100, abs=.006)
    assert all(len(f[k]) == len(E["periodos"]) for f in E["filas"] for k in ("remesas", "credito", "vencido", "millones", *QUE))


# ---------------------------------------------------------------- la página
def test_el_titulo_de_cada_indicador():
    f = lambda *v: estados_html.titulo(*v).replace(N, " ")
    assert f("remesas", "Zacatecas", 1180.4, 482.7) == "Zacatecas recibió 1,180 dólares de remesas por habitante en un año, 2.4 veces lo del país"
    assert f("remesas", "Ciudad de México", 485, 483).startswith("La Ciudad de México recibió") and f("remesas", "Ciudad de México", 485, 483).endswith("casi lo mismo que en el país")
    assert f("remesas", "Tabasco", 130.9, 482.7).endswith("73 % menos que en el país") and f("remesas", "Morelos", 601, 482.7).endswith("25 % más que en el país")
    assert f("credito", "Morelos", -17.91, 5.41) == "En Morelos, el crédito a las empresas bajó 17.9 % en un año, sin inflación; en el país creció 5.4 %"
    assert "no cambió en un año" in f("credito", "Jalisco", .04, -.3) and f("credito", "Jalisco", .04, -.3).endswith("en el país bajó 0.3 %")
    assert f("desocupacion", "Jalisco", 2.4, 2.9, False) == "En Jalisco, la desocupación es de 2.4 % y no se distingue de la del país"
    assert f("informalidad", "Durango", 55.9, 55.0, False) == "En Durango, 55.9 % de quienes trabajan son informales, casi como en el país"


def test_de_que_lado_queda_cada_estado(E):
    """En una encuesta cuenta el margen; en lo demás, lo que se lee."""
    pais, *filas = E["filas"]
    n = E["periodos"].index("2026-Q3")
    L = estados_html.lados(filas, pais, "informalidad", n)
    assert len(L) == 32 and (L["20"], L["05"], L["10"]) == ("arriba", "abajo", "igual")  # Oaxaca, Coahuila y Durango
    assert estados_html.titulo_mapa("informalidad", L) == "14 estados están arriba del país y 14, abajo; los otros 4 no se distinguen"
    assert "igual" not in estados_html.lados(filas, pais, "credito", n).values()
    f = lambda a, b, c: estados_html.titulo_mapa("desocupacion", {**{f"a{i}": "arriba" for i in range(a)}, **{f"b{i}": "abajo" for i in range(b)}, **{f"c{i}": "igual" for i in range(c)}})
    assert f(1, 30, 1) == "1 estado está arriba del país y 30, abajo; el otro no se distingue" and f(16, 16, 0) == "16 estados están arriba del país y 16, abajo"


@pytest.mark.parametrize("ind, dice", [("informalidad", "Cada tasa tiene su margen de error: de "), ("desocupacion", "Cada tasa tiene su margen de error: de "), ("remesas", "No tiene margen de error de muestra"), ("credito", "No tiene margen de error de muestra")])
def test_cada_mapa_dice_su_margen_de_error_o_que_no_lo_tiene(api, ind, dice):
    h = api.get(f"/estados?indicador={ind}&estado=jalisco").text
    mapa = h[h.index('<section class="mapa">'):h.index("</section>", h.index('<section class="mapa">'))]
    assert dice in llano(mapa) and mapa.count("<path") == 33 and mapa.index("clave-mapa") < mapa.index("<svg")  # los 32 y el contorno del elegido; la clave va antes del dibujo
    assert len(re.findall(r'<li><a href="/estados\?', h)) == 32 and h.count("<s style=") == (32 if "Cada" in dice else 0)


def test_el_mapa_tiene_a_los_32_estados():
    m = json.loads(estados_html.MAPA.read_text())
    assert sorted(m["estados"]) == [f"{i:02d}" for i in range(1, 33)] and "INEGI" in m["fuente"]
    for d in m["estados"].values():
        v = [float(z) for z in re.findall(r"-?\d+\.?\d*", d)]
        assert d.startswith("M") and len(v) >= 6


def test_un_indicador_que_llega_tarde_usa_su_ultimo_trimestre(api, E):
    """Banxico e INEGI no publican el mismo día: si falta el último, la página no se cae ni lo inventa."""
    tarde = E | dict(filas=[f | dict(remesas=f["remesas"][:-1] + [None]) for f in E["filas"]])
    h = llano(estados_html.pagina(p.copia() | dict(estados=tarde), dict(indicador="remesas", estado="jalisco")))
    assert "Segundo trimestre de 2026" in h and "None" not in h
    nada = E | dict(filas=[f | dict(credito=[None] * len(E["periodos"])) for f in E["filas"]])
    h = estados_html.pagina(p.copia() | dict(estados=nada), dict(indicador="credito", estado="jalisco"))
    assert "indicador=credito" not in h and "informales" in h


def test_el_relato_no_llama_cambio_a_lo_que_cabe_en_el_margen(api):
    durango, jalisco = (llano(api.get(f"/estados?indicador=desocupacion&estado={e}").text) for e in ("durango", "jalisco"))
    assert "y ese cambio no cabe en el margen" in durango and "un cambio que cabe en el margen" in jalisco


def test_la_api_trae_el_margen(api):
    r = api.get("/api/estados?estado=Oaxaca&desde=2026-Q3&hasta=2026-Q3").json()
    d = r["datos"][0]
    assert d["margen_informalidad"] == pytest.approx(1.645 * .9, abs=.3) and {"remesas", "credito", "credito_vencido", "remesas_millones", "margen_desocupacion"} < set(d) and set(r["columnas"]) < set(d)
