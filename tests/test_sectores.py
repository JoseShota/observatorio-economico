"""El PIB por sector, el empleo del IMSS, el crédito, la inversión extranjera y las finanzas públicas: que cada cuenta dé lo que publica el organismo y que cada título cambie con los datos.

tests/sie_2026-12-29.json es una copia textual de lo que daban ese día el SIE de Banxico y los archivos abiertos de INEGI. Con ella las cuentas se repiten sin red.
"""
import copy, datetime as dt, json, re
from html import unescape
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import catalogo as c, compartir, datos, fuentes as f, imss, main, panel as p, revisiones, sectores_html as h, transforma as t

CRUDO = json.loads((Path(__file__).parent / "sie_2026-12-29.json").read_text())


def llano(x):
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", x)).replace(h.N, " ").split())


@pytest.fixture(autouse=True)
def sin_red(monkeypatch):
    monkeypatch.setattr(f, "banxico", CRUDO["sie"].__getitem__)
    monkeypatch.setattr(f, "banxico_varias", lambda series: {s: CRUDO["sie"][s] for s in series})
    monkeypatch.setattr(f, "inegi", CRUDO["inegi"].__getitem__)


@pytest.fixture
def X():
    return c.sectores()


@pytest.fixture
def copia(X):
    return json.loads(revisiones.SEMILLA.read_text()) | dict(sectores=X)


@pytest.fixture
def api(monkeypatch, copia):
    monkeypatch.setattr(p, "_panel", copia)
    monkeypatch.setattr(p, "vencido", lambda: False)
    return TestClient(main.app)


def serie(id):
    """La serie como la calcula el catálogo, con el primero de sus orígenes."""
    return next(s for s in c.SERIES if s["id"] == id)["origenes"][0]["leer"]()


# ---------------------------------------------------------------- las cuentas, contra lo publicado
# INEGI, boletín 699/26 del 23 de noviembre de 2026, cuadro 2: cambio en un año del tercer trimestre de 2026, cifras originales.
BOLETIN = {"campo": 2.1, "mineria": -0.3, "energia": 2.1, "construccion": 7.0, "fabricas": 1.9, "mayoreo": 12.0, "menudeo": 3.7, "transportes": 2.8, "medios": 3.0, "bancos": 2.3, "inmuebles": 0.9, "profesionales": -0.8,
           "corporativos": 1.5, "apoyo": -1.7, "educacion": 0.2, "salud": 3.1, "recreacion": 4.4, "hoteles": -2.2, "otros": 5.0, "gobierno": 3.6}


def test_cada_sector_cambia_lo_que_dice_inegi(X):
    R = h.cuenta(X, "2026-Q3")
    assert round(R["pib"], 1) == 3.3 and R["contra"] == "2025-Q3"
    assert {x["id"]: round(x["cambio"], 1) for x in R["sectores"] if x["grupo"]} == BOLETIN


def test_los_puntos_suman_el_pib_en_todos_los_trimestres(X):
    for q in X["periodos"][4:]:
        R = h.cuenta(X, q)
        assert len(R["sectores"]) == 21 and sum(x["puntos"] for x in R["sectores"]) == pytest.approx(R["pib"], abs=.002) and sum(x["peso"] for x in R["sectores"]) == pytest.approx(100, abs=.002), q


def test_las_tres_partes_del_pib():
    """Mismo boletín, cuadro 1: cambio en un año con cifras desestacionalizadas."""
    assert [round(serie(f"mx_pib_{x}")["2026-Q3"], 1) for x in ("primarias", "secundarias", "terciarias")] == [1.5, 2.7, 3.6]


def test_la_construccion_es_la_del_boletin():
    """INEGI, boletín 793/26 del 11 de diciembre de 2026, actividad industrial de octubre: 10.6 % en un año, desestacionalizado."""
    assert round(serie("mx_construccion")["2026-10"], 1) == 10.6


def test_el_credito_es_el_que_publica_banxico():
    """Banxico, Agregados Monetarios y Actividad Financiera en Octubre de 2026, del 30 de noviembre: cambio real en un año del crédito vigente de la banca comercial."""
    assert {x: round(serie(i)["2026-10"], 1) for x, i in dict(total="mx_credito", consumo="mx_credito_consumo", vivienda="mx_credito_vivienda", empresas="mx_credito_empresas").items()} == dict(total=5.5, consumo=8.0, vivienda=.9, empresas=5.2)


def test_la_inversion_extranjera_suma_lo_publicado():
    """Secretaría de Economía: 43,090 millones de dólares de enero a septiembre de 2026. La serie del sitio suma cuatro trimestres."""
    d = t.trimestral(CRUDO["sie"][c.IED["total"]])
    assert round(sum(d[f"2026-Q{i}"] for i in (1, 2, 3))) == 43090
    assert serie("mx_ied")["2026-Q3"] == pytest.approx((43090 + d["2025-Q4"]) / 1000, abs=.001) and serie("mx_ied_nueva")["2026-Q3"] < serie("mx_ied")["2026-Q3"]


# Hacienda, Criterios Generales de Política Económica 2027, finanzas públicas como % del PIB, de 2020 a 2024. El año de 2025 no se compara: después de ese documento INEGI corrigió hacia arriba el PIB.
CRITERIOS = dict(mx_balance=[-2.7, -2.9, -3.2, -3.4, -5.0], mx_ingresos=[22.2, 22.3, 22.4, 22.1, 22.3], mx_tributarios=[13.9, 13.4, 12.9, 14.2, 14.7], mx_gasto=[24.9, 25.2, 25.6, 25.5, 27.3], mx_intereses=[2.8, 2.6, 2.8, 3.3, 3.4],
                 mx_balance_primario=[.1, -.3, -.5, -.1, -1.6])


@pytest.mark.parametrize("id", CRITERIOS)
def test_las_finanzas_publicas_son_las_de_hacienda(id):
    d = serie(id)
    for anio, v in zip(range(2020, 2025), CRITERIOS[id]):
        assert d[f"{anio}-12"] == pytest.approx(v, abs=.1), (id, anio)


def test_el_balance_es_ingresos_menos_gasto():
    b, i, g = serie("mx_balance"), serie("mx_ingresos"), serie("mx_gasto")
    assert all(b[q] == pytest.approx(i[q] - g[q], abs=.001) for q in b) and len(b) > 40


# ---------------------------------------------------------------- las piezas de la cuenta
def test_lo_acumulado_se_reparte_por_mes_y_un_hueco_se_queda():
    assert t.desacumula({"2025-11": 90., "2025-12": 100., "2026-01": 5., "2026-02": 12.}) == {"2025-12": 10., "2026-01": 5., "2026-02": 7.}
    assert t.desacumula({"2026-01": 5., "2026-03": 20.}) == {"2026-01": 5.}
    assert t.trimestral({"2026-01-01": 1., "2026-07-01": 3., "2026-12-31": 4.}) == {"2026-Q1": 1., "2026-Q3": 3., "2026-Q4": 4.}


def test_la_parte_del_pib_usa_cuatro_trimestres_completos():
    pib = {f"2025-Q{i}": 100. * i for i in (1, 2, 3, 4)} | {"2026-Q1": 500.}
    d = t.en_pib({"2025-11": 25., "2025-12": 25., "2026-02": 25., "2026-03": 35., "2026-05": 35., "2026-06": 35., "2026-09": 35.}, pib)
    assert d == {"2025-12": 10., "2026-02": 10., "2026-03": 10., "2026-05": 10., "2026-06": 10.}  # en noviembre falta un trimestre anterior; en septiembre, el más nuevo salió hace dos


def test_varias_series_se_piden_de_veinte_en_veinte(monkeypatch):
    monkeypatch.undo()
    pedidas = []

    def traer(fuente, url, cabeceras=None):
        ids = url.split("/series/")[1].split("/")[0].split(",")
        pedidas.append(ids)
        return json.dumps(dict(bmx=dict(series=[dict(idSerie=i, datos=[dict(fecha="01/07/2026", dato="1,234.5"), dict(fecha="01/10/2026", dato="N/E")]) for i in reversed(ids)])))
    monkeypatch.setattr(f, "_traer", traer)
    monkeypatch.setenv("BANXICO_TOKEN", "a" * 64)
    ids = [f"SR{i}" for i in range(22)]
    assert f.banxico_varias(ids) == {i: {"2026-07-01": 1234.5} for i in ids} and [len(x) for x in pedidas] == [20, 2]


def test_sin_clave_no_hay_sectores_y_la_pagina_lo_dice(monkeypatch, copia):
    def sin(series):
        raise f.SinClave("falta")
    monkeypatch.setattr(f, "banxico_varias", sin)
    assert c.sectores() is None
    assert "llegan en cuanto responde el servidor" in h.pagina(copia | dict(sectores=None)) and h.resumen(copia | dict(sectores=None)) == ""


# ---------------------------------------------------------------- el informe del IMSS
# Cuatro renglones del cuadro A.5 de noviembre de 2026, como los entrega pypdf, y uno del informe de julio de 2021, que repite el año.
CUADRO = """Cuadro A.5.: Puestos de Trabajo Asegurado por Tipo de Empleo
Ago-26 22,798,473 19,860,128 2,782,460 155,885 22,831,434 19,872,145 2,773,526 200,290
Sep-26 22,927,276 19,967,281 2,796,528 163,467 22,870,123 19,915,506 2,771,540 196,543
Oct-26 23,088,353 20,043,824 2,860,094 184,435 22,909,910 19,902,451 2,786,600 205,415
Nov-26 23,246,917 20,178,020 2,874,197 194,700 22,978,015 19,989,007 2,784,270 202,378
"""


def renglones(n):
    nombres = "Ene Feb Mar Abr May Jun Jul Ago Sep Oct Nov Dic".split()
    return "".join(f"{nombres[i % 12]}-{24 + i // 12} 1,{i:03d} 1,{i:03d} 0 0 1 1 0 0 \n" for i in range(n))


def test_lee_el_cuadro_del_imss():
    d = imss.lee(renglones(31) + CUADRO)
    assert len(d) == 35 and d["2026-11"] == 23246917 and d["2024-01"] == 1000
    with pytest.raises(ValueError, match="no suma"):
        imss.lee(renglones(31) + CUADRO.replace("20,178,020", "20,178,120"))
    with pytest.raises(ValueError, match="le falta un mes"):
        imss.lee(renglones(30) + CUADRO)
    with pytest.raises(ValueError, match="no encontré"):
        imss.lee(CUADRO)
    assert imss.lee(renglones(12).replace("Jul-24 1,006", "Jul-24 \n-24 1,006"))["2024-07"] == 1006


def test_encuentra_los_informes_del_imss():
    a = '<li><a href="/sites/all/statics/pdf/informes/afiliacion/2026/11_Nota_Indicadores_HCT_2026-11-30.pdf" target=" _blank ">Informe</a></li><a href="/otra/cosa_2026-10-31.pdf">'
    assert imss.informes(a) == {"2026-11": "https://www.imss.gob.mx/sites/all/statics/pdf/informes/afiliacion/2026/11_Nota_Indicadores_HCT_2026-11-30.pdf"}


def test_los_puestos_guardados_son_los_del_informe():
    """IMSS, noviembre de 2026: 23,246,917 puestos, 409,149 más que un año antes, 1.8 %."""
    d = imss.guardado()["puestos"]
    assert d["2026-11"] == 23246917 and d["2026-11"] - d["2025-11"] == 409149 and round((d["2026-11"] / d["2025-11"] - 1) * 100, 1) == 1.8
    assert min(d) == "2010-01" and all(t.corre(q, 1) in d for q in sorted(d)[1:])


def test_un_informe_que_no_abre_no_borra_lo_guardado(monkeypatch, tmp_path):
    ruta, salida = tmp_path / "imss.json", tmp_path / "salida"
    ruta.write_text(imss.RUTA.read_text())
    monkeypatch.setattr(imss, "RUTA", ruta)
    monkeypatch.setenv("GITHUB_OUTPUT", str(salida))
    monkeypatch.setattr("sys.argv", ["imss"])

    def falla(*x, **y):
        raise imss.httpx.ConnectError("sin red")
    monkeypatch.setattr(imss.httpx, "get", falla)
    imss.main()
    assert ruta.read_text() == (Path(__file__).parent.parent / "datos" / "imss.json").read_text() and "avisos=IMSS: ConnectError: sin red" in salida.read_text()


@pytest.mark.parametrize("pagina, dia, avisa", [
    ('<html><title></title><script src="/_Incapsula_Resource?SWJIYLWA=1"></script></html>', dt.date(2026, 12, 29), None),  # ya está el informe de noviembre y el de diciembre todavía no toca
    ('<html><title></title><script src="/_Incapsula_Resource?SWJIYLWA=1"></script></html>', dt.date(2027, 1, 20), "el sitio no dejó leer: contestó 200 con"),
    ("<html><title>Informes</title><p>Nueva sección</p></html>", dt.date(2026, 12, 29), "la lista de informes cambió: contestó 200 con 56 letras y el título «Informes»")])
def test_si_el_imss_no_ensena_su_lista_solo_se_avisa_cuando_ya_falta_un_dato(monkeypatch, tmp_path, pagina, dia, avisa):
    ruta, salida = tmp_path / "imss.json", tmp_path / "salida"
    ruta.write_text(json.dumps(dict(informe="x", puestos={"2026-11": 23246917})))
    monkeypatch.setattr(imss, "RUTA", ruta)
    monkeypatch.setattr(imss, "hoy", lambda: dia)
    monkeypatch.setenv("GITHUB_OUTPUT", str(salida))
    monkeypatch.setattr("sys.argv", ["imss"])
    monkeypatch.setattr(imss.httpx, "get", lambda url, **y: imss.httpx.Response(200, text=pagina, request=imss.httpx.Request("GET", url)))
    imss.main()
    dice = salida.read_text().strip().removeprefix("avisos=")
    assert (avisa in dice if avisa else not dice) and "2026-11" in ruta.read_text()


# ---------------------------------------------------------------- los títulos cambian con los datos
def con(R, pib=None, **puntos):
    """La cuenta con otros puntos y otro PIB."""
    R = copy.deepcopy(R) | ({} if pib is None else dict(pib=pib))
    for x in R["sectores"]:
        x["puntos"] = puntos.get(x["id"], x["puntos"])
    R["sectores"].sort(key=lambda x: -x["puntos"])
    return R


def test_titulo_del_pib_por_sector(X):
    R, f_ = h.cuenta(X, "2026-Q3"), lambda *a, **k: h.titulo(con(*a, **k)).replace(h.N, " ")
    assert f_(R) == "El comercio al por mayor pone 1.2 de los 3.3 puntos que creció el PIB"
    assert f_(R, fabricas=2) == "Las fábricas ponen 2.0 de los 3.3 puntos que creció el PIB" and "El comercio" not in f_(R, mineria=3)
    assert f_(R, .5) == "El comercio al por mayor empuja el PIB 1.2 puntos, y otros sectores lo frenan"
    assert f_(R, -.8, construccion=-.9) == "La construcción le quita 0.9 puntos al PIB, que cae 0.8 %" and "La economía produce lo mismo que hace un año" in f_(R, .04)
    assert f_(R, -.8, **{x["id"]: 1 for x in R["sectores"]}) == "La economía produce 0.8 % menos que hace un año"  # ninguno explica la caída
    assert f_(R, impuestos=3) == f_(R)  # los impuestos no son un sector
    assert h.titulo(h.cuenta(X, "2020-Q2")).replace(h.N, " ") == "Las fábricas le quitan 5.4 puntos al PIB, que cae 20.3 %"


def test_relato_del_pib_por_sector(X):
    f_ = lambda q: h.relato(h.cuenta(X, q)).replace(h.N, " ")
    assert f_("2026-Q3") == "El PIB creció 3.3 % en un año. De los 20 sectores, crecieron 16 y cayeron 4. Los servicios sumaron 2.3 puntos, la industria 0.8 y el campo 0.07."
    assert f_("2020-Q2") == "El PIB cayó 20.3 % en un año. De los 20 sectores, crecieron 2 y cayeron 18. Los servicios restaron 10.8 puntos, la industria 7.8 y el campo 0.04."
    assert "Los servicios sumaron" in f_("2025-Q2") and "La industria restó" in f_("2025-Q2")
    assert "El PIB no cambió en un año." in h.relato(con(h.cuenta(X, "2026-Q3"), .01))


def test_titulo_de_un_sector_y_de_los_tres_grupos(X):
    R = h.cuenta(X, "2026-Q3")
    f_ = lambda id, v: h.titulo_sector(next(x for x in R["sectores"] if x["id"] == id) | dict(cambio=v), R).replace(h.N, " ")
    assert f_("mayoreo", 12.04) == "El comercio al por mayor produce 12.0 % más que hace un año" and f_("hoteles", -2.2) == "Los hoteles y restaurantes producen 2.2 % menos que hace un año"
    assert f_("campo", .04) == "El campo produce lo mismo que hace un año" and f_("impuestos", 3.2) == "Los impuestos a los productos suben 3.2 % frente a hace un año"
    g = lambda **v: h.titulo_grupos([(n, [["2026-Q3", 100 + v[k]]]) for k, n in (("s", "los servicios"), ("i", "la industria"), ("c", "el campo"))]).replace(h.N, " ")
    assert g(s=10.4, i=1.6, c=8.2) == "Desde 2018, los servicios crecieron 10.4 %, el campo creció 8.2 % y la industria creció 1.6 %"
    assert g(s=0, i=-1, c=2) == "Desde 2018, el campo creció 2.0 %, los servicios están igual y la industria cayó 1.0 %"


# ---------------------------------------------------------------- la página, la API y la imagen
def test_la_pagina_de_sectores(api, X):
    x = api.get("/sectores").text
    assert "De los 20 sectores, crecieron 16" in llano(x) and x.count("data-elige aria-current") == 1 and x.count('class="riel"') == 21 + 2  # los dos encabezados
    assert re.search(r"<h1>(.*?)</h1>", x)[1].replace(h.N, " ") == "El comercio al por mayor pone 1.2 de los 3.3 puntos que creció el PIB"
    x = llano(api.get("/sectores?sector=hoteles&periodo=2020-Q2").text)
    assert "Los hoteles y restaurantes producen 65.9 % menos que un año antes" in x and "Un año antes pesaba 2.5 % del PIB." in x and "Segundo trimestre de 2020, contra el mismo trimestre de 2019" in x
    assert "No encontré el sector «magia». Este es el que más mueve el PIB." in llano(api.get("/sectores?sector=magia").text) and "Este es el último trimestre." in llano(api.get("/sectores?periodo=1990-Q1").text)
    assert "<script>x" not in api.get("/sectores?sector=<script>x").text


def test_produccion_ensena_los_sectores(api):
    x = api.get("/produccion").text
    assert "/sectores?sector=mayoreo" in x and 'href="/sectores"' in x and "El comercio al por mayor pone 1.2 de los 3.3 puntos" in llano(x)


def test_la_api_de_sectores(api):
    x = api.get("/api/sectores?periodo=2026-Q3").json()
    assert x["periodo"] == "2026-Q3" and x["sectores"][0]["id"] == "mayoreo" and x["sectores"][0]["puntos"] == pytest.approx(1.18, abs=.01) and "originales" in x["nota"]
    filas = api.get("/api/sectores?formato=csv").text.strip().splitlines()
    assert len(filas) == 22 and "puntos" in filas[0]
    assert api.get("/api/sectores?periodo=1990-Q1").status_code == 404


def test_la_imagen_de_sectores_y_de_finanzas(copia):
    x = compartir.tarjeta("sectores", copia)
    assert x["titulo"] == h.titulo(h.cuenta(copia["sectores"])).replace(h.N, " ")
    v = next(s for s in copia["series"] if s["id"] == "mx_balance")["datos"]
    for ultimo, dice in ((-4.1, "El sector público gasta más de lo que recibe"), (.5, "El sector público recibe más de lo que gasta"), (.01, "El sector público gasta lo mismo que recibe")):
        v[-1][1] = ultimo
        assert compartir.tarjeta("finanzas", copia)["titulo"] == dice


def test_la_pagina_de_datos_no_inventa_cuando_respondio_el_imss(copia):
    """El archivo del IMSS llega al servidor con la fecha que le pone Vercel, de 2018: no es la hora de ninguna consulta."""
    copia["estado"]["fuentes"]["imss"] = dict(ok=True, consultado=1540000000.0, error=None)
    x = llano(datos.pagina(copia))
    assert "Puestos de trabajo registrados Leído de su informe, que se busca cada día" in x and "Respondió el 19 de octubre" not in x
