"""El cuaderno: que una apuesta se califique bien y no se pueda cambiar, que la página no sugiera la conclusión y que solo el autor publique."""
import copy, datetime as dt, json, re, subprocess
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi.testclient import TestClient

from app import apuestas, carta, compartir, cuaderno, cuaderno_html, lecturas, main, panel as p, renglones as r, revisiones, transforma as t

DIA = dt.date(2026, 12, 28)
CLAVE = "una clave larga de prueba"


@pytest.fixture(scope="module")
def copia():
    return json.loads((Path(__file__).parent / "panel_2026-12-28.json").read_text())


@pytest.fixture
def completo(monkeypatch):
    """La última copia del sitio, con todas sus series, y el día en que se tomó. La de arriba trae solo las de la Carta."""
    x = json.loads(revisiones.SEMILLA.read_text())
    monkeypatch.setattr(carta, "hoy", lambda: dt.date.fromisoformat(x["estado"]["actualizado"][:10]))
    return x


@pytest.fixture(autouse=True)
def quieto(monkeypatch, tmp_path):
    """El 28 de diciembre de 2026, sin lecturas guardadas ni registro de cambios."""
    monkeypatch.setattr(carta, "hoy", lambda: DIA)
    monkeypatch.setattr(lecturas, "CARPETA", tmp_path)
    monkeypatch.setattr(revisiones, "REGISTRO", tmp_path / "revisiones.csv")
    for k in ("CUADERNO_CLAVE", "CUADERNO_GITHUB"):
        monkeypatch.delenv(k, raising=False)


@pytest.fixture
def api(monkeypatch, copia):
    monkeypatch.setattr(p, "_panel", copia)
    monkeypatch.setattr(p, "vencido", lambda: False)
    monkeypatch.setattr(main.time, "sleep", lambda s: None)
    return TestClient(main.app)


def registra(*filas):
    revisiones.REGISTRO.write_text("capturado,serie,periodo,antes,ahora\n" + "".join(",".join(map(str, f)) + "\n" for f in filas))


def apuesta(serie="mx_inflacion", periodo="2027-01", signo=">", umbral=4.5):
    return dict(serie=serie, periodo=periodo, signo=signo, umbral=umbral)


def limpio(x):
    return x.replace(carta.N, " ")


# ---------------------------------------------------------------- las reglas de una apuesta
def test_una_regla_se_escribe_y_se_vuelve_a_leer():
    for a in (apuesta(), apuesta("mx_inflacion_q", "2027-01-q2", "<", 3.97), apuesta("mx_pib", "2026-Q4", ">", -0.5), apuesta("mx_balanza", "2027-01", "<", -1234567), apuesta("mx_tasa_objetivo", "2027-02", "=", 6.25)):
        assert apuestas.lee(f"`{apuestas.escribe(a)}`") == a
    for mal in ("mx_inflacion@2027-01 >= 4.5", "otra@2027-01 > 4.5", "mx_inflacion@2027 > 4.5", "mx_inflacion@2027-01 > mucho", ""):
        with pytest.raises(ValueError):
            apuestas.lee(mal)


def test_la_oracion_dice_que_cuando_y_cuanto(completo):
    S = r.series(completo)
    for a, dice in [(apuesta(), "La inflación anual del mes será mayor que 4.50 % en enero de 2027."), (apuesta("mx_pib", "2026-Q4", "<", 2), "El cambio anual del PIB será menor que 2.0 % en el cuarto trimestre de 2026."),
                    (apuesta("usdmxn", "2027-01", ">", 20), "El promedio del dólar en el mes será mayor que 20.00 pesos en enero de 2027."),
                    (apuesta("mx_inflacion_q", "2026-12-q2", ">", 4), "La inflación anual de la quincena será mayor que 4.00 % en la segunda quincena de diciembre de 2026.")]:
        assert limpio(apuestas.texto(a, S[a["serie"]])) == dice


def test_todas_las_series_se_pueden_apostar(completo):
    S = r.series(completo)
    for id in apuestas.SERIES:
        plazos = apuestas.plazos(id, completo)
        assert plazos and all(dia > carta.hoy() and p > S[id]["datos"][-1][0] for p, dia in plazos), id
        assert [d for _, d in plazos] == sorted(d for _, d in plazos), id
        x = cuaderno.una(apuesta(id, plazos[0][0], ">", S[id]["datos"][-1][1]), completo)
        assert x["texto"].endswith(".") and 1 <= x["habitual"]["de_cien"] <= 99, id


def test_solo_se_apuesta_sobre_lo_que_no_se_sabe(copia):
    assert apuestas.plazos("mx_inflacion", copia)[0] == ("2026-12", dt.date(2027, 1, 7))  # la fecha del calendario de INEGI
    assert apuestas.plazos("usdmxn", copia)[0][0] == "2027-01"  # el promedio de diciembre casi se conoce
    for mal in (apuesta(periodo="2026-11"), apuesta(periodo="2029-01"), apuesta(signo="="), apuesta(umbral=float("nan")), apuesta("mx_pobreza"), {}):
        with pytest.raises(ValueError):
            cuaderno.una(mal, copia)


def test_se_califica_con_la_primera_cifra_y_los_decimales_que_se_leen(copia):
    a = apuesta("mx_desempleo", "2026-11", ">", 2.8)
    assert apuestas.califica(a, copia)["estado"] == "fallida"  # 2.8261 se lee 2.8, y 2.8 no es mayor que 2.8
    assert apuestas.califica(a | dict(signo="<", umbral=2.9), copia) == dict(estado="cumplida", valor=2.8, cifra=f"2.8{carta.N}%")
    registra(("2026-12-24", "mx_desempleo", "2026-11", "", 3.1), ("2027-01-24", "mx_desempleo", "2026-11", 3.1, 2.8261))
    assert apuestas.califica(a, copia)["estado"] == "cumplida"  # la fuente lo corrigió después: cuenta lo que publicó primero
    assert apuestas.califica(a, copia, "2026-12-01")["estado"] == "cumplida" and apuestas.califica(a, copia, "2026-12-24")["estado"] == "tarde"  # ese día el dato ya era público
    assert apuestas.califica(apuesta(), copia)["estado"] == "abierta"
    assert apuestas.califica(apuesta("mx_tasa_objetivo", "2026-12", "=", 6.25), copia, "2026-12-10")["estado"] == "cumplida" and apuestas.califica(apuesta("mx_tasa_objetivo", "2026-12", "=", 6.25), copia, "2026-12-17")["estado"] == "tarde"


def test_lo_que_suele_pasar(copia):
    """Con una serie inventada para la cuenta: sube 1 en cada mes, así que en dos meses siempre sube 2."""
    c = copy.deepcopy(copia)
    s = next(s for s in c["series"] if s["id"] == "mx_desempleo")
    s["datos"] = [[t.corre("2026-11", i), 200.0 - i] for i in range(180, -1, -1)]
    sube = lambda umbral, signo=">": apuestas.habitual(apuesta("mx_desempleo", "2027-01", signo, umbral), c)
    assert sube(201.9) == dict(de_cien=round(100 * 121 / 122), casos=120) and sube(202)["de_cien"] == round(100 / 122) and sube(202.1, "<")["de_cien"] == 99
    s["datos"] = s["datos"][-9:]
    assert sube(201) is None  # siete casos no son historia


def test_la_quincena_nueva_cuenta_para_el_mes(copia):
    """La inflación de noviembre fue 3.88, pero la primera quincena de diciembre ya va en 4.68: lo que suele pasar parte de ahí."""
    assert apuestas.habitual(apuesta(periodo="2026-12", umbral=4.3), copia)["de_cien"] > 80
    c = copy.deepcopy(copia)
    c["series"] = [s for s in c["series"] if s["id"] != "mx_inflacion_q"]
    assert apuestas.habitual(apuesta(periodo="2026-12", umbral=4.3), c)["de_cien"] < 30


def test_el_puntaje():
    assert apuestas.brier(100, True) == 0 and apuestas.brier(100, False) == 1 and apuestas.brier(50, True) == apuestas.brier(50, False) == .25
    m = apuestas.marcador([dict(probabilidad=80, paso=True, habitual=50), dict(probabilidad=80, paso=False, habitual=None), dict(probabilidad=100, paso=True, habitual=90)])
    assert m["total"] == 3 and m["cumplidas"] == 2 and m["puntaje"] == pytest.approx((.04 + .64) / 3)
    assert m["contra"] == dict(total=2, puntaje=pytest.approx(.02), rival=pytest.approx((.25 + .01) / 2)) and m["grupos"] == [dict(de=80, a=100, total=3, cumplidas=2)]
    assert apuestas.marcador([]) is None


# ---------------------------------------------------------------- la hoja
def test_antes_de_escribir_no_se_ve_ninguna_interpretacion(copia):
    c = carta.arma(copia)
    interpreta = [limpio(carta.llano(f["texto"])) for q in c["partes"] for f in [*q["frases"], q["encabezado"]] if f and f["tipo"] != "dato"]
    assert len(interpreta) >= 8
    for id in ("mx_inflacion_q", "mx_tasa_objetivo", "usdmxn", "mx_igae", "mx_desempleo"):
        h = limpio(cuaderno_html.escribir(copia, dict(dato=id)))
        assert not [x for x in interpreta if x in h], id
        assert h.count("<h1") == 1 and "undefined" not in h and "None" not in h
    campos, h, errores = cuaderno.compone(dict(lectura="Texto de prueba."), copia)
    final = limpio(cuaderno_html.final(campos, h, lecturas.arma(h.fecha, campos)))
    assert not errores and "todavía no es general" in final  # y al terminar, sí


def test_toda_serie_se_puede_leer(completo):
    ids = [i for _, lista in cuaderno.opciones(completo) for i, _ in lista]
    assert len(ids) == len(set(ids)) > 40
    for id in ids:
        h = cuaderno.Hoja(completo, id)
        assert h.id == id and h.titulo() and h.pregunta()["texto"]
        for k, (_, _, ops) in h.preguntas().items():
            era, texto, _ = h.comprueba(k)
            assert texto and (era is None or era in ops), (id, k)
    assert cuaderno.Hoja(completo, "no-existe").id in cuaderno.PARTES and "banxico" not in cuaderno.Hoja(completo, "mx_tasa_objetivo").preguntas()


def test_las_respuestas_del_dato(copia):
    h = cuaderno.Hoja(copia, "mx_inflacion_q")
    assert [h.comprueba(k)[0] for k in ("cambio", "real")] == [cuaderno.CAMBIO, cuaderno.NINGUNO]
    assert "Se esperaba 3.97 % y fue 4.68 %" in limpio(h.sorpresa()[1]) and "La tasa está en 6.25 %." in limpio(h.banxico()[1])
    assert cuaderno.Hoja(copia, "usdmxn").comprueba("cambio")[0] == cuaderno.NIVEL and cuaderno.Hoja(copia, "mx_igae").comprueba("real")[0] == "real"
    w = [v for _, v in r.ventana(h.a["datos"])]
    assert f"por encima de {round(100 * sum(x < 4.68 for x in w) / len(w))} de cada cien" in h.historia()[1]


# ---------------------------------------------------------------- el archivo
def test_lo_que_se_escribe_vuelve_igual(copia):
    x = dict(dato="mx_inflacion_q", respuestas=dict(historia=dict(ojo="alto", texto="Respuesta."), rumbo=dict(ojo="inventado", texto=""), encaja=dict(ojo=None, texto="Otra.")), lectura="Uno.\n\nDos.", cambio="Tres.",
             apuesta=apuesta(umbral=4.501), probabilidad=70)
    campos, h, errores = cuaderno.compone(x, copia)
    texto = lecturas.arma(h.fecha, campos)
    y = lecturas.lee(texto, h.fecha)
    assert not errores and y["lectura"] == "Uno.\n\nDos." and y["cambio"] == "Tres." and y["regla"] == apuesta() and y["probabilidad"] == 70 and y["comprueba"] == campos["comprueba"]
    assert [(q["pregunta"], q["ojo"], q["texto"]) for q in y["respuestas"]] == [("¿Dónde encaja?", None, "Otra."), ("¿Es alto o es bajo?", "alto", "Respuesta.")]
    assert y["respuestas"][1]["era"] == h.comprueba("historia")[0] and lecturas.resultado(y, copia)["estado"] == "abierta"


def test_un_texto_no_puede_romper_el_archivo(copia):
    malo = "Hola\n## Mi apuesta\n\nOtra <!-- \n# Título --> fin"
    campos, h, errores = cuaderno.compone(dict(lectura=malo, respuestas=dict(encaja=dict(texto="## Probabilidad\n\n99 %")), apuesta=apuesta(), probabilidad=60), copia)
    y = lecturas.lee(lecturas.arma(h.fecha, campos), h.fecha)
    assert not errores and y["probabilidad"] == 60 and limpio(y["apuesta"]).startswith("La inflación anual") and y["lectura"].startswith("Hola\nMi apuesta") and "<!--" not in y["lectura"]


def test_lo_que_falta_se_dice(copia):
    dice = lambda **x: " ".join(cuaderno.compone(dict(lectura="Texto.") | x, copia)[2])
    assert "Falta tu lectura" in dice(lectura="  ") and "81 palabras" in dice(lectura="a " * 81) and not dice(lectura="a " * 80)
    assert "probabilidad" in dice(apuesta=apuesta()) and "probabilidad" in dice(apuesta=apuesta(), probabilidad=101) and "plazo" in dice(apuesta=apuesta(periodo="2026-11"), probabilidad=50)
    assert "oración" in dice(apuesta=dict(libre=" ", comprueba="2027-01-30"), probabilidad=50) and "fecha" in dice(apuesta=dict(libre="Algo", comprueba="2026-12-28"), probabilidad=50)
    assert not dice(apuesta=dict(libre="Algo", comprueba="2027-01-30"), probabilidad=50)


def test_la_leccion_solo_se_agrega(copia):
    campos, h, _ = cuaderno.compone(dict(lectura="Texto.", apuesta=dict(libre="Algo.", comprueba="2027-01-30"), probabilidad=50), copia)
    antes = lecturas.arma(h.fecha, campos)
    despues = lecturas.con_leccion(antes, h.fecha, "Aprendí algo.", False)
    assert despues.startswith(antes.rstrip("\n")) and lecturas.lee(despues, h.fecha)["cumplio"] is False and lecturas.lee(despues, h.fecha)["aprendi"] == "Aprendí algo."
    for mal in (lambda: lecturas.con_leccion(despues, h.fecha, "Otra."), lambda: lecturas.con_leccion(antes, h.fecha, " ")):
        with pytest.raises(ValueError):
            mal()


def test_se_nota_si_una_apuesta_cambia(tmp_path, monkeypatch, copia):
    git = lambda *x: subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=x", "-c", "user.email=x@x", *x], check=True, capture_output=True)
    git("init", "-q")
    monkeypatch.setenv("GIT_COMMITTER_DATE", "2026-12-28T20:00:00")
    campos, h, _ = cuaderno.compone(dict(lectura="Texto.", apuesta=apuesta(), probabilidad=70), copia)
    a = tmp_path / "2026-12-28.md"
    a.write_text(lecturas.arma(h.fecha, campos))
    git("add", "."), git("commit", "-qm", "x")
    assert lecturas.cambios() == []
    a.write_text(lecturas.con_leccion(a.read_text(), a.stem, "Algo."))
    git("commit", "-qam", "x")
    assert lecturas.cambios() == []  # la lección sí se puede agregar
    a.write_text(a.read_text().replace("70 %", "95 %"))
    git("commit", "-qam", "x")
    assert lecturas.cambios() == ["2026-12-28.md: cambió «Probabilidad» después de guardarse"]
    a.unlink()
    git("commit", "-qam", "x")
    assert lecturas.cambios() == ["2026-12-28.md: se borró"]
    monkeypatch.setenv("GIT_COMMITTER_DATE", "2027-01-05T20:00:00")
    (tmp_path / "2026-12-20.md").write_text(lecturas.arma("2026-12-20", campos))
    git("add", "."), git("commit", "-qm", "x")
    assert "2026-12-20.md: se guardó el 5 de enero de 2027, después de su fecha" in lecturas.cambios()


# ---------------------------------------------------------------- las páginas
def guarda(fecha, copia, **x):
    campos, _, errores = cuaderno.compone(dict(lectura=f"Lectura del {fecha}.") | x, copia)
    (lecturas.CARPETA / f"{fecha}.md").write_text(lecturas.arma(fecha, campos))


def test_el_titulo_del_cuaderno(copia):
    titulo = lambda: limpio(re.search(r"<h1>(.+?)</h1>", cuaderno_html.pagina(copia))[1])
    assert titulo() == "Un cuaderno para aprender a leer la economía"
    guarda("2026-12-27", copia)
    assert titulo() == "Una lectura de la economía"
    guarda("2026-12-28", copia, apuesta=apuesta(periodo="2026-12"), probabilidad=70)
    assert titulo() == "Una apuesta abierta, que se sabrá el 7 de enero de 2027"
    cerrada = lambda fecha, si: (lecturas.CARPETA / f"{fecha}.md").write_text(f"## Mi lectura\n\nTexto.\n\n## Mi apuesta\n\nAlgo.\n\n## Probabilidad\n\n80 %\n\n## Se cumplió\n\n{si}\n")
    cerrada("2026-12-01", "No")
    assert titulo() == "La primera apuesta no se cumplió"
    cerrada("2026-12-02", "No")
    assert titulo() == "Ninguna de las 2 apuestas se ha cumplido"
    cerrada("2026-12-03", "Sí")
    assert titulo() == "1 de 3 apuestas se cumplió"
    cerrada("2026-12-04", "sí")
    h = limpio(cuaderno_html.pagina(copia))
    assert "2 de 4 apuestas se cumplieron" in h and "Puntaje: 0.34." in h and "Con menos de 10 apuestas" in h  # (0.64 + 0.64 + 0.04 + 0.04) / 4


def test_la_imagen_al_compartir_dice_lo_mismo_y_no_da_pistas(copia):
    guarda("2026-12-28", copia, apuesta=apuesta(periodo="2026-12"), probabilidad=70)
    for ruta, h in (("/cuaderno", cuaderno_html.pagina(copia)), ("/cuaderno/escribir", cuaderno_html.escribir(copia)), ("/cuaderno/escribir/usdmxn", cuaderno_html.escribir(copia, dict(dato="usdmxn"))), ("/cuaderno/2026-12-28", cuaderno_html.una("2026-12-28", copia))):
        x = compartir.tarjeta(ruta.strip("/"), copia)
        assert limpio(x["titulo"]) == limpio(re.search(r"<h1>(.+?)</h1>", h)[1]) and f"/compartir{ruta}.png" in h, ruta
        assert compartir.dibuja(x).startswith(b"\x89PNG") and not x.get("regla") and not x.get("lugar"), ruta


def test_las_direcciones(api, copia):
    guarda("2026-12-28", copia, lectura="Esto <b>es</b> una prueba. Sigue.")
    h = api.get("/cuaderno/2026-12-28").text
    assert "<h1>Esto &lt;b&gt;es&lt;/b&gt; una prueba.</h1>" in h and "Es la opinión de una persona" in h
    assert [api.get(u).status_code for u in ("/cuaderno", "/cuaderno/escribir", "/cuaderno/escribir?dato=usdmxn", "/cuaderno/2026-12-27", "/cuaderno/ayer")] == [200, 200, 200, 404, 422]
    assert api.get("/api/cuaderno").json()["lecturas"][0]["lectura"].startswith("Esto <b>")
    assert "Escribe tu respuesta" in api.get("/").text and "Escribe tu respuesta" not in api.get("/carta/2026-11-30").text


def test_la_api_de_apuestas(api):
    x = api.get("/api/cuaderno/apuesta", params=apuesta()).json()
    assert limpio(x["texto"]) == "La inflación anual del mes será mayor que 4.50 % en enero de 2027." and x["resultado"] is None and 1 <= x["habitual"]["de_cien"] <= 99
    assert api.get("/api/cuaderno/apuesta", params=apuesta("mx_desempleo", "2026-11", "<", 2.9)).json()["resultado"]["estado"] == "cumplida"
    assert [api.get("/api/cuaderno/apuesta", params=x).status_code for x in (apuesta("no_existe"), apuesta(periodo="2031-01"), apuesta(umbral="nan"), apuesta(umbral="inf"), apuesta(signo="!"))] == [422] * 5


# ---------------------------------------------------------------- publicar
def test_sin_claves_se_publica_en_github(api):
    x = api.post("/api/cuaderno/termina", json=dict(lectura="Texto.")).json()
    d = urlparse(x["enlace"])
    assert not x["clave"] and d.path == "/JoseShota/observatorio-economico/new/main" and parse_qs(d.query)["filename"] == ["lecturas/2026-12-28.md"] and parse_qs(d.query)["value"] == [x["texto"]]
    assert api.post("/api/cuaderno/termina", json=dict(lectura="ñ" * 1000 + " " + "a" * 100, cambio="ñ" * 400, respuestas=dict(encaja=dict(texto="ñ" * 600)))).json()["enlace"] is None  # no cabe: se copia y se pega
    assert api.post("/api/cuaderno/termina", json=dict(lectura="")).status_code == 422 and api.post("/api/cuaderno/termina", json=dict(lectura="x" * 5000)).status_code == 422
    for ruta, cuerpo in (("publica", dict(lectura="Texto.")), ("aprende", dict(fecha="2026-12-28", aprendi="x")), ("entra", dict(clave=""))):
        assert api.post(f"/api/cuaderno/{ruta}", json=cuerpo).status_code == 409


def test_solo_publica_quien_tiene_la_clave(api, monkeypatch):
    guardado = []
    monkeypatch.setattr(lecturas, "guarda", lambda fecha, texto: guardado.append((fecha, texto)) or "https://github.com/x")
    lectura = dict(lectura="Texto.", fecha="2026-12-28")
    publica = lambda **h: api.post("/api/cuaderno/publica", json=lectura, headers=h).status_code
    monkeypatch.setenv("CUADERNO_GITHUB", "x")
    monkeypatch.setenv("CUADERNO_CLAVE", "corta")
    assert publica() == 409  # una clave corta se adivina: es como no tenerla
    monkeypatch.setenv("CUADERNO_CLAVE", CLAVE)
    assert publica() == 401 and api.post("/api/cuaderno/entra", json=dict(clave="otra")).status_code == 401 and publica() == 401
    for galleta in ("", "9999999999.", "9999999999.abc", "x.y", f"1.{main._firma('1')}", "9999999999.%c3%b1"):  # sin firma, con otra o vencida
        assert publica(cookie=f"cuaderno={galleta}") == 401, galleta
    entra = api.post("/api/cuaderno/entra", json=dict(clave=CLAVE))
    galleta = entra.headers["set-cookie"].lower()
    assert entra.status_code == 200 and "httponly" in galleta and "samesite=strict" in galleta and CLAVE not in galleta
    assert publica(**{"sec-fetch-site": "cross-site"}) == 403 and not guardado
    assert publica() == 200 and guardado[0][0] == "2026-12-28" and "Texto." in guardado[0][1]
    assert api.post("/api/cuaderno/publica", json=lectura | dict(fecha="2026-12-27")).status_code == 422  # pasó la medianoche
    monkeypatch.setenv("CUADERNO_CLAVE", CLAVE + " nueva")
    assert publica() == 401  # cambiar la clave saca a todos


def test_lo_que_se_le_manda_a_github(monkeypatch):
    pedidos, contesta = [], dict(estado=201)
    class Respuesta:
        def __init__(self, estado, cuerpo):
            self.status_code, self.is_error, self.json = estado, estado >= 400, lambda: cuerpo
    def pide(metodo, url, **x):
        pedidos.append((metodo, url, x["json"]))
        return Respuesta(200, dict(content=lecturas.base64.b64encode(b"## Mi lectura\n\nTexto.\n").decode(), sha="abc")) if metodo == "GET" else Respuesta(contesta["estado"], dict(commit=dict(html_url="https://github.com/x")))
    monkeypatch.setattr(lecturas.httpx, "request", pide)
    monkeypatch.setenv("CUADERNO_GITHUB", "secreto")
    assert lecturas.guarda("2026-12-28", "Texto") == "https://github.com/x"
    metodo, url, x = pedidos[0]
    assert (metodo, url) == ("PUT", "https://api.github.com/repos/JoseShota/observatorio-economico/contents/lecturas/2026-12-28.md") and x["branch"] == "main" and "sha" not in x  # sin versión que reemplazar, GitHub no pisa nada
    lecturas.aprende("2026-12-28", "Algo.")
    assert [m for m, _, _ in pedidos[1:]] == ["GET", "PUT"] and pedidos[2][2]["sha"] == "abc" and lecturas.base64.b64decode(pedidos[2][2]["content"]).decode().endswith("## Qué aprendí\n\nAlgo.\n")
    for estado, dice in ((401, "venció"), (404, "no alcanza"), (422, "Ya hay una lectura"), (500, "error")):
        contesta["estado"] = estado
        with pytest.raises(lecturas.NoSePudo, match=dice) as e:
            lecturas.guarda("2026-12-28", "Texto")
        assert "secreto" not in str(e.value)
