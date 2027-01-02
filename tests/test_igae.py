"""La actividad antes de que salga: los boletines, los modelos, el sello y la página.

boletines_igae.json   fragmentos textuales de veinte boletines de INEGI, uno por cada manera en que los ha redactado desde 2014. Su clave es el tipo y el mes en que
                      salió; la dirección de cada uno la da boletines.ruta
Los sellos de estas pruebas son inventados y viven en una carpeta temporal.
"""
import copy, csv, datetime as dt, json, re
from pathlib import Path

import pytest

from app import igae_html, panel as p, pronosticos as lab, transforma as t, variables as v, variables_html as vh
from lab import sello
from lab.variables import boletines as b, igae, motor

TEXTOS = json.loads((Path(__file__).parent / "boletines_igae.json").read_text())
# Lo que dice cada uno, copiado a mano: el día en que salió, el mes que mide y su cambio mensual desestacionalizado.
DICE = {"igae 2014-12": ("2014-12-23", "2014-10", [.59]), "igae 2020-06": ("2020-06-26", "2020-04", [-17.3]), "igae 2021-07": ("2021-07-27", "2021-05", [.6]), "igae 2023-03": ("2023-03-24", "2023-01", [.6]),
        "igae 2026-12": ("2026-12-23", "2026-10", [.5]), "industria 2018-08": ("2018-08-10", "2018-06", [.3]), "industria 2021-04": ("2021-04-09", "2021-02", [.4]), "industria 2026-12": ("2026-12-11", "2026-10", [1.3]),
        "comercio 2016-05": ("2016-05-23", "2016-03", [.7, 3.]), "comercio 2022-10": ("2022-10-21", "2022-08", [-1., -.4]), "comercio 2026-12": ("2026-12-17", "2026-10", [-.5, .2]),
        "servicios 2017-09": ("2017-09-21", "2017-07", [-.3]), "servicios 2023-11": ("2023-11-22", "2023-09", [1.4]), "servicios 2026-12": ("2026-12-17", "2026-10", [-1.1]),
        "exportaciones 2015-03": ("2015-03-27", "2015-02", [.42]), "exportaciones 2020-05": ("2020-05-25", "2020-04", [-37.67]), "exportaciones 2026-11": ("2026-11-27", "2026-10", [5.64])}
OPORTUNO = {"2021-08": {"2021-06": .3, "2021-07": .5}, "2024-04": {"2024-02": .6, "2024-03": .2}, "2026-12": {"2026-10": .7, "2026-11": -.1}}
TODOS = b.lee()
PANEL = json.loads((Path(__file__).parent / "panel_2026-12-28.json").read_text())


def al(dia):
    """Los boletines como estaban un día: el archivo crece a diario."""
    d = {s: {m: x for m, x in TODOS[s].items() if x[1] <= dia} for s in TODOS if s != "oportuno"}
    d["oportuno"] = {m: y for m, x in TODOS["oportuno"].items() if (y := [z for z in x if z[1] <= dia])}
    return dict(boletines=d, hoy=dia, mx_igae_indice=dict(map(tuple, next(s for s in PANEL["series"] if s["id"] == "mx_igae_indice")["datos"])))


D = al("2027-01-02")


# ---------------------------------------------------------------- los boletines
@pytest.mark.parametrize("cual", DICE)
def test_lee_cada_boletin_como_esta_escrito(cual):
    (tipo, mes), (salio, mide, valores) = cual.split(), DICE[cual]
    assert b.dia(TEXTOS[cual], mes) == salio and b.mide(TEXTOS[cual], mes, b.TIPOS[tipo][1]) == mide and b.una(tipo, TEXTOS[cual], salio) == valores
    for serie, valor in zip(b.TIPOS[tipo][0], valores):
        assert TODOS[serie][mide] == [valor, salio, b.ruta(tipo, mes)]


@pytest.mark.parametrize("mes", OPORTUNO)
def test_lee_el_indicador_oportuno(mes):
    x = TEXTOS[f"oportuno {mes}"]
    assert b.oportuno(x, b.dia(x, mes)) == OPORTUNO[mes]
    for m, valor in OPORTUNO[mes].items():
        assert valor in [y[0] for y in TODOS["oportuno"][m]]


def test_si_el_cuadro_y_la_oracion_no_dicen_lo_mismo_no_se_guarda():
    x = TEXTOS["igae 2026-12"]
    for mala in (x.replace("▲ 0.5 %", "▲ 0.9 %", 1), "nada que se entienda"):
        with pytest.raises(b.NoCuadra):
            b.una("igae", mala, "2026-12-23")


def test_los_boletines_estan_completos_y_en_orden():
    """Un mes que falte dejaría a los modelos sin el dato anterior. Solo falta noviembre de 2013, que INEGI no conserva, y por eso el historial empieza en enero de 2019."""
    for s in igae.NOMBRES:
        meses = sorted(m for m in D["boletines"][s] if m >= "2013-12")
        assert meses[0] <= "2014-01" and all(t.corre(a, -1) == c for a, c in zip(meses, meses[1:])), s
        assert all(t.corre(m, -1) <= x[1][:7] <= t.corre(m, -4) for m, x in D["boletines"][s].items()), s
    assert TODOS["igae"]["2020-04"][0] == -17.3 and TODOS["igae"]["2023-06"][2].startswith("https://www.cefp.gob.mx")  # el único que INEGI ya no tiene


def test_lo_que_sale_cada_dia_se_agrega_y_no_reemplaza():
    d, x = copy.deepcopy(D["boletines"]), {"igae": {"2026-10": .5}}
    del d["igae"]["2026-10"]
    trae = lambda tipo, mes: b"%PDF" if (tipo, mes) == ("igae", "2026-12") else None
    lee = b.lee_boletin
    try:
        b.lee_boletin = lambda tipo, mes, pdf: [("igae", "2026-10", [.5, "2026-12-23", b.ruta(tipo, mes)])]
        assert b.al_dia(d, "2026-12-26", trae, {"2026-11": -.5, "2026-12": .3}, x) == [] and d["igae"]["2026-10"][0] == .5
        assert d["eua"]["2026-11"][0] == -.12 and d["eua"]["2026-12"] == [.3, "2026-12-26", "OCDE, 2026-12-26"]
        del d["igae"]["2026-10"]
        faltan = b.al_dia(d, "2026-12-26", trae, {}, {"igae": {"2026-10": .9}})
        assert len(faltan) == 1 and "0.9" in faltan[0] and "2026-10" not in d["igae"]  # no dice lo mismo que los datos de INEGI
        assert [x for x in b.al_dia(d, "2027-01-02", lambda *a: None, {}, {}) if "igae de 2026-12" in x]  # diciembre ya se acabó y ese boletín no apareció
    finally:
        b.lee_boletin = lee


# ---------------------------------------------------------------- los modelos
@pytest.mark.parametrize("ronda, momento", [("2020-05", "encuesta"), ("2024-08", "antes"), ("2026-10", "encuesta"), ("2026-10", "antes")])
def test_ningun_modelo_ve_lo_que_salio_despues(ronda, momento):
    """Cambia por un valor absurdo todo lo que salió después del corte, también el dato que se pronostica. Nada se mueve."""
    corte, otro = igae.corte(D, ronda, momento), copy.deepcopy(D)
    for s in igae.NOMBRES:
        for x in otro["boletines"][s].values():
            x[0] = 99. if x[1] > corte else x[0]
    for x in otro["boletines"]["oportuno"].values():
        for y in x:
            y[0] = 99. if y[1] > corte else y[0]
    assert otro["boletines"]["igae"][ronda][0] == 99.
    a, c = igae.visto(D, ronda, momento), igae.visto(otro, ronda, momento)
    for r, m in igae.OBJETIVOS["igae_mes"]["rivales"].items():
        assert m["calcula"](a) == m["calcula"](c), r
    assert igae.movio(D, ronda, momento) == igae.movio(otro, ronda, momento)


@pytest.mark.parametrize("serie", igae.NOMBRES)
def test_un_boletin_que_falte_no_detiene_el_pronostico(serie):
    d = copy.deepcopy(D)
    del d["boletines"][serie]["2026-08"], d["boletines"][serie]["2026-09"]
    for ronda, momento in (("2026-10", "encuesta"), ("2026-11", "antes")):
        assert None not in [m["calcula"](igae.visto(d, ronda, momento)) for m in igae.OBJETIVOS["igae_mes"]["rivales"].values()] and igae.movio(d, ronda, momento)


@pytest.mark.parametrize("ronda, momento", [("2019-01", "antes"), ("2020-04", "encuesta"), ("2026-10", "encuesta"), ("2026-11", "antes")])
def test_lo_que_movio_cada_dato_suma_el_pronostico(ronda, momento):
    d, x = igae.visto(D, ronda, momento), igae.movio(D, ronda, momento)
    c = igae.OBJETIVOS["igae_mes"]["rivales"]
    assert x[0]["valor"] == pytest.approx(c["normal"]["calcula"](d), abs=1e-4) and x[-1]["valor"] == pytest.approx(c["promedio"]["calcula"](d), abs=1e-4)
    assert x[0]["valor"] + sum(y["cambio"] for y in x) == pytest.approx(x[-1]["valor"], abs=5e-4)
    assert all(y["sale"] <= igae.corte(D, ronda, momento) for y in x[1:]) and set(y["paso"] for y in x) <= set(igae_html.PASOS)


def test_el_factor_y_la_regla_a_mano():
    d = igae.visto(D, "2026-10", "encuesta")
    diez = sorted(x for m, x in d["x"]["igae"].items() if t.corre("2026-10", 120) <= m < "2026-10")
    assert len(diez) == 120 and igae._regla(d) == pytest.approx((diez[59] + diez[60]) / 2)


def test_los_resultados_publicados_se_repiten():
    """Los últimos doce meses, calculados de nuevo, contra lo que está guardado en pronosticos/."""
    guardado = {(x["momento"], x["competidor"], x["periodo"]): float(x["pronostico"]) for x in csv.DictReader((lab.CARPETA / "historico_igae.csv").open())}
    for momento in ("antes", "encuesta"):
        for ronda in igae.rondas(D, momento)[-12:]:
            if ronda in D["boletines"]["igae"]:
                for r, m in igae.OBJETIVOS["igae_mes"]["rivales"].items():
                    x = m["calcula"](igae.visto(D, ronda, momento))
                    if x is not None:
                        assert guardado[momento, r, ronda] == pytest.approx(x, abs=1e-4), (momento, r, ronda)


def test_cuanto_se_corrige_la_primera_cifra():
    """La página dice la mediana y cuántas cambiaron de signo. Aquí se cuentan de otra manera."""
    hoy = D["mx_igae_indice"]
    dif, signo = [], 0
    for m, x in D["boletines"]["igae"].items():
        if m <= "2025-11" and t.corre(m, 1) in hoy:
            y = (hoy[m] / hoy[t.corre(m, 1)] - 1) * 100
            dif.append(abs(y - x[0]))
            signo += round(y, 1) * round(x[0], 1) < 0
    c = igae.resumen_movio(D)["correccion"]
    assert c["n"] == len(dif) > 140 and c["signo"] == signo and .2 < c["mediana"] < .5
    assert c["mediana"] == pytest.approx(sorted(dif)[len(dif) // 2] if len(dif) % 2 else sum(sorted(dif)[len(dif) // 2 - 1:len(dif) // 2 + 1]) / 2, abs=1e-3)


def test_inegi_suele_contestar_sin_el_comercio_ni_los_servicios():
    """La página lo dice para que la comparación sea justa."""
    meses = [m for m, x in D["boletines"]["oportuno"].items() if len(x) > 1 and m in D["boletines"]["igae"]]
    ya = [m for m in meses if any(D["boletines"][s][m][1] <= D["boletines"]["oportuno"][m][-1][1] for s in ("mayoreo", "menudeo", "servicios"))]
    assert len(meses) > 60 and len(ya) / len(meses) < .25
    assert all(0 < (dt.date.fromisoformat(D["boletines"]["igae"][m][1]) - dt.date.fromisoformat(D["boletines"]["oportuno"][m][-1][1])).days <= 10 for m in meses)


# ---------------------------------------------------------------- el sello
def test_cuando_se_sella():
    """Un mes antes, hasta la víspera de la industria; y otra vez, solo el día anterior al dato."""
    dias = {x["fecha"]: x["nombres"] for x in PANEL["calendario"]}
    assert "Actividad industrial" in dias["2027-01-11"] and "Actividad económica (IGAE)" in dias["2027-01-25"]
    que = lambda hoy, d=D, panel=PANEL: [(m, mo, x["igae_mes"]) for m, mo, x in igae.ventanas(d, panel, hoy)]
    assert que("2026-12-31") == [] and que("2027-01-01") == que("2027-01-10") == [("2026-11", "antes", "2027-01-25")]
    con = copy.deepcopy(D)
    con["boletines"]["industria"]["2026-11"] = [.1, "2027-01-11", "inventado para la prueba"]
    assert que("2027-01-11", con) == que("2027-01-23", con) == que("2027-01-25", con) == [] and que("2027-01-24", con) == [("2026-11", "encuesta", "2027-01-25")]
    assert que("2027-01-05", panel=PANEL | dict(calendario=[])) == []  # sin fecha oficial no se sella


@pytest.fixture
def sellado(monkeypatch, tmp_path):
    """El pronóstico de noviembre como quedaría sellado el 2 de enero, y la página que lo enseña. Lo guardado crece a diario: aquí llega hasta octubre."""
    (tmp_path / "sellados").mkdir()
    for a in lab.CARPETA.glob("*.*"):
        (tmp_path / a.name).write_bytes(a.read_bytes())
    c = json.loads((tmp_path / "variables.json").read_text())
    for tema in c["temas"]:
        for o in tema["objetivos"]:
            o["vigente"] = [x for x in o["vigente"] if x["periodo"] <= "2026-10"] if o["id"] == "igae_mes" else o["vigente"]
    (tmp_path / "variables.json").write_text(json.dumps(c))
    a = tmp_path / "historico_igae.csv"
    primero, *filas = a.read_text().splitlines(keepends=True)
    col = primero.strip().split(",").index("periodo")
    a.write_text(primero + "".join(x for x in filas if x.split(",")[col] <= "2026-10"))
    monkeypatch.setattr(lab, "CARPETA", tmp_path)
    monkeypatch.setattr(sello, "CARPETA", tmp_path / "sellados")
    monkeypatch.setattr(motor, "TEMAS", {"igae": igae})
    monkeypatch.setattr(motor, "carga", lambda panel, hoy=None, **k: D | dict(hoy=hoy))
    x = motor.arma(PANEL, dt.datetime(2027, 1, 2, 14, 7, tzinfo=dt.timezone.utc), "abc", "https://github.com/JoseShota/observatorio-economico/actions/runs/1")
    sello.guarda(x)
    return x


def test_el_sello_lleva_lo_que_movio_cada_dato(sellado):
    assert set(sellado) == {f"2026-11/igae_mes--{r}--antes.json" for r in igae.OBJETIVOS["igae_mes"]["rivales"]} and sello.invalidos() == []
    x = sellado["2026-11/igae_mes--promedio--antes.json"]
    assert (x["periodo"], x["dato_desde"], x["corte"]) == ("2026-11", "2027-01-25", "2027-01-01") and x["movio"][-1]["valor"] == x["valor"]
    assert sellado["2026-11/igae_mes--oportuno--antes.json"]["valor"] == -.1 and "movio" not in sellado["2026-11/igae_mes--oportuno--antes.json"]


# ---------------------------------------------------------------- la página
limpio = lambda s: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s)).replace("\u00a0", " ")


def test_la_pagina_con_un_pronostico_sellado(sellado):
    s = igae_html.pagina(PANEL)
    x = limpio(s)
    assert "Esperamos que la actividad económica crezca 0.1 % en noviembre de 2026" in x and "Se sabrá el 25 de enero de 2027" in x and "no está sellado" not in x
    assert "Faltan la industria de México, que sale el 11 de enero, y el comercio y los servicios, que salen el 21 de enero." in x and "Sellado el 2 de enero de 2027" in x
    assert "Todavía es pronto" in x and "1 pronóstico guardado antes del dato, ninguno con resultado" in x
    assert x.count("Lo normal en diez años") == 2 and "Comercio y servicios" not in s[:s.index('id="historial"')]  # lo que no ha salido no tiene renglón


def test_la_equivalencia_en_un_anio(sellado):
    """Lo que ya se sabe de once meses más el pronóstico, hecho con los cambios mensuales."""
    o, = v.consulta(tema="igae")["objetivos"]
    g, i = v.actual(o), D["mx_igae_indice"]
    x = 1 + v.de(g)["valor"] / 100
    for m in range(1, 12):
        x *= i[t.corre("2026-11", m)] / i[t.corre("2026-11", m + 1)]
    assert max(i) == "2026-10" and igae_html.en_un_anio(PANEL, g) == pytest.approx((x - 1) * 100)
    assert igae_html.en_un_anio(PANEL, g | dict(periodo="2026-10")) is None  # ese mes ya se conoce


def _g(valor, observado=None):
    return dict(periodo="2026-11", momento="encuesta", observado=observado, pronosticos=[dict(rival="promedio", valor=valor)])


@pytest.mark.parametrize("valor, observado, dice", [
    (.3, None, "Esperamos que la actividad económica crezca 0.3 % en noviembre de 2026"), (-.24, None, "Esperamos que la actividad económica caiga 0.2 % en noviembre de 2026"),
    (.04, None, "Esperamos que la actividad económica casi no cambie en noviembre de 2026"), (.3, -.2, "Esperábamos que la actividad económica creciera 0.3 % en noviembre de 2026 y cayó 0.2 %"),
    (-.04, 0., "Esperábamos que la actividad económica casi no cambiara en noviembre de 2026 y no cambió")])
def test_la_primera_oracion(valor, observado, dice):
    assert igae_html.frase(_g(valor, observado)).replace("\u00a0", " ") == dice


def test_el_titulo_de_lo_que_lo_movio():
    x = lambda *c: [dict(paso="normal", cambio=0)] + [dict(paso=k, cambio=y) for k, y in c]
    f = igae_html.titulo_movio
    assert f(x(("previo", -.1), ("industria", .47), ("comercio", -.36)), False) == "Lo que más lo movió fue la industria de México: 0.5 puntos hacia arriba"
    assert f(x(("previo", -.1), ("comercio", -.36)), True) == "Lo que más lo ha movido son el comercio y los servicios: 0.4 puntos hacia abajo"
    assert f(x(("exportaciones", .2)), False) == "Lo que más lo movió fueron las exportaciones: 0.2 puntos hacia arriba"
    assert f(x(("previo", .04)), True) == "Hasta ahora casi nada lo ha movido" and f(x(("previo", .04)), False) == "Casi nada lo movió"
    assert f(x(), True) == "Todavía no sale ningún dato de ese mes"


def test_los_titulos_del_historial_salen_de_las_comparaciones():
    def m(normal=None, inegi=None, a=.36, b_=.5):
        c = [dict(rival="promedio", contra=r, menor_error=g, distinguible=bool(g)) for r, g in (("normal", normal), ("oportuno", inegi))]
        return dict(rivales=dict(promedio=dict(recm=a), normal=dict(recm=b_)), comparaciones=c)
    f = lambda vispera, con: igae_html.titulo_historial(None, vispera, con).replace("\u00a0", " ")
    assert f(m("promedio"), m()) == "Un día antes fallamos 28 % menos que la regla simple y casi lo mismo que INEGI"
    assert f(m("promedio"), m(inegi="promedio")).endswith("menos que INEGI") and f(m("promedio"), m(inegi="oportuno")).endswith("más que INEGI")
    assert f(m(), m()) == f(m("normal"), m()) == "Todavía no le ganamos con claridad a una regla simple"


def test_el_dato_que_mas_ensena_es_el_que_mas_baja_el_error():
    x = [dict(paso=k, recm=r) for k, r in (("normal", .53), ("previo", .52), ("industria", .38), ("comercio", .36))]
    assert igae_html.titulo_ensena(x) == "La industria de México es el dato que más enseña: con ella, el error baja de 0.52 a 0.38 puntos"
    x[-1]["recm"] = .1
    assert igae_html.titulo_ensena(x) == "El comercio y los servicios son los datos que más enseñan: con ellos, el error baja de 0.38 a 0.10 puntos"


def test_la_pagina_dice_lo_que_esta_guardado():
    """Cada cifra del historial, contra el archivo con el mes por mes: el error después de cada dato y cuántas veces fue el que más movió."""
    o = v._objetivos()["igae_mes"]
    filas = [x for x in csv.DictReader((lab.CARPETA / "igae_pasos.csv").open()) if x["periodo"][:4] not in ("2020", "2021")]
    m = next(x for x in o["movio"]["muestras"] if x["muestra"] == "sin_pandemia")
    assert len(filas) == m["n"] and [x["paso"] for x in m["pasos"]] == list(igae_html.PASOS)
    suma = [float(x["normal"]) for x in filas]
    for paso in m["pasos"]:
        if paso["paso"] != "normal":
            suma = [s + float(x[paso["paso"]] or 0) for s, x in zip(suma, filas)]
            mayor = sum(abs(float(x[paso["paso"]] or 0)) == max(abs(float(x[k] or 0)) for k in igae.PASOS) for x in filas)
            assert mayor == paso["mayor"], paso
        assert (sum((s - float(x["observado"])) ** 2 for s, x in zip(suma, filas)) / len(filas)) ** .5 == pytest.approx(paso["recm"], abs=2e-3)
    assert m["pasos"][-1]["recm"] == pytest.approx(vh._muestra(o | dict(historial=o["historial"]), "encuesta", "sin_pandemia")["rivales"]["promedio"]["recm"], abs=1e-3)


def test_cada_modelo_tiene_su_nombre_y_su_ficha():
    o = v._objetivos()["igae_mes"]
    assert set(o["rivales"]) <= set(vh.CORTO) and set(igae_html.FICHAS) == set(o["rivales"]) - {"promedio", "oportuno", "normal"}
    s = limpio(igae_html.pagina(p.copia()))
    assert all(f"{vh.CORTO[r]}." in s for r in igae_html.FICHAS)
