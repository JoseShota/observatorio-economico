"""Aprender: que cada respuesta diga lo que dicen los datos, que los títulos cambien con ellos y que ninguna palabra enlazada falte en el glosario."""
import copy, datetime as dt, json, re
from pathlib import Path

import pytest

from app import aprender as a, catalogo, compartir, dibujo, glosario as g, paginas, revisiones, transforma as t
from app.dibujo import num

DIA = dt.date(2026, 12, 28)
CORTES = [dt.date(y, m, 28) for y in range(2012, 2027) for m in (2, 5, 8, 11)]


@pytest.fixture(scope="module")
def fijo():
    """Los datos del 28 de diciembre de 2026, para comprobar cifras escritas."""
    return json.loads((Path(__file__).parent / "panel_2026-12-28.json").read_text())


@pytest.fixture(scope="module")
def sitio_():
    """La última copia del sitio, con todas las series. Cambia a diario: aquí solo se prueba lo que debe cumplirse con cualquier dato."""
    return json.loads(revisiones.SEMILLA.read_text())


def llano(x):
    return re.sub(r"<[^>]+>", "", x).replace("\u00a0", " ")


def con(panel, **cambios):
    """El mismo panel con otros datos: {serie: función que recibe {periodo: valor} y lo cambia}."""
    x = copy.deepcopy(panel)
    for s in x["series"]:
        if s["id"] in cambios:
            d = dict(map(tuple, s["datos"]))
            cambios[s["id"]](d)
            s["datos"] = [[p, v] for p, v in sorted(d.items())]
    return x


def ultimo(v, antes=None):
    """Cambia el último dato y, si se pide, el de un año antes."""
    def f(d):
        p = max(d)
        d[p] = v
        if antes is not None:
            d[t.corre(p, 12)] = antes
    return f


# ---------------------------------------------------------------- las cinco preguntas
def test_las_cinco_preguntas_con_el_dato_de_diciembre(fijo):
    T = a.Todo(fijo, DIA)
    D = T.piezas["inflacion"]
    r = {q: (x[0], llano(" ".join(x[1]))) for q, x in a.responde(D, T)}
    assert T.hoy == "inflacion" and a.titulo(D).replace("\u00a0", " ") == "Cinco preguntas para entender una inflación de 4.68 %"
    assert "con 1,000 pesos hoy se llena con 1,047" in a.en_pesos(D, T)
    assert r["¿Es alto o es bajo?"][0] == "Arriba del rango de Banxico." and "entre 2 y 4 %" in r["¿Es alto o es bajo?"][1] and "en cambio, es normal" in r["¿Es alto o es bajo?"][1]
    assert ("La cifra anual subió de 3.80 a 4.68 % porque entró una quincena con 1.02 % y salió la de hace un año, con 0.17 %. En esas fechas lo común es 0.40 %. Lo raro es la de ahora, así que no es solo efecto base."
            in r["¿Es el nivel o es el cambio?"][1])
    # el promedio de seis quincenas, calculado aparte
    v = [x for _, x in next(s for s in fijo["series"] if s["id"] == "mx_inflacion_q")["datos"]]
    assert f"dan {num(sum(v[-6:]) / 6)} %; las seis anteriores, {num(sum(v[-12:-6]) / 6)} %" in r["¿Hacia dónde va?"][1] and r["¿Hacia dónde va?"][0] == "Los precios suben más rápido."
    T = a.Todo(fijo)  # la tasa de diciembre ya se sabe, aunque el mes no termine
    b = T.piezas["tasa-de-banxico"]
    assert "Hace un año estaba en 7.00 %, así que bajó 0.75 puntos" in llano(" ".join(a.nivel(b, T)[1])) and a.rumbo(b, T)[0] == "Sin cambios desde noviembre de 2026."


def test_las_doce_piezas_contestan_todo_con_el_dato_de_hoy(sitio_):
    T = a.Todo(sitio_)
    assert set(T.piezas) == set(a.PIEZAS) == set(a.ORDEN) and T.vivo
    for id, D in T.piezas.items():
        for q, r in a.responde(D, T):
            assert r and r[0].endswith(".") and " ".join(r[1]).strip() and r[2], (id, q)


@pytest.mark.parametrize("anio", range(2012, 2027))
def test_nada_se_escribe_mal_con_los_datos_de_otras_fechas(sitio_, anio):
    n = 0
    for corte in [c for c in CORTES if c.year == anio]:
        T = a.Todo(sitio_, corte)
        for id, D in T.piezas.items():
            assert t.corre(D.p, 0) <= f"{corte:%Y-%m}~", (id, corte)  # nada posterior al corte
            textos = [a.titulo(D), a.en_pesos(D, T)]
            for _, r in a.responde(D, T):
                if r:
                    n += 1
                    textos += [r[0], " ".join(x for x in r[1] if x)]
                    assert not re.search(r"None|nan|NaN|inf\b", llano(r[2]))
            x = llano(" ".join(textos))
            malo = re.search(r"None|\bnan\b|\{|\}|  |\.\.|,,| \.| ,|\bde el\b|\ba el\b|−0(\.0+)?(?![\d.])|(crezca|caiga|subió|bajó|subieron|bajaron|cayó|creció|más|menos) −|(subió|bajó|subieron|bajaron) 0(\.0+)? ", x)
            assert not malo, (id, corte, x[max(0, malo.start() - 60):malo.end() + 40])
    assert n > 100


def test_cada_respuesta_coincide_con_sus_datos(sitio_):
    """Se vuelve a calcular aparte lo que afirma cada oración, en sesenta fechas."""
    vistas = set()
    for corte in CORTES:
        T = a.Todo(sitio_, corte)
        for id, D in T.piezas.items():
            r = dict(zip("encaja alto nivel rumbo real".split(), (x for _, x in a.responde(D, T))))
            if r["alto"] and not D.z["serie"].startswith("mx_inflacion"):
                v, q = sorted(D.diez), r["alto"][0]
                esperado = {"Inusualmente alto.": lambda x: x > dibujo.cuantil(v, .9), "Inusualmente bajo.": lambda x: x < dibujo.cuantil(v, .1), "Alto.": lambda x: dibujo.cuantil(v, .7) < x <= dibujo.cuantil(v, .9),
                            "Bajo.": lambda x: dibujo.cuantil(v, .1) <= x < dibujo.cuantil(v, .3), "Normal.": lambda x: dibujo.cuantil(v, .3) <= x <= dibujo.cuantil(v, .7)}
                assert esperado[q](D.crudo), (id, corte, q)
                m = re.search(r"encima de (\d+) de cada cien", " ".join(r["alto"][1]))
                assert m is None or abs(int(m[1]) - 100 * sum(x < D.crudo for x in v) / len(v)) <= 1, (id, corte)
                vistas.add(q)
            if r["nivel"] and D.z["anual"] and id != "inflacion":
                x, hace = llano(" ".join(r["nivel"][1])), D.d.get(t.corre(D.p, 12))
                if hace is not None:
                    suma = ((1 + hace / 100) * (1 + D.crudo / 100) - 1) * 100
                    m = re.search(r"un nivel ([\d.]+) % (arriba|abajo) de hace dos años", x)
                    assert float(m[1]) == pytest.approx(abs(suma), abs=.051) and (m[2] == "arriba") == (suma > 0) if m else abs(suma) < .051, (id, corte, x)
                    pesa = abs(round(hace, 1)) > .5 and abs(round(hace, 1)) >= abs(D.v) / 4
                    assert ("Todo el avance es recuperación" in x) == (pesa and hace < 0 < D.v and round(suma, 1) <= 0), (id, corte, x)
                    assert ("Una parte del avance es recuperación" in x) == (pesa and hace < 0 < D.v and round(suma, 1) > 0), (id, corte, x)
                    assert ("efecto base" in x) == (pesa and hace * D.v < 0), (id, corte, x)
                    vistas |= set(re.findall(r"Todo el avance|Una parte del avance|Una parte de la caída|La caída no borra", x))
            if r["rumbo"] and not id.startswith("tasa") and not D.diario:
                V, k, q = [v for _, v in D.datos], D.k, r["rumbo"][0]
                m1, m0 = sum(V[-k:]) / k, sum(V[-2 * k:-k]) / k
                sube = {"Crece más rápido.": True, "Cae menos que antes.": True, "Hacia arriba.": True, "Los precios suben más rápido.": True, "Dejó de caer.": True, "Sin un rumbo claro.": None}.get(q, False)
                assert sube is None or (m1 > m0) == sube, (id, corte, q)
                if sube is not None and D.z["anual"]:
                    r1 = round(m1, D.dec)
                    assert q.startswith(("Crece", "Los precios suben") if r1 > 0 else ("Cae", "Los precios bajan") if r1 < 0 else ("Dejó", "Los precios ya no")), (id, corte, q, m1)
                vistas.add(q)
            if r["rumbo"] and id.startswith("tasa"):
                vistas.add(r["rumbo"][0].split(" desde")[0])
    # las reglas se probaron de los dos lados
    assert {"Alto.", "Bajo.", "Normal.", "Inusualmente alto.", "Inusualmente bajo.", "Todo el avance", "Una parte del avance", "Una parte de la caída", "La caída no borra", "Crece más rápido.", "Crece más despacio.",
            "Cae.", "Cae menos que antes.", "Hacia arriba.", "Hacia abajo.", "Sin un rumbo claro.", "Los precios suben más rápido.", "Los precios suben más despacio.", "Acaba de subir.", "Acaba de bajar.", "Sin cambios"} <= vistas


@pytest.mark.parametrize("id, serie, v, dice", [
    ("actividad", "mx_igae", 3.1, "que la economía crezca 3.1 %"), ("actividad", "mx_igae", -0.4, "que la economía caiga 0.4 %"), ("actividad", "mx_igae", 0.04, "que la economía no crezca"),
    ("consumo", "mx_consumo", -2.0, "que el consumo caiga 2.0 %"), ("desocupacion", "mx_desempleo", 3.25, "una desocupación de 3.2 %"), ("tasa-de-banxico", "mx_tasa_objetivo", 6.0, "una tasa de Banxico de 6.00 %")])
def test_el_titulo_cambia_con_el_dato(fijo, id, serie, v, dice):
    T = a.Todo(con(fijo, **{serie: ultimo(v)}))
    assert a.titulo(T.piezas[id]).replace("\u00a0", " ") == f"Cinco preguntas para entender {dice}"


def test_efecto_base_y_recuperacion(fijo):
    def dice(v, antes):
        T = a.Todo(con(fijo, mx_igae=ultimo(v, antes)), DIA)
        return llano(" ".join(a.nivel(T.piezas["actividad"], T)[1]))
    assert "Una parte del avance es recuperación. A eso se le llama efecto base." in dice(5.0, -2.0) and "un nivel 2.9 % arriba de hace dos años" in dice(5.0, -2.0)
    assert "Todo el avance es recuperación" in dice(1.0, -5.0) and "un nivel 4.0 % abajo" in dice(1.0, -5.0)
    assert "Una parte de la caída es regreso" not in dice(-1.0, 5.0) and "La caída no borra lo ganado" in dice(-1.0, 5.0) and "cuánto menos se produjo" in dice(-1.0, 5.0)
    assert not any("recuperación" in x or "efecto base" in x for x in (dice(2.0, 3.0), dice(-22.1, 0.2), dice(4.0, -0.4)))  # un año antes casi quieto no explica nada


def test_en_la_inflacion_dice_si_lo_raro_es_lo_que_entra_o_lo_que_sale(fijo):
    q = {p: v for p, v in a.Todo(fijo, DIA).e["quincenas"].items()}
    p = max(q)

    def dice(entra, sale, anual, antes):
        T = a.Todo(con(fijo, mx_inflacion_q=lambda d: d.update({p: anual, t.corre(p, 1): antes})), DIA)
        T.e["quincenas"] = q | {p: entra, t.corre(p, 24): sale}
        return llano(" ".join(a.nivel(T.piezas["inflacion"], T)[1]))
    assert "Lo raro fue la de hace un año, así que es efecto base." in dice(.42, -.30, 4.5, 3.8) and "Lo raro es la de ahora, así que no es solo efecto base." in dice(1.0, .4, 4.4, 3.8)
    assert "común" not in dice(.45, .40, 3.85, 3.80) and "bajó de 4.00 a 3.60 % porque entró una quincena con 0.00 % y salió la de hace un año, con 0.40 %" in dice(0.0, .40, 3.6, 4.0)
    assert "La cifra anual no cambió, pues la que entró, con 0.40 %, se parece a la que salió, con 0.40 %." in dice(.40, .40, 3.8, 3.8) and "porque" not in dice(.10, .40, 4.0, 3.8)  # no cuadra: no lo dice


def test_si_falta_una_serie_la_pagina_sigue(sitio_):
    sin = dict(sitio_, series=[s for s in sitio_["series"] if s["id"] not in ("us_industria", "mx_salario_nominal", "mx_adelantado", "mx_igae_indice")])
    h = a.pagina(sin)
    assert "industria-de-eua" not in h.split('id="mapa"')[1].split('id="palabras"')[0] and h.count('class="pregunta"') == 5
    assert "no está disponible" in a.pagina(sin, "industria-de-eua") and a.ejemplos(sin).count("<section") == 1


# ---------------------------------------------------------------- las figuras
def test_los_puntos_y_la_regla_usan_la_misma_escala(sitio_):
    T = a.Todo(sitio_)
    for id, D in T.piezas.items():
        rango = a.fichas.FICHAS[D.serie]["rango"]
        regla, X = dibujo.regla(D.datos, D.crudo if D.diario else None, rango, D.dec, ambos=True)[0], a.escala(D, rango)
        assert float(re.search(r'class="ultimo" style="left:([\d.]+)%', regla)[1]) == pytest.approx(X(D.crudo), abs=.06), id
        assert float(re.search(r'class="franja" style="left:([\d.]+)%', regla)[1]) == pytest.approx(X(dibujo.cuantil(D.diez, .1)), abs=.06), id


@pytest.mark.parametrize("m", [a.GRANDE, a.CHICO], ids=["computadora", "celular"])
def test_ninguna_flecha_pasa_por_encima_de_una_pieza(m):
    centros = {k: a._centro(k, m) for k in a.PIEZAS}
    assert len(set(centros.values())) == len(a.PIEZAS) and all(m["bw"] / 2 <= x <= m["w"] - m["bw"] / 2 + .1 and m["bh"] / 2 <= y <= m["h"] - m["bh"] / 2 + .1 for x, y in centros.values())
    assert m["dx"] > m["bw"] and m["dy"] > m["bh"] and len({f[:2] for f in a.FLECHAS}) == len(a.FLECHAS)
    for desde, hasta, _ in a.FLECHAS:
        x0, y0, x1, y1, _ = a.flecha(desde, hasta, m)
        for k, (cx, cy) in centros.items():
            for i in range(101):
                x, y = x0 + (x1 - x0) * i / 100, y0 + (y1 - y0) * i / 100
                assert abs(x - cx) > m["bw"] / 2 or abs(y - cy) > m["bh"] / 2, (desde, hasta, k)


def test_el_mapa_dice_quien_mueve_a_quien(sitio_):
    T = a.Todo(sitio_)
    for id in a.PIEZAS:
        h = a.mapa(T, id)
        clase = {k: c for k, c in re.findall(r'data-n="([\w-]+)" class="(\w*)"', h)}
        assert {k for k, c in clase.items() if c == "causa"} == {x for x, y, _ in a.FLECHAS if y == id} and {k for k, c in clase.items() if c == "efecto"} == {y for x, y, _ in a.FLECHAS if x == id} and clase[id] == "elegida"
        assert h.count('class="ficha"') == 12 and h.count(" hidden>") == 11 and h.count('aria-current="true"') == 1
    assert all(any(k in f[:2] for f in a.FLECHAS) for k in a.PIEZAS)


# ---------------------------------------------------------------- las palabras
def test_el_glosario_no_repite_ni_deja_huecos(sitio_):
    T = a.Todo(sitio_)
    h = g.seccion(T.ultimo)
    ids = re.findall(r'id="([\w-]+)"', h)
    assert len(ids) == len(set(ids)) and set(ids) == {"palabras", *g.PALABRAS, *g.ALIAS} and all(re.fullmatch(r"[a-z0-9-]+", i) for i in ids)
    for k, p in g.PALABRAS.items():
        assert p["define"].endswith(".") and p["ejemplo"].endswith(".") and re.search(r"\d|\b(pesos|personas|hogar|kilo|precio|empresa)\b", p["ejemplo"]), k
        if p["vivo"]:  # con el dato del día y, si falta, con el fijo
            assert g.ejemplo(p, {}) == p["ejemplo"] and not re.search(r"None|nan", g.ejemplo(p, T.ultimo)), k
    with pytest.raises(KeyError):
        g.liga("no-existe")


def test_todos_los_enlaces_a_una_palabra_llegan(sitio_):
    buenos = {*g.PALABRAS, *g.ALIAS}
    for ruta in a.RUTAS:
        h = paginas.RUTAS[ruta](sitio_)
        assert set(re.findall(r'href="/aprender#([\w-]+)"', h)) <= buenos, ruta
        assert set(re.findall(r'href="(/aprender/[\w-]+)', h)) <= set(a.RUTAS), ruta
        ids = re.findall(r'\bid="([\w-]+)"', h)
        assert len(ids) == len(set(ids)) and set(re.findall(r'href="#([\w-]+)"', h)) <= set(ids), ruta


@pytest.mark.parametrize("id, cuenta", [
    ("nominal", [10000 * 1.05]), ("indice", [280 / 200 * 100, (280 / 200 - 1) * 100]), ("variacion-anual", [(21 / 20 - 1) * 100]), ("efecto-base", [(75 / 50 - 1) * 100]), ("puntos", [1000 * .12, 1000 * .10]),
    ("mediana", [19.5, (18 + 19 + 19.5 + 20 + 26) / 5]), ("inflacion", [1000 * 1.04]), ("meta", [1000 * 1.03]), ("incidencia", [2 * .10 * 100, 2 * .10]), ("encuesta", [1000 * .004]), ("sorpresa", [(6 - 4) / 10]),
    ("tasa-objetivo", [1000 * .07]), ("tasa-real", [1000 * 1.10, 1100 - 1040, 1000 * .10]), ("neutral", [18, 36]), ("diferencial", [1000 * .02]), ("fed", [1000 * .04]), ("cetes", [1000 * .072 * 28 / 360]), ("bono", [1000 * .09]),
    ("tipo-de-cambio", [100 * 20]), ("reservas", [100 * 20, 100 * 21]), ("pib", [100 - 40]), ("consumo", [80 + 150]), ("pea", [57 + 2]), ("desocupacion", [1000 * .03]), ("subocupacion", [50 * (40 - 20)]), ("balanza", [120 - 100]),
    ("deficit-publico", [115 - 100, (115 - 100) / 500 * 100]), ("remesas", [100 * 20, 100 * 17]), ("wti", [round(80 * 20 / 159)]), ("gini", [90]), ("error", [(1 + 7) / 2, ((1 + 49) / 2) ** .5])])
def test_los_ejemplos_del_glosario_suman(id, cuenta):
    x = g.PALABRAS[id]["ejemplo"].replace("\u00a0", " ")
    for v in cuenta:
        assert re.search(rf"(?<![\d.,]){re.escape(num(v, 0 if abs(v - round(v)) < 1e-9 else 1 if abs(v * 10 - round(v * 10)) < 1e-9 else 2))}0?(?![\d]|\.\d)", x), (id, v, x)


def test_el_gini_del_ejemplo():
    """Diez hogares y uno se queda con todo: 0.9, sin la corrección para muestras chicas."""
    y = [0] * 9 + [1000]
    assert 100 * sum(abs(p - q) for p in y for q in y) / (2 * 100 * 100) == pytest.approx(90)


# ---------------------------------------------------------------- los ejemplos
def test_el_salto_de_2021_es_efecto_base(sitio_):
    T = a.Todo(sitio_)
    d = dict(map(tuple, T.S["mx_igae_indice"]["datos"]))
    h1, h = a._lentes(T)
    assert (d["2021-05"] < d["2020-02"]) == ("seguía peor que antes de la pandemia" in h1) and num((d["2021-05"] / d["2020-05"] - 1) * 100, 1) in h1
    otro = con(sitio_, mx_igae_indice=lambda d: d.update({"2021-05": d["2020-02"] + 1}))  # si ya se hubiera recuperado, no lo dice
    h1, h = a._lentes(a.Todo(otro))
    assert h1 == "Cuatro ejemplos para no leer mal un dato" and "ya se había recuperado" in h and "todavía faltaba" not in h


def test_los_titulos_de_los_ejemplos_cambian_con_los_datos(sitio_):
    def salario(r):
        def f(d):
            d[max(d)] = r
        return re.search("<h2>(.*?)</h2>", a._nominal(a.Todo(con(sitio_, mx_salario_real=f))))[1]
    assert "le ganó a los precios" in salario(2.0) and "perdió contra los precios" in salario(-2.0) and "empató con los precios" in salario(0.01)

    def reloj(antes, hoy):
        def f(d):
            p = max(d)
            d[p], d[t.corre(p, 3)] = hoy, antes
        return re.search("<h2>(.*?)</h2>", a._reloj(a.Todo(con(sitio_, mx_adelantado=f))))[1]
    assert [reloj(*x) for x in ((100.5, 101), (101, 100.5), (99.5, 99), (99, 99.5))] == [f"La economía {a.FASES[k][1]}" for k in ((True, True), (True, False), (False, False), (False, True))]

    # el termómetro cuenta los que quedan fuera de la franja, uno por uno
    def raros(T):
        n = 0
        for id, _, _ in a.TERMO:
            d = T.S[id]["datos"]
            v = [x for p, x in d if p > str(int(d[-1][0][:4]) - 10) + d[-1][0][4:]]
            n += not dibujo.cuantil(v, .1) <= d[-1][1] <= dibujo.cuantil(v, .9)
        return n
    for panel in (sitio_, con(sitio_, mx_consumo=ultimo(40.0), mx_desempleo=ultimo(1.0))):
        T = a.Todo(panel)
        assert a._termometro(T).split("<h2>")[1].startswith(f"{a.NUMERO[raros(T)]} de estos nueve indicadores")


# ---------------------------------------------------------------- los textos de las series
SIN_EXPLICAR = {  # palabra técnica: lo que debe acompañarla en la misma serie
    r"\bmediana\b": "la mitad dijo más", r"ajuste estacional": "se repite cada año|dato original", r"estacionalidad": "nunca", r"restrictiva": "frena", r"neutral": "ni frena ni empuja", r"rendimiento": "interés",
    r"deprecia": "vale menos", r"revaluación": "vale más", r"estimación oportuna": "primera cifra", r"tipo de cambio real": "descuenta", r"\bPEA\b": "trabajan o buscan", r"subocupación": "más horas", r"holgura": "nunca",
    r"insumos": "nunca", r"productividad": "se produce en esa hora", r"valor bruto": "nunca", r"ingreso corriente": "nunca", r"paridades": "nunca", r"microdatos": "respuestas", r"anualizada": "si todos los trimestres",
    r"\bWTI\b": "West Texas", r"déficit": "comprar más de lo que se vende|gastó más de lo que recibió|lo que pagó el sector público.*compáralo con los ingresos", r"\bPCE\b": "gasto de los hogares", r"\bINPC\b": "índice de precios", r"subyacente": "quita|sin los productos|sin productos|productos que suben y bajan"}


def test_ninguna_palabra_tecnica_queda_sin_explicar():
    for s in catalogo.SERIES:
        x = " ".join(s[k] for k in ("mide", "lee", "ojo"))
        assert all(s[k].endswith(".") and len(s[k]) <= 205 for k in ("mide", "lee", "ojo")), s["id"]
        for palabra, explica in SIN_EXPLICAR.items():
            assert not re.search(palabra, x) or re.search(explica, x, re.I), (s["id"], palabra)


# ---------------------------------------------------------------- la imagen al compartir
def test_la_imagen_dice_lo_mismo_que_la_pagina(sitio_):
    T = a.Todo(sitio_)
    for ruta in a.RUTAS:
        x, h = compartir.tarjeta(ruta.strip("/"), sitio_), paginas.RUTAS[ruta](sitio_)
        assert llano(x["titulo"]) == llano(re.search(r"<h1>(.*?)</h1>", h)[1]) and f"/compartir{ruta}.png" in h, ruta
        if ruta != "/aprender/ejemplos":
            D = T.piezas[ruta.split("/")[2] if ruta.count("/") > 1 else T.hoy]
            assert x["cifra"] == D.n().replace("\u00a0", " ") and x["cuando"] == dibujo.mayus(D.cuando), ruta
