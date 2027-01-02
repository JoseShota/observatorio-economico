"""Lo que la página y la API leen de pronosticos/. Los sellos de estas pruebas son inventados y viven en una carpeta temporal."""
import json
import shutil

import pytest
from fastapi.testclient import TestClient

from app import main, panel as p, pronosticos as l, variables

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
    for a in ("calificaciones.json", "historico.csv", "variables.json", "historico_dolar.csv", "historico_banxico.csv", "historico_pib.csv", "historico_igae.csv"):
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


def test_un_modelo_que_llega_despues_no_entra_en_el_promedio(carpeta):
    """Pasó en diciembre de 2026: el promedio se guardó con dos modelos y los otros se sellaron después."""
    for r, v in (("promedio", .5), ("encuesta", .4), ("mismo_mes", .45), ("estacional", .52), ("componentes", .48)):
        _sella(carpeta, "2099-01", "encuesta", r, v, "2099-01-21T00:00:00+00:00", dato_desde="2099-02-07")
    _sella(carpeta, "2099-01", "encuesta", "factores", .9, "2099-01-23T00:00:00+00:00", dato_desde="2099-02-07")
    g = _mes()["sellados"][0]
    assert g["promedia"] == ["estacional", "componentes"] and g["sellado"].startswith("2099-01-21")
    s = _pagina()
    dentro, luego = s.split("Los dos modelos que promediamos")[1].split("Un modelo que guardamos después")
    assert "Estacional" in dentro and "Por componentes" in dentro and "Factores" not in dentro and "Factores" in luego.split("</details>")[0]
    assert "Se selló el 23 de enero de 2099 y no entra en nuestro pronóstico" in luego and "Sellado el 21 de enero de 2099" in s


def test_el_promedio_sellado_sale_de_los_modelos_que_dice():
    """Con los sellos de verdad: el pronóstico oficial es el promedio simple de los modelos que la página enseña como suyos."""
    vistos = 0
    for o in l.consulta(p.panel())["objetivos"] + variables.consulta()["objetivos"]:
        for g in o["sellados"]:
            v = {f["rival"]: f["valor"] for f in g["pronosticos"]}
            if l.OFICIAL in v:
                partes = [v[l.OFICIAL], *(v[r] for r in g["promedia"])]
                for oficial, *modelos in zip(*(x.values() if isinstance(x, dict) else [x] for x in partes)):
                    assert sum(modelos) / len(modelos) == pytest.approx(oficial, abs=2e-4), (o["id"], g["ronda"])
                vistos += 1
    assert vistos >= 2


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


# ---------------------------------------------------------------- la página: cada título sale de una regla y aquí se prueba con otros datos
from copy import deepcopy
import re

from app import pronosticos_html as h


def _f(rival, v, b50=None, b80=None):
    return dict(rival=rival, nombre=rival, valor=v, bandas=b80 and {"50": b50 or b80, "80": b80}, archivo="https://x/a", corrida="https://x/c")


def _g(*pronosticos, periodo="2099-01", observado=None, momento="encuesta", hasta="2098-12-q2"):
    return dict(ronda="2099-01", momento=momento, periodo=periodo, sellado="2099-01-20T00:00:00+00:00", dato_desde="2099-02-07", observado=observado, datos_hasta=hasta, pronosticos=list(pronosticos))


MES, SIG, ANUAL = ({"id": i, "meses_adelante": n, "regla": r, "serie": s} for i, n, r, s in
                   (("inflacion_mes", 0, "mismo_mes", "mx_inflacion_mes"), ("inflacion_mes_siguiente", 1, "mismo_mes", "mx_inflacion_mes"), ("inflacion_12m", 12, "sin_cambio", "mx_inflacion")))


def _limpio(s):
    return s.replace("\u00a0", " ")


@pytest.mark.parametrize("o, valor, observado, periodo, dice", [
    (MES, .456, None, "2099-01", "Esperamos que los precios suban 0.46 % en enero"),
    (MES, -.12, None, "2099-05", "Esperamos que los precios bajen 0.12 % en mayo"),
    (MES, .004, None, "2099-01", "Esperamos que los precios casi no cambien en enero"),
    (MES, .456, .83, "2099-01", "Esperábamos 0.46 % en enero y fue 0.83 %"),
    (ANUAL, 4.888, None, "2100-01", "Esperamos una inflación de 4.89 % en enero de 2100"),
    (ANUAL, 4.888, 3.1, "2100-01", "Esperábamos 4.89 % en enero de 2100 y fue 3.10 %")])
def test_la_primera_oracion_dice_el_pronostico(o, valor, observado, periodo, dice):
    assert _limpio(h._frase(o, _g(_f("promedio", valor), periodo=periodo, observado=observado))) == dice


def test_la_distancia_con_la_encuesta_usa_las_cifras_que_se_ven():
    con = lambda a, b: h._contra_encuesta(_g(_f("promedio", a), _f("encuesta", b)))
    assert con(4.8877, 3.87) == "1.02 puntos más que la encuesta"
    assert con(3.5, 3.87) == "0.37 puntos menos que la encuesta"
    assert con(3.871, 3.87) == "lo mismo que la encuesta"
    assert h._contra_encuesta(_g(_f("promedio", 4.))) == ""


@pytest.mark.parametrize("valor, regla, ultimo, dice", [
    (.46, .42, .78, "Menos inflación que en diciembre y parecida a la de un enero promedio"),
    (.46, .20, .30, "Más inflación que en diciembre y mayor que la de un enero promedio"),
    (.46, .90, .46, "La misma inflación que en diciembre y menor que la de un enero promedio")])
def test_el_titulo_de_la_grafica_compara_con_el_ultimo_mes_y_con_uno_promedio(valor, regla, ultimo, dice):
    g = _g(_f("promedio", valor, [valor - .05, valor + .05], [valor - .1, valor + .1]), _f("mismo_mes", regla))
    assert h._titulo_dibujo(MES, g, [("2098-11", .1), ("2098-12", ultimo)]) == dice


def test_el_titulo_de_la_grafica_anual_dice_el_rango():
    dice = lambda v: h._titulo_dibujo(ANUAL, _g(_f("promedio", v)), [("2098-11", 3.), ("2098-12", 3.88)])
    assert dice(4.89) == "Más inflación que en diciembre, arriba del rango de Banxico" and dice(3.2) == "Menos inflación que en diciembre, dentro del rango de Banxico"
    assert h._titulo_dibujo(ANUAL, _g(_f("promedio", 4.), observado=3.5), [("2098-12", 3.88), ("2099-01", 3.5)]) == "Menos inflación que en diciembre"


@pytest.fixture
def quincena(monkeypatch):
    """La primera quincena de enero de 2099 subió lo que diga la prueba; antes, tantos meses parecidos, de los que tantos terminaron del mismo lado."""
    def pon(x, parecidos=0, igual=0):
        filas = [dict(competidor="promedio", periodo=f"{2020 + i}-01", pronostico=.4, banda80_baja=.2, banda80_alta=.6, observado=(.9 if x > .6 else .1) if i < igual else .4, error=0) for i in range(parecidos)]
        monkeypatch.setattr(h.carta, "_quincenas", lambda id, n: {"2099-01-q1": x} | {f["periodo"] + "-q1": x for f in filas})
        monkeypatch.setattr(h.lab, "historia", lambda *a: filas)
        return dict(series=[dict(id="mx_inflacion_q", datos=[["2099-01-q1", 4.]])])
    return pon


def test_avisa_si_ya_salio_una_quincena_que_no_uso(quincena):
    g = _g(_f("promedio", .4, [.3, .5], [.2, .6]))
    assert _limpio(h._quincena(MES, g, quincena(.31))) == "El pronóstico no usa la primera quincena de enero, que salió después de su fecha de corte. En ella, los precios subieron 0.31 %."
    s = _limpio(h._quincena(MES, g, quincena(1.02, 5, 5)))
    assert "más de lo que nuestra banda daba a todo el mes" in s and "quede arriba de la banda" in s and "las cinco veces que pasó algo parecido desde 2020" in s
    assert "nueve de las diez veces" in h._quincena(MES, g, quincena(1.02, 10, 9))
    s = _limpio(h._quincena(MES, g, quincena(-.3, 4, 4)))
    assert "los precios bajaron 0.30 %, menos de lo que" in s and "quede abajo de la banda" in s
    assert "probable" not in h._quincena(MES, g, quincena(1.02, 10, 7))  # siete de diez no alcanza para decirlo
    assert "probable" not in h._quincena(MES, g, quincena(1.02, 2, 2))  # ni dos veces, aunque sean todas


def test_no_avisa_de_una_quincena_que_no_hace_falta(quincena):
    panel, bandas = quincena(1.02, 5, 5), ([.3, .5], [.2, .6])
    assert h._quincena(MES, _g(_f("promedio", .4, *bandas), hasta="2099-01-q1"), panel) == ""  # ya la conocía
    assert h._quincena(MES, _g(_f("promedio", .4, *bandas), observado=.8), panel) == ""  # ya salió el dato
    assert h._quincena(MES, _g(_f("promedio", .4, *bandas), periodo="2099-03"), panel) == ""  # todavía no sale
    s = h._quincena(ANUAL, _g(_f("promedio", 4., *bandas), periodo="2100-01"), panel)
    assert s == "El pronóstico no usa la primera quincena de enero, que salió después de su fecha de corte."  # a 12 meses no se compara con la banda


def test_dice_si_fallamos_casi_siempre_del_mismo_lado():
    filas = lambda arriba, abajo: [dict(pronostico=2, observado=1)] * arriba + [dict(pronostico=1, observado=2)] * abajo
    assert h._cargado(filas(23, 1)) == "en 23 de los últimos 24 meses esperábamos más inflación de la que hubo"
    assert h._cargado(filas(6, 18)) == "en 18 de los últimos 24 meses esperábamos menos inflación de la que hubo"
    assert h._cargado(filas(17, 7)) is None


def _con(encuesta, regla):
    """Un historial donde el promedio gana (1), pierde (−1) o no se distingue (0) de la encuesta y de la regla simple."""
    def c(contra, v):
        return dict(rival="promedio", contra=contra, distinguible=bool(v), menor_error="promedio" if v > 0 else contra)
    return dict(regla="r", historial=[dict(momento="encuesta", muestra="todo", comparaciones=[c("encuesta", encuesta), c("r", regla)])])


@pytest.mark.parametrize("casos, dice", [
    ([(0, 1)] * 3, "No nos distinguimos de la encuesta de Banxico y le ganamos a una regla simple"),
    ([(0, 0)] * 3, "No nos distinguimos de la encuesta de Banxico, y tampoco le ganamos a una regla simple"),
    ([(1, 1)] * 3, "Nos equivocamos menos que la encuesta de Banxico y le ganamos a una regla simple"),
    ([(-1, 1)] * 3, "Nos equivocamos más que la encuesta de Banxico y le ganamos a una regla simple"),
    ([(1, 1), (0, 1), (-1, 0)], "Frente a la encuesta de Banxico, depende del plazo. A una regla simple le ganamos en dos de tres plazos"),
    ([(0, 1), (0, 0), (0, -1)], "No nos distinguimos de la encuesta de Banxico. A una regla simple le ganamos en uno de tres plazos")])
def test_el_titulo_del_historial_sale_de_las_comparaciones(casos, dice):
    assert h._balance([_con(*c) for c in casos]) == dice


def test_el_dictamen_de_un_plazo():
    d = lambda e, r: h._dictamen(_con(e, r)["historial"][0], "r")
    assert d(0, 1) == "No nos distinguimos de la encuesta. Le ganamos a la regla simple."
    assert d(-1, 0) == "Perdemos contra la encuesta. No nos distinguimos de la regla simple."
    assert h._dictamen(dict(comparaciones=[]), "r") == ""


def test_como_le_va_a_un_modelo_sale_de_sus_calificaciones():
    reales = l.calificaciones()["objetivos"]
    otros = deepcopy(reales)
    for o in otros:
        x = h._muestra(o)
        x["rivales"]["estacional"]["recm"] = 9.
        for c in x["comparaciones"]:
            if c["rival"] == "estacional":
                c |= dict(distinguible=True, menor_error=c["contra"])
    s = h._le_va("estacional", otros)
    assert "9.00 en el mes en curso" in s and "el que más se equivoca en el mes en curso, en el siguiente y a 12 meses" in s
    assert "No le gana a la regla simple" in s and "Pierde contra la encuesta" in s and s != h._le_va("estacional", reales)


def _pagina(panel=None):
    return _limpio(h.pagina(panel or p.panel()))


def test_la_pagina_abre_con_la_apuesta_y_su_banda(carpeta):
    for r, v in (("promedio", .5), ("encuesta", .4), ("mismo_mes", .45), ("estacional", .52)):
        _sella(carpeta, "2099-01", "encuesta", r, v, "2099-01-21T00:00:00+00:00", dato_desde="2099-02-07")
    s = _pagina()
    assert s.count("<h1") == 1 and "<h1>Esperamos que los precios suban 0.50 % en enero</h1>" in s
    assert "entre 0.30 y 0.70 %" in s and "Se sabrá el 7 de febrero de 2099" in s and 'class="hueco"' in s
    assert "Todavía no hay resultados: el primero se sabrá el 7 de febrero de 2099" in s and 'class="sellos"' not in s  # lo único sellado ya está arriba
    assert "«mes siguiente y a 12 meses» todavía no hay" in s


def test_la_pagina_sin_sellos_no_inventa_una_apuesta(carpeta):
    s = _pagina()
    assert "<h1>Pronósticos de inflación</h1>" in s and "Todavía no hay un pronóstico guardado antes de su dato" in s
    assert 'class="hueco"' not in s and 'id="historial"' in s


def test_la_pagina_califica_lo_que_ya_se_sabe(carpeta):
    panel = p.panel()
    datos = next(x for x in panel["series"] if x["id"] == "mx_inflacion_mes")["datos"][-2:]
    for (periodo, valor), lejos in zip(datos, (0, 5)):
        _sella(carpeta, periodo, "encuesta", "promedio", valor + lejos, "2026-12-01T00:00:00+00:00")
    s = _pagina(panel)
    assert f"y fue {datos[-1][1]:.2f} %</h1>" in s and "abajo de nuestra banda" in s and "Fallamos por 5.00 puntos" in s and "Se sabrá" not in s.split("</h1>")[1].split("<section")[0]
    assert "1 de 2 resultados cayó dentro de nuestra banda" in s
    filas = re.findall(r"<tr><td class=\"que\">.*?</tr>", s)
    assert len(filas) == 2 and "abajo de la banda" in filas[0] and "dentro de la banda" in filas[1] and filas[0].count("—") == 2  # sin encuesta ni regla, un guion


def test_los_titulos_de_lo_sellado(carpeta):
    def titulo(*observados):
        gs = [_g(_f("promedio", .5, [.4, .6], [.3, .7]), periodo="2099-01", observado=x) for x in observados]
        return re.search("<h2>(.*?)</h2>", h._sellados([MES | dict(sellados=gs)], 1)).group(1)
    assert titulo(None) == "Todavía no hay resultados: el primero se sabrá el 7 de febrero de 2099"
    assert titulo(.5) == "El primer resultado quedó dentro de nuestra banda" and titulo(.9, None) == "El primer resultado quedó arriba de nuestra banda"
    assert titulo(.5, .6, .1) == "2 de 3 resultados cayeron dentro de nuestra banda" and titulo(.9, .1) == "Ninguno de los 2 resultados cayó dentro de nuestra banda"


def test_todo_el_historial_se_lee_sin_javascript():
    s = _pagina()
    casos = re.findall(r'<div class="caso" data-objetivo="(\w+)" data-momento="(\w+)"( hidden)?>', s)
    assert len(casos) == 6 and sum(not x[2] for x in casos) == 1
    assert ".caso[hidden],.califica[hidden]{display:revert!important}" in s
    for o in l.calificaciones()["objetivos"]:
        for x in o["historial"]:
            if x["n"]:
                assert f"<b>{x['rivales']['promedio']['recm']:.3f}</b>" in s


def test_lo_que_viene_de_un_archivo_no_se_vuelve_codigo(carpeta):
    _sella(carpeta, "2099-01", "encuesta", "promedio", .5, "2099-01-21T00:00:00+00:00", corrida='"><script>alert(1)</script>')
    for r in ("<b>raro</b>", "otro"):
        _sella(carpeta, "2099-01", "encuesta", r.replace("/", "_"), .5, "2099-01-21T00:00:00+00:00")
    s = _pagina()
    assert "<script>alert" not in s and "<b>raro" not in s


def test_cada_modelo_tiene_su_nombre_y_su_ficha():
    """Un modelo nuevo en las calificaciones necesita su nombre corto, y su ficha si no es la encuesta ni una regla."""
    for o in l.calificaciones()["objetivos"]:
        assert set(o["rivales"]) <= set(h.CORTO) and set(o["rivales"]) - {"promedio", "encuesta", "mismo_mes", "sin_cambio"} <= set(h.FICHAS)
        assert o["regla"] in h.REGLA and o["meses_adelante"] in h.PLAZO
