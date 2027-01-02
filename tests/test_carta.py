"""La Carta: que ninguna cifra salga mal, que no se use lo que ese día no se sabía y que la página diga lo mismo que las reglas."""
import copy, datetime as dt, json, re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import agenda, boletin, canasta, carta, carta_html, catalogo as c, decisiones as d, fichas, lecturas, main, panel as p, portada, pronosticos as lab, revisiones, transforma as t, variables

DIA = dt.date(2026, 12, 28)


@pytest.fixture(scope="module")
def copia():
    """Los datos como estaban el 28 de diciembre de 2026. La copia del sitio cambia a diario y las pruebas no deben fallar por eso."""
    return json.loads((Path(__file__).parent / "panel_2026-12-28.json").read_text())


def frases(x, parte=None):
    return [carta.llano(f["texto"]).replace(carta.N, " ") for q in x["partes"] if parte in (None, q["id"]) for f in q["frases"]]


# ---------------------------------------------------------------- lo fijo
def test_toda_serie_tiene_ficha():
    ids = {s["id"] for s in c.SERIES}
    assert set(fichas.FICHAS) == ids and all(j in ids for f in fichas.FICHAS.values() for j in f["junto"])
    for s in c.SERIES:  # INEGI dice en el nemónico si la serie está desestacionalizada
        final = {"_D": fichas.AJUSTADO, "_O": fichas.ORIGINAL}.get((s["nem"] or "")[-2:])
        assert final in (None, fichas.FICHAS[s["id"]]["ajuste"]), s["id"]
    assert fichas.clase("mx_igae") == "Dato desestacionalizado, descontada la inflación. La variación anual se calcula aquí."
    assert all(fichas.FICHAS[i]["tarda"] is not None for i in carta.USA)


def test_los_productos_tienen_nombre_con_articulo():
    x = canasta.textos()
    assert len(x) == 292 and all(re.match(r"(el|la|los|las) \S", v) for v in x.values()) and x["070"] == "el jitomate"


# ---------------------------------------------------------------- decisiones
def test_lee_la_lista_de_banxico():
    fila = lambda fecha, texto: f'<TR><TD><SPAN>{fecha}\n</span></td><TD>El objetivo (tasa objetivo) {texto}<br/><A HREF="/publicaciones-y-prensa/x/{{A}}.pdf">Texto completo</a></td></tr>'
    lista = fila("17/12/26", "se mantiene sin cambio en 6.25 por ciento") + fila("05/11/26", "disminuye en 25 puntos base") + fila("24/09/26", "se mantiene sin cambio en 6.50 por ciento") + '<tr><td>18/05/01 El "corto" se reduce</td></tr>'
    x = d.lee_lista(lista)
    assert [(y["fecha"], y["cambio"], y["tasa"]) for y in x] == [("2026-09-24", 0, 6.5), ("2026-11-05", -25, 6.25), ("2026-12-17", 0, 6.25)] and x[0]["url"].startswith("https://www.banxico.org.mx/publicaciones")
    with pytest.raises(ValueError):  # si una pausa no coincide con la suma de los cambios, falta un anuncio
        d.lee_lista(lista.replace("en 6.25", "en 6.00"))


@pytest.mark.parametrize("texto, esperado", [
    ("la Junta de Gobierno decidió por unanimidad mantener el objetivo", dict(unanimidad=True)),
    ("Votaron a favor de la decisión Victoria Rodríguez Ceja, Galia Borja Gómez, José Gabriel Cuadra García y Omar Mejía Castelazo. Votó a favor de incrementar en 25 puntos base el objetivo para la Tasa de Interés Interbancaria a un día a un nivel de 6.50% Jonathan Heath. Pronósticos de la inflación",
     dict(unanimidad=False, favor=4, contra=[dict(nombres=["Jonathan Heath"], tasa=6.5)])),
    ("Votaron a favor de la decisión Victoria Rodríguez Ceja, José Gabriel Cuadra García y Omar Mejía Castelazo. Votaron a favor de mantener el objetivo para la Tasa de Interés Interbancaria a un día en un nivel de 6.50% Galia Borja Gómez y Jonathan Heath. Pronósticos de",
     dict(unanimidad=False, favor=3, contra=[dict(nombres=["Galia Borja Gómez", "Jonathan Heath"], tasa=6.5)])),
    ("La Junta de Gobierno decidió por mayoría", None)])
def test_lee_la_votacion(texto, esperado):
    assert d.lee_votos(texto) == esperado


def test_lee_los_calendarios():
    j = dict(webFutureResources={"2": [dict(futureResources=[dict(referenceDate="11/02/2027", title="Anuncio de la Decisión de Política Monetaria"), dict(referenceDate="02/02/2027", title="Remesas")])]})
    assert list(d.lee_calendario_banxico(j)) == [dict(fecha="2027-02-11", nombre="Decisión de Banxico")]
    fila = lambda mes, dias, nota="": f'<div class="fomc-meeting__month col"><strong>{mes}</strong></div><div class="fomc-meeting__date col">{dias}</div><div class="fomc-meeting__minutes">{nota}</div>'
    h = "<a>2027 FOMC Meetings</a>" + fila("March", "16-17*") + fila("Apr/May", "30-1") + fila("October", "26-27", "<p>Monetary Policy Strategy Meeting</p>")
    assert [x["fecha"] for x in d.lee_calendario_fed(h)] == ["2027-03-17", "2027-05-01"]


def test_decisiones_guardadas_cuadran_con_la_serie(copia):
    x, serie = d.guardado()["banxico"], dict(next(s for s in copia["series"] if s["id"] == "mx_tasa_objetivo")["datos"])
    assert len(x) >= 162 and [y["fecha"] for y in x] == sorted({y["fecha"] for y in x})
    assert all(b["tasa"] == pytest.approx(a["tasa"] + b["cambio"] / 100) for a, b in zip(x, x[1:]))
    cierre = {y["fecha"][:7]: y for y in x if y["fecha"][8:] < "30"}  # la tasa entra en vigor al día siguiente: una decisión del día 30 cuenta para el otro mes
    assert not [m for m, y in cierre.items() if m in serie and serie[m] != pytest.approx(y["tasa"])]
    assert all(y["votos"]["unanimidad"] or y["votos"]["favor"] + sum(len(v["nombres"]) for v in y["votos"]["contra"]) in (4, 5) for y in x if y["votos"])
    assert d.neutral("2018-01-01") is None and d.neutral("2024-08-27")["a"] == 3.4 and d.neutral("2026-12-28")["a"] == 3.6


# ---------------------------------------------------------------- lo que se sabía
def test_la_inflacion_quincenal_calculada_es_la_publicada(copia):
    """INEGI solo da en abierto la serie desde 2024. Lo anterior sale de sus índices, y donde hay las dos coinciden a dos decimales. La quincena: boletín 807/26."""
    for id, indice in carta.QUINCENALES.items():
        publicada, mia = dict(next(s for s in copia["series"] if s["id"] == id)["datos"]), carta._quincenas(indice, 24)
        comunes = [q for q in publicada if q in mia]
        assert len(comunes) > 50 and all(round(publicada[q], 2) == round(mia[q], 2) for q in comunes)
    quincena = carta._quincenas("inpc", 1)
    assert round(quincena["2026-12-q1"], 2) == 1.02 and t.corre("2026-12-q1", 238) == "2017-01-q1" and max(v for q, v in quincena.items() if "2017-01-q1" < q < "2026-12-q1") < 1.02 < quincena["2017-01-q1"]


def test_no_usa_lo_que_no_se_sabia(copia, monkeypatch):
    monkeypatch.setattr(revisiones, "lee", lambda serie=None: [dict(capturado="2026-12-20", serie="mx_igae_indice", periodo="2026-05", antes=50.0, ahora=1.0), dict(capturado="2026-12-20", serie="mx_consumo", periodo="2026-06", antes=None, ahora=1.0),
                                                               dict(capturado="2026-09-01", serie="mx_igae_indice", periodo="2026-04", antes=50.0, ahora=1.0)])
    corte = dt.date(2026, 10, 15)
    x, _ = carta.conocidas(copia, corte, False)
    ultimo = {k: s["datos"][-1][0] for k, s in x.items()}
    assert ultimo["mx_inflacion"] == "2026-09" and ultimo["mx_inflacion_q"] == "2026-09-q2" and ultimo["mx_igae"] == "2026-07" and ultimo["usdmxn"] == "2026-09" and ultimo["mx_tasa_objetivo"] == "2026-09"
    igae = dict(x["mx_igae_indice"]["datos"])
    assert igae["2026-05"] == 50 != igae["2026-04"] and "2026-06" not in dict(x["mx_consumo"]["datos"])
    assert all(s["publicado"] is None for s in x.values())


def test_no_dice_la_diferencia_con_la_fed_si_no_sabe_que_dia_se_movio(copia):
    """La Fed subió el 4 de mayo de 2022. La serie es mensual, así que el día 12 no se sabe si ya se había movido."""
    assert not any("Reserva Federal" in f for f in frases(carta.arma(copia, dt.date(2022, 5, 12))))
    assert any("Reserva Federal" in f for f in frases(carta.arma(copia, dt.date(2022, 5, 31))))


# ---------------------------------------------------------------- las reglas
def test_la_carta_del_28_de_diciembre(copia):
    x = carta.arma(copia, DIA)
    assert carta.llano(x["titular"]) == "El jitomate saca a la inflación del rango de Banxico" and [q["id"] for q in x["partes"]][:6] == ["actividad", "empleo", "precios", "banxico", "dolar", "finanzas"]
    texto = " ".join(frases(x))
    for y in ("saltó de 3.80 a 4.68 % en la primera quincena de diciembre", "Se esperaba una inflación anual de 3.97 %. La sorpresa es grande y al alza.", "subieron 1.02 %, lo más desde la primera quincena de enero de 2017",
              "El jitomate, que se encareció 58 %, explica la mitad de lo que subieron los precios en la quincena. La subyacente", "pasó de 3.62 a 3.77 %", "tarifas, pasó de 4.40 a 7.76 %", "En el tercer trimestre, el PIB creció 3.3 % en un año. Crecieron 16 de 20 sectores, y ninguno le sumó tanto al PIB como el comercio al por mayor, con 1.2 puntos.",
              "En octubre, la actividad económica creció 3.1 % en un año y 0.5 % en el mes.", "En noviembre había 23.2 millones de puestos en el IMSS, 1.8 % más que un año antes.", "el déficit del sector público fue de 4.1 % del PIB", "La deuda neta equivale a 51.0 % del PIB.", "Los intereses de la deuda costaron 3.5 % del PIB, y sin ellos habría un déficit de 0.6 %.", "mantuvo la tasa en 6.25 % el 17 de diciembre. Descontada la inflación esperada a un año, la tasa real es de 2.35 %; para Banxico, la neutral va de 1.8 a 3.6 %.", "Un integrante votó por subir la tasa a 6.50 %."):
        assert y in texto
    assert not x["omitidas"] and x["pregunta"]


def test_dieciseis_anios_sin_una_cifra_equivocada(copia):
    """Una Carta por mes desde 2010. Cada cifra se vuelve a leer de los datos y ninguna oración queda rota."""
    dia, cartas = dt.date(2010, 1, 31), []
    while dia < DIA:
        cartas.append(carta.arma(copia, dia))
        dia = (dia + dt.timedelta(1)).replace(day=28) + dt.timedelta(4)
        dia -= dt.timedelta(dia.day)
    assert len(cartas) == 203 and not [o for x in cartas for o in x["omitidas"]]
    for x in cartas:
        dicen = [carta.llano(q["encabezado"]["texto"]) for q in x["partes"] if q["encabezado"]]
        titulo, texto = carta.llano(x["titular"]), " ".join(frases(x))
        assert len(dicen) >= 6 and max(map(len, dicen)) < 105 and len(x["resumen"]) == 2, x["fecha"]
        texto += " " + ". ".join(dicen) + ". " + " ".join(carta.llano(f["texto"]) for f in x["resumen"])
        assert 240 < len(texto.split()) < 510 and len(titulo) < 95, (x["fecha"], titulo)
        assert not re.search(r"\bnan\b|None|  | ,|\.\.|\bde el\b|\ba el\b|[-−]0\.00", texto + titulo), x["fecha"]
    titulares = {x["fecha"]: carta.llano(x["titular"]).replace(carta.N, " ") for x in cartas}
    assert titulares["2020-06-30"] == "La economía cae 22.1 % anual en abril" and titulares["2017-01-31"] == "La inflación sale del rango de Banxico"


def test_lo_esencial_va_primero_y_el_detalle_se_entiende_solo(copia):
    """En el celular el detalle sale al abrir cada parte: va después de lo esencial, y ninguna de las dos mitades empieza con una oración que depende de otra."""
    depende = ("Está ", "Con ello", "Así, ", "Queda ", "Lleva ", "Es ", "La sorpresa ", "Se compara ")
    for dia in (DIA, dt.date(2026, 11, 30), dt.date(2024, 6, 30), dt.date(2021, 4, 30), dt.date(2020, 6, 30), dt.date(2015, 1, 31), dt.date(2010, 1, 31)):
        for q in carta.arma(copia, dia)["partes"]:
            es = ["detalle" in f for f in q["frases"]]
            assert es == sorted(es) and not es[0], (dia, q["id"])
            for mitad in (False, True):
                L = [carta.llano(f["texto"]) for f in q["frases"] if ("detalle" in f) == mitad and not f.get("ya")]
                assert not L or not L[0].startswith(depende), (dia, L[0])
            assert len(" ".join(carta.llano(f["texto"]) for f in q["frases"] if "detalle" not in f and not f.get("ya")).split()) < 80, (dia, q["id"])
    x = {q["id"]: [carta.llano(f["texto"]) for f in q["frases"] if "detalle" not in f] for q in carta.arma(copia, DIA)["partes"]}
    assert [any(y in " ".join(x["precios"]) for y in z) for z in (["La inflación anual"], ["El jitomate"], ["La subyacente"], ["La no subyacente"], ["Se esperaba"])] == [True] * 4 + [False]
    sin_pib = copy.deepcopy(copia)
    sin_pib["series"] = [s for s in sin_pib["series"] if s["id"] != "mx_pib"]
    assert "detalle" not in next(q for q in carta.arma(sin_pib, DIA)["partes"] if q["id"] == "actividad")["frases"][0]  # sin el PIB, lo esencial es el mes


def test_una_cifra_equivocada_no_sale(copia, monkeypatch):
    x = carta.arma(copia, DIA)
    e, frase = x["_e"], next(q for q in x["partes"] if q["id"] == "precios")["frases"][0]["texto"]
    assert not carta.fallas(frase, e)
    assert "da 4.68" in carta.fallas(frase.replace("4.68", "4.86"), e)[0]
    assert "sin ancla" in carta.fallas("Subió 3 veces.", e)[0] and "KeyError" in carta.fallas("[1 %](mx_inflacion@1950-01)", e)[0]
    bueno = carta.valor
    monkeypatch.setattr(carta, "valor", lambda a, e: 99 if a.startswith("mx_inflacion_q@2026-12-q1") else bueno(a, e))
    y = carta.arma(copia, DIA)
    assert not any("4.68" in f for f in frases(y)) and y["omitidas"]


@pytest.mark.parametrize("falta", ["mx_inflacion", "mx_inflacion_q", "us_tasa_fed", "usdmxn", "mx_igae", "mx_desempleo", "mx_pib", "mx_inversion", "mx_informalidad", "mx_balance"])
def test_si_falta_una_serie_sale_lo_demas(copia, falta):
    x = copia | dict(series=[s for s in copia["series"] if s["id"] != falta])
    assert len(carta.arma(x, DIA)["partes"]) >= 4 and carta_html.pagina(x, DIA).count('class="parte"') >= 4 and carta_html.pagina(x)


def test_con_los_datos_de_hoy_hay_carta():
    hoy = json.loads(revisiones.SEMILLA.read_text())
    assert len(carta.arma(hoy)["partes"]) >= 5 and "</html>" in carta_html.pagina(hoy)


def test_todas_las_cifras_dicen_su_origen(copia):
    r = carta.consulta(copia, DIA)
    assert len(r["cifras"]) > 25 and all(y["origen"] and y["valor"] is not None for y in r["cifras"]) and "](" not in json.dumps(r)
    assert any("Lo que se esperaba" in y["origen"] for y in r["cifras"]) and any("voto en contra" in y["origen"] for y in r["cifras"])


def test_fracciones():
    assert [carta.fraccion(x) for x in (.26, .33, .4, .45, .492, .55, .66, .75, .9, 1)] == [
        "algo más de la cuarta parte", "cerca de la tercera parte", "más de la tercera parte", "casi la mitad", "la mitad", "más de la mitad", "cerca de dos terceras partes", "cerca de tres cuartas partes", "la mayor parte", "casi toda"]


# ---------------------------------------------------------------- la página y la lectura propia
@pytest.fixture
def api(monkeypatch, copia, tmp_path):
    monkeypatch.setattr(p, "_panel", copia)
    monkeypatch.setattr(p, "vencido", lambda: False)
    monkeypatch.setattr(lecturas, "CARPETA", tmp_path)
    return TestClient(main.app)


def test_la_pagina_se_lee_sin_javascript(api):
    h = api.get("/carta/2026-12-28").text
    assert re.findall(r'<script[^>]* src="([^"]+)"', h) == ["/js/marco.js"] and h.count("<script") == 1 and h.count("<h1") == 1 and h.count('class="linea') == 5 and h.count('class="lienzo"') == 1 and h.count('class="regla"') == 6 and "Esta Carta se reconstruyó" in h and 'name="robots" content="noindex"' in h
    n = [int(x) for x in re.findall(r'href="#c(\d+)"', h)]
    assert n == list(range(1, len(n) + 1)) and all(f'id="c{x}"' in h for x in n)
    assert "Lectura de José" not in h  # sin lectura no hay hueco
    hoy = api.get("/")
    assert hoy.status_code == 200 and "se reconstruyó" not in hoy.text and "noindex" not in hoy.text and "s-maxage" in hoy.headers["Cache-Control"]
    vieja = api.get("/carta", follow_redirects=False)
    assert vieja.status_code == 308 and vieja.headers["location"] == "/"


def test_los_dias_sin_noticia_y_las_fuentes_caidas_se_dicen(copia, monkeypatch):
    def portada(dia):
        monkeypatch.setattr(carta, "hoy", lambda: dt.date.fromisoformat(dia))
        return carta_html.pagina(copia)
    dato, quieto, viejo = portada("2026-12-28"), portada("2027-01-02"), portada("2027-02-20")
    assert "Nuevo en la semana" in dato and "última vez que se pudieron consultar" not in dato and 'class="lienzo"' in dato
    assert "Sin datos nuevos esta semana.</b> El siguiente sale el 7 de enero: la inflación del mes y la confianza del consumidor." in quieto
    assert "Sin cambios grandes" in viejo and 'class="lienzo"' not in viejo and "consultar las fuentes fue el 28 de diciembre de 2026" in viejo


def seccion(h, cual):
    """El texto de una sección de la portada, sin marcas."""
    x = h.split(f'<section class="{cual}"')[1].split("</section>")[0]
    return " ".join(re.sub(r"<[^>]+>", " ", x[x.index(">") + 1:]).replace(carta.N, " ").split())


def test_las_cinco_cifras(copia, monkeypatch):
    """De la economía real a lo financiero: cada una con su periodo, su palabra y contra qué se compara. El orden lo pidió José y está en docs/carta.md."""
    monkeypatch.setattr(carta, "hoy", lambda: DIA)
    h = carta_html.pagina(copia).replace(carta.N, " ")
    cinco = re.findall(r"<li>(.+?)</li>", h.split('<section class="recuadro cinco">')[1].split("</section>")[0])
    espera = [("Crecimiento (PIB)", "actividad", "3.er trim.", "3.3 %", "Alto", "Se espera 2.0 % en 2027."), ("Desocupación", "empleo", "nov", "2.8 %", "Normal", "55 de cada cien ocupados son informales."),
              ("Inflación", "precios", "1.ª quinc. dic", "4.68 %", "Arriba del rango de Banxico", "Se esperaba 3.97 %."), ("Tasa de Banxico", "banxico", "dic", "6.25 %", "Bajo", "Se espera 6.25 % al cierre de 2027."),
              ("Dólar", "dolar", "28 dic", "19.92", "Normal", "Se espera 19.50 al cierre de 2027.")]
    assert len(cinco) == 5
    for dato, (nombre, parte, cuando, cifra, palabra, contra) in zip(cinco, espera):
        assert f'<a href="#{parte}">{nombre}</a> <small>{cuando}</small>' in dato and f'id="{parte}"' in h and f"<b>{cifra}</b>" in dato and (f"<p><strong>{palabra}.</strong> {contra}</p>" if "rango" in palabra else f"<p>{palabra}. {contra}</p>") in dato and 'class="regla"' in dato, nombre
    antes = [re.sub("<.*?>", "", re.search(r'class="antes-de"><small>(.+?)</small>', x)[1]) for x in cinco]
    assert antes == ["antes 2.1 ▲", "antes 3.0 ▼", "antes 3.80 ▲", "igual que antes", "en nov 18.96 ▲"]  # el dólar de un día se compara con el promedio de un mes, y lo dice
    tablero = h.split('<div class="solari"')[1].split("<main")[0]
    assert "Subyacente" in tablero and not any(f'/serie/{i}"' in tablero for i in ("mx_inflacion", "mx_inflacion_q", "mx_pib", "mx_desempleo", "mx_tasa_objetivo", "usdmxn"))  # lo de la tabla no se repite arriba
    c = copy.deepcopy(copia)
    c["series"] = [s for s in c["series"] if not s["id"].startswith(("mx_desempleo", "usdmxn"))]
    h = carta_html.pagina(c)
    assert h.split('class="recuadro cinco"')[1].split("</section>")[0].count("<li>") == 3
    vieja = seccion(carta_html.pagina(copia, dt.date(2020, 6, 30)), "recuadro cinco")
    assert "-" not in vieja and "Se espera" not in vieja and "−2.2 %" in vieja  # la encuesta guardada es la de hoy: en una fecha pasada no se usa


def test_la_portada_dice_que_es_y_en_que_orden(api):
    h = api.get("/").text
    orden = ["Los indicadores clave para leer la economía mexicana, en vivo.", "<h1", "La economía en cinco cifras", 'id="actividad"', 'id="empleo"', 'id="precios"', 'id="banxico"', 'id="dolar"', 'id="finanzas"', "Lo que casi no se ve", 'id="esperamos"', 'id="vigilar"', "Para pensar", "Qué más puedes hacer aquí"]
    assert [h.index(x) for x in orden] == sorted(h.index(x) for x in orden) and h.count('class="dice"') == 9
    assert 'class="entrada"' not in h  # las cinco cifras ya lo dicen
    assert "en vivo" not in api.get("/carta/2026-11-30").text and "Qué esperamos" not in api.get("/carta/2026-11-30").text


def test_el_boton_de_cada_parte_dice_lo_que_abre(copia, monkeypatch):
    botones = lambda h: dict(re.findall(r'<section class="parte[^"]*" id="(\w+)">(?:(?!</section>).)*?<details class="mas(?: en-chico)?"><summary>(?:<span class="en-chico">)?Ver ([^<]+)<', h, re.S))
    monkeypatch.setattr(carta, "hoy", lambda: DIA)
    assert botones(carta_html.pagina(copia)) == dict(actividad="los sectores, el último mes y la inversión", empleo="los informales y los puestos del IMSS", precios="los productos y lo que se esperaba", banxico="la votación, la tasa real y la Reserva Federal",
                                                     dolar="su gráfica", finanzas="los ingresos, el gasto y los intereses")
    h = carta_html.pagina(copia)
    assert '<span class="en-grande">Ver los puestos del IMSS</span>' in h and '<details class="mas en-chico"><summary>Ver su gráfica' in h  # en una pantalla grande el dibujo pequeño ya se ve: no se ofrece
    vieja = botones(carta_html.pagina(copia, dt.date(2010, 1, 31)))
    assert "productos" not in vieja["precios"] and "la tasa real" not in vieja.get("banxico", "")  # lo que ese día no había no se ofrece


# ---------------------------------------------------------------- la no subyacente, los sectores y las finanzas públicas
# INEGI, boletín del 23 de diciembre de 2026, cuadro 1: variación e incidencia anual de la primera quincena de diciembre.
@pytest.mark.parametrize("subyacente, variacion, incidencia", [(True, 3.77, 2.907), (False, 7.76, 1.775)])
def test_la_no_subyacente_es_la_del_boletin(subyacente, variacion, incidencia):
    g = canasta.resume([x for x in canasta.consulta("2026-12-q1")["componentes"] if x["subyacente"] == subyacente])
    assert round(g["variacion"], 2) == variacion and g["incidencia"] == pytest.approx(incidencia, abs=.0006)


def test_la_no_subyacente_cuadra_con_la_subyacente_de_inegi():
    """Por otro camino: lo que le falta a la subyacente publicada para dar la general. Antes de agosto de 2025 no hay cuentas y no se dice nada."""
    general, sub, p = carta._quincenas("inpc", 24), carta._quincenas("subyacente", 24), "2026-12-q1"
    while (x := carta.no_subyacente(p)) is not None:
        w = sum(f["peso"] for f in canasta.consulta(p)["componentes"] if f["subyacente"]) / 100
        assert x == pytest.approx((general[p] - w * sub[p]) / (1 - w), abs=.02), p
        p = t.corre(p, 1)
    assert p == "2025-07-q1" or p < "2025-08-q2"


def test_de_donde_salen_los_puntos(copia, monkeypatch):
    monkeypatch.setattr(carta, "hoy", lambda: DIA)
    x = seccion(carta_html.pagina(copia), 'parte noticia-del-dia" id="precios')
    assert "De dónde salen los 4.68 puntos de la inflación Subyacente 3.77 % en un año 2.91 No subyacente 7.76 % en un año 1.77" in x and "pesa 23 % del gasto, pero pone 38 % de la inflación" in x
    assert "De dónde salen" not in carta_html.pagina(copia, dt.date(2024, 6, 30)) and "La no subyacente" not in " ".join(frases(carta.arma(copia, dt.date(2024, 6, 30))))


def test_el_trimestre_y_el_mes_que_se_contradicen_se_dicen_los_dos(copia):
    dice = lambda *f: carta.llano(next(q for q in carta.arma(copia, dt.date(*f))["partes"] if q["id"] == "actividad")["encabezado"]["texto"]).replace(carta.N, " ")
    assert dice(2026, 12, 28) == "La economía crece y está casi en su nivel más alto" and dice(2020, 6, 30) == "La economía produce menos que hace un año"
    assert dice(2021, 5, 31) == "El PIB cayó en el primer trimestre, pero la actividad creció en marzo"


def test_la_tasa_real_de_al_lado_es_la_del_texto(copia):
    """El 25 de junio de 2020 Banxico bajó la tasa a 5.00 % y la encuesta más reciente era la de mayo."""
    for dia in (dt.date(2020, 6, 30), dt.date(2022, 9, 30), dt.date(2024, 8, 31)):
        c = carta.arma(copia, dia)
        dice = next(f for f in frases(c, "banxico") if f.startswith("Descontada"))
        cifra, regla = re.search(r"es de ([−\d.]+ %)", dice)[1], carta_html.Dibujos(c, c["_e"]).explica_banxico().replace(carta.N, " ")
        donde = {"frena a la economía": "Arriba", "empuja a la economía": "Abajo", "ni frena ni empuja a la economía con claridad": "Dentro"}[next(q for q in c["partes"] if q["id"] == "banxico")["encabezado"]["texto"].removeprefix("La tasa ")]
        assert f"<b>{cifra}</b>" in regla and f"<strong>{donde} del rango neutral" in regla, dia


# ---------------------------------------------------------------- qué esperamos y qué vigilar
def test_la_tabla_de_pronosticos(copia):
    """Las mismas cifras que en /pronosticos, con el error de la encuesta al lado aunque nos gane."""
    h = portada.esperamos(copia).replace(carta.N, " ")
    assert re.findall(r'<tr><td><a href="([^"]+)"', h) == ["/pronosticos/pib", "/pronosticos", "/pronosticos/banxico", "/pronosticos/dolar"]
    O = {o["id"]: o for o in variables.consulta()["objetivos"]}
    for id in ("pib_trimestre", "dolar_mes"):
        x = variables.de(variables.actual(O[id]))["valor"]
        assert f"<b>{x:.{1 if id[0] == 'p' else 2}f}" in h.replace("−", "-"), id
    a = next(m for m in O["pib_trimestre"]["historial"] if (m["momento"], m["muestra"]) == ("encuesta", "todo"))["rivales"]
    assert f"Fallamos {a['promedio']['eam']:.1f} puntos; la encuesta, {a['encuesta']['eam']:.1f}" in h


def test_un_pronostico_que_falta_no_tira_la_portada(copia, monkeypatch):
    monkeypatch.setattr(lab, "consulta", lambda *a: dict(objetivos=[]))
    h = portada.esperamos(copia)
    assert h.count("<tr><td>") == 3 and 'href="/pronosticos">Inflación' not in h


def test_que_vigilar(copia, monkeypatch):
    """Lo que mueve decisiones, una vez cada dato: de la segunda inflación no se sabe qué esperar hasta que sale la primera."""
    monkeypatch.setattr(carta, "hoy", lambda: DIA)
    h = portada.vigilar(copia, "")
    nombres = re.findall(r'<td><a href="[^"]+">([^<]+)</a>', h)
    assert nombres[0] == "Inflación del mes" and len(nombres) == len(set(nombres)) == 4 and set(nombres) <= set(portada.VIGILA) <= set(agenda.DATO) and "Antes sale" not in h


def test_rutas_de_la_carta(api):
    assert api.get("/api/carta?fecha=2026-10-31").json()["fecha"] == "2026-10-31"
    assert [api.get(u).status_code for u in ("/carta/2009-12-31", "/api/carta?fecha=2999-01-01", "/carta/ayer", "/api/carta?fecha=ayer")] == [404, 404, 422, 422]
    assert "/carta/2010-01-31" in api.get("/carta/2010-02-28").text and "/carta/2009-" not in api.get("/carta/2010-02-28").text  # no enlaza a Cartas que no existen
    r = api.get("/carta/escribir", follow_redirects=False)
    assert r.status_code == 307 and r.headers["location"] == "/cuaderno/escribir?autor=1"


def test_la_lectura_sale_con_su_carta(api, tmp_path, monkeypatch):
    monkeypatch.setattr(carta, "hoy", lambda: DIA)
    (tmp_path / "2026-12-28.md").write_text("# Lectura\n\n<!-- nota --> \n## Pregunta\n\n¿Sube?\n\n## Mi lectura\n\nEs <b>ruido</b>.\n\n## Mi apuesta\n\nBaja en enero.\n\n## Probabilidad\n\n70 %\n\n## Se comprueba el\n\n2027-01-07\n")
    h = api.get("/carta/2026-12-28").text.replace(carta.N, " ")
    assert "Es &lt;b&gt;ruido&lt;/b&gt;." in h and "Probabilidad: 70 %. Se comprueba el 7 de enero de 2027." in h and "Lectura de José" not in api.get("/carta/2026-11-30").text
    monkeypatch.setattr(carta, "hoy", lambda: dt.date(2027, 1, 8))
    assert "Probabilidad: 70 %. Ya se puede comprobar desde el 7 de enero de 2027." in api.get("/carta/2026-12-28").text.replace(carta.N, " ")


def test_formato_de_las_lecturas():
    vacia = "## Mi lectura\n\n<!-- Hasta 80 palabras -->\n\n## Probabilidad\n\n"
    assert lecturas.lee(vacia, "2026-12-28") is None
    for mal in ("## Mi lectura\n\nx\n\n## Probabilidad\n\n140 %", "## Mi lectura\n\nx\n\n## Se comprueba el\n\n7 de enero"):
        with pytest.raises(ValueError):
            lecturas.lee(mal, "2026-12-28")


@pytest.mark.parametrize("archivo", sorted(lecturas.CARPETA.glob("????-??-??.md")), ids=lambda a: a.stem)
def test_las_lecturas_guardadas_se_leen(archivo):
    assert lecturas.lee(archivo.read_text(), archivo.stem)


@pytest.mark.red
def test_banxico_y_la_fed_siguen_publicando_igual():
    assert d.lee_lista(d._baja(d.LISTA).content.decode("utf-8", "replace"))[-1]["fecha"] >= "2026-12-17"
    assert len(list(d.lee_calendario_fed(d._baja(d.CALENDARIO_FED).text))) >= 8


def test_las_alzas_y_las_bajas_de_la_portada(api):
    """Los ocho productos salen ordenados por lo que aportan, igual que en su página; antes de la canasta de 2024 no hay cuentas y la lista no sale."""
    h = api.get("/").text
    x = [p for p in canasta.consulta("2026-12-q1", "periodo")["productos"]]
    suben, bajan = [[p["producto"].split(",")[0] for p in l] for l in (x[:4], x[:-5:-1])]
    assert re.findall(r'horizonte=periodo#producto">([^<]+)</a>', h) == suben + bajan and suben[0] == "Jitomate"
    assert "ese día</span>" not in h and "ese día</span>" in (vieja := api.get("/carta/2020-06-30").text) and vieja.count("Empujaron") == 1  # la de los sectores; la de los productos no
