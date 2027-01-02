"""El dólar, la próxima decisión de Banxico y el PIB (el IGAE está en test_igae.py): datos, modelos, sello y páginas. Los sellos de estas pruebas son inventados y viven en una carpeta temporal."""
import copy, csv, datetime as dt, io, json, math, re, shutil, types
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient
from scipy import optimize
from scipy.special import expit

from app import apuestas, cuaderno, main, panel as p, pronosticos as lab, transforma as t, variables as v, variables_html as h
from lab import sello
from lab.variables import banxico, datos as insumos, dolar, motor, pib

CORRIDA = "https://github.com/JoseShota/observatorio-economico/actions/runs/1"
AHORA = dt.datetime(2026, 12, 29, 14, 7, tzinfo=dt.timezone.utc)
PANEL = json.loads((Path(__file__).parent / "panel_2026-12-28.json").read_text())


def al(dia, d=None):
    """Los insumos como estaban un día. Los archivos crecen a diario: sin esto, una prueba cambiaría de resultado sola."""
    d = d or motor.carga(PANEL)
    mes, encuesta = dia[:7], dia[:7] if dia[5:] >= "12-17" else t.corre(dia[:7], 1)
    precios, trimestre = t.corre(mes, 1 if dia[8:] >= "15" else 2), insumos.trimestre_de(t.corre(mes, 3 if dia[8:] >= "31" else 4))
    tope = dict.fromkeys(("fix", "fed", "cetes28", "cetes91"), dia) | dict.fromkeys(("inpc_mes", "ipc_eua", "mx_subyacente"), precios) | dict(mx_tasa_objetivo=mes, primera=trimestre)
    r = {k: {q: y for q, y in x.items() if q <= tope.get(k, encuesta)} for k, x in d.items() if isinstance(x, dict) and k != "fotos"}
    fotos = {k: x for k, x in d["fotos"].items() if insumos.mes_del_corte(*k.rsplit("-", 1)) <= t.corre(encuesta, -1)}
    dec = [x for x in d["decisiones"] if x["fecha"] <= dia]
    proximas = [dict(fecha=x["fecha"], nombre="Decisión de Banxico") for x in d["decisiones"] if x["fecha"] > dia] + d["proximas"]
    return r | dict(fotos=fotos, decisiones=dec, proximas=proximas, hoy=max(r["fix"]))


D = al("2026-12-28")


def _dias(serie, hasta, valor=None):
    """Una serie cortada en un día, o con valores absurdos después de él: si un pronóstico los ve, cambia."""
    return {k: x if k <= hasta else valor for k, x in serie.items() if k <= hasta or valor is not None}


# ---------------------------------------------------------------- los datos
def test_una_respuesta_incompleta_no_reemplaza_a_la_copia():
    previa = {f"2020-{m:02d}": 1. for m in range(1, 13)}
    assert insumos.junta(previa, previa | {"2021-01": 2.})["2021-01"] == 2.
    for mala in ({}, dict(list(previa.items())[:6]), {"2019-01": 1.} | dict(list(previa.items())[:-1])):
        with pytest.raises(insumos.NoCuadra):
            insumos.junta(previa, mala)


def test_el_promedio_del_fix_es_el_del_sitio():
    """Dos caminos al mismo dato: el FIX diario que usan los modelos y el promedio mensual del panel."""
    sitio = dict(next(s for s in PANEL["series"] if s["id"] == "usdmxn")["datos"])
    mes = t.mensual(D["fix"])
    ultimo = max(D["fix"])[:7]
    comunes = [k for k in sitio if k in mes and k < ultimo]
    assert len(comunes) > 300 and max(abs(sitio[k] - mes[k]) for k in comunes) < 1e-3


def test_una_foto_del_pib_no_se_vuelve_a_tomar():
    """Lo que ya estaba guardado se queda igual aunque la fuente haya corregido."""
    fotos = dict(primera=dict(D["primera"]), fotos=dict(D["fotos"]))
    antes = copy.deepcopy(fotos)
    corregida = {k: {q: 99. for q in insumos.abre(fotos["fotos"]["2026-Q4-encuesta"][k])} for k in insumos.EDICIONES}
    insumos.al_dia(fotos, D["pib_trimestre"], corregida, "2026-12-30")
    assert fotos["fotos"] == antes["fotos"] and {k: fotos["primera"][k] for k in antes["primera"]} == antes["primera"]


def test_las_fotos_son_de_series_sin_estacionalidad():
    """La OCDE guardó el PIB sin ajuste entre 2000 y 2006. Sin él, el primer trimestre siempre cae mucho frente al cuarto."""
    x = insumos.abre(D["fotos"]["2019-Q4-encuesta"]["pib"])
    primeros = [y for q, y in x.items() if q.endswith("Q1")]
    assert min(D["fotos"]) >= insumos.PRIMERA_FOTO and abs(np.mean(primeros) - np.mean(list(x.values()))) < 1


# ---------------------------------------------------------------- los modelos
def test_el_futuro_no_cambia_el_pronostico_del_dolar():
    ronda, corte = "2015-06", "2015-06-30"
    otro = D | dict(fix=_dias(D["fix"], corte, 500.), fed=_dias(D["fed"], corte, 50.), inpc_mes=_dias(D["inpc_mes"], "2015-05", 30.), ipc_eua=_dias(D["ipc_eua"], "2015-05", 9999.),
                    mx_tasa_objetivo=_dias(D["mx_tasa_objetivo"], "2015-06", 90.), dolar_1=_dias(D["dolar_1"], "2015-06", 90.), dolar_12=_dias(D["dolar_12"], "2015-06", 90.))
    a, b = dolar.visto(D, ronda), dolar.visto(otro, ronda)
    for o in dolar.OBJETIVOS.values():
        for r in o["rivales"].values():
            assert r["calcula"](a) == r["calcula"](b)


@pytest.mark.parametrize("momento, corte", [("antes", "2023-03-30"), ("encuesta", "2023-05-13")])
def test_el_futuro_no_cambia_las_probabilidades_de_banxico(momento, corte):
    ronda = "2023-05-18"
    i = next(i for i, x in enumerate(D["decisiones"]) if x["fecha"] == ronda)
    limpio = {k: x for k, x in D.items() if k != "_previas"}
    falsas = [x | dict(cambio=300, tasa=99.) for x in D["decisiones"][i:]]
    otro = limpio | dict(decisiones=D["decisiones"][:i] + falsas, **{k: _dias(D[k], corte, 99.) for k in ("fed", "cetes28", "cetes91")}, mx_esperada_12m=_dias(D["mx_esperada_12m"], corte[:7], 99.),
                         mx_subyacente=_dias(D["mx_subyacente"], corte[:7], 99.))
    a, b = (motor.recorre("banxico", momento, x, ronda) for x in (dict(limpio), otro))
    assert {k: x[0]["valor"] for k, x in a.items() if x} == {k: x[0]["valor"] for k, x in b.items() if x} and len(a) >= 5


def test_el_pib_usa_la_foto_de_su_fecha():
    """Cambiar todas las fotos posteriores y las primeras cifras no mueve un pronóstico anterior."""
    x = D | dict(fotos=D["fotos"] | {k: D["fotos"]["2009-Q2-encuesta"] for k in D["fotos"] if k > "2018-Q3"}, primera={q: dict(valor=99.) for q in D["primera"]})
    for r in pib.OBJETIVOS["pib_trimestre"]["rivales"].values():
        assert r["calcula"](pib.visto(D, "2018-Q2", "encuesta")) == r["calcula"](pib.visto(x, "2018-Q2", "encuesta"))


def test_los_modelos_del_dolar_a_mano():
    """La paridad suma la diferencia de tasas; el poder de compra recorre la mitad de la distancia en tres años."""
    d = dolar.visto(D, "2026-11")
    r = dolar.OBJETIVOS["dolar_12m"]["rivales"]
    assert r["sin_cambio"]["calcula"](d) == D["fix"]["2026-11-30"]
    plazo = 11.5 / 12
    assert r["tasas"]["calcula"](d) == pytest.approx(d["fix"] * ((1 + d["tasa_mx"] / 100) / (1 + d["tasa_eua"] / 100)) ** plazo, rel=2e-3)
    distancia = sum(d["real"]) / len(d["real"]) - (math.log(d["fix"]) + d["precios"])
    assert r["ppa"]["calcula"](d) == pytest.approx(d["fix"] * math.exp(distancia * (1 - .5 ** (plazo / 3))), rel=1e-6)
    assert r["promedio"]["calcula"](d) == pytest.approx((r["tasas"]["calcula"](d) + r["ppa"]["calcula"](d)) / 2, rel=2e-3)


def test_el_logit_ordenado_llega_al_maximo():
    """Contra un maximizador que no usa derivadas, sobre los datos de verdad."""
    x, y, nuevo = banxico.visto(D, "2026-12-17", "encuesta")["matriz"](banxico.MERCADO)
    a = banxico.logit_ordenado(x, y, nuevo)
    z, w = (x - x.mean(0)) / x.std(0), (nuevo - x.mean(0)) / x.std(0)

    def menos_log(q):
        i = z @ q[2:]
        fa, fb = expit(q[0] - i), expit(q[0] + np.exp(q[1]) - i)
        return -np.log(np.choose(y, [fa, fb - fa, 1 - fb])).sum() + q[2:] @ q[2:] / 2
    q = optimize.minimize(menos_log, np.zeros(2 + z.shape[1]), method="Powell", options=dict(xtol=1e-9, ftol=1e-12, maxiter=20000)).x
    fa, fb = expit(q[0] - w @ q[2:]), expit(q[0] + np.exp(q[1]) - w @ q[2:])
    assert a == pytest.approx((fa, fb - fa, 1 - fb), abs=1e-3) and sum(a) == pytest.approx(1)


def test_la_regla_simple_de_banxico_cuenta_lo_que_siguio():
    assert banxico.otras_veces(dict(resultados=[1, 0, 0, 1, 0])) == pytest.approx((2 / 5, 2 / 5, 1 / 5))  # tras una baja: una baja y un igual, más uno a cada uno


# ---------------------------------------------------------------- cómo se califica
def test_rps_con_casos_conocidos():
    assert motor.rps([0, 1, 0], 1) == 0 and motor.rps([1, 0, 0], 2) == 1 and motor.rps([0, 1, 0], 0) == .5
    assert motor.rps([.2, .5, .3], 1) == pytest.approx((.2 ** 2 + .3 ** 2) / 2)
    assert motor.rps([.1, .8, .1], 0) < motor.rps([.1, .1, .8], 0)  # equivocarse por dos lugares cuesta más


def test_replica_la_evaluacion_publicada_de_la_encuesta_del_dolar():
    """Capistrán y López-Moctezuma (Banco de México, 2008-11, cuadro 4) reportan 0.169 pesos a un mes, de enero de 2002 a abril de 2008. Ellos usan el promedio
    de los especialistas y aquí va la mediana."""
    mes, e, m = t.mensual(D["fix"]), [], "2002-01"
    while m <= "2008-04":
        e.append(mes[m] - D["dolar_1"][t.corre(m, 1)])
        m = t.corre(m, -1)
    assert len(e) == 76 and math.sqrt(sum(x * x for x in e) / len(e)) == pytest.approx(.169, abs=.005)


def _publicado(tema):
    with (motor.SALIDA / f"historico_{tema}.csv").open() as fh:
        return list(csv.DictReader(fh))


def _igual(nuevo, guardado):
    """Otro procesador puede mover el último decimal."""
    for k in nuevo:
        if k in ("objetivo", "momento", "competidor", "ronda", "corte", "periodo") or not nuevo[k] or nuevo[k] in banxico.RESULTADOS:
            assert nuevo[k] == guardado[k] or k == "corte"
        else:
            assert float(nuevo[k]) == pytest.approx(float(guardado[k]), abs=2e-3, rel=2e-3)


@pytest.mark.parametrize("tema, momento", [("dolar", "encuesta"), ("pib", "antes"), ("pib", "encuesta")])
def test_los_resultados_publicados_se_repiten(tema, momento):
    guardado = {tuple(f[k] for k in ("objetivo", "momento", "competidor", "ronda")): f for f in _publicado(tema)}
    nuevas = list(csv.DictReader(io.StringIO(motor.en_csv(tema, {(tema, momento): motor.recorre(tema, momento, D)}))))
    con = [f for f in nuevas if f["observado"]]
    assert len(con) > 200
    for f in con:
        _igual(f, guardado[tuple(f[k] for k in ("objetivo", "momento", "competidor", "ronda"))])


@pytest.mark.parametrize("ronda, momento", [("2026-12-17", "encuesta"), ("2024-03-21", "antes"), ("2020-03-20", "encuesta")])
def test_las_probabilidades_publicadas_se_repiten(ronda, momento):
    guardado = {f["competidor"]: f for f in _publicado("banxico") if (f["ronda"], f["momento"]) == (ronda, momento)}
    nuevas = list(csv.DictReader(io.StringIO(motor.en_csv("banxico", {("banxico", momento): motor.recorre("banxico", momento, D, ronda)}))))
    assert {f["competidor"] for f in nuevas} == set(guardado)
    for f in nuevas:
        _igual(f, guardado[f["competidor"]])


def test_el_historial_reproduce_las_calificaciones():
    """El error que se publica sale de las mismas filas que la página dibuja."""
    for tema in json.loads((motor.SALIDA / "variables.json").read_text())["temas"]:
        for o in tema["objetivos"]:
            for m in (m for m in o["historial"] if m["n"]):
                con = {r: {f["periodo"]: f for f in v.historia(o["id"], m["momento"]) if f["competidor"] == r and f["observado"] is not None} for r in m["rivales"]}
                comunes = [k for k in set.intersection(*map(set, con.values())) if m["desde"] <= k <= m["hasta"] and not (m["muestra"] == "sin_pandemia" and k[:4] in ("2020", "2021"))]
                for r, q in m["rivales"].items():
                    e = [con[r][k]["rps"] if "rps" in q else con[r][k]["error"] ** 2 for k in comunes]
                    x = sum(e) / len(e)
                    assert (len(e), x if "rps" in q else x ** .5) == (q["n"], pytest.approx(q.get("rps", q.get("recm")), abs=3e-4))


# ---------------------------------------------------------------- el sello
@pytest.fixture
def congela(monkeypatch):
    """Los datos de un día. El sello del IGAE se prueba en test_igae.py."""
    monkeypatch.setattr(motor, "TEMAS", {k: m for k, m in motor.TEMAS.items() if k != "igae"})
    monkeypatch.setattr(motor, "carga", lambda panel, hoy=None, **k: dict(D) | dict(hoy=hoy))


def test_sella_lo_que_tiene_ventana_abierta(congela, monkeypatch, tmp_path):
    monkeypatch.setattr(sello, "CARPETA", tmp_path)
    sellos = motor.arma(PANEL, AHORA, "abc", CORRIDA)
    assert {k for k in sellos if "decision" in k} == {f"2027-02/decision--{r}--antes.json" for r in ("promedio", "otras_veces", "economia", "mercado", "bosque")}
    assert {k for k in sellos if "pib" in k} == {f"2026-12/pib_trimestre--{r}.json" for r in pib.OBJETIVOS["pib_trimestre"]["rivales"]} and len(sellos) == 11
    x, y = sellos["2027-02/decision--promedio--antes.json"], sellos["2026-12/pib_trimestre--promedio.json"]
    assert sum(x["valor"].values()) == pytest.approx(1, abs=2e-4) and (x["periodo"], x["dato_desde"]) == ("2027-02-11", "2027-02-11")
    assert (y["periodo"], y["dato_desde"]) == ("2026-Q4", "2027-01-29") and y["bandas"]["80"][0] < y["valor"] < y["bandas"]["80"][1]
    assert y["corte"] <= AHORA.date().isoformat() and y["insumos"]["PIB"]["ultimo"] == "2026-Q3"
    assert sello.guarda(sellos) == list(sellos) and sello.invalidos() == []


def test_no_sella_cuando_el_dato_ya_puede_conocerse(congela):
    sin_fecha = PANEL | dict(calendario=[])
    dia = lambda *a: dt.datetime(*a, 14, tzinfo=dt.timezone.utc)
    que = lambda panel, cuando: {k.split("/")[1].split("--")[0] for k in motor.arma(panel, cuando)}
    assert que(PANEL, dia(2027, 1, 28)) == {"decision", "pib_trimestre"}
    assert que(PANEL, dia(2027, 1, 29)) == {"decision"}  # ese día sale el PIB
    assert que(sin_fecha, dia(2027, 1, 3)) == {"decision"}  # sin fecha oficial y ya en el mes en que sale, no
    assert que(PANEL, dia(2027, 2, 11)) == set()  # ese día decide Banxico


def test_en_la_vispera_se_sella_otra_vez():
    v5 = [banxico.ventanas(D, None, f"2027-02-{d:02d}") for d in (5, 6, 10, 11)]
    assert [x[0][1] if x else None for x in v5] == ["antes", "encuesta", "encuesta", None]


def test_el_dolar_se_sella_en_los_primeros_diez_dias():
    enero = D | dict(fix=D["fix"] | {"2026-12-31": 19.9, "2027-01-04": 19.95}, dolar_1=D["dolar_1"] | {"2026-12": 19.3}, dolar_12=D["dolar_12"] | {"2026-12": 19.5})
    assert dolar.ventanas(D, None, "2026-12-29") == [] and dolar.ventanas(D, None, "2027-01-04") == []  # falta el último FIX del mes
    (m, momento, desde), = dolar.ventanas(enero, None, "2027-01-05")
    assert (m, momento, desde) == ("2026-12", "encuesta", {"dolar_mes": "2027-01-16", "dolar_12m": "2027-12-16"})
    assert dolar.ventanas(enero, None, "2027-01-11") == [] and dolar.visto(enero, "2026-12")["fix"] == 19.9  # no usa los días de enero


def test_una_falla_no_deja_sin_sello_a_los_demas(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(sello, "CARPETA", tmp_path / "s")
    monkeypatch.setattr(sello.sys, "argv", ["sello"])
    monkeypatch.setattr(sello, "arma", lambda *a: 1 / 0)
    monkeypatch.setattr(motor, "arma", lambda *a: {"2099-01/x.json": dict(valor=1., unidad="u", periodo="2099-01", bandas=None)})
    for k, x in dict(GITHUB_ACTIONS="true", GITHUB_REF="refs/heads/main", GITHUB_SERVER_URL="https://github.com", GITHUB_REPOSITORY="a/b", GITHUB_RUN_ID="1", GITHUB_OUTPUT=str(tmp_path / "salida")).items():
        monkeypatch.setenv(k, x)
    sello.main()
    salida = (tmp_path / "salida").read_text()
    assert (tmp_path / "s/2099-01/x.json").exists() and "pronosticos/sellados/2099-01/x.json" in salida and "avisos=No se pudo armar el sello de inflación" in salida


# ---------------------------------------------------------------- lo que lee la página
@pytest.fixture
def carpeta(monkeypatch, tmp_path):
    """Los resultados reales y ningún sello."""
    for a in ("calificaciones.json", "historico.csv", "variables.json", "historico_dolar.csv", "historico_banxico.csv", "historico_pib.csv", "historico_igae.csv"):
        shutil.copy(lab.CARPETA / a, tmp_path / a)
    monkeypatch.setattr(lab, "CARPETA", tmp_path)
    return tmp_path


def _sella(carpeta, objetivo, periodo, valores, momento="encuesta", bandas=None, corrida=CORRIDA, insumos_=None):
    d = carpeta / "sellados" / "2099-01"
    d.mkdir(parents=True, exist_ok=True)
    for r, x in valores.items():
        s = dict(objetivo=objetivo, rival=r, ronda="2099-01", momento=momento, periodo=periodo, valor=x, bandas=bandas, sellado="2099-01-03T14:00:00+00:00", dato_desde="2099-01-16",
                 insumos=insumos_ or {}, corrida=corrida)
        (d / f"{objetivo}--{r}{'--antes' if momento == 'antes' else ''}.json").write_text(json.dumps(s))


def _limpio(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s.split("<main")[1].split("</main>")[0].replace("\u00a0", " ")))


def test_las_paginas_dicen_que_no_esta_sellado(carpeta):
    for f in (h.dolar, h.banxico, h.pib):
        s = f(p.panel())
        assert s.count("<h1") == 1 and "Este pronóstico no está sellado" in s and "Sellado el" not in s


def test_un_sello_manda_sobre_lo_reconstruido(carpeta):
    b = {"50": [20., 22.], "80": [19., 23.]}
    _sella(carpeta, "dolar_mes", "2099-01", dict(promedio=21., encuesta=20.5, sin_cambio=20.9, tasas=21., ppa=21.), bandas=b)
    _sella(carpeta, "dolar_12m", "2099-12", dict(promedio=22., encuesta=21.5, sin_cambio=20.9, tasas=22., ppa=22.), bandas={"50": [18., 26.], "80": [15., 31.]})
    s = _limpio(h.dolar(p.panel()))
    assert "Esperamos un dólar de 21.00 pesos en promedio en enero de 2099" in s and "entre 19.00 y 23.00" in s and "no está sellado" not in s and "Sellado el 3 de enero de 2099" in s
    assert "2 pronósticos guardados antes del dato, ninguno con resultado" in s


def test_lo_que_viene_de_un_sello_no_se_vuelve_codigo(carpeta):
    b = {"50": [20., 22.], "80": [19., 23.]}
    _sella(carpeta, "dolar_mes", "2099-01", dict(promedio=21.), bandas=b, corrida='"><script>alert(1)</script>')
    assert "<script>alert" not in h.dolar(p.panel())


def _g(valor, observado=None, tasa=6.25, periodo="2027-02-11", bandas=None):
    return dict(periodo=periodo, momento="antes", observado=observado, pronosticos=[dict(rival="promedio", valor=valor, bandas=bandas, insumos={"Tasa objetivo de Banxico": dict(ultimo="x", valor=tasa)})])


@pytest.mark.parametrize("prob, observado, dice", [
    ((.12, .74, .14), None, "Lo más probable es que Banxico deje su tasa en 6.25 % el 11 de febrero"),
    ((.7, .2, .1), None, "Lo más probable es que Banxico baje su tasa el 11 de febrero"),
    ((.45, .45, .1), None, "La decisión de Banxico del 11 de febrero está abierta"),
    ((.12, .74, .14), "igual", "Banxico dejó su tasa en 6.25 % el 11 de febrero, lo que dábamos por más probable"),
    ((.12, .74, .14), "baja", "Banxico bajó su tasa el 11 de febrero, y lo más probable para nosotros era que no la moviera")])
def test_la_primera_oracion_de_banxico(prob, observado, dice):
    assert h.frase_banxico(_g(dict(zip(v.RESULTADOS, prob)), observado)).replace("\u00a0", " ") == dice


@pytest.mark.parametrize("valor, observado, dice", [
    (.4496, None, "Esperamos que el PIB crezca 0.4 % en el cuarto trimestre de 2026"), (-.31, None, "Esperamos que el PIB caiga 0.3 % en el cuarto trimestre de 2026"),
    (.04, None, "Esperamos que el PIB casi no cambie en el cuarto trimestre de 2026"), (.4496, -.2, "Esperábamos que el PIB creciera 0.4 % en el cuarto trimestre de 2026 y cayó 0.2 %")])
def test_la_primera_oracion_del_pib(valor, observado, dice):
    assert h.frase_pib(_g(valor, observado, periodo="2026-Q4")).replace("\u00a0", " ") == dice


def test_la_primera_oracion_del_dolar():
    assert h.frase_dolar(_g(19.733, periodo="2026-12")) == "Esperamos un dólar de 19.73 pesos en promedio en diciembre de 2026"
    assert h.frase_dolar(_g(19.733, 19.86, periodo="2026-12")) == "Esperábamos el dólar en 19.73 pesos en diciembre de 2026 y promedió 19.86"
    va = lambda dias: dict(reconstruidos=[dict(periodo="2026-12", avance=dict(dias=dias, hasta="2026-12-28", promedio=19.857))])
    g = _g(19.733, periodo="2026-12")
    assert h.frase_dolar(g, h._avance(va(19), g)) == "El dólar promedia 19.86 pesos en lo que va de diciembre, cuando esperábamos 19.73" and h._avance(va(9), g) is None


def test_los_porcentajes_suman_cien():
    for x in ((.1202, .7417, .1381), (1 / 3, 1 / 3, 1 / 3), (.005, .99, .005), (.125, .75, .125), (0, 1, 0)):
        c = v.cien(dict(zip(v.RESULTADOS, x)))
        assert sum(c.values()) == 100 and all(abs(c[k] - 100 * y) < 1 for k, y in zip(v.RESULTADOS, x))


def test_la_calculadora_es_la_misma_cuenta_que_la_banda():
    """En la orilla de la banda de 80 % quedan diez de cada cien arriba, y en el pronóstico, la mitad."""
    for o in (o for x in ("dolar", "pib") for o in v.consulta(tema=x)["objetivos"]):
        g = o["reconstruidos"][-1]
        f, porcentaje = v.de(g), o["error"] == "porcentaje"
        baja, alta = f["bandas"]["80"]
        assert v.arriba_de(alta, f["valor"], g["fallas"], porcentaje) == pytest.approx(10, abs=3) and v.arriba_de(baja, f["valor"], g["fallas"], porcentaje) == pytest.approx(90, abs=3)
        assert v.arriba_de(f["valor"], f["valor"], g["fallas"], porcentaje) == 50 and v.arriba_de(1000, f["valor"], g["fallas"], porcentaje) == 0


def test_la_calculadora_del_dolar():
    api = TestClient(main.app)
    pide = lambda x: _limpio(api.get(f"/pronosticos/dolar?precio={x}").text)
    assert "Probabilidad de un dólar arriba de 22.50" in pide("22.5") and "arriba de 22.50" in pide("22,50")
    for malo in ("hola", "-3", "0", "1e9", "nan", "<b>"):
        assert "Escribe un precio entre 1 y 500 pesos" in pide(malo)
    s = api.get("/pronosticos/dolar?precio=21").text
    assert "?precio=21.00" in s.split("canonical")[1][:120]


def test_los_titulos_del_historial_salen_de_las_comparaciones():
    def m(valor, **mas):
        c = [dict(rival="promedio", contra="normal", distinguible=bool(valor), menor_error="promedio" if valor > 0 else "normal")]
        return dict(comparaciones=c)
    assert h.titulo_pib(m(0), m(1)) == "Al cerrar el trimestre nos equivocamos menos que la regla simple; al empezarlo, no"
    assert h.titulo_pib(m(1), m(1)).startswith("Nos equivocamos menos") and h.titulo_pib(m(0), m(0)) == h.titulo_pib(m(0), m(-1)) == "Todavía no le ganamos con claridad a una regla simple"

    def o(id, quien):
        c = [dict(rival=r, contra="sin_cambio", distinguible=r == quien, menor_error=r) for r in ("promedio", "tasas")]
        return dict(id=id, regla="sin_cambio", rivales=dict.fromkeys(("promedio", "tasas", "sin_cambio")), historial=[dict(momento="encuesta", muestra="todo", comparaciones=c)])
    assert h.titulo_dolar([o("a", None), o("b", None)]).startswith("Nadie le ha ganado")
    assert h.titulo_dolar([o("a", None), o("b", "promedio")]) == "Le ganamos a suponer que el dólar no cambia a 12 meses"
    assert h.titulo_dolar([o("a", "tasas"), o("b", None)]) == "Algún modelo le gana a suponer que el dólar no cambia, pero no nuestro promedio"


def test_cada_modelo_tiene_su_nombre_y_su_ficha():
    for o in (o for tema in ("dolar", "banxico", "pib") for o in v.consulta(tema=tema)["objetivos"]):
        assert set(o["rivales"]) <= set(h.CORTO) and set(o["rivales"]) - {"promedio", "encuesta", o["regla"]} <= set(h.FICHAS) and o["regla"] in h.REGLA
        for g in o["reconstruidos"]:
            assert not (set(v.de(g)["insumos"]) - set(h.INSUMOS))


def test_api_y_conector():
    api = TestClient(main.app)
    r = api.get("/api/pronosticos").json()
    assert set(r["otros"]) == {"dolar_mes", "dolar_12m", "decision", "pib_trimestre", "igae_mes"} and len(r["objetivos"]) == 3
    x = api.get("/api/pronosticos?objetivo=decision").json()["objetivos"][0]
    assert set(x["reconstruidos"][0]["pronosticos"][0]["valor"]) == {"baja", "igual", "alza"} and x["calificacion_sellados"]
    assert "pib_trimestre" in api.get("/api/pronosticos?objetivo=pib").json()["detail"]
    h_ = api.get("/api/pronosticos/historia?objetivo=decision&momento=antes").json()["filas"]
    assert len(h_) > 500 and {"prob_baja", "observado", "rps"} <= set(h_[0])
    assert api.get("/api/pronosticos/historia?objetivo=dolar_12m&formato=csv").text.startswith("objetivo,momento,competidor,ronda")
    assert api.get("/api/pronosticos/historia?objetivo=dolar_mes&momento=antes").status_code == 404
    for tema in ("dolar", "banxico", "pib", "igae"):
        assert api.get(f"/pronosticos/{tema}").status_code == 200 and api.get(f"/compartir/pronosticos/{tema}.png").headers["content-type"] == "image/png"
    s = api.get("/pronosticos").text
    assert all(f'href="/pronosticos/{x}"' in s for x in ("dolar", "banxico", "pib", "igae"))


def test_el_cuaderno_compara_la_apuesta_sobre_banxico(carpeta):
    """Al apostar sobre la próxima decisión se enseña lo que dicen los modelos. Sobre otra no, porque de esa no hay pronóstico."""
    _sella(carpeta, "decision", "2099-02-12", dict(promedio=dict(baja=.1202, igual=.7417, alza=.1381)), "antes")
    x = p.panel()
    h_ = types.SimpleNamespace(panel=x, S={s["id"]: s for s in x["series"]}, c=dict(partes=[]), parte="banxico")
    dice = lambda periodo: dict(cuaderno.contrasta(dict(regla=dict(serie=apuestas.JUNTA, periodo=periodo, signo="<", umbral=6.25)), h_)).get("Los modelos del observatorio")
    assert dice("2099-02").replace("\u00a0", " ") == "Le dan 12 % a que Banxico baje la tasa en esa decisión, 74 % a que no cambie y 14 % a que suba. Se selló el 3 de enero de 2099."
    assert dice("2099-03") is None
