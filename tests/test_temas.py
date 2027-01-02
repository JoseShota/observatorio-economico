"""Temas, series, por producto, por estado y el mundo: que cada título que afirma algo cambie cuando cambian los datos, y que ninguna serie se quede sin página."""
import copy, json, re
from html import unescape
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import canasta, catalogo as c, estados_html, main, mundo_html, panel as p, productos_html, renglones as r, revisiones, serie_html, temas

N = r.N


@pytest.fixture(scope="module")
def copia():
    """Los datos como estaban el 28 de diciembre de 2026, para que las pruebas no cambien cada día. Lo que esa copia no trae sale de la del sitio."""
    sitio, fija = json.loads(revisiones.SEMILLA.read_text()), json.loads((Path(__file__).parent / "panel_2026-12-28.json").read_text())
    propias = {s["id"]: s for s in fija["series"]}
    return sitio | {k: v for k, v in fija.items() if v} | dict(series=[propias.get(s["id"], s) for s in sitio["series"]])


@pytest.fixture
def api(monkeypatch, copia):
    monkeypatch.setattr(p, "_panel", copia)
    monkeypatch.setattr(p, "vencido", lambda: False)
    return TestClient(main.app)


def llano(h):
    return unescape(re.sub(r"<[^>]+>", " ", h)).replace(N, " ")


def con(copia, **datos):
    """El panel con otros datos: con(copia, mx_igae=[…]) cambia la serie completa; un número, solo su último dato."""
    x = copy.deepcopy(copia)
    for s in x["series"]:
        if s["id"] in datos:
            v = datos[s["id"]]
            s["datos"] = v if isinstance(v, list) else s["datos"][:-1] + [[s["datos"][-1][0], v]]
    return x


def titulo(funcion, x):
    return funcion(r.series(x), x).replace(N, " ")


def h2(h):
    return llano(re.search(r"<h2>.*?</h2>", h)[0]).strip()


def meses(valores, fin=(2026, 11)):
    a, m = fin
    return [[f"{(a * 12 + m - 1 - i) // 12}-{(a * 12 + m - 1 - i) % 12 + 1:02d}", float(v)] for i, v in reversed(list(enumerate(reversed(valores))))]


# ---------------------------------------------------------------- cada tema y sus series
def test_cada_serie_esta_en_su_tema_una_vez_y_tiene_pagina(copia, api):
    por_tema = {x.id: [i for _, ids in x.grupos for i in ids] for x in temas.TEMAS}
    for tema, ids in por_tema.items():
        assert sorted(ids) == sorted(s["id"] for s in c.SERIES if s["tema"] == tema), tema
    for s in copia["series"]:
        h = serie_html.pagina(s["id"], copia)
        assert h.count("<h1") == 1 and "Qué mide" in h and "Descargar CSV" in h and not re.search(r"\b(None|nan|inf)\b", llano(h.split("<main")[1].split("<details")[0])), s["id"]
        assert f'href="/serie/{s["id"]}"' in temas.pagina(temas.DE[s["tema"]], copia), s["id"]
    assert api.get("/serie/mx_igae").status_code == 200 and api.get("/serie/no_existe", headers={"accept": "text/html"}).status_code == 404


def test_una_pagina_sale_aunque_falte_su_serie_principal(copia):
    x = copy.deepcopy(copia)
    x["series"] = [s for s in x["series"] if s["id"] not in ("mx_inflacion", "usdmxn", "mx_igae_indice", "mx_desempleo", "us_imp_china", "mx_pobreza")]
    x["deciles"], x["comparacion"], x["estados"] = None, [], None
    for funcion in [*temas.RUTAS.values(), mundo_html.pagina, estados_html.pagina, productos_html.pagina]:
        h = funcion(x)
        assert h.count("<h1") == 1 and "Traceback" not in h and "None" not in llano(h.split("<main")[1].split("</main")[0])


# ---------------------------------------------------------------- los títulos de los temas
def test_titulo_de_precios(copia):
    f = lambda v: titulo(temas.titulo_precios, con(copia, mx_inflacion_q=v))
    assert f(4.68) == "Los precios suben 4.68 % en un año, arriba del rango de Banxico"
    assert f(3.2).endswith("dentro del rango de Banxico") and f(1.5).endswith("abajo del rango de Banxico") and f(-.4) == "Los precios bajan 0.40 % en un año, abajo del rango de Banxico"
    assert f(0.0).startswith("Los precios no cambian")
    viejo = con(copia, mx_inflacion_q=[o for s in copia["series"] if s["id"] == "mx_inflacion_q" for o in s["datos"] if o[0] < "2026-12"], mx_inflacion=3.9)
    assert "3.90 %" in titulo(temas.titulo_precios, viejo)  # la quincena no es más nueva que el mes: manda el mes


def test_titulo_de_tasas(copia, monkeypatch):
    def f(cambio, tasa, ahora, antes):
        monkeypatch.setattr(temas.decisiones, "historia", lambda *_: [dict(cambio=cambio, tasa=tasa)])
        x = con(copia, usdmxn=[["2026-08", antes], ["2026-09", antes], ["2026-10", antes], ["2026-11", ahora]])
        x["diarios"] = {}
        return titulo(temas.titulo_tasas, x)
    assert f(0, 6.25, 20, 18) == "Banxico mantuvo su tasa en 6.25 % y el dólar se encarece" and f(-25, 6, 18, 20) == "Banxico bajó su tasa a 6.00 % y el dólar se abarata"
    assert f(25, 6.5, 20.1, 20) == "Banxico subió su tasa a 6.50 % y el dólar casi no cambia"
    assert f(0, 6.25, 20.4, 20).endswith("el dólar sube un poco") and f(0, 6.25, 19.6, 20).endswith("el dólar baja un poco")


def test_titulo_de_produccion(copia):
    f = lambda v, *z: titulo(temas.titulo_produccion, con(copia, mx_igae=v, mx_igae_indice=meses(z)))
    assert f(2.0, 100, 105, 106) == "La economía produce 2.0 % más que hace un año y llega a su nivel más alto" and f(-1.2, 100, 110, 104.5) == "La economía produce 1.2 % menos que hace un año y está 5.0 % debajo de su máximo"
    assert f(0.0, 100, 106, 105.9) == "La economía produce lo mismo que hace un año y está casi en su máximo"
    g = lambda v: h2(temas.figura_produccion(r.series(x := con(copia, mx_igae_indice=v)), x))
    assert g(107.0) == "La economía produce 7.0 % más que en el promedio de 2018" and g(98.0).startswith("La economía produce 2.0 % menos") and g(100.0).startswith("La economía produce lo mismo")


def test_titulo_de_empleo(copia):
    f = lambda d, i: titulo(temas.titulo_empleo, con(copia, mx_desempleo=d, mx_informalidad=i))
    assert f(2.8, 55.0) == "La desocupación es de 2.8 %, pero más de la mitad de quienes trabajan son informales" and f(6.1, 49.0) == "La desocupación es de 6.1 %, y cerca de la mitad de quienes trabajan son informales"
    assert f(3.0, 41.2) == "La desocupación es de 3.0 %, y 41 de cada cien de quienes trabajan son informales"
    g = lambda v: h2(temas.figura_empleo(r.series(x := con(copia, mx_desempleo=meses([v] * 36), us_desempleo=meses([4.0] * 36))), x))
    assert g(3) == "En diez años, la desocupación de México fue menor que la de Estados Unidos en 36 de 36 meses" and "fue mayor que" in g(5)


def test_titulo_del_sector_externo(copia):
    f = lambda m, ch, ca: titulo(temas.titulo_externo, con(copia, us_imp_mexico=m, us_imp_china=ch, us_imp_canada=ca))
    assert f(17.2, 7, 11) == "México le vende a Estados Unidos más que China y que Canadá: 17.2 % de lo que importa"
    assert f(12, 20, 11).startswith("China le vende a Estados Unidos más que México, que pone 12.0 %") and f(10, 20, 11).startswith("China y Canadá le venden a Estados Unidos más que México")
    assert f(11, 7, 11) == "México pone 11.0 % de lo que importa Estados Unidos"
    g = lambda m, ch: h2(temas.figura_externo(r.series(x := con(copia, us_imp_mexico=meses(m), us_imp_china=meses(ch))), x))
    assert g([13, 17], [21, 7]) == "En diez años, China perdió 14.0 puntos en las compras de Estados Unidos y México ganó 4.0 puntos" and "China quedó igual" in g([17, 13], [7, 7]) and "México perdió 4.0" in g([17, 13], [7, 7])


def test_titulo_de_bienestar(copia):
    f = lambda a, b: titulo(temas.titulo_bienestar, con(copia, mx_pobreza=[["2022", a], ["2024", b]]))
    assert f(36.3, 29.6) == "La pobreza bajó de 36.3 a 29.6 % de la población entre 2022 y 2024" and "subió de 29.6 a 36.3" in f(29.6, 36.3) and f(30.01, 30.04) == "La pobreza se mantuvo en 30.0 % de la población entre 2022 y 2024"
    x = copy.deepcopy(copia)
    x["deciles"]["valores"] = [10000.0 * (i + 1) for i in range(10)]
    assert h2(temas.figura_bienestar({}, x)) == "Un hogar del grupo más rico recibe 10 veces lo que uno del más pobre"


def test_titulo_de_finanzas(copia):
    def f(hoy, antes):
        return titulo(temas.titulo_finanzas, con(copia, mx_balance=meses([antes] + [-9] * 11 + [hoy], (2026, 10))))
    assert f(-4.1, -4.0) == "El déficit del sector público es de 4.1 % del PIB, mayor que hace un año" and f(-3, -4).endswith("menor que hace un año") and f(-4.12, -4.08).endswith("4.1 % del PIB, igual que hace un año")
    assert f(.5, .2) == "El superávit del sector público es de 0.5 % del PIB, mayor que hace un año" and f(-1, .5) == "El déficit del sector público es de 1.0 % del PIB"
    assert f(-.04, -3) == "En doce meses, el sector público gastó lo mismo que recibió"


def test_titulo_de_la_grafica_de_finanzas(copia):
    def f(gasto, ingresos):
        x = con(copia, mx_gasto=meses([gasto[0]] * 120 + [gasto[1]]), mx_ingresos=meses([ingresos[0]] * 120 + [ingresos[1]]))
        return h2(temas.figura_finanzas(r.series(x), x))
    assert f((25.4, 26.4), (23.7, 22.3)) == "En diez años, el gasto pasó de 25.4 a 26.4 % del PIB y los ingresos pasaron de 23.7 a 22.3 %"
    assert f((26, 26.04), (22, 22)) == "En diez años, el gasto sigue en 26.0 % del PIB y los ingresos siguen en 22.0 %"


def test_titulo_de_la_grafica_de_precios(copia):
    f = lambda v: h2(temas.figura_precios(r.series(x := con(copia, mx_inflacion=meses(v))), x))
    assert f([3] * 100 + [5] * 20) == "En diez años, la inflación estuvo arriba de 4 % en 20 de 120 meses" and f([3] * 120) == "En diez años, la inflación nunca estuvo arriba de 4 %"
    assert f([3] * 119 + [4.004]) == "En diez años, la inflación nunca estuvo arriba de 4 %"  # se lee 4.00


def test_titulo_de_la_grafica_de_tasas(copia):
    f = lambda *v: h2(temas.figura_tasas(r.series(x := con(copia, dif_tasas=meses(v))), x))
    assert f(*[5] * 24, 2) == "Banxico tiene su tasa 2.00 puntos arriba de la Reserva Federal, lo menos desde que hay datos, en noviembre de 2024"
    assert f(1, *[5] * 24, 2) == "Banxico tiene su tasa 2.00 puntos arriba de la Reserva Federal, lo menos desde octubre de 2024"
    assert f(6, *[1] * 24, 5).endswith("lo más desde octubre de 2024") and f(*[2, 3] * 12, 2.5) == "Banxico tiene su tasa 2.50 puntos arriba de la Reserva Federal"
    assert "0.50 puntos debajo" in f(*[1] * 24, -.5) and f(*[1] * 24, 0) == "La tasa de Banxico es igual a la de la Reserva Federal"


def test_titulo_de_las_expectativas(copia):
    def f(*v):
        ruta = [[f"2027-Q{i + 1}", x] for i, x in enumerate(v)]
        return h2(temas.expectativas({}, dict(expectativas=dict(fecha="2026-12", tasa=ruta, filas=[dict(nombre="Inflación al cierre de 2027", valor=3.87, unidad="% anual")]))))
    assert f(6.25, 6.25) == "Los especialistas esperan que la tasa siga en 6.25 % hasta el segundo trimestre de 2027" and "baje de 6.25 a 5.75 %" in f(6.25, 6, 5.75) and "suba de 6.25 a 7.00 %" in f(6.25, 7)
    assert "se mueva y vuelva a 6.25 %" in f(6.25, 6, 6.25) and temas.expectativas({}, {}) == ""


def test_titulo_del_cuadro(copia):
    S = r.series(copia)
    fuera = temas.fuera_de_lo_comun(S, copia)
    assert ("Inflación", "arriba del rango de Banxico") in fuera and all("inusual" in d or "rango" in d for _, d in fuera)
    assert temas.titulo_cuadro(S, copia) == temas.mayus(temas.cuantos(len(fuera))) + " indicadores principales están fuera de lo común"
    quieto = con(copia, **{s["id"]: [[q, 3.0 + i % 5 / 10] for i, (q, _) in enumerate(s["datos"][:-1])] + [[s["datos"][-1][0], 3.2]] for s in copia["series"] if len(s["datos"]) > 1})
    quieto["diarios"] = {}
    S = {i: s | dict(datos=x["datos"]) for i, s in r.series(quieto).items() for x in quieto["series"] if x["id"] == i}
    assert temas.titulo_cuadro(S, quieto) == "Ningún indicador principal está fuera de lo común" and temas.fuera_de_lo_comun(S, quieto) == []


# ---------------------------------------------------------------- los renglones
def test_una_serie_que_siempre_crece_o_con_pocos_datos_no_lleva_regla(copia):
    h = r.renglones(["mx_reservas", "mx_pobreza", "mx_igae"], copia)
    assert h.count('class="tendencia"') == 2 and h.count('class="regla"') == 1 and "vacia" not in h
    S = r.series(copia)
    assert r.lugar(S["mx_reservas"], r.ahora(S["mx_reservas"], copia)) is None and r.lugar(S["mx_igae"], r.ahora(S["mx_igae"], copia))


def test_el_dato_del_dia_se_compara_con_meses_completos(copia):
    s = r.series(copia)["usdmxn"]
    a = r.ahora(s, copia)
    assert a["p"] == copia["diarios"]["usdmxn"]["fecha"] and a["antes"][0] == "2026-11" and a["datos"][-1][0] == "2026-11"
    sin = copia | dict(diarios={})
    assert r.en_curso(s, r.ahora(s, sin), sin) and "promedio hasta hoy" in r.cuando(s, r.ahora(s, sin), sin)


def test_la_inflacion_quincenal_se_completa_con_los_indices_de_inegi(copia):
    """La historia calculada no tiene huecos y respeta lo que INEGI sí publica. Que el cálculo coincida con INEGI lo comprueba test_carta.py."""
    original, s = next(x for x in copia["series"] if x["id"] == "mx_inflacion_q"), r.series(copia)["mx_inflacion_q"]
    completa = dict(map(tuple, s["datos"]))
    assert all(completa[q] == v for q, v in original["datos"]) and len(completa) > 500 and s["calculada"] < original["datos"][0][0]
    assert all(b == c_ for (_, _), (b, _), c_ in zip(s["datos"], s["datos"][1:], [serie_html.t.corre(q, -1) for q, _ in s["datos"]]))


# ---------------------------------------------------------------- la página de una serie
def test_lo_que_cambio_y_lo_que_se_ve_en_la_historia(copia):
    base = next(s for s in copia["series"] if s["id"] == "mx_igae")
    def f(v):
        s = base | dict(datos=meses(v))
        a = r.ahora(s, copia)
        return serie_html.cambio(s, a).replace(N, " "), serie_html.titulo_historia(s, a).replace(N, " ")
    assert f([1.0] + [2.0] * 11 + [3.0]) == ("En noviembre de 2026 subió de 2.0 a 3.0 %. Un año antes era de 1.0 %.", "Está en su punto más alto desde que empieza la serie, en noviembre de 2025")
    assert f([3.0, 2.0, 1.0]) == ("En noviembre de 2026 bajó de 2.0 a 1.0 %.", "Está en su punto más bajo desde que empieza la serie, en septiembre de 2026")
    assert f([1.0, 3.0, 2.0, 2.04])[0] == "En noviembre de 2026 se mantuvo en 2.0 %." and f([1.0, 3.0, 2.0, 2.04])[1] == "Desde agosto de 2026, lo más alto fue 3.0 %, en septiembre de 2026, y lo más bajo, 1.0 %, en agosto de 2026"
    assert f([3.0, 1.0, 3.0])[1] == "Está en su punto más alto, igual que en septiembre de 2026"
    anual = next(s for s in copia["series"] if s["id"] == "mx_pobreza") | dict(datos=[["2022", 36.3], ["2024", 29.6]])
    assert serie_html.cambio(anual, r.ahora(anual, copia)).replace(N, " ") == "De 2022 a 2024 bajó de 36.3 a 29.6 %."


def test_la_tabla_deja_el_hueco(copia):
    s = next(s for s in copia["series"] if s["id"] == "mx_igae") | dict(datos=[["2026-01", 1.0], ["2026-03", 3.0]])
    assert "<th scope='row'>2026</th><td>1.0</td><td></td><td>3.0</td>" in serie_html.tabla(s)


# ---------------------------------------------------------------- por estado
def test_titulo_de_un_estado():
    f = lambda *x: estados_html.titulo(*x).replace(N, " ")
    assert f("informalidad", "Oaxaca", 80.59, 55.0) == "En Oaxaca, 80.6 % de quienes trabajan son informales, 25.6 puntos más que en el país"
    assert f("desocupacion", "Ciudad de México", 4.3, 2.9) == "En la Ciudad de México, la desocupación es de 4.3 %, 1.4 puntos más que en el país"
    assert f("desocupacion", "Estado de México", 1.9, 2.9) == "En el Estado de México, la desocupación es de 1.9 %, 1.0 punto menos que en el país" and f("desocupacion", "Jalisco", 2.94, 2.91).endswith("igual que en el país")
    v = [float(x) for x in range(32)]
    assert estados_html.lugar(v, 31) == "la cifra más alta de los 32 estados" and estados_html.lugar(v, 0) == "la cifra más baja de los 32 estados" and estados_html.lugar(v, 29) == "el lugar 3 de 32, de mayor a menor"


def test_el_estado_elegido_va_en_la_direccion(api):
    h = llano(api.get("/estados?estado=ciudad-de-mexico&indicador=desocupacion").text)
    assert "En la Ciudad de México, la desocupación" in h and "la muestra capta pocos desocupados" in h
    assert api.get("/estados?estado=Ciudad de México&indicador=desocupacion").text == api.get("/estados?estado=09&indicador=desocupacion").text
    raro = api.get("/estados", params=dict(estado="<script>x", indicador="nada"))
    assert raro.status_code == 200 and "No encontré «&lt;script&gt;x»" in raro.text and "<script>x" not in raro.text
    assert len(re.findall(r'<li><a href="/estados\?', raro.text)) == 32


# ---------------------------------------------------------------- por producto
def test_titulo_de_un_producto():
    clave = {x["producto"]: k for k, x in canasta.catalogo().items()}
    f = lambda nombre, v, total: productos_html.titulo_producto(dict(clave=clave[nombre], incidencia=v), total).replace(N, " ")
    assert f("Jitomate", .886, 4.68) == "El jitomate pone 0.89 de los 4.68 puntos de la inflación" and f("Jitomate", -.012, 4.68) == "El jitomate le restó 0.012 puntos a la inflación"
    assert f("Jitomate", .0002, 4.68) == "El jitomate no movió la inflación" and f("Jitomate", .5, .3) == "El jitomate empujó la inflación 0.50 puntos"
    varios = next(x for x, k in clave.items() if canasta.textos()[k].startswith("los "))
    assert " ponen " in f(varios, .2, 4.68) and " restaron " in f(varios, -.2, 4.68) and " movieron " in f(varios, 0, 4.68)


def test_titulo_de_los_grupos():
    f = lambda a, b: productos_html.titulo_grupos([dict(incidencia=a, subyacente=True), dict(incidencia=b, subyacente=False)])
    assert f(2.91, 1.77) == "La inflación subyacente pone 2.91 de los 4.68 puntos" and f(.2, -.35) == "La inflación subyacente suma 0.20 puntos; lo demás resta 0.35 puntos" and f(0, .1) == "La inflación subyacente no mueve nada; lo demás suma 0.10 puntos"


def test_lo_que_mas_empuja_y_el_producto_elegido(api):
    """Los datos de productos se agregan y no se borran, así que un periodo ya publicado no cambia."""
    h = api.get("/productos?periodo=2026-12-q1").text
    l = llano(h)
    assert "Jitomate, vivienda propia y loncherías suman 1.73 de los 4.68 puntos de la inflación" in l and "Los precios subieron 4.68 % en un año. Subieron 254 productos, bajaron 37 y 1 quedó igual." in l
    assert "El jitomate pone 0.89 de los 4.68 puntos" in l and h.count("<tr data-g=") == 292 and h.count('<li><a href="/productos?') == 20
    g = api.get("/productos?periodo=2026-12-q1&producto=huevo")
    assert "<title>El huevo le restó 0.088 puntos a la inflación" in g.text and h.count("<h1") == 1
    assert api.get("/productos?periodo=2026-12-q1&producto=070").status_code == 200


def test_lo_que_no_existe_se_dice(api):
    f = lambda **x: llano(api.get("/productos", params=dict(periodo="2026-11") | x).text)
    assert "No encontré «zzz» entre los 292 productos" in f(producto="zzz") and "También coinciden:" in f(producto="carne")
    assert "Jitomate no está en la canasta" in f(producto="jitomate", canasta="canasta_basica") or "El jitomate" in f(producto="jitomate", canasta="canasta_basica")
    assert "No hay incidencias para «2020-01»" in f(periodo="2020-01") and "<img" not in api.get("/productos", params=dict(producto="<img src=x>")).text.split("<main")[1]
    assert api.get("/productos?horizonte=nada&canasta=nada").status_code == 200 and "contra el mes anterior" in f(horizonte="periodo")
    # al pasar de «en el mes» a «en un año», un periodo sin incidencia anual se suelta en vez de llevar a un aviso
    h = api.get("/productos?periodo=2024-10&horizonte=periodo").text
    assert '<a href="/productos" data-elige>En un año</a>' in h


# ---------------------------------------------------------------- México y el mundo
def test_titulo_del_mundo():
    def f(inflacion, tasa):
        d = lambda v: v is not None and dict(valor=v, periodo="2026-11", fuente="x")
        return mundo_html.titulo([dict(pais=n, inflacion=d(a), tasa=d(b)) for n, a, b in zip(["México", "Brasil", "China", "Japón"], inflacion, tasa)])
    assert f([4, 5, 1, 2], [6, 13, 3, 1]) == "México tiene la segunda inflación y la segunda tasa de interés más altas de cuatro economías"
    assert f([9, 5, 1, 2], [6, 13, 3, 1]) == "México tiene la inflación y la segunda tasa de interés más altas de cuatro economías"
    assert f([4, 5, 1, 2], [.5, 13, 3, 1]) == "México tiene la segunda inflación más alta y la tasa de interés más baja de cuatro economías"
    assert f([.5, 5, 1, 2], [.1, 13, 3, 1]) == "México tiene la inflación y la tasa de interés más bajas de cuatro economías" and f([4, 5, None, 2], [6, 13, 3, 1]) == "México tiene la segunda inflación más alta de tres economías"


def test_el_mundo_dice_que_falta(copia):
    x = copy.deepcopy(copia)
    next(f for f in x["comparacion"] if f["pais"] == "Canadá")["industria"] = None
    h = llano(mundo_html.pagina(x))
    assert re.search(r"Sin dato: [^.]*Canadá", h) and "INEGI" in h
