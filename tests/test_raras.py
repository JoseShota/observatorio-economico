"""Lo que dicen otras series y lo que casi no se ve: cada umbral de docs/carta.md cambia la oración cuando cambia el dato, y cada cuenta propia es la de una cifra publicada."""
import copy, datetime as dt, json, re, statistics
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import canasta, carta, carta_html, catalogo, fichas, indice, lecturas, main, panel as p, raras, temas, transforma as t

DIA = dt.date(2027, 1, 2)
RAIZ = Path(__file__).parent.parent


@pytest.fixture(scope="module")
def copia():
    """Las 95 series como estaban el 2 de enero de 2027: las 87 que había y las ocho de app/externos.py. No se actualiza: la copia del sitio cambia a diario."""
    lee = lambda que: json.loads((Path(__file__).parent / f"{que}_2027-01-02.json").read_text())
    return (x := lee("panel")) | dict(series=x["series"] + lee("externos"))


@pytest.fixture(autouse=True)
def ese_dia(monkeypatch):
    monkeypatch.setattr(carta, "hoy", lambda: DIA)


@pytest.fixture(scope="module")
def cartas(copia):
    """Una Carta por mes, de enero de 2010 a noviembre de 2026."""
    L, dia = [], dt.date(2010, 1, 31)
    while dia < dt.date(2026, 12, 28):
        L.append(carta.arma(copia, dia))
        dia = (dia + dt.timedelta(1)).replace(day=28) + dt.timedelta(4)
        dia -= dt.timedelta(dia.day)
    return L


limpio = lambda x: carta.llano(x).replace(carta.N, " ")


def dice(x):
    return " ".join(limpio(f["texto"]) for q in x["partes"] for f in q["frases"])


def datos(panel, id):
    return dict(map(tuple, next(s for s in panel["series"] if s["id"] == id)["datos"]))


def con(panel, **cambia):
    """El panel con otros datos en algunas series. Solo para probar que la regla cambia de lado: nada de esto sale de aquí."""
    x = copy.copy(panel)
    x["series"] = [s | dict(datos=[[q, v] for q, v in cambia[s["id"]](dict(map(tuple, s["datos"]))).items()]) if s["id"] in cambia else s for s in panel["series"]]
    return x


def doce(d, q):
    """La suma de doce meses que terminan en `q`, uno por uno."""
    suma = 0
    for _ in range(12):
        suma, q = suma + d[q], t.corre(q, 1)
    return suma


# ---------------------------------------------------------------- contra lo publicado
def test_los_meses_de_importaciones_que_pagan_las_reservas(copia):
    """Banxico, estado de cuenta del 30 de diciembre de 2025: 252,130 millones de dólares. INEGI, boletín de enero de 2026: importaciones de 664,066 millones en 2025."""
    x = carta.arma(copia, dt.date(2026, 2, 5))
    assert round(252130 / (664066 / 12), 1) == 4.6 == round(carta.valor("cobertura 2025-12", x["_e"]), 1)
    assert "Las reservas internacionales pagan 4.6 meses de importaciones en diciembre" in dice(x)


def test_lo_que_compran_las_remesas(copia):
    """CEMLA, Notas de Remesas 2026-3: de 2020 a 2025 las remesas pasaron de 100 a 148.2 en dólares, 131.7 en pesos y 100.7 en pesos constantes.
    Banxico corrigió después los dólares, así que se compara lo que es cuenta nuestra: pasar de dólares a pesos y de pesos a pesos constantes."""
    R, f, I = datos(copia, "mx_remesas_mes"), datos(copia, "usdmxn"), indice.meses()
    usd, pesos, real = ({q: v * k(q) for q, v in R.items() if q >= "2020-01"} for k in (lambda q: 1, lambda q: f[q], lambda q: f[q] / I[q]))
    crece = lambda d: doce(d, "2025-12") / doce(d, "2020-12")
    assert crece(pesos) / crece(usd) == pytest.approx(131.7 / 148.2, abs=.001) and crece(real) / crece(pesos) == pytest.approx(100.7 / 131.7, abs=.001)
    x = carta.arma(copia)
    assert carta.valor("remesas_reales 2026-10", x["_e"]) == pytest.approx((real["2026-10"] / real["2025-10"] - 1) * 100)
    assert "Las remesas crecieron 6.3 % en dólares en un año en octubre; en pesos y sin inflación, crecieron 2.5 %." in dice(x)


def test_quien_necesita_mas_horas(copia):
    """INEGI, ENOE del tercer trimestre de 2026: 6.9 % de los ocupados, 4.1 millones, contra 1,800,080 desocupados."""
    assert 4.1e6 / 1800080 >= carta.DOBLE
    assert "En el tercer trimestre, 6.9 % de quienes trabajan necesitaban y podían trabajar más horas, contra 7.2 % un año antes; son más del doble que los desocupados." in dice(carta.arma(copia))


def test_las_exportaciones_sin_temporada(copia):
    """INEGI, boletín 808/26: en noviembre de 2026 las exportaciones crecieron 1.19 % en el mes con series desestacionalizadas. El 44.3 % anual es de la serie original, y la página dice 40.2."""
    X, M = datos(copia, "mx_exportaciones"), datos(copia, "mx_importaciones")
    assert round((X["2026-11"] / X["2026-10"] - 1) * 100, 2) == 1.19
    assert sum(v for q, v in X.items() if q[:4] == "2026") == pytest.approx(794.5, rel=.01) and sum(v for q, v in M.items() if q[:4] == "2026") == pytest.approx(783.7, rel=.01)
    assert "En noviembre, las exportaciones crecieron 40.2 % en un año y las importaciones, 38.6 %, en dólares." in dice(carta.arma(copia)) and "fue de 40.2 % y el original, de 44.3 %" in (RAIZ / "docs/carta.md").read_text()


# ---------------------------------------------------------------- las preguntas: cada umbral, de los dos lados
def sigue(d, n, cambio, desde=12):
    """Los últimos `n` meses, con ese cambio porcentual contra un año antes."""
    return d | {q: d[t.corre(q, desde)] * (1 + cambio / 100) for q in list(d)[-n:]}


def test_las_exportaciones_solo_si_se_salen_de_lo_comun(copia):
    auge, tambien, no = "las exportaciones crecieron", "Ese auge de las exportaciones también se ve en lo que producen las fábricas.", "Ese auge de las exportaciones no se ve en lo que producen las fábricas."
    assert no in dice(carta.arma(copia))
    y = dice(carta.arma(con(copia, mx_manufactura=lambda d: d | {q: 9.0 for q in list(d)[-3:]})))
    assert tambien in y and no not in y
    assert auge not in dice(carta.arma(con(copia, mx_exportaciones=lambda d: sigue(d, 3, 6)))) and "las exportaciones" not in dice(carta.arma(con(copia, mx_exportaciones=lambda d: sigue(d, 1, -1))))
    y = dice(carta.arma(con(copia, mx_exportaciones=lambda d: sigue(d, 3, -30), mx_manufactura=lambda d: d | {q: -9.0 for q in list(d)[-3:]})))
    assert "las exportaciones cayeron 30.0 % en un año" in y and "Esa caída de las exportaciones también se ve en lo que producen las fábricas." in y


def test_quien_construye(copia):
    frase = "El impulso de la construcción no parece venir de dinero nuevo de fuera."
    sube, poca = lambda d: d | {q: 20.0 for q in list(d)[-3:]}, lambda d: d | {list(d)[-1]: 1.0}
    assert "La construcción" not in dice(carta.arma(copia))
    y = dice(carta.arma(con(copia, mx_construccion=sube, mx_ied_nueva=poca)))
    assert "La construcción creció 20.0 % en un año en octubre. La inversión extranjera nueva sumó 1.0 mil millones de dólares en los cuatro trimestres que terminaron en el tercer trimestre, contra" in y and frase in y
    assert frase not in dice(carta.arma(con(copia, mx_construccion=sube, mx_ied_nueva=lambda d: d | {list(d)[-1]: 30.0})))
    y = dice(carta.arma(con(copia, mx_construccion=lambda d: d | {q: -20.0 for q in list(d)[-3:]}, mx_ied_nueva=poca)))
    assert "La construcción cayó 20.0 %" in y and frase not in y and "inversión extranjera nueva" not in y


def test_mas_del_doble(copia):
    otro = lambda v: lambda d: d | {list(d)[-1]: v}
    doble = lambda x: "son más del doble que los desocupados" in dice(carta.arma(x))
    justo = carta.DOBLE * 2.8 / .972  # con la desocupación en 2.8 %, lo que hace falta
    fija = dict(mx_desempleo=lambda d: d | {q: 2.8 for q in ("2026-07", "2026-08", "2026-09")})
    assert doble(con(copia, mx_subocupacion=otro(justo + .01), **fija)) and not doble(con(copia, mx_subocupacion=otro(justo - .01), **fija))


@pytest.mark.parametrize("credito, tasa, esperada", [
    (1.0, -.5, "más baja que un año antes, el crédito crece más."), (.9, -.5, "más baja que un año antes, el crédito crece casi igual."), (-1.0, -.5, "más baja que un año antes, el crédito crece menos."),
    (-1.0, .5, "más alta que un año antes, el crédito crece menos."), (3.0, .25, None), (3.0, 0, None)])
def test_el_credito_y_la_tasa(copia, credito, tasa, esperada):
    x = con(copia, mx_credito=lambda d: d | {"2026-11": 6.0, "2025-11": 6.0 - credito}, mx_tasa_objetivo=lambda d: d | {"2026-11": 6.25, "2025-11": 6.25 - tasa})
    x = carta.arma(x)
    assert not x["omitidas"] and "Descontada la inflación, el crédito de los bancos creció 6.0 % en el año que terminó en noviembre" in dice(x)
    assert (f"0.5 puntos {esperada}" in dice(x)) if esperada else "el crédito crece" not in dice(x)


def test_el_colchon_de_tres_meses(copia):
    doce_ = doce(datos(copia, "mx_importaciones"), "2026-11") / 12
    y = dice(carta.arma(copia))
    assert "pagan 3.7 meses de importaciones en noviembre, contra 4.6 un año antes, aunque en dólares crecieron 2.4 %. Las reservas alcanzan para más de los tres meses de importaciones que suelen usarse como mínimo." in y
    for meses, dicen in ((3.01, "más"), (2.99, "menos")):
        y = dice(carta.arma(con(copia, mx_reservas=lambda d: {q: v for q, v in d.items() if q < "2026-11"} | {"2026-11": meses * doce_})))
        assert f"Las reservas alcanzan para {dicen} de los tres meses" in y and "aunque en dólares" not in y


def test_llegan_mas_dolares_y_compran_menos(copia):
    """En octubre de 2026 las dos cifras suben, así que no hay lectura. Con las remesas de agosto, las dos bajan; con un poco más de dólares, van en sentidos contrarios."""
    dicen = lambda v: dice(carta.arma(con(copia, mx_remesas_mes=lambda d: d | {"2026-10": d["2025-10"] * (1 + v / 100)})))
    assert "aquí compran" not in dicen(6.3) and "aquí compran" not in dicen(-5)
    assert "Llegan más dólares de remesas que hace un año, pero aquí compran menos." in dicen(2)


def test_lo_que_no_hay_no_se_dice(copia):
    """Si falta una serie, su pregunta no sale y las demás siguen."""
    for id, frase in dict(mx_importaciones="Las reservas internacionales", mx_credito_vivienda="crédito de los bancos", mx_remesas_mes="remesas", mx_subocupacion="más horas", mx_manufactura="las exportaciones").items():
        x = carta.arma(copia | dict(series=[s for s in copia["series"] if s["id"] != id]))
        assert not x["omitidas"] and frase in dice(carta.arma(copia)) and frase not in dice(x), id


# ---------------------------------------------------------------- lo que casi no se ve
def test_que_es_un_extremo():
    meses = lambda *v: {t.corre("2026-12", len(v) - 1 - i): x for i, x in enumerate(v)}
    llano_ = [5.0, 6.0] * 65  # diez años y diez meses
    assert raras.extremo(meses(*llano_, 7.0), 1) == (True, None) and raras.extremo(meses(*llano_, 4.0), 1) == (False, None) and raras.extremo(meses(*llano_, 5.5), 1) is None
    assert raras.extremo(meses(*llano_, 6.04), 1) is None and raras.extremo(meses(*llano_, 6.05 + .001), 1) == (True, None)  # cuenta lo que se escribe
    assert raras.extremo(meses(9.0, *llano_, 7.0), 1) == (True, t.corre("2026-12", 131)) and raras.extremo(meses(*llano_[:-20], 9.0, *llano_[:20], 7.0), 1) is None
    assert raras.extremo(meses(*llano_, 7.0, 7.0, 7.0), 1) == (True, None) and raras.extremo(meses(5.0, 5.0, 5.0), 1) is None  # una tasa que no se mueve cuenta como un solo periodo
    assert raras.extremo(meses(7.0, *llano_, 7.0), 1) == (True, t.corre("2026-12", 131))  # «desde» es la última vez que estuvo igual


def test_las_de_hoy(copia):
    R = carta.arma(copia)["raras"]
    assert [(f["serie"], f["sube"], f["a_la_vista"]) for f in R["series"]] == [("us_imp_mexico", True, True), ("us_imp_china", False, False), ("us_imp_canada", False, False), ("mx_deuda", True, True)] and R["comparadas"] == 80
    assert [limpio(f["texto"]) for f in R["series"]][1:] == ["El peso de China en lo que importa Estados Unidos sigue en 7.8 % en octubre, lo más bajo desde al menos 2000.", "El peso de Canadá en lo que importa Estados Unidos bajó a 10.8 % en octubre, lo más bajo desde al menos 2000.",
                                                             "La deuda del sector público llegó a 51.0 % del PIB en octubre, lo más alto desde al menos 2000."]
    assert "la menor desde marzo de 2007" in dice(carta.arma(copia))  # la diferencia con la Reserva Federal también es rara, pero ya se dijo arriba


def test_cuantas_es_comun_que_haya(cartas):
    """La página dice que la mitad de los meses tuvo entre cuatro y nueve. Si cambia la regla o entran series, hay que volver a contar."""
    n = [len(x["raras"]["series"]) for x in cartas if x["fecha"] >= "2012"]
    a, _, b = statistics.quantiles(n, n=4)
    assert len(n) == 179 and (a, b) == raras.COMUN and {x["raras"]["comparadas"] for x in cartas} <= set(range(64, 81))


def test_las_cartas_de_dieciseis_anios_no_llevan_una_cifra_equivocada(cartas):
    assert len(cartas) == 203 and not [(x["fecha"], o) for x in cartas for o in x["omitidas"]]
    for x in cartas:
        texto = dice(x) + " " + " ".join(limpio(f["texto"]) for f in x["raras"]["series"])
        assert not re.search(r"\bnan\b|None|  | ,|\.\.|\bde el\b|\ba el\b|[-−]0\.0+\b|(creció|cayó|crecieron|cayeron) 0\.0 ", texto), x["fecha"]
    todas = [(f["serie"], f["sube"]) for x in cartas for f in x["raras"]["series"]]
    assert len({i for i, _ in todas}) > 55
    grupos = {i: n for x in temas.TEMAS for n, ids in x.grupos for i in ids}
    for x in cartas:
        vista = [f["serie"] for f in x["raras"]["series"] if f["a_la_vista"]]
        assert len(vista) <= raras.A_LA_VISTA and bool(vista) == bool(x["raras"]["series"]) and len({grupos[i] for i in vista}) >= len(vista) - 1, x["fecha"]


@pytest.mark.parametrize("veces", [20, .01])  # el gasto de los viajeros se multiplicó por siete al terminar la pandemia, así que un extremo tiene que ser mayor
def test_toda_serie_sabe_decir_que_es_rara(copia, veces):
    """Con el último dato de cada serie llevado a un extremo, todas las que se pueden comparar tienen su oración y ninguna cifra queda sin comprobar."""
    def lejos(d):
        lo, hi = min(d.values()), max(d.values())
        return d | {list(d)[-1]: hi + 1 + (hi - lo) / 2 if veces > 1 else lo - 1 - (hi - lo) / 2}
    ids = [s["id"] for s in copia["series"] if raras.compara(s)]
    for id in ids:
        f = (lambda d: d | {list(d)[-1]: list(d.values())[-13 if len(list(d)[-1]) == 7 and "Q" not in list(d)[-1] else -5] * veces}) if id in fichas.CRECEN else lejos
        y = con(copia, **{id: f})
        S = {s["id"]: s for s in y["series"]}
        x = carta.arma(y)
        R = raras.busca([S[id]], lambda q: t.periodo(q))
        assert len(R["series"]) == 1 and R["series"][0]["sube"] == (veces > 1), id
        assert not carta.fallas(R["series"][0]["texto"], x["_e"] | dict(datos=x["_e"]["datos"] | dict(series=S))), (id, R["series"][0]["texto"])


def test_las_series_que_no_se_comparan(copia):
    """Las anuales y las de la ENOE no juntan 40 datos en diez años; otras dos ya son el cambio en un año de otra, y los salarios tienen un salto sin explicar."""
    fuera = {s["id"] for s in copia["series"] if not raras.compara(s)}
    assert raras.FUERA < fuera and {s["id"] for s in copia["series"] if s["frec"] == "A"} < fuera and fuera - raras.FUERA - {s["id"] for s in copia["series"] if s["frec"] == "A"} == {"mx_informalidad", "mx_subocupacion", "mx_participacion"}
    s = next(s for s in copia["series"] if s["id"] == "mx_deuda")
    assert raras.compara(s) and not raras.compara(s | dict(avisos=["atrasada: 200 días"]))
    assert {s["unidad"] for s in catalogo.SERIES if s["frec"] != "A" and s["id"] not in fichas.CRECEN | {"us_nomina"}} <= set(raras.UNIDAD)  # una unidad nueva necesita sus palabras


# ---------------------------------------------------------------- dónde sale
@pytest.fixture
def api(monkeypatch, copia, tmp_path):
    monkeypatch.setattr(p, "_panel", copia)
    monkeypatch.setattr(p, "vencido", lambda: False)
    monkeypatch.setattr(lecturas, "CARPETA", tmp_path)
    return TestClient(main.app)


def test_la_portada_las_ensena(api, copia):
    h = api.get("/").text
    s = h[h.index('<section class="raras">'):].split("</section>")[0]
    assert h.index('id="finanzas"') < h.index('class="raras"') < h.index('id="esperamos"')
    assert "Cuatro series están en su punto más alto o más bajo de diez años" in s and s.count('<div class="tendencia"') == 4 and s.count("class=detalle") == 2 and "<summary>Ver las otras dos</summary>" in s
    assert '<a href="/serie/mx_deuda">La deuda del sector público</a> llegó a' in s and "Cada día se revisan 80 series. No es una alarma: desde 2012, la mitad de los meses tuvo entre cuatro y nueve así." in s
    plana = copia | dict(series=[s for s in copia["series"] if not s["id"].startswith("us_imp") and s["id"] != "mx_deuda"])
    assert 'class="raras"' not in carta_html.pagina(plana)
    assert 'class="raras"' in api.get("/carta/2022-09-30").text


def test_el_detalle_y_su_boton(api):
    h = api.get("/").text
    for y in ("los sectores, el último mes, la inversión, las exportaciones y los aranceles", "los puestos del IMSS y quién necesita más horas", "la votación, la tasa real, la Reserva Federal y el crédito", "cuánto llega a los precios, las reservas y las remesas"):
        assert f"Ver {y}</" in h
    assert 'class="detalle">En <' not in h and re.search(r'<p class="detalle">Descontada la inflación, el crédito', h)  # lo de otra serie va en su propio párrafo


def test_el_sector_externo_lleva_lo_suyo(api):
    h, tasas = api.get("/exterior").text, api.get("/tasas").text
    for y in ("las exportaciones crecieron", "Las reservas internacionales pagan", "Las remesas crecieron"):
        assert y in h
    assert h.count("<p>", h.index('class="relato"'), h.index("</div>", h.index('class="relato"'))) == 3 and "</p><p>Descontada la inflación, el crédito" in tasas and tasas.count("<b>El tipo de cambio.</b>") == 1
    assert "no se ve en lo que producen las fábricas" in api.get("/produccion").text and "Las reservas internacionales pagan" in tasas and "Las remesas crecieron" not in tasas


def test_la_api_las_da_con_su_cifra(copia):
    r = carta.consulta(copia)
    R = r["raras"]
    assert R["comun"] == [4, 9] and R["comparadas"] == 80 and all("](" not in f["texto"] for f in R["series"]) and "aparte" not in json.dumps(r) and '"tema": "externo"' not in json.dumps(r)
    origen = {y["escrito"]: y["origen"] for y in r["cifras"]}
    assert "Reservas internacionales entre el promedio de doce meses de importaciones" in origen["3.7 meses"] and any("Remesas en pesos, sin inflación" in y["origen"] for y in r["cifras"])
    assert any(y["origen"].startswith("Última vez que estuvo igual o más abajo") for y in r["cifras"])


def test_cada_umbral_esta_escrito():
    """docs/carta.md dice los mismos cortes que el código."""
    guia = (RAIZ / "docs/carta.md").read_text()
    assert (carta.DOBLE, carta.MUEVE, carta.CREDITO, carta.MESES, raras.MINIMO, raras.COMUN, raras.A_LA_VISTA) == (2.2, .5, 1, 3, 40, (4, 9), 4)
    for y in ("2.2 veces o más", "la tasa cambió medio punto o más", "si cambió un punto o más", "de los tres meses", "Hacen falta 40 datos en diez años", "tuvo entre cuatro y nueve", "hasta cuatro"):
        assert y in guia, y
