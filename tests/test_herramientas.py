"""Herramientas: que cada cuenta dé lo que publica la fuente y que cada título que afirma algo cambie cuando cambian los datos."""
import copy, datetime as dt, json, math, re
import xml.etree.ElementTree as ET
from html import unescape
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app import agenda, bolsillo, calor, camino, canasta, carta, compartir, controles, cruza, decisiones, efectos, estadistica as e, herramientas, indice, junta, main, panel as p, parecidos, renglones as r, revisiones, sitio, tablero, transforma as t, tuya

N = "\u00a0"
CORTE, HOY = "2026-12-q1", dt.date(2026, 12, 28)


@pytest.fixture(scope="module")
def copia():
    """Los datos como estaban el 28 de diciembre de 2026. Lo que esa copia no trae sale de la del sitio."""
    sitio_, fija = json.loads(revisiones.SEMILLA.read_text()), json.loads((Path(__file__).parent / "panel_2026-12-28.json").read_text())
    propias = {s["id"]: s for s in fija["series"]}
    return sitio_ | {k: v for k, v in fija.items() if v} | dict(series=[propias.get(s["id"], s) for s in sitio_["series"]])


@pytest.fixture(scope="module")
def S(copia):
    return r.series(copia)


@pytest.fixture(autouse=True)
def ese_dia(monkeypatch):
    """El INPC, el calendario y el reloj, detenidos en esa fecha: las cifras de estas pruebas no cambian con el dato de mañana."""
    q = {x: {k: v for k, v in indice.quincenas(x).items() if k <= CORTE} for x in ("inpc", "subyacente")}
    m = {x: indice.a_meses(v) for x, v in q.items()}
    guardado = decisiones.guardado()
    monkeypatch.setattr(indice, "quincenas", lambda nombre="inpc": q[nombre])
    monkeypatch.setattr(indice, "meses", lambda nombre="inpc": m[nombre])
    monkeypatch.setattr(carta, "hoy", lambda: HOY)
    monkeypatch.setattr(decisiones, "guardado", lambda: guardado | dict(banxico=[x for x in guardado["banxico"] if x["fecha"] <= HOY.isoformat()], neutral=[x for x in guardado["neutral"] if x["desde"] <= HOY.isoformat()]))
    P = [x for x in decisiones.pronosticos() if x["fecha"] <= HOY.isoformat()]
    monkeypatch.setattr(decisiones, "pronosticos", lambda: P)
    actual = tuya.precios
    monkeypatch.setattr(tuya, "precios", lambda periodo=None: actual(periodo or CORTE))


@pytest.fixture
def api(monkeypatch, copia):
    monkeypatch.setattr(p, "_panel", copia)
    monkeypatch.setattr(p, "vencido", lambda: False)
    return TestClient(main.app)


def con(copia, **datos):
    x = copy.deepcopy(copia)
    for s in x["series"]:
        if s["id"] in datos:
            s["datos"] = datos[s["id"]]
    return x


def llano(h):
    return unescape(re.sub(r"<[^>]+>", " ", h)).replace(N, " ")


def meses(valores, fin="2026-11"):
    return [[t.corre(fin, len(valores) - 1 - i), float(v)] for i, v in enumerate(valores)]


# ---------------------------------------------------------------- el índice, contra lo que publica INEGI
def test_el_indice_da_la_inflacion_que_publica_inegi(S):
    for id, serie, d in (("mx_inflacion_q", "inpc", indice.quincenas()), ("mx_inflacion", "inpc", indice.meses()), ("mx_subyacente", "subyacente", indice.meses("subyacente"))):
        a, oficial = indice.anual(d), dict(map(tuple, S[id]["datos"]))
        comunes = [x for x in a if x in oficial]
        assert len(comunes) > 280 and max(abs(a[x] - oficial[x]) for x in comunes) < .011, id
    assert round(indice.anual(indice.quincenas())[CORTE], 2) == 4.68 and round(indice.anual(indice.meses())["2026-11"], 2) == 3.88  # boletines de INEGI


def test_el_trimestre_es_el_que_usa_banxico():
    """Cada cuadro de Banxico trae también los trimestres que ya pasaron: son lo observado y tienen que ser los nuestros."""
    a, vistos = indice.anual(indice.a_trimestres(indice.meses())), 0
    for x in decisiones.pronosticos():
        for q, v in x["inflacion"].items():
            if q < indice.trimestre(x["fecha"]) and q in a:
                assert abs(a[q] - v) <= .051 + 1e-9, (x["fecha"], q)
                vistos += 1
    assert vistos > 40


# ---------------------------------------------------------------- la estadística, contra numpy
def test_la_tendencia_es_la_de_hodrick_y_prescott():
    y = np.cumsum(np.random.default_rng(1).normal(size=120))
    K = np.diff(np.eye(120), 2, axis=0)
    assert np.allclose(e.tendencia(list(y)), np.linalg.solve(np.eye(120) + 129600 * K.T @ K, y), atol=1e-6)
    assert np.allclose(e.tendencia([3 + .2 * i for i in range(60)]), [3 + .2 * i for i in range(60)])  # una recta es su propia tendencia


def test_correlacion_recta_y_datos_utiles():
    g = np.random.default_rng(2)
    x = g.normal(size=400)
    y = .5 * x + g.normal(size=400)
    assert e.correlacion(list(x), list(y)) == pytest.approx(np.corrcoef(x, y)[0, 1]) and e.recta(list(x), list(y)) == pytest.approx(tuple(np.polyfit(x, y, 1)))
    assert e.correlacion([1, 1, 1], [1, 2, 3]) is None
    assert e.datos_utiles(list(x), list(y)) > 250  # datos sueltos: casi todos cuentan
    lento = [0.0]
    for v in g.normal(size=400):
        lento.append(.95 * lento[-1] + v)
    assert e.datos_utiles(lento, lento) < 60 and e.cota(100) == pytest.approx(.196) and e.cota(2) == 1


# ---------------------------------------------------------------- el camino
def test_el_camino_llega_al_ritmo_que_se_pide():
    q = indice.quincenas()
    d = camino.proyecta(q, 3.0, 24)
    assert (d[t.corre(CORTE, -24)] / d[CORTE] - 1) * 100 == pytest.approx(3.0)
    r_ = camino.pide(q, "2027-12", 3)
    assert indice.anual(indice.a_meses(camino.proyecta(q, r_, 48)))["2027-12"] == pytest.approx(3, abs=1e-6)
    sube = camino.proyecta(q, 3.0, 24, golpe=1.0)
    assert sube[t.corre(CORTE, -24)] / d[t.corre(CORTE, -24)] == pytest.approx(1.01)
    diciembre, mayo = (d[f"{a}-{m}-q2"] / d[f"{b}-q2"] for a, m, b in (("2027", "11", "2027-10"), ("2027", "05", "2027-04")))
    assert diciembre > mayo  # noviembre sube más que mayo, como siempre


def test_un_golpe_es_el_peso_por_el_cambio():
    g = camino.choque("214", 10)
    assert g["efecto"] == pytest.approx(g["peso"] / 10) and 3 < g["peso"] < 7


def test_el_titulo_del_camino_dice_que_pasa_con_el_rango():
    c = lambda ahora, A: dict(ritmo=3.0, ahora=ahora, meses=[dict(periodo=t.corre("2026-12", -i), anual=a, a_medias=not i) for i, a in enumerate(A)])
    dice = lambda *x: camino.titulo(c(*x)).replace(N, " ")
    assert "regresa al rango de Banxico en enero de 2027" in dice(4.7, [4.5, 3.9, 3.8]) and "no regresa al rango de Banxico, al menos hasta febrero de 2027" in dice(4.7, [4.5, 3.9, 4.2])
    assert "sigue dentro del rango" in dice(3.5, [3.5, 3.9]) and "se sale del rango de Banxico en enero de 2027" in dice(3.5, [3.5, 4.1]) and "sigue dentro" in dice(4.004, [4.004])


def test_el_titulo_del_efecto_base():
    x = lambda sale, entra: [dict(periodo=t.corre("2026-12", -i), sale=a, entra=b, a_medias=False) for i, (a, b) in enumerate(zip(sale, entra))]
    assert camino.titulo_base(x([.1, .9, .2], [.3, .3, .6])) == "Enero es el mes que más ayuda y febrero, el que más estorba"
    assert camino.titulo_base(x([.1, .1], [.3, .4])).startswith("Ningún mes ayuda") and camino.titulo_base(x([.5, .9], [.3, .3])) == "Todos los meses ayudan, sobre todo enero"


def test_como_le_ha_ido_a_banxico():
    L = camino.aciertos(decisiones.pronosticos(), indice.anual(indice.a_trimestres(indice.meses())))
    assert len(L) >= 15 and all(t.corre(x["hecho"], -4) == x["para"] for x in L)
    assert "casi siempre esperaba menos inflación" in camino.titulo_aciertos([dict(dijo=3, fue=4)] * 4) and "falla hacia los dos lados" in camino.titulo_aciertos([dict(dijo=3, fue=4), dict(dijo=4, fue=3)] * 2)
    c = camino.camino()
    B = decisiones.pronosticos()[-1]
    assert camino.contra_banxico(dict(trimestres=dict(B["inflacion"])), B)[:2] == (0, 0) and c["mes_anual"] == pytest.approx(3.88, abs=.006)


# ---------------------------------------------------------------- tu inflación
def test_el_gasto_de_la_enigh_es_el_del_boletin():
    """ENIGH 2024, resultados para los hogares, gasto corriente monetario trimestral: https://www.inegi.org.mx/contenidos/saladeprensa/boletines/2025/enigh/ENIGH2024_RR.pdf"""
    E = tuya._enigh()
    trimestre = lambda rubros: round(sum(sum(E[k]) / 10 for k in rubros.split()) * 3)
    for rubros, boletin in (("cereales carnes pescado leche huevo aceites tuberculo verduras frutas azucar cafe especias otros_alim bebidas ali_fuera tabaco", 17982), ("publico foraneo adqui_vehi refaccion combus comunica", 9319),
                            ("educacion esparci paq_turist", 4593), ("alquiler pred_cons agua energia", 4346), ("cuida_pers acces_pers otros_gas", 3709), ("cuidados utensilios enseres", 3014), ("vestido calzado", 1830), ("salud", 1605)):
        assert trimestre(rubros) == boletin, rubros


def test_los_diez_grupos_juntos_dan_la_inflacion_de_inegi():
    claves = [c for v in tuya.RUBROS.values() for c in v]
    assert len(claves) == len(set(claves)) == 292 and set(claves) == set(canasta.textos())
    assert sorted(k for *_, x in tuya.CAMPOS.values() for k in x.split()) == sorted(set(tuya.RUBROS) - {"estim_alqu"})
    _, _, general, P = tuya.precios()
    d = tuya.por_decil(P)
    assert sum(i * g for i, g in zip(d["inflacion"], d["gasto"])) / sum(d["gasto"]) == pytest.approx(general, abs=1e-3) and round(general, 2) == 4.68
    assert d["inflacion"][0] > general > d["inflacion"][9] and all(sum(d["pesos"][k][i] for k in d["pesos"]) == pytest.approx(100) for i in range(10))


def test_tu_inflacion_es_lo_de_hoy_entre_lo_de_antes():
    c = tuya.cuenta(dict(a=110, b=95), dict(a=10, b=-5))
    assert c["antes"] == pytest.approx(200) and c["inflacion"] == pytest.approx(2.5) and [x["campo"] for x in c["partes"]] == ["a", "b"] and tuya.cuenta(dict(a=0), dict(a=10))["inflacion"] is None


def test_el_titulo_dice_quien_carga_con_mas():
    dice = lambda a, b: tuya.titulo_deciles(dict(inflacion=[a] + [0] * 8 + [b])).replace(N, " ")
    assert "5.8 % para el 10 % de hogares con menos ingreso y 4.2 % para el 10 % con más" in dice(5.8, 4.2) and "5.8 % para el 10 % de hogares con más ingreso" in dice(4.2, 5.8) and "casi igual" in dice(4.2, 4.1)
    assert "más que la general" in tuya.titulo(5, 4) and "igual que la general" in tuya.titulo(4.01, 4.04)


# ---------------------------------------------------------------- la Junta
def test_la_regla_es_la_de_taylor():
    """Con meta de 2 y neutral de 2, Taylor (1993) escribe r = p + .5y + .5(p − 2) + 2. Aquí la meta es la de Banxico, 3 %."""
    assert junta.tasa(3, 0, 2) == 5 and junta.tasa(5, 2, 2) == 2 + 5 + .5 * 2 + .5 * 2 and junta.tasa(3, -4, 2, 0, 1) == 1 and junta.tasa(-6, 0, 2) == 0
    x = junta.inflacion_que_cuadra(6.25, .5, 2.7, .5, .5)
    assert junta.tasa(x, .5, 2.7) == pytest.approx(6.25)


def test_la_junta_usa_la_ultima_decision_y_el_rango_de_banxico(copia):
    c = junta.cuenta(copia)
    assert c["actual"] == 6.25 and c["rango"]["de"] < c["medio"] < c["rango"]["a"] and c["infl"] == pytest.approx(4.68, abs=.006) and c["cuando"] == CORTE
    assert c["regla"] == pytest.approx(c["medio"] + c["infl"] + .5 * (c["infl"] - 3) + .5 * c["g"]) and c["regla"] > c["actual"]
    assert abs(np.mean(list(c["G"].values()))) < .01  # la brecha promedia cero: la tendencia no se va para ningún lado


def test_los_titulos_de_la_junta():
    assert "casi la de Banxico" in junta.titulo(6.4, 6.25) and "8.5 %, y Banxico la tiene en 6.25 %" in junta.titulo(8.5, 6.25).replace(N, " ")
    assert "2.2 puntos abajo de la regla, lo más desde que hay datos" in junta.titulo_historia([["2026-08", 1.0], ["2026-09", -.5], ["2026-10", -1.0], ["2026-11", -2.2]])
    assert "abajo de la regla, lo más desde marzo de 2025" in junta.titulo_historia(meses([1, -3] + [-.5] * 19 + [-2.2]))
    assert "casi en el mismo lugar" in junta.titulo_historia([["2026-10", 1.0], ["2026-11", .1]])
    C = lambda *x: [dict(tasas=x[i:i + 3]) for i in (0, 3, 6)]
    assert "Con cualquiera" in junta.titulo_cuadro(C(*[8] * 9), 6.25) and "En 7 de 9 combinaciones la regla pide una tasa menor" == junta.titulo_cuadro(C(*[5] * 7, 7, 7), 6.25) and "depende" in junta.titulo_cuadro(C(*[5] * 4, *[7] * 5), 6.25)
    voto = lambda *n: dict(votos=dict(unanimidad=not n, contra=[dict(nombres=list(n), tasa=6.5)] if n else []))
    assert junta.titulo_votos([voto()] * 8) == "Las últimas 8 decisiones fueron unánimes" and junta.titulo_votos([voto("A")] * 5 + [voto()] * 3) == "A votó distinto en 5 de las últimas 8 decisiones"
    assert junta.titulo_votos([voto("A")] * 2 + [voto("B")] + [voto()] * 5) == "3 de las últimas 8 decisiones fueron divididas"


# ---------------------------------------------------------------- cruzar series
def test_cruzar_encuentra_el_adelanto():
    g = np.random.default_rng(3)
    x = g.normal(size=203)
    y = np.concatenate([g.normal(size=3), x[:-3]]) * 2 + g.normal(size=203) * .3
    base = dict(unidad="% anual", frec="M")
    c = cruza.cruza({"a": base | dict(id="a", datos=meses(x)), "b": base | dict(id="b", datos=meses(y))}, "a", "b")
    assert c["mejor"] == 3 and c["todas"][3] > .95 and abs(c["r"]) < .25
    assert cruza.fuerza(.5, .6) == "nada" and cruza.fuerza(.2, .1) == "nada" and cruza.fuerza(-.5, .3) == "algo" and cruza.fuerza(.8, .3) == "mucho"


def test_un_nivel_se_compara_por_su_cambio(S):
    assert cruza.es_nivel(S["usdmxn"]) and not cruza.es_nivel(S["mx_inflacion"]) and cruza.prepara(S["usdmxn"], "usual")[1] == "% anual" and cruza.prepara(S["mx_inflacion"], "usual")[1] == S["mx_inflacion"]["unidad"]
    d = dict(map(tuple, S["usdmxn"]["datos"]))
    assert cruza.prepara(S["usdmxn"], "usual")[0]["2026-11"] == pytest.approx((d["2026-11"] / d["2025-11"] - 1) * 100)


def test_cruzar_avisa_y_cambia_de_titulo(copia, S):
    dice = lambda v, c=.2: cruza.titulo(dict(a="usdmxn", b="mx_subyacente", r=v, cota=c), S)
    assert "no hay una relación clara" in dice(.1) and "van de la mano" in dice(.8) and "suelen ir en sentido contrario, pero no siempre" in dice(-.5) and "no hay una relación clara" in dice(.5, .6)
    h = llano(cruza.pagina(copia, dict(a="mx_tasa_real_ex", b="mx_tasa_objetivo")))
    assert "Una es parte de la otra" in h and "no dice cuál mueve a cuál" in h
    crecen = con(copia, mx_inversion=meses([100 * 1.004 ** i for i in range(240)]), mx_consumo=meses([90 * 1.003 ** i + i % 3 for i in range(240)]))
    assert "aunque no tengan nada que ver" in llano(cruza.pagina(crecen, dict(a="mx_inversion", b="mx_consumo", como="nivel")))
    assert "Sin la pandemia" in h and len(cruza.une(*[{f"2020-{m:02d}": 1.0 for m in range(1, 13)}] * 2, 0, True)) == 2


# ---------------------------------------------------------------- los meses parecidos
def test_los_parecidos_estan_separados_y_ya_tienen_un_anio(copia):
    D, precio = parecidos._tabla(copia)
    x = parecidos.busca(D, parecidos.USUAL)
    n = [parecidos._n(q) for _, q in x["cerca"]]
    assert len(n) == 5 and all(abs(a - b) >= 6 for i, a in enumerate(n) for b in n[:i]) and max(q for _, q in x["cerca"]) <= t.corre(x["fin"], 12) and [d for d, _ in x["cerca"]] == sorted(d for d, _ in x["cerca"])


def test_la_prueba_de_los_parecidos_no_ve_el_futuro(copia):
    """Si se cambia todo lo que pasó después de un mes, la búsqueda de ese mes no se mueve."""
    D, _ = parecidos._tabla(copia)
    otro = {k: {q: v if q <= "2018-06" else v * 9 + 40 for q, v in d.items()} for k, d in D.items()}
    a, b = (parecidos.busca(x, parecidos.USUAL, "2018-06")["cerca"] for x in (D, otro))
    assert a == b and all(q <= "2017-06" for _, q in a)


def test_los_titulos_de_los_parecidos():
    x = dict(cerca=[(.2, "2003-12")])
    assert parecidos.titulo(x, False) == "El mes que más se parece a hoy es diciembre de 2003" and parecidos.titulo(x, True).startswith("Hoy no se parece mucho")
    assert parecidos.titulo_despues("inflacion", [1, 1, 1, 1, -1]) == "La inflación subió en 4 de 5" and "no tomó un solo rumbo" in parecidos.titulo_despues("tasa", [1, 1, 1, -1, -1])
    E = lambda *v: {k: dict(parecidos=a, igual=b) for k, (a, b) in zip(parecidos.SIGUE, v)}
    assert "no le gana" in parecidos.titulo_prueba(E((2, 2), (3, 2), (2, 2), (2, 2))) and "le gana por poco a suponer que nada cambia en la inflación" in parecidos.titulo_prueba(E((1.8, 2), (3, 2), (2, 2), (2, 2)))
    assert parecidos.titulo_prueba(E(*[(1, 2)] * 4)) == "Como pronóstico, le gana a suponer que nada cambia"


# ---------------------------------------------------------------- el mapa de calor
def test_el_mapa_usa_la_misma_regla_que_el_sitio():
    """Cada mes, contra los diez años que terminan en él, y no contra lo que vino después."""
    d = meses([math.sin(i / 7) * 3 + i % 5 for i in range(300)])
    C = calor.clases(d)
    assert len(C) == 300 - 59
    for q in ("2015-03", "2026-11"):
        i = [x for x, _ in d].index(q)
        w = sorted(v for _, v in d[max(0, i - 119):i + 1])
        v, corte = d[i][1], [np.quantile(w, f) for f in (.1, .3, .7, .9)]
        assert C[q] == (0 if v < corte[0] else 4 if v > corte[3] else 1 if v < corte[1] else 3 if v > corte[2] else 2)
    assert calor.clases(d[:-40]) == {k: v for k, v in C.items() if k <= d[-41][0]}


def test_los_titulos_del_mapa(copia):
    f = lambda n: [dict()] * n
    assert calor.titulo(f(0), 25).startswith("Ninguno de 25 indicadores está") and calor.titulo(f(1), 25).startswith("Uno de 25") and calor.titulo(f(2), 25).startswith("Dos de 25 indicadores están")
    d = meses([20] * 30)
    assert "más de lo usual" in calor.titulo_fuera(d[:-1] + [[d[-1][0], 40]]) and "menos de lo usual" in calor.titulo_fuera(d[:-1] + [[d[-1][0], 5]]) and calor.titulo_fuera(d).endswith("lo usual")
    M = calor.mapa(con(copia, mx_inflacion=meses([4] * 60 + list(range(5, 65)))))
    x = next(x for x in calor.extremos(M) if x["id"] == "mx_inflacion")
    assert x["clase"] == 4 and x["llevan"] >= 12


# ---------------------------------------------------------------- las calculadoras
def test_los_pesos_de_antes_y_el_tope_de_la_renta(S):
    x = bolsillo.consulta(1000, "2025-11", "2026-11")
    assert x["inflacion_acumulada"] == pytest.approx(dict(map(tuple, S["mx_inflacion"]["datos"]))["2026-11"], abs=.011) and x["equivale"] == pytest.approx(1038.8, abs=.1)
    assert bolsillo.tope_renta()["vale"] == 2026 and round(bolsillo.tope_renta()["valor"], 2) == 3.69  # inflación de diciembre de 2025, INEGI
    with pytest.raises(KeyError):
        bolsillo.consulta(1, "1980-01")


def test_el_ahorro_descuenta_la_retencion_y_los_precios():
    a = bolsillo.ahorro(10000, 7, 4, .68)
    assert (a["interes"], round(a["isr"], 2), round(a["final"], 2)) == (700, 68, 10632) and a["real"] == pytest.approx(10632 / 1.04) and a["empata"] == pytest.approx(4.68)
    assert bolsillo.ahorro(10000, a["empata"], 4, .68)["gana"] == pytest.approx(0, abs=1e-6)
    assert bolsillo.retencion(2027)[0] == 2027 and bolsillo.retencion(2031)[0] in bolsillo.RETENCION
    c = bolsillo.gano_cetes({f"{a}-{m:02d}": 12.0 for a in (2024, 2025, 2026) for m in range(1, 13)})
    assert c["2026-11"] == pytest.approx((1.01 ** 12 / (1 + indice.anual(indice.meses())["2026-11"] / 100) - 1) * 100)


def test_los_titulos_del_bolsillo():
    assert "rinde casi lo mismo" in bolsillo.titulo_sueldo(100, 104, "2025-11", 1.04) and "rinde 3.8 % menos" in bolsillo.titulo_sueldo(100, 100, "2025-11", 1.04).replace(N, " ") and "% más" in bolsillo.titulo_sueldo(100, 120, "2025-11", 1.04).replace(N, " ")
    assert "empata" in bolsillo.titulo_ahorro(dict(gana_pct=.01, gana=1), 1) and "le pierde" in bolsillo.titulo_ahorro(dict(gana_pct=-2, gana=-1), 1)
    assert "siempre" in bolsillo.titulo_cetes({1: 1, 2: 2}) and "cinco de cada diez" in bolsillo.titulo_cetes({1: 1, 2: -2})


# ---------------------------------------------------------------- la agenda
def test_la_encuesta_de_banxico_cuadra_con_la_cuenta(S, copia):
    """La encuesta pide por separado la inflación de diciembre y la de cierre de año. Con 0.41 % en el mes, la cuenta da 4.01 %, que es lo que contestaron para el cierre."""
    x = agenda.ficha("Inflación del mes", "2027-01-07", S, copia)
    assert x["esperado"] == .41 and "dejaría la anual en 4.01 %" in x["espera"].replace(N, " ") and "Menos de 0.28 o más de 0.54" in x["espera"]
    cierre = [f for f in copia["expectativas"]["filas"] if "2026" in json.dumps(f, ensure_ascii=False) and "nflaci" in json.dumps(f, ensure_ascii=False)]
    assert any("4.01" in json.dumps(f) for f in cierre)


def test_el_segundo_dato_igual_avanza_un_periodo(copia):
    F = [("2027-01-07", ["Inflación quincenal"]), ("2027-01-22", ["Inflación quincenal"])]
    a, b = [L[0] for _, L in agenda.fichas_(copia, F)]
    assert (a["toca"], b["toca"]) == ("2026-12-q2", "2027-01-q1") and "Antes sale la de la segunda quincena de diciembre de 2026" in b["ultimo"]


def test_el_titulo_y_los_dias():
    F = [("2027-01-04", ["Remesas"]), ("2027-01-07", ["Confianza del consumidor", "Inflación del mes"])]
    assert agenda.titulo(F, HOY).endswith("el jueves 7 de enero") and "inflación del mes" in agenda.titulo(F, HOY) and agenda.titulo([], HOY) == "Sin fechas en el calendario"
    assert [agenda.cuando(x, HOY) for x in ("2026-12-28", "2026-12-29")] == ["hoy", "mañana"]
    assert agenda.usual(meses([i % 2 for i in range(60)]), 1) == 1 and agenda.usual(meses([1, 2]), 1) is None


def test_el_calendario_que_se_suscribe(copia, api):
    x = api.get("/agenda.ics")
    crudo = x.content.decode()
    assert x.headers["content-type"].startswith("text/calendar") and all(len(y.encode()) <= 75 for y in crudo.split("\r\n")) and "\n" not in crudo.replace("\r\n", "")
    entero = crudo.replace("\r\n ", "")
    uid = re.findall(r"^UID:(.+)$", entero, re.M)
    assert entero.count("BEGIN:VEVENT") == entero.count("END:VEVENT") == len(uid) == len(set(uid)) > 10 and crudo.startswith("BEGIN:VCALENDAR") and crudo.endswith("END:VCALENDAR\r\n")
    assert "SUMMARY:Inflación del mes" in entero and N not in entero and re.search(r"^DTSTART;VALUE=DATE:20270107", entero, re.M)
    assert not re.search(r"(?<!\\),", next(y for y in entero.split("\r\n") if y.startswith("DESCRIPTION")))


# ---------------------------------------------------------------- el tablero
def test_la_direccion_del_tablero_va_y_viene(S):
    L = tablero.lee({"ver": "usdmxn,no_existe,mx_igae", "mas.usdmxn": "20.5", "menos.usdmxn": "nan", "agrega": "mx_gini"}, S)
    assert L == [("usdmxn", 20.5, None), ("mx_igae", None, None), ("mx_gini", None, None)]
    from urllib.parse import parse_qsl
    assert tablero.lee(dict(parse_qsl(tablero.direccion(L).split("?")[1])), S) == L
    assert tablero.lee({"ver": ""}, S) == [] and [i for i, *_ in tablero.lee({}, S)][0] == "mx_inflacion_q" and tablero.lee({"agrega": "usdmxn"}, S) == [("usdmxn", None, None)]


def test_cruzar_un_limite(S, copia):
    assert tablero.cruza(4, 4, 2) is None and tablero.cruza(4.1, 4, 2) == "mas" and tablero.cruza(1.9, 4, 2) == "menos"
    d = meses([3, 5, 5, 3, 1, 5])
    assert [(x[1], x[2]) for x in tablero.cruces(d, 4, 2)] == [(5, "mas"), (1, "menos"), (5, "mas")]  # seguir del mismo lado no vuelve a avisar
    x = con(copia, mx_igae=meses([2] * 130 + [3, 5, 5]))
    est = tablero.estado(r.series(x)["mx_igae"], 4, None, x)
    assert est["lado"] == "mas" and est["desde"] == "2026-10" and tablero.frase(est) == f"Pasó de 4.0{N}%, desde el octubre de 2026." .replace("el octubre", "octubre")
    E = lambda *lados: [dict(serie=dict(id="mx_igae"), mas=1, menos=None, lado=y) for y in lados]
    assert tablero.titulo(E("mas")).endswith("pasó de tu límite") and tablero.titulo(E(None, None)) == "Nada de lo que vigilas ha cruzado su límite" and tablero.titulo(E("mas", "mas", None)) == "Dos de tus tres límites ya se cruzaron" and tablero.titulo([]) == "Tu tablero está vacío"


def test_los_avisos_no_se_repiten(copia, api):
    ruta = "/avisos.xml?ver=mx_igae&mas.mx_igae=4"
    x = con(copia, mx_igae=meses([2] * 130 + [3, 5]))
    g = lambda y: [i.findtext("guid") for i in ET.fromstring(tablero.rss(y, {"ver": "mx_igae", "mas.mx_igae": "4"})).iter("item")]
    assert g(x) == ["mx_igae-mas-4-2026-11", "mx_igae-dato-2026-11"]
    despues = con(copia, mx_igae=meses([2] * 130 + [3, 5, 5.5], "2026-12"))
    assert g(despues) == ["mx_igae-mas-4-2026-11", "mx_igae-dato-2026-12"]  # el cruce conserva su clave; el dato nuevo trae otra
    r_ = api.get(ruta)
    assert r_.status_code == 200 and "rss+xml" in r_.headers["content-type"] and ET.fromstring(r_.content).find("channel/title").text.startswith("Mi tablero")
    assert api.get("/avisos.xml?ver=%22%3E%3Cscript%3E&mas.x=1").status_code == 200


# ---------------------------------------------------------------- los controles
def test_los_controles_no_dejan_pasar_cualquier_cosa():
    k = controles.Controles("/x", dict(a="99", b="nan", c="<b>", d="−2.5", e="1e400"))
    assert [k.numero(x, 3, -5, 10) for x in "abcde"] == [10, 3, 3, -2.5, 3] and k.opcion("c", "uno", {"uno": "Uno"}) == "uno"
    assert "<b>" not in k.forma(k.escribe("a", "A")) and controles.Controles("/x", dict(otra="1")).consulta() == ""


# ---------------------------------------------------------------- la sección completa
def test_la_portada_y_el_menu_tienen_las_mismas(copia):
    assert [x for x, _ in sitio.HERRAMIENTAS] and {x for x, _ in sitio.HERRAMIENTAS} == {m.RUTA for m in herramientas.TODAS} and ("/herramientas", "Herramientas") in sitio.MENU
    h = herramientas.portada(copia)
    assert h.count('class="hoy-dice"') == len(herramientas.TODAS) == 10 and all(f'href="{m.RUTA}"' in h.split("<main")[1] for m in herramientas.TODAS)


@pytest.mark.parametrize("m", herramientas.TODAS, ids=lambda m: m.RUTA)
def test_cada_herramienta_tiene_pagina_resumen_e_imagen(m, copia):
    h, x = m.pagina(copia), m.resumen(copia)
    assert h.count("<h1") == 1 and "Herramientas</a>" in h and not re.search(r"\b(None|nan|inf)\b", llano(h.split("<main")[1].split("</main")[0]))
    assert {"titulo", "cifra", "nombre", "cuando", "fuente"} <= set(x) and all(isinstance(v, str) and v for v in x.values())
    assert compartir.imagen(m.RUTA.strip("/"), copia)[:4] == b"\x89PNG"


def test_los_supuestos_raros_no_tumban_la_pagina(copia):
    for m, elige in ((camino, dict(ritmo="x", que="999", cuanto="9999")), (junta, dict(a="2", b="2", neutral="6", inflacion="nada")), (efectos, dict(dolar="inf", eua="<b>")), (efectos, dict(dolar="0", eua="0")), (cruza, dict(a="mx_inflacion", b="mx_inflacion", meses="-12", sin="1")), (parecidos, dict(elegidas="1", inflacion="1")),
                     (calor, dict(anios="3")), (tuya, dict(perfil="99", super="0")), (bolsillo, dict(cuenta="ahorro", monto="0", tasa="-3", meses="900")), (bolsillo, dict(cuenta="precios", anio="1900", mes="44")), (tablero, dict(ver="<script>", agrega="'")), (tablero, dict(ver=""))):
        h = m.pagina(copia, elige)
        assert h.count("<h1") == 1 and "<script>'" not in h and "None" not in llano(h.split("<main")[1].split("</main")[0]), (m.RUTA, elige)


def test_la_api_de_las_herramientas(api):
    for ruta in ("/api/camino?ritmo=4&producto=bajo+octanaje&cambio=10", "/api/tu-inflacion", "/api/junta?inflacion=subyacente", "/api/que-pasa-si?dolar=-5&eua=1", "/api/cruza?a=us_industria&b=mx_manufactura", "/api/parecidos", "/api/calor", "/api/pesos?monto=500&desde=2010-01", "/api/agenda"):
        x = api.get(ruta)
        assert x.status_code == 200 and "s-maxage" in x.headers["Cache-Control"] and x.json(), ruta
    for ruta, codigo in (("/api/cruza?a=x&b=y", 404), ("/api/pesos?desde=1980-01", 404), ("/api/pesos?monto=-1", 422), ("/api/pesos?monto=nan", 422), ("/api/camino?ritmo=inf", 422), ("/api/camino?ritmo=-300", 422), ("/api/junta?inflacion=otra", 404), ("/api/que-pasa-si?dolar=900", 422), ("/api/que-pasa-si?eua=nan", 422), ("/api/junta?neutral=nan", 422), ("/api/tu-inflacion?periodo=2001-01", 404)):
        assert api.get(ruta).status_code == codigo, ruta
    assert "/api/junta" in api.get("/docs").text or "/api/junta" in json.dumps(api.get("/openapi.json").json())


def test_el_conector_tiene_las_cuentas():
    import asyncio
    nombres = {x.name for x in asyncio.run(main.mcp.list_tools())}
    assert {"camino_de_la_inflacion", "inflacion_por_ingreso", "regla_de_tasa", "que_pasa_si", "cruza_series", "meses_parecidos", "pesos_de_hoy", "agenda_de_datos"} <= nombres


def test_la_carta_y_las_series_llevan_a_su_herramienta(copia):
    from app import carta_html, paginas, serie_html
    h = carta_html.pagina(copia).split("<main")[1]
    assert all(f'href="{x}"' in h for x in ("/camino", "/junta", "/agenda", "/pronosticos/banxico", "/pronosticos/dolar", "/pronosticos/pib")) and set(serie_html.SIGUE) <= {s["id"] for s in copia["series"]}
    for id, ligas in serie_html.SIGUE.items():
        assert all(f'href="{x}"' in serie_html.pagina(id, copia) and x.split("?")[0] in paginas.RUTAS for x, _ in ligas), id
