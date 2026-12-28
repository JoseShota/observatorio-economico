"""Inflación por producto. Las cifras publicadas están en tres archivos junto a este:
inpc_boletines.csv    los 20 productos del cuadro 2 de seis boletines de INEGI (columna `boletin`)
inpc_incidencias.csv  incidencia de cada componente: serie oficial de INEGI y, en el horizonte anual, cuadro 1 de los boletines 807/26, 788/26 y 684/26
inpc_canastas.csv     índices oficiales de la canasta de consumo mínimo (865543) y de la canasta básica (865544)"""
import csv, json, re
from pathlib import Path

import httpx, pytest
from fastapi.testclient import TestClient

from app import canasta as c, main, transforma as t

AQUI = Path(__file__).parent


def lee(nombre):
    with (AQUI / nombre).open() as fh:
        return list(csv.DictReader(fh))


@pytest.fixture(scope="module")
def tablas():
    return c.tablas(json.loads(c.SALIDA.read_text()))


@pytest.fixture
def copia(monkeypatch, tmp_path):
    """Una copia aparte de los datos, para probar la actualización sin tocar los del repositorio."""
    monkeypatch.setattr(c, "SALIDA", tmp_path / "canasta.json")
    c.SALIDA.write_text(c.DATOS.joinpath("inpc_canasta.json").read_text())
    c._guardado.cache_clear()
    yield monkeypatch
    c._guardado.cache_clear()


# ---------------------------------------------------------------- catálogo
def test_la_canasta_tiene_292_productos_que_suman_cien():
    x = c.catalogo().values()
    assert len(x) == 292 and sum(f["ponderador"] for f in x) == pytest.approx(100, abs=1e-3)
    assert sum(f["canasta_basica"] for f in x) == 84 and sum(f["consumo_minimo"] for f in x) == 170
    assert {f["componente"] for f in x} == set(c.COMPONENTES) == set(c.OJO)


# Ponderadores por componente del documento metodológico del INPC 2024, cuadros 11 y 20.
@pytest.mark.parametrize("componentes, peso", [
    (set(c.COMPONENTES) - c.NO_SUBYACENTE, 76.74), (c.NO_SUBYACENTE, 23.26), ({"alimentos"}, 17.21), ({"mercancias"}, 20.32), ({"vivienda"}, 18.05), ({"educacion"}, 2.52),
    ({"otros_servicios"}, 18.64), ({"frutas_verduras"}, 4.78), ({"pecuarios"}, 5.88), ({"energeticos"}, 8.05), ({"tarifas"}, 4.55)])
def test_ponderadores_por_componente(componentes, peso):
    assert sum(f["ponderador"] for f in c.catalogo().values() if f["componente"] in componentes) == pytest.approx(peso, abs=0.0101)


# ---------------------------------------------------------------- cálculo contra lo publicado
def test_los_productos_reproducen_el_inpc_en_cada_periodo(tablas):
    assert all(x.error() < 0.001 for x in tablas.values())  # puntos de índice


def test_incidencia_de_productos_contra_los_boletines():
    filas = lee("inpc_boletines.csv")
    assert len(filas) == 120
    for periodo in {f["periodo"] for f in filas}:
        x = {f["producto"]: f for f in c.consulta(periodo, "periodo")["productos"]}
        for f in (f for f in filas if f["periodo"] == periodo):
            assert x[f["producto"]]["variacion"] == pytest.approx(float(f["variacion"]), abs=0.0051), f
            assert x[f["producto"]]["incidencia"] == pytest.approx(float(f["incidencia"]), abs=0.00051), f


def test_incidencia_de_componentes_contra_inegi():
    filas = lee("inpc_incidencias.csv")
    assert len(filas) == 900
    for h, p in {(f["horizonte"], f["periodo"]) for f in filas}:
        r = c.consulta(p, h)
        x = {g["id"]: g["incidencia"] for g in r["componentes"]} | dict(total=r["canasta"]["incidencia"])
        assert x["total"] == pytest.approx(r["inflacion"], abs=1e-3)
        for f in (f for f in filas if (f["horizonte"], f["periodo"]) == (h, p)):
            assert x[f["componente"]] == pytest.approx(float(f["incidencia"]), abs=0.0006), f  # el redondeo a tres decimales de INEGI y el de los índices


@pytest.mark.parametrize("canasta", ["consumo_minimo", "canasta_basica"])
def test_inflacion_de_las_canastas_contra_su_indice(canasta):
    i = {f["periodo"]: float(f[canasta]) for f in lee("inpc_canastas.csv")}
    comparados = 0
    for horizonte, n in (("anual", 12), ("periodo", 1)):
        for p in i:
            if t.corre(p, n) in i:
                assert c.consulta(p, horizonte, canasta)["canasta"]["variacion"] == pytest.approx((i[p] / i[t.corre(p, n)] - 1) * 100, abs=0.001), p
                comparados += 1
    assert comparados > 40


def test_un_hueco_se_queda_como_hueco(tablas):
    r = c.consulta("2025-07", "anual")  # compara la canasta vigente con la anterior
    assert r["nota"] and all(f["incidencia"] is None and f["peso"] is None and f["parte"] is None for f in r["productos"])
    assert sum(f["variacion"] is None for f in r["productos"]) == 15  # productos sin índice mensual antes de agosto de 2024
    assert not c.consulta("2025-08", "anual")["nota"]
    assert c.periodos()["anual"]["mensual"][-1] == "2025-08" and c.periodos()["periodo"]["mensual"][-1] == "2024-09"
    assert all(c.consulta(p, h)["nota"] is None for h, x in c.periodos().items() for f in x.values() for p in f)


def test_la_parte_solo_se_da_en_el_cambio_anual():
    assert sum(f["parte"] for f in c.consulta()["productos"]) == pytest.approx(100, abs=0.01)
    assert all(f["parte"] is None and f["incidencia"] is not None for f in c.consulta("2026-11-q1", "periodo")["productos"])


def test_el_titulo_es_cierto_en_todos_los_periodos():
    """Tres productos pueden sumar más que la inflación cuando otros bajan: ahí no se dice «X de los Y puntos»."""
    titulos = {}
    for h, x in c.periodos().items():
        for p in (p for l in x.values() for p in l):
            r = c.consulta(p, h)
            titulos[h, p] = r["titulo"]
            if m := re.search(r"suman (\S+) de los (\S+) puntos", r["titulo"]):
                assert h == "anual" and 0 < float(m[1]) <= float(m[2]), p
            assert ("bajaron" in r["titulo"]) == (round(r["inflacion"], 2) < 0), p
    assert titulos["anual", "2026-12-q1"] == "Jitomate, vivienda propia y loncherías suman 1.73 de los 4.68 puntos de la inflación"
    assert titulos["periodo", "2026-04-q1"] == "Lo que más empujó los precios fue jitomate, chile serrano y autobús urbano"
    assert titulos["periodo", "2026-06"] == "Los precios bajaron 0.27\u00a0%: lo que más restó fue jitomate, huevo y chile serrano"
    assert c.consulta("2026-12-q1", canasta="consumo_minimo")["titulo"] == "La canasta de consumo mínimo subió 4.97\u00a0%, por arriba de la inflación general"


# ---------------------------------------------------------------- descarga
def test_lee_exportacion_ignora_lo_que_no_es_numero():
    xml = """<D xmlns:p="urn:p"><p:Series INDICADOR="1"><p:Obs PERIODO="2026/11" OBS_VALOR="147.5"/><p:Obs PERIODO="2026/12" OBS_VALOR="N/E"/></p:Series>
             <p:Series INDICADOR="2"><p:Obs PERIODO="2026/11/02" OBS_VALOR="10"/><p:Obs PERIODO="2026/12/01" OBS_VALOR=""/></p:Series></D>"""
    assert c.lee_exportacion(xml.encode()) == {"1": {"2026-11": 147.5}, "2": {"2026-11-q2": 10.0}}


def estructura(frec, d):
    """La respuesta de INEGI con la lista de productos, armada con los datos guardados."""
    x = d[frec]
    nodo = lambda k, nombre: dict(descripcion=nombre, tematica="Clasificación por objeto del gasto", numeroSerie=f"9{k}", ultimos_3Datos=[
        dict(periodoAño=int(p[:4]), periodoMes=p[5:7], otroPeriodo=p[-1] if "q" in p else "0", valorNumerico=v) for p, v in list(zip(x["periodos"], x["indices"][k]))[-3:]])
    return dict(data=dict(nodos=[nodo(c.GENERAL, "Índice general")] + [nodo(k, f"{k} {f['producto']}") for k, f in c.catalogo().items()]))


@pytest.fixture
def inegi(copia):
    """INEGI de mentira: responde con los datos guardados. `falla` dice qué series vienen incompletas en cada petición."""
    d = json.loads(c.SALIDA.read_text())
    x = dict(datos=d, pedidos=[], falla=lambda n, series: set())
    x["est"] = {f: estructura(f, d) for f in c.CUADROS}

    def exporta(frec, series):
        x["pedidos"].append(len(series))
        malas = x["falla"](len(x["pedidos"]), series)
        return {s: {p: v for p, v in zip(d[frec]["periodos"], d[frec]["indices"][s[1:]]) if v is not None and s not in malas} for s in series}

    class R:
        def __init__(self, j): self.j = j
        def raise_for_status(self): pass
        def json(self): return self.j

    copia.setattr(c.httpx, "get", lambda url, **k: R(x["est"][next(f for f, q in c.CUADROS.items() if url.endswith(q))]))
    copia.setattr(c, "_exporta", exporta)
    copia.delenv("GITHUB_OUTPUT", raising=False)
    return x


def test_no_descarga_si_no_hay_nada_nuevo(inegi):
    assert c.actualiza() is False and inegi["pedidos"] == []


def test_la_descarga_repite_en_grupos_chicos_lo_que_falta(inegi):
    original = c.SALIDA.read_text()
    c.SALIDA.unlink()
    inegi["falla"] = lambda n, series: set(series[10:22]) if n == 1 else set()  # la primera respuesta trae 12 series vacías
    assert c.actualiza() is True
    assert inegi["pedidos"] == [293, 5, 5, 2, 293] and c.SALIDA.read_text() == original


@pytest.mark.parametrize("dania, aviso", [
    (lambda x: x.update(falla=lambda n, series: {"9070"}), "incompleta en 1 productos"),
    (lambda x: x["est"]["mensual"]["data"]["nodos"][5].update(descripcion="005 Otra cosa"), "cambió la lista de productos"),
    (lambda x: x["datos"]["mensual"]["indices"].update({"139": [v and v * 1.01 for v in x["datos"]["mensual"]["indices"]["139"]]}), "ya no reproducen el INPC")])
def test_si_algo_no_cuadra_conserva_la_copia_y_avisa(inegi, monkeypatch, tmp_path, dania, aviso):
    d = json.loads(c.SALIDA.read_text())  # a la copia le falta la última quincena, así que hay que descargar
    d["quincenal"] = dict(periodos=d["quincenal"]["periodos"][:-1], indices={k: v[:-1] for k, v in d["quincenal"]["indices"].items()})
    c.escribe(d)
    antes = c.SALIDA.read_text()
    dania(inegi)
    if "reproducen" in aviso:
        inegi["est"]["mensual"] = estructura("mensual", inegi["datos"])
    salida = tmp_path / "salida"
    monkeypatch.setenv("GITHUB_OUTPUT", str(salida))
    c.main()
    assert c.SALIDA.read_text() == antes and aviso in salida.read_text()


# ---------------------------------------------------------------- API y conector
def test_busca_por_clave_nombre_o_parte():
    assert {c.busca(x)["clave"] for x in ("070", "Jitomate", "JITOMATE", "jitom")} == {"070"}
    with pytest.raises(KeyError, match="varios productos"):
        c.busca("gasolina")
    with pytest.raises(KeyError, match="No existe"):
        c.busca("unicornio")


def test_api_de_la_canasta():
    api = TestClient(main.app)
    r = api.get("/api/canasta?canasta=canasta_basica&horizonte=periodo&periodo=2026-11").json()
    assert (r["periodo"], r["contra"], len(r["productos"])) == ("2026-11", "2026-10", 84) and r["fuente"] and r["url"].startswith("https://www.inegi")
    assert [f["incidencia"] for f in r["productos"]] == sorted((f["incidencia"] for f in r["productos"]), reverse=True)
    lineas = api.get("/api/canasta?formato=csv").text.splitlines()
    assert len(lineas) == 293 and lineas[0].startswith("periodo,contra,clave,producto")
    assert api.get("/api/canasta/periodos").json() == c.periodos()
    h = api.get("/api/canasta/jitomate").json()
    assert h["datos"][0]["periodo"] == "2015-01" and h["datos"][0]["variacion_anual"] is None and h["datos"][-1]["incidencia_anual"] is not None
    assert api.get("/api/canasta/070?formato=csv").text.startswith("clave,producto,periodo,indice")
    assert [api.get(f"/api/canasta{x}").status_code for x in ("?periodo=1990-01", "?periodo=ayer", "/unicornio", "?canasta=otra")] == [404, 404, 404, 422]


def test_conector_de_productos():
    r = main.productos(limite=5)
    assert len(r["productos"]) == 5 and abs(r["productos"][0]["incidencia"]) >= abs(r["productos"][4]["incidencia"]) and len(r["componentes"]) == 9
    assert main.productos(producto="huevo")["producto"] == "Huevo"


# ---------------------------------------------------------------- con red
@pytest.mark.red
def test_inegi_conserva_los_292_productos():
    for frec in c.CUADROS:
        assert len(c._estructura(frec)) == 293
