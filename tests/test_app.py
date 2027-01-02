import csv, datetime as dt, json, re
from pathlib import Path

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app import carta, catalogo as c, dibujo, fuentes as f, main, microdatos, paginas, panel as p, revisiones, sitio, transforma as t


@pytest.fixture
def sin_red(monkeypatch, tmp_path):
    monkeypatch.setattr(f, "RUTA_CACHE", tmp_path / "c.sqlite")
    monkeypatch.setattr(f.time, "sleep", lambda s: None)
    for v in ("BANXICO_TOKEN", "INEGI_TOKEN", "BLS_KEY", "BEA_KEY", "EIA_KEY"):
        monkeypatch.delenv(v, raising=False)
    monkeypatch.setattr(f.httpx, "get", lambda *a, **k: pytest.fail("no debía llamar a la red"))
    return monkeypatch


class Respuesta:
    def __init__(self, contenido):
        self.content = contenido

    def raise_for_status(self):
        pass


# ---------------------------------------------------------------- transformaciones
def test_corre_cruza_el_anio():
    assert [t.corre("2026-01", 1), t.corre("2026-Q1", 4), t.corre("2024", 2), t.corre("2026-01-q1", 1)] == ["2025-12", "2025-Q1", "2022", "2025-12-q2"]


def test_variacion_no_rellena_huecos():
    assert t.variacion({"2025-01": 100.0, "2026-01": 104.0, "2026-02": 105.0}, 12) == {"2026-01": pytest.approx(4.0)}


def test_suma_movil_exige_ventana_completa():
    assert t.suma_movil({f"2025-{m:02d}": 1.0 for m in range(1, 13)}) == {"2025-12": 12.0}


def test_deflacta():
    assert t.deflacta({"2026-09": 7.0}, {"2026-09": 7.0})["2026-09"] == pytest.approx(0)


# ---------------------------------------------------------------- lectores
def test_lee_banxico():
    j = {"bmx": {"series": [{"idSerie": "SF43718", "datos": [{"fecha": "02/01/2026", "dato": "1,020.5"}, {"fecha": "01/01/2026", "dato": "N/E"}]}]}}
    assert f.lee_banxico(j) == {"2026-01-02": 1020.5}


def test_la_tasa_no_trae_un_mes_que_no_ha_empezado(monkeypatch):
    """El 31 de diciembre de 2026 por la tarde, Banxico ya publicaba la tasa del 1 de enero y el sitio decía «ene 2027». Las tasas de aquí son de prueba."""
    monkeypatch.setattr(f, "banxico", lambda serie: {"2026-11-30": 6.5, "2026-12-17": 6.5, "2026-12-18": 6.25, "2026-12-31": 6.25, "2027-01-01": 6.0})
    monkeypatch.setattr(f, "bis_tasa", lambda pais: {"2026-10-31": 7.0})

    def el(dia):
        monkeypatch.setattr(carta, "hoy", lambda: dt.date.fromisoformat(dia))
        return list(c.tasa_objetivo().items())[-1], p._diaria(c.DIARIAS["mx_tasa_objetivo"])
    assert el("2026-12-31") == (("2026-12", 6.25), dict(fecha="2026-12-31", valor=6.25))
    assert el("2027-01-01") == (("2027-01", 6.0), dict(fecha="2027-01-01", valor=6.0))
    monkeypatch.setattr(f, "banxico", lambda serie: {"2026-12-17": 6.5, "2026-12-18": 6.25})
    assert el("2026-12-17")[0] == ("2026-12", 6.25), "el día de la decisión ya se ve la tasa nueva"


@pytest.mark.parametrize("frec, periodo, esperado", [("Quincenal", "2026/12/01", "2026-12-q1"), ("Mensual", "2026/11", "2026-11"), ("Trimestral", "2026/03", "2026-Q3"), ("Anual", "2025", "2025")])
def test_lee_inegi(frec, periodo, esperado):
    xml = f'''<?xml version="1.0"?><DATASET><METADATA><Freq>x</Freq><Freq>{frec}</Freq><LastUpdate>23/12/2026</LastUpdate></METADATA>
              <SERIE><Obs TimePeriod="{periodo}" CurrentValue="4.68"/></SERIE></DATASET>'''
    assert f.lee_inegi(xml.encode("utf-8-sig")) == ({esperado: 4.68}, "2026-12-23")


def test_lee_bea(sin_red):
    sin_red.setenv("BEA_KEY", "x")
    datos = [dict(LineNumber="1", TimePeriod="2026Q3", DataValue="24,663,360"), dict(LineNumber="2", TimePeriod="2026Q3", DataValue="1")]
    sin_red.setattr(f.httpx, "get", lambda *a, **k: Respuesta(json.dumps(dict(BEAAPI=dict(Results=dict(Data=datos)))).encode()))
    assert f.bea_pib() == {"2026-Q3": 24663360.0}


# ---------------------------------------------------------------- robustez
def test_sin_clave_no_llama_a_la_red(sin_red):
    for leer in (lambda: f.banxico("SF61745"), lambda: f.inegi_api("1"), f.bea_pib):
        with pytest.raises(f.SinClave):
            leer()


def test_usa_respaldo_si_la_fuente_cae(sin_red):
    crudo = json.dumps(dict(response=dict(data=[dict(period="2026-01-02", value="80.5")]))).encode()
    sin_red.setattr(f.httpx, "get", lambda *a, **k: Respuesta(crudo))
    assert f.eia_wti() == {"2026-01-02": 80.5}
    sin_red.setitem(f.VIGENCIA, "eia", 0)

    def cae(*a, **k):
        raise f.httpx.ConnectError("caída")
    sin_red.setattr(f.httpx, "get", cae)
    assert f.eia_wti() == {"2026-01-02": 80.5} and f.estado()["eia"]["ok"] is False


def test_un_200_con_error_no_se_guarda(sin_red):
    sin_red.setattr(f.httpx, "post", lambda *a, **k: Respuesta(b'{"status": "REQUEST_NOT_PROCESSED"}'))
    with pytest.raises(RuntimeError):
        f.bls("LNS14000000")


def test_una_serie_caida_conserva_su_copia(sin_red):
    def cae(*a, **k):
        raise f.httpx.ConnectError("sin red")
    sin_red.setattr(f.httpx, "get", cae)
    sin_red.setattr(f.httpx, "post", cae)
    antes, ahora = json.loads(p.SEMILLA.read_text()), p.construye()
    inflacion = next(s for s in ahora["series"] if s["id"] == "mx_inflacion")
    assert len(ahora["series"]) >= 40 and "última copia" in inflacion["avisos"][-1] and ahora["calendario"] == antes["calendario"]


def test_una_serie_calculada_tampoco_desaparece(sin_red):
    """El 2 de enero de 2027 Banxico no dio su encuesta y dos páginas dejaron de existir, aunque el mapa del sitio las anunciaba."""
    def cae(*a, **k):
        raise f.httpx.ConnectError("sin red")
    sin_red.setattr(f.httpx, "get", cae)
    sin_red.setattr(f.httpx, "post", cae)
    sin_red.setenv("BANXICO_TOKEN", "X")
    ahora = {s["id"]: s for s in p.construye()["series"]}
    for i in ("mx_sorpresa", "mx_tasa_real_ex"):
        assert "última copia" in ahora[i]["avisos"][-1] and ahora[i]["datos"]


def test_las_claves_no_quedan_guardadas(sin_red):
    sin_red.setenv("EIA_KEY", "SECRETO")
    sin_red.setattr(f.httpx, "get", lambda *a, **k: Respuesta(b'{"response": {"data": []}}'))
    f.eia_wti()
    assert b"SECRETO" not in f.RUTA_CACHE.read_bytes() and "SECRETO" not in json.dumps(f.estado())


# ---------------------------------------------------------------- cifras contra lo publicado
def test_microdatos_reproducen_lo_publicado_por_inegi():
    """ENIGH 2024 (comunicado 112/25) y ENOE, tercer trimestre de 2026 (boletín del 25 de noviembre de 2026)."""
    media, deciles = f.microdatos("enigh", "promedio")["2024"], f.microdatos("enigh", "deciles")["2024"]
    assert (round(media), round(deciles[0]), round(deciles[9])) == (77864, 16795, 236095)
    publicado = dict(desocupacion=2.9, informalidad=55.0, subocupacion=6.9, participacion=59.0)
    assert {k: round(f.microdatos("enoe", k)["2026-Q3"], 1) for k in publicado} == publicado


def test_estados_reproducen_todos_los_boletines_de_la_enoe():
    """Las 32 entidades y el país, del primer trimestre de 2023 al tercero de 2026. Las cifras de enoe_boletines.csv se copiaron de los
    comunicados 279/23, 490/23, 711/23, 133/24, 313/24, 504/24 y 695/24 y los boletines 96/25, 265/25, 433/25, 636/25, 97/26, 301/26, 503/26 y 703/26."""
    e = c.estados()
    propio = {(q, x["clave"]): (round(x["desocupacion"][n], 1), round(x["informalidad"][n], 1)) for x in e["filas"] for n, q in enumerate(e["periodos"])}
    with (Path(__file__).parent / "enoe_boletines.csv").open() as fh:
        publicado = {(r["periodo"], r["clave"]): (float(r["desocupacion"]), float(r["informalidad"])) for r in csv.DictReader(fh)}
    assert len(publicado) == 15 * 33 and {k: propio[k] for k in publicado} == publicado


def test_enoe_por_estado_aplica_los_criterios_de_inegi():
    """Columnas: r_def, c_res, eda, clase1, clase2, emp_ppal, sub_o, fac_tri, entidad."""
    r = microdatos.tasas_enoe([
        ["0", "1", "30", "1", "1", "1", "0", "30", "9"], ["00", "3", "40", "1", "1", "2", "1", "60", "09"], ["0", "1", "50", "1", "2", "0", "0", "10", "09"],
        ["0", "1", "30", "1", "1", "2", "0", "100", "20"],
        ["0", "2", "30", "1", "2", "0", "0", "999", "20"], ["1", "1", "30", "1", "2", "0", "0", "999", "20"], ["0", "1", "14", "1", "2", "0", "0", "999", "20"], ["0", "1", "99", "1", "2", "0", "0", "999", "20"]])
    assert r["estados"] == {"09": dict(desocupacion=10.0, informalidad=33.3333), "20": dict(desocupacion=0.0, informalidad=0.0)}
    assert r["desocupacion"] == pytest.approx(5) and r["informalidad"] == pytest.approx(30 / 190 * 100)


def test_consulta_de_estados(monkeypatch):
    monkeypatch.setattr(p, "panel", lambda: dict(estados=c.estados()))
    oaxaca = main.estados("oaxaca")
    assert [x["periodo"] for x in oaxaca["datos"]][:2] == ["2023-Q1", "2023-Q2"] and not oaxaca["notas"]
    assert main.consulta_estados("20")["datos"] == oaxaca["datos"] and main.estados("Michoacan", "2026-Q3")["datos"][0]["clave"] == "16"
    corte = main.estados(periodo="2026-Q3")["datos"]
    assert len(corte) == 33 and corte[0]["estado"] == "Nacional"
    assert main.estados("Guerrero")["notas"][0]["periodo"] == "2023-Q4" and not main.estados("Guerrero", "2026-Q3")["notas"]
    assert main.api_estados("Oaxaca", "2026-Q3", None, "csv").body.decode().split() == ["clave,estado,periodo,informalidad,desocupacion", "20,Oaxaca,2026-Q3,80.5903,1.3744"]
    with pytest.raises(HTTPException):
        main.api_estados("Atlantis")


def test_expectativas_y_sorpresa_con_clave(sin_red):
    """Con el formato documentado de la API de Banxico, sin red."""
    sin_red.setenv("BANXICO_TOKEN", "x")

    def responde(url, headers=None, **k):
        assert headers["Bmx-Token"] == "x"
        ids = url.split("/series/")[1].split("/")[0].split(",")
        fila = lambda i: dict(idSerie=i, titulo="t", datos=[dict(fecha="01/11/2026", dato="0.50"), dict(fecha="01/12/2026", dato="6.25")])
        return Respuesta(json.dumps(dict(bmx=dict(series=[fila(i) for i in ids]))).encode())
    sin_red.setattr(f.httpx, "get", responde)
    e = c.expectativas()
    assert e["fecha"] == "2026-12" and [x["nombre"] for x in e["filas"]][3:5] == ["PIB de 2026", "PIB de 2027"]
    assert e["tasa"][0] == ["2026-Q4", 6.25] and e["tasa"][-1][0] == "2028-Q4"
    esperada = next(s for s in c.SERIES if s["id"] == "mx_esperada_mes")["origenes"][0]["leer"]()
    assert c.DERIVADAS["mx_sorpresa"](dict(mx_inflacion_mes={"2026-11": 0.62}, mx_esperada_mes=esperada)) == {"2026-11": pytest.approx(0.12)}


def test_diciembre_de_la_encuesta_usa_el_cierre_del_anio_siguiente(monkeypatch):
    datos = dict(SR14195={"2026-11-01": 3.9, "2027-01-01": 3.8}, SR14146={"2026-11-01": 3.7, "2026-12-01": 3.87})
    monkeypatch.setattr(f, "banxico", lambda s: datos[s])
    assert c.esperada_12m() == {"2026-11": 3.9, "2026-12": 3.87, "2027-01": 3.8}


def test_expectativas_tolera_series_sin_dato(monkeypatch):
    monkeypatch.setattr(f, "banxico_ultimos", lambda ids: {"SR14139": ("2026-12-01", 4.01), "SR14659": ("2026-12-01", 6.25), "SR14455": ("2026-11-01", 2.0)})
    e = c.expectativas()
    assert [x["nombre"] for x in e["filas"]] == ["Inflación al cierre de 2026"] and e["tasa"] == [["2026-Q4", 6.25]]


def test_revisiones_distingue_nuevo_de_corregido():
    serie = lambda datos, **k: dict(dict(id="a", directa=True, dec=1, datos=datos), **k)
    viejo = dict(series=[serie([["2026-09", 3.0], ["2026-10", 3.1]]), serie([["2026-10", 1.0]], id="calc", directa=None)])
    nuevo = dict(series=[serie([["2026-09", 3.2], ["2026-10", 3.1004], ["2026-11", 2.9], ["2026-12", 9.9]]), serie([["2026-10", 5.0]], id="calc", directa=None), serie([["2026-10", 7.0]], id="otra")])
    assert revisiones.compara(viejo, nuevo, "2026-12-26") == [["2026-12-26", "a", "2026-09", 3.0, 3.2], ["2026-12-26", "a", "2026-11", "", 2.9]]


def test_catalogo_completo():
    ids = [s["id"] for s in c.SERIES]
    assert len(ids) == len(set(ids)) and set(c.DERIVADAS) <= set(ids)
    assert all(s["mide"] and s["lee"] and s["ojo"] and s["origenes"] for s in c.SERIES)


def test_copia_guardada_es_valida():
    d = json.loads(p.SEMILLA.read_text())
    assert len(d["series"]) > 40 and all(s["datos"] == sorted(s["datos"]) for s in d["series"]) and len(d["estados"]["filas"]) == 33


def test_las_visitas_simultaneas_esperan_el_dato_nuevo(monkeypatch):
    import datetime as dt, threading, time
    viejo = dict(series=[], estado=dict(actualizado="2020-01-01T00:00:00+00:00"))
    veces = []

    def lento():
        veces.append(1)
        time.sleep(.2)
        return dict(series=[], estado=dict(actualizado=dt.datetime.now(dt.timezone.utc).isoformat()))
    monkeypatch.setattr(p, "_panel", viejo)
    monkeypatch.setattr(p, "_falla", 0.0)
    monkeypatch.setattr(p, "construye", lento)
    salidas = []
    hilos = [threading.Thread(target=lambda: salidas.append(p.panel())) for _ in range(5)]
    [h.start() for h in hilos]
    [h.join() for h in hilos]
    assert len(veces) == 1 and all(s is not viejo for s in salidas)


def test_si_todo_falla_entrega_lo_anterior_sin_insistir(monkeypatch):
    viejo, veces = dict(series=[], estado=dict(actualizado="2020-01-01T00:00:00+00:00")), []

    def cae():
        veces.append(1)
        raise RuntimeError("sin red")
    monkeypatch.setattr(p, "_panel", viejo)
    monkeypatch.setattr(p, "_falla", 0.0)
    monkeypatch.setattr(p, "construye", cae)
    assert p.panel() is viejo and p.panel() is viejo and len(veces) == 1 and p.vencido()


def test_una_pagina_sale_al_instante_aunque_su_copia_sea_vieja(monkeypatch):
    """La página no espera a las fuentes ni se guarda en la red; quien las consulta es /api/estado, que pide la misma página."""
    import copy, datetime as dt
    vieja = json.loads(revisiones.SEMILLA.read_text())
    vieja["estado"]["actualizado"] = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=20)).isoformat(timespec="seconds")  # con una copia de hace días, la portada además avisa
    nueva, veces = copy.deepcopy(vieja), []
    nueva["estado"]["actualizado"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    monkeypatch.setattr(p, "_panel", vieja)
    monkeypatch.setattr(p, "_falla", 0.0)
    monkeypatch.setattr(p, "construye", lambda: veces.append(1) or nueva)
    api = TestClient(main.app)
    de = lambda h: re.search(r'data-hecha="([^"]+)" data-huella="([^"]+)"', h).groups()
    rutas = ["/", "/serie/mx_inflacion", "/camino?ritmo=4", "/boletin", "/datos", "/consulta?q=in"]
    antes = [api.get(r) for r in rutas]
    assert not veces and all(r.status_code == 200 and r.headers["cache-control"] == "no-store" and de(r.text)[0] == vieja["estado"]["actualizado"] for r in antes)
    assert api.get("/api/estado").json()["actualizado"] == nueva["estado"]["actualizado"] and veces == [1]
    for a, r in zip(antes, rutas):
        b = api.get(r)
        assert "s-maxage" in b.headers["cache-control"] and de(b.text) == (nueva["estado"]["actualizado"], de(a.text)[1]), r  # misma huella: solo cambió la hora
    nueva["series"] = [s | dict(datos=s["datos"][:-1]) if s["id"] == "mx_inflacion" else s for s in nueva["series"]]
    assert de(api.get("/serie/mx_inflacion").text)[1] != de(antes[1].text)[1]


def test_los_datos_de_hoy_se_guardan_una_sola_vez():
    """GitHub lanza el trabajo diario varias veces y con retraso: trabaja la primera que llega después de que publica INEGI."""
    import datetime as dt, subprocess, sys
    a = dt.datetime.fromisoformat
    ayer, hoy = "2026-12-28T23:27:09+00:00", "2026-12-29T12:40:00+00:00"
    assert not revisiones.toca(ayer, a("2026-12-29T11:59:00+00:00")) and revisiones.toca(ayer, a("2026-12-29T12:23:00+00:00")) and not revisiones.toca(hoy, a("2026-12-29T18:00:00+00:00"))
    assert not revisiones.toca(hoy, a("2026-12-30T05:00:00+00:00")) and revisiones.toca(hoy, a("2026-12-30T14:00:00+00:00"))
    r = subprocess.run([sys.executable, "-S", "-m", "app.revisiones", "--toca"], capture_output=True, text=True, cwd=revisiones.RAIZ)  # -S: sin paquetes instalados
    assert r.stdout.strip() in ("si", "no"), r.stderr


@pytest.mark.red
def test_boletin_de_inegi_coincide_con_la_serie():
    """INPC, boletín 807/26: primera quincena de diciembre de 2026."""
    assert f.inegi("INPCVI_Q_O")["2026-12-q1"] == pytest.approx(4.68) and f.inegi("INPCVSI_Q_O")["2026-12-q1"] == pytest.approx(3.77)


# ---------------------------------------------------------------- páginas
def test_todas_las_paginas_tienen_direccion_y_se_revisan_en_pantalla(monkeypatch):
    monkeypatch.setattr(p, "_panel", json.loads(revisiones.SEMILLA.read_text()))
    monkeypatch.setattr(p, "vencido", lambda: False)
    api, revisadas = TestClient(main.app), (Path(__file__).parent / "pantallas.cjs").read_text()
    assert {r for r, _ in sitio.MENU + sitio.TEMAS + sitio.HERRAMIENTAS} <= set(paginas.RUTAS) | {"/", "/boletin"} and set(sitio.ANTES.values()) <= set(paginas.RUTAS) | {"/", "/boletin"}
    for ruta in ["/", "/boletin", *paginas.RUTAS]:
        r = api.get(ruta)
        assert r.status_code == 200 and r.text.count("<h1") == 1 and r.text.count("<title>") == 1 and "José Bustamante" in r.text and f"'{ruta}'" in revisadas, ruta
        assert r.text.count('aria-current="page"') == (0 if ruta in ("/acerca", "/privacidad", "/autor") else 2 if ruta in dict(sitio.TEMAS + sitio.PRONOSTICOS + sitio.HERRAMIENTAS) else 1), ruta
        assert set(re.findall(r'href="#([^"]+)"', r.text)) <= set(re.findall(r"""\sid=['"]([^'"]+)""", r.text)), ruta  # ningún enlace a una parte que no está


def test_una_direccion_que_no_existe():
    api = TestClient(main.app)
    r = api.get("/nada", headers={"accept": "text/html"})
    assert r.status_code == 404 and "No encontré esa página" in r.text and "noindex" in r.text
    assert api.get("/nada").json() and api.get("/api/series/nada", headers={"accept": "text/html"}).status_code == 404


# ---------------------------------------------------------------- dibujos
def test_la_palabra_de_la_regla():
    v = [float(x) for x in range(101)]
    assert [dibujo.lugar(v, x) for x in (5, 10, 20, 50, 80, 90, 95)] == ["inusualmente bajo", "bajo", "bajo", "normal", "alto", "alto", "inusualmente alto"]
    assert [dibujo.lugar(v, x, [2, 4]) for x in (1, 2, 4, 4.01)] == ["abajo del rango de Banxico", "dentro del rango de Banxico", "dentro del rango de Banxico", "arriba del rango de Banxico"]
    datos = [[f"{a}-{m:02d}", float(a * 12 + m)] for a in range(2016, 2027) for m in range(1, 13)]
    h, palabra = dibujo.regla(datos, pronostico=24330.0)
    assert palabra == "inusualmente alto" and 'class="abierto"' in h and "Pronóstico" in h and "$dice" not in h
    assert "vacia" in dibujo.renglon("Nueva", "2026", "1", datos[-1:])


LIMITE = r'class="limite[^"]*" style="[^"]*">([\d.]+)<'


def test_la_regla_escribe_los_numeros_de_su_franja():
    """Los números de las orillas son los de los datos. Con un rango oficial sale su recuadro en lugar de la franja, y las dos cosas solo donde se explican."""
    datos = [[f"{a}-{m:02d}", 3 + (a - 2016) * .2 + m / 100] for a in range(2016, 2027) for m in range(1, 13)]
    diez = [v for q, v in datos if q > "2016-12"]
    h, o, ambos = (dibujo.regla(datos, dec=2, **k)[0] for k in ({}, dict(rango=[2, 4]), dict(rango=[2, 4], ambos=True)))
    assert re.findall(LIMITE, h) == [dibujo.num(dibujo.cuantil(diez, q), 1) for q in (.1, .9)] and 'class="franja"' in h and 'class="oficial"' not in h
    assert re.findall(LIMITE, o) == ["2", "4"] and 'class="oficial"' in o and 'class="franja"' not in o and "El rango de Banxico va de 2 a 4." in o
    assert 'class="franja"' in ambos and 'class="corchete"' in ambos and not re.findall(LIMITE, ambos)
    tasas = [[f"{a}-{m:02d}", 4.25 if a < 2020 else 8.25] for a in range(2016, 2027) for m in range(1, 13)]
    assert re.findall(LIMITE, dibujo.regla(tasas, dec=2)[0]) == ["4.25", "8.25"]  # una tasa de cuarto en cuarto no se redondea
    junto = dibujo.regla([[q, v / 1000 + 5] for q, v in datos[:-1]] + [["2026-12", 90.0]], dec=1)[0]
    assert junto.count('class="limite') == 1 and "5.0 a 5.0" in junto  # si se encimarían, van en un solo letrero


def test_lo_que_no_lleva_regla_ensena_su_linea():
    """Lo que casi siempre crece y lo que lleva poco tiempo no dicen «alto»: dibujan su línea y dicen de dónde vienen."""
    datos = [[f"{a}-{m:02d}", float(a * 12 + m)] for a in range(2016, 2027) for m in range(1, 13)]
    mucho, poco = dibujo.renglon("Remesas", "2026", "1", datos, nivel=True), dibujo.renglon("Nueva", "2026", "1", datos[-24:])
    assert all('class="tendencia"' in h and 'class="regla' not in h and "alto" not in h for h in (mucho, poco))
    assert "En dic 2016, 24,204.00" in mucho and "En ene 2025, 24,301.00" in poco


def test_el_cambio_dice_desde_donde():
    lee = lambda *x: re.sub(" +", " ", re.sub("<[^>]+>", " ", dibujo.cambio(*x)).replace("\u00a0", " ")).strip()
    assert lee(4.68, 3.8, 2, " %") == "▲ 0.88 desde 3.80 %" and lee(17.9, 18.96, 2, "", "nov") == "▼ 1.06 desde 18.96 en nov" and lee(2.0, 2.0, 1, " %") == "sin cambio"


def test_el_nombre_va_junto_a_su_linea_y_en_el_mismo_lugar_que_en_el_navegador():
    """El nombre queda a un paso de su línea y lejos de las demás; si alguno no cabe, no sale ninguno y se queda la leyenda. El navegador vuelve a dibujar la gráfica con la misma
    cuenta, en web/js/grafica.js: si una cambia y la otra no, los nombres saltarían."""
    import math, shutil, subprocess
    linea = lambda f: [[x * 2.88, f(x)] for x in range(101)]
    casos = [([linea(lambda x: 60), linea(lambda x: 140)], ["General", "Subyacente"], 200, []),
             ([linea(lambda x: 60 + 30 * math.sin(x / 9)), linea(lambda x: 150 + 20 * math.cos(x / 14)), linea(lambda x: 215 - x / 20)], ["México", "Estados Unidos", "Brasil"], 270, [[200, 0, 288, 90]]),
             ([linea(lambda x: 10 + 180 * (x % 2))] * 2, ["General", "Subyacente"], 200, [])]
    aqui = [dibujo.nombra(*c) for c in casos]
    assert aqui[0] and aqui[1] and aqui[2] is None
    for (lineas, nombres, alto, _), lugares in zip(casos, aqui[:2]):
        for i, (n, (x, y, abajo)) in enumerate(zip(nombres, lugares)):
            w, y0 = len(n) * dibujo.LETRA + 6, y + 5 if abajo else y - 20
            assert 0 <= x - w / 2 and x + w / 2 <= dibujo.ANCHO and not any(x - w / 2 <= a <= x + w / 2 and y0 <= b <= y0 + 15 for d in lineas for a, b in d), n
    if not shutil.which("node"):
        pytest.skip("sin node no se compara con el navegador")
    js = Path(__file__).parent.parent / "web/js"
    guion = (js / "grafica.js").read_text().replace("'./util.js'", f"'{(js / 'util.js').as_uri()}'") + "\nconsole.log(JSON.stringify(" + json.dumps(casos) + ".map(c => nombra(...c))));"
    r = subprocess.run(["node", "--input-type=module"], input=guion, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-600:]
    for a, b in zip(aqui, json.loads(r.stdout)):
        assert (a is None) == (b is None) and all(x == pytest.approx(z) for x, z in zip(a or [], b or []))


def test_la_grafica_grande_escapa_y_separa_sus_letreros():
    datos = [[f"{a}-{m:02d}", 4 + m / 10] for a in range(2016, 2027) for m in range(1, 13)]
    h = dibujo.lamina([dict(datos=datos), dict(datos=[[q, v + .01] for q, v in datos])], nombre="<b>", banda=[2, 4], notas=dibujo.extremos(datos), marca=dict(p="2027-01-q1", v=5.9), dice='"x"')
    alturas = sorted(float(x) for x in re.findall(r'<b class="u\d" style="left:[\d.]+%;top:([\d.]+)%">', h))
    assert "<b>" not in h and "&quot;x&quot;" in h and 'class="t0 nuevo"' in h and alturas[1] - alturas[0] > 8
    s = dict(id="x", nombre="</script>", unidad="%", dec=1, frec="M", datos=datos, clave="no sale")
    g = sitio.grafica([s], "algo")
    assert g.count("</script>") == 1 and "no sale" not in g


def test_una_sola_escala_de_letra():
    """Las hojas piden el tamaño de letra por su variable: llegó a haber 28 en el sitio, muchos a medio pixel de distancia, y una página así parece no tener orden (docs/diseno.md)."""
    hojas = {f.name: f.read_text() for f in (Path(__file__).parents[1] / "web" / "css").glob("*.css")}
    letra = re.compile(r"(?<![\w-])font(?:-size)?:([^;}]+)")
    sueltas = [f"{n}: {x}" for n, h in hojas.items() for x in letra.findall(h) if not re.search(r"var\(--(t-\w+|nombre)\)|^inherit$", x)]
    assert len(hojas) == 10 and sueltas == []
    pasos = [dict(re.findall(r"--(t-\w+|nombre):([\d.]+)px", x)) for x in re.findall(r":root\{[^}]+\}", hojas["base.css"])]
    assert len(pasos) == 2 and set(pasos[1]) < set(pasos[0]) and len({v for x in pasos for v in x.values()}) <= 12 and all(float(v) >= 14 and "." not in v for x in pasos for v in x.values())


def test_los_dibujos_aceptan_cualquier_frecuencia_y_no_cruzan_huecos():
    assert [dibujo.pos(x) for x in ("2024", "2026-Q3")] == [2024.5, 2026.625] and [dibujo.corto(x) for x in ("2024", "2026-Q3", "2026-12-q1", "2026-12-28")] == ["2024", "T3 2026", "dic 2026", "28 dic 2026"]
    bienal = [[str(a), a / 100] for a in range(2016, 2025, 2)]
    h = dibujo.lamina([dict(datos=bienal)], notas=dibujo.extremos(bienal))
    assert h.count("M") - h.count("Más") == 1 and dibujo.regla(bienal)[1] and "2016" in h  # cada dos años es su paso normal, no un hueco
    meses = [[f"2026-{m:02d}", float(m)] for m in (1, 2, 3, 4, 7, 8, 9)]
    assert re.search(r'class="t0" d="([^"]+)"', dibujo.lamina([dict(datos=meses)]))[1].count("M") == 2 and re.search(r'class="serie" d="([^"]+)"', dibujo.linea(meses))[1].count("M") == 2


def test_un_cero_no_lleva_signo_de_menos():
    from app.dibujo import num
    assert [num(-.04, 1), num(-.06, 1), num(-0.0), num(-10, 0)] == ["0.0", "−0.1", "0.00", "−10"]
