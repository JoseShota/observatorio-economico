"""Lo que viene de fuera: el arancel efectivo contra lo que se publicó, la lectura de cada archivo y la oración de la Carta."""
import csv, datetime as dt, json, re
from pathlib import Path

import httpx
import pytest

from app import carta, carta_html, catalogo as c, externos as x, fichas, glosario, temas, transforma as t

AQUI, DIA = Path(__file__).parent, dt.date(2027, 1, 2)
FOTO = json.loads((AQUI / "externos_2027-01-02.json").read_text())  # las ocho series como estaban ese día. No se actualiza
NUEVAS = ("us_arancel_mexico", "us_arancel_canada", "us_arancel_china", "us_arancel", "mx_incertidumbre", "us_incertidumbre_comercial", "riesgo_geopolitico", "us_condiciones")
serie = lambda id: dict(next(s for s in FOTO if s["id"] == id)["datos"])


# ---------------------------------------------------------------- contra lo publicado
def test_el_arancel_es_el_que_se_publico():
    """Con datos del Censo: IMCO (junio de 2026), México pagó 3.4 % en marzo y 3.6 % en abril; Excélsior, 2.7 % en octubre.
    Para China en abril de 2026 no hay una sola cifra publicada: IMCO da 20.3 % y Penn Wharton, 24 %. La de aquí queda en medio."""
    mx = serie("us_arancel_mexico")
    assert {m: round(mx[m], 1) for m in ("2026-03", "2026-04", "2026-10")} == {"2026-03": 3.4, "2026-04": 3.6, "2026-10": 2.7}
    assert 20.3 < serie("us_arancel_china")["2026-04"] < 24


def test_los_aranceles_de_cada_anio_son_los_oficiales():
    """Comisión de Comercio Internacional de Estados Unidos (USITC), cuadro 1 de febrero de 2025, en miles de dólares: lo que entró para consumo y lo que se cobró, de 2010 a 2024.
    Los doce meses suman lo mismo hasta 2021. De 2022 en adelante difieren en menos de medio punto porcentual, porque el Censo corrigió después."""
    d = x.guardado()["arancel"]
    with (AQUI / "usitc_aranceles.csv").open() as fh:
        filas = list(csv.DictReader(fh))
    assert len(filas) == 15
    for r in filas:
        meses = [v["todos"] for m, v in d.items() if m[:4] == r["anio"]]
        for n, k in enumerate(("importaciones", "aranceles")):
            assert len(meses) == 12 and sum(v[n] for v in meses) / 1000 == pytest.approx(int(r[k]), rel=1e-6 if r["anio"] < "2022" else .005), (r["anio"], k)


def test_los_indices_valen_cien_donde_dicen_sus_autores():
    """Baker, Bloom y Davis ponen en 100 el promedio de 1996 a 2016; Caldara e Iacoviello, el de 1985 a 2019. Sale del archivo que guarda app/externos.py."""
    d = x.guardado()
    media = lambda k, a, b: (lambda v: sum(v) / len(v))([y for m, y in d[k].items() if a <= m[:4] <= b])
    assert media("incertidumbre", "1996", "2016") == pytest.approx(100, abs=1) and media("riesgo", "1985", "2019") == pytest.approx(100, abs=1)


# ---------------------------------------------------------------- cómo se lee cada archivo
def test_el_archivo_del_censo():
    """Tres renglones textuales de IMP_CTY.TXT, octubre de 2026."""
    texto = (AQUI / "imp_cty_2026-10.txt").read_text()
    r = x.suma_paises(texto, "2026-10")
    assert r["mexico"] == [65842564706, 1806174041] and r["china"] == [31579011922, 6485915801] and r["todos"] == [sum(r[k][i] for k in ("mexico", "canada", "china")) for i in (0, 1)]
    with pytest.raises(x.NoCuadra):
        x.suma_paises(texto, "2026-09")
    with pytest.raises(x.NoCuadra):
        x.suma_paises("\n".join(texto.splitlines()[:2]), "2026-10")


def test_los_meses_que_faltan(monkeypatch):
    """Un mes sin publicar no es una falla; uno viejo que no aparece, sí. Cada día se repasa además uno de los últimos 36."""
    pedidos = []

    def arancel(m, cliente, hoy):
        pedidos.append(m)
        if m in faltan:
            raise FileNotFoundError(m)
        return dict(mexico=[1, 1])
    monkeypatch.setattr(x, "arancel", arancel)
    tengo = {m: dict(mexico=[1, 0]) for m in x.rango("2010-01", "2026-10")}
    faltan = {"2026-11", "2026-12"}
    r = x.aranceles(tengo, DIA)
    assert max(r) == "2026-10" and len(pedidos) == 3 and sum(v["mexico"][1] for v in r.values()) == 1
    faltan = {"2026-12"}
    assert max(x.aranceles(tengo, DIA)) == "2026-11"
    dias = {m for n in range(36) for m, v in x.aranceles(tengo, dt.date(2026, 11, 20) + dt.timedelta(n)).items() if v["mexico"][1]}
    assert set(x.rango("2023-11", "2026-10")) <= dias
    faltan = {"2015-05"}
    with pytest.raises(FileNotFoundError):
        x.aranceles({m: v for m, v in tengo.items() if m != "2015-05"}, DIA)


def test_un_archivo_se_lee_por_pedazos():
    """El del Censo pesa 240 megas. Aquí uno de 300 mil bytes: se lee el final y el pedazo que hace falta, y un «no existe» pasajero se vuelve a intentar."""
    import io, random, zipfile
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("relleno.bin", random.Random(1).randbytes(300000))
        z.writestr("datos/IMP_CTY.TXT", (AQUI / "imp_cty_2026-10.txt").read_text())
    cuerpo, pedidos = b.getvalue(), []

    def responde(r):
        pedidos.append(r.headers["range"])
        if len(pedidos) == 1:
            return httpx.Response(404)
        a, z = re.fullmatch(r"bytes=(\d*)-(\d+)", r.headers["range"]).groups()
        a, z = (int(a), min(int(z), len(cuerpo) - 1)) if a else (max(0, len(cuerpo) - int(z)), len(cuerpo) - 1)
        return httpx.Response(206, content=cuerpo[a:z + 1], headers={"content-range": f"bytes {a}-{z}/{len(cuerpo)}"})
    with httpx.Client(transport=httpx.MockTransport(responde)) as cliente:
        assert x.arancel("2026-10", cliente, DIA)["mexico"][1] == 1806174041
        assert len(pedidos) <= 3
    with httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(404))) as cliente, pytest.raises(FileNotFoundError, match="IMDB2612"):
        x.arancel("2026-12", cliente, DIA)


def test_una_hoja_con_notas_y_fechas():
    filas = [[2026, 11, 103.4567], ["2026", "12", 55.0], ["Source: Baker", None, None], [2027, 1, None]]
    assert x.de_filas(filas, lambda f: f"{int(f[0])}-{int(f[1]):02d}", lambda f: f[2]) == {"2026-11": 103.457, "2026-12": 55.0}
    assert x._mes(46327.0) == "2026-11" and x._mes(dt.datetime(2026, 11, 1)) == "2026-11"  # 46327 es el 1 de noviembre de 2026 en Excel
    csv = "date,FCI-G Index (baseline),FFR\n2026-10-31,-0.6694,0.1\n2026-11-30,-0.4131,0.1\n"
    assert x.condiciones(csv.encode()) == {"2026-10": -.669, "2026-11": -.413}


def test_un_archivo_cortado_no_reemplaza_a_la_copia():
    bueno = {m: 1.0 for m in x.rango("2000-01", "2026-11")}
    assert x.revisa("riesgo", bueno, bueno) == bueno
    for malo in ({}, {k: v for k, v in bueno.items() if k != "2010-05"}, {k: v for k, v in bueno.items() if k < "2026-11"}, {k: v for k, v in bueno.items() if k > "2020"}):
        with pytest.raises(x.NoCuadra):
            x.revisa("riesgo", bueno, malo)


def test_avisa_si_una_fuente_se_atrasa():
    d = {k: {"2026-10": 1} for k in x.TARDA}
    assert x.atrasadas(d, dt.date(2027, 1, 10)) == [] and x.atrasadas(d, dt.date(2027, 3, 20))[0] == "arancel: el último mes es 2026-10" and len(x.atrasadas({}, DIA)) == 5


def test_la_copia_que_usa_el_sitio():
    """datos/externos.json: sin huecos, con los cuatro aranceles de cada mes y nada fuera de lo posible."""
    d = x.guardado()
    assert set(d) == set(x.TARDA) and all(list(v) == x.rango(min(v), max(v)) for v in d.values()) and min(d["arancel"]) == x.EMPIEZA
    for m, v in d["arancel"].items():
        assert set(v) == {"todos", *x.PAISES.values()} and all(0 <= b < a for a, b in v.values()) and sum(v[k][0] for k in x.PAISES.values()) < v["todos"][0], m


# ---------------------------------------------------------------- dónde sale
def test_las_ocho_series_tienen_su_lugar():
    cat = {s["id"]: s for s in c.SERIES}
    de = [i for _, ids in temas.DE["externo"].grupos for i in ids]
    for id in NUEVAS:
        assert id in cat and id in fichas.FICHAS and id in fichas.CLAVES and de.count(id) == 1 and cat[id]["origenes"][0]["directa"] is not False
    assert "arancel efectivo" in glosario.liga("arancel")


def test_el_titulo_y_la_grafica_dicen_el_mismo_mes():
    """El arancel a México se lee 0.1 % en muchos meses de 2010 a 2018: el título nombra el más bajo de verdad, igual que el letrero de la gráfica."""
    from app import dibujo, serie_html
    s = next(s for s in FOTO if s["id"] == "us_arancel_mexico")
    letrero = dibujo.extremos(s["datos"], 1)[1]
    assert serie_html.titulo_historia(s, dict(datos=s["datos"], hoy=None)).endswith(t.periodo(letrero["p"]))


@pytest.fixture
def panel(monkeypatch):
    monkeypatch.setattr(carta, "hoy", lambda: DIA)
    d = json.loads((AQUI / "panel_2027-01-02.json").read_text())
    return d | dict(series=d["series"] + FOTO)


dice = lambda y: " ".join(carta.llano(f["texto"]).replace(carta.N, " ") for q in y["partes"] for f in q["frases"])


def test_la_carta_dice_cuanto_cobra_estados_unidos(panel):
    y = carta.arma(panel)
    mx, todos = serie("us_arancel_mexico"), serie("us_arancel")
    assert f"Por cada cien dólares que compró en México en octubre, Estados Unidos cobró 2.7 de arancel, contra {mx['2025-10']:.1f} un año antes. A todos los países juntos les cobró {todos['2026-10']:.1f}." in dice(y)
    assert not y["omitidas"] and any(f.get("tema") == "externo" and "de arancel" in f["texto"] for q in y["partes"] for f in q["frases"])
    assert "los aranceles" in carta_html._abre("actividad", "cobró 2.7 de arancel")
    sin = panel | dict(series=[s for s in panel["series"] if s["id"] != "us_arancel"])
    assert "de arancel" not in dice(carta.arma(sin)) and not carta.arma(sin)["omitidas"]
    antes = carta.arma(panel, dt.date(2026, 12, 1))  # el dato de octubre salió después: ese día se sabía el de septiembre
    assert f"en México en septiembre, Estados Unidos cobró {mx['2026-09']:.1f} de arancel" in dice(antes)


def test_una_cifra_que_no_es_la_suya_no_sale(panel):
    e = carta.arma(panel)["_e"]
    assert carta.fallas("[2.7](us_arancel_mexico@2026-10)", e) == [] and carta.fallas("[2.9](us_arancel_mexico@2026-10)", e)
