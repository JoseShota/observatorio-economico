"""Los avisos: que una falla pasajera no moleste, que una que dura no se pierda y que un paso caído no detenga a los demás."""
import datetime as dt, json, re, subprocess, sys

import httpx, pytest
from fastapi.testclient import TestClient

from app import autor_html, avisos as a, carta, datos, fuentes, github, main, marca, microdatos, revisiones

HOY = dt.date(2027, 1, 1)
DIA = lambda n: HOY + dt.timedelta(n)
bien = lambda avisos="": dict(outcome="success", outputs=dict(avisos=avisos))
MAL = dict(outcome="failure", outputs={})


class Buzon:
    """Los issues de un GitHub de mentira."""
    def __init__(self, *otros):
        self.issues, self.comentarios = list(otros), []

    def pide(self, metodo, ruta, dice=None, params=None, **c):
        if metodo == "GET":
            return [x for x in self.issues if x["state"] == "open"]
        if ruta == "issues":
            self.issues.append(dict(c, number=len(self.issues) + 1, state="open", user=dict(type="Bot")))
        elif ruta.endswith("/comments"):
            self.comentarios.append(c["body"])
        else:
            self.issues[int(ruta.split("/")[1]) - 1].update(c)


# ---------------------------------------------------------------- qué es un aviso
def test_una_falla_pasajera_no_avisa_y_una_que_dura_si():
    x = {}
    for n, error in enumerate(("HTTP 503", "HTTP 404", "ReadTimeout")):  # la misma fuente, aunque cambie el error
        x = a.al_dia(x, a.de_los_pasos("datos", dict(datos=bien(f"EUA, Departamento del Tesoro: {error}"))), DIA(n))
        atender, mirar = a.separa(dict(datos=x), DIA(n))
        assert (len(atender), len(mirar)) == ((0, 1) if n < a.DURA else (1, 0))
    assert atender[0]["desde"] == "2027-01-01" and atender[0]["texto"].endswith("ReadTimeout")
    assert a.al_dia(x, a.de_los_pasos("datos", dict(datos=bien())), DIA(3)) == {}  # volvió: se olvida, y si falla otra vez cuenta desde cero


@pytest.mark.parametrize("pasos", [dict(pruebas=MAL), dict(guardar=MAL), dict(canasta=bien("productos del INPC: CambioDeCanasta: faltan dos")), dict(datos=bien("Carta: el dólar costó 20 pesos")),
                                   dict(datos=bien("La clave de GitHub del sitio vence el 2 de enero de 2028"))])
def test_lo_que_no_se_arregla_solo_avisa_el_mismo_dia(pasos):
    assert len(a.separa(dict(datos=a.al_dia({}, a.de_los_pasos("datos", pasos), HOY)), HOY)[0]) == 1


def test_un_pronostico_sin_sello_no_espera():
    nada = a.de_los_pasos("pronosticos", dict(sello=bien(), intactos=bien(), califica=dict(outcome="skipped", outputs={})))
    assert nada == {} and a.separa(dict(pronosticos=a.al_dia({}, a.de_los_pasos("pronosticos", dict(sello=bien("No se pudo armar el sello de inflación: KeyError: 'x'."), califica=MAL)), HOY)), HOY)[0][0]["clave"].startswith("pronosticos/sello")


def test_dos_fallas_del_mismo_tema_no_se_pisan():
    x = a.de_los_pasos("datos", dict(decisiones=bien("votación del 2026-12-17: no se leyó | votación del 2026-11-05: no se leyó"), imss=MAL))
    assert len(x) == 2 and "2026-12-17" in x["decisiones/votación del #-#-#"] and "2026-11-05" in x["decisiones/votación del #-#-#"] and x["imss"].startswith("No se pudo")


# ---------------------------------------------------------------- el aviso en GitHub
def test_hay_un_solo_aviso_que_se_corrige_y_se_cierra(monkeypatch):
    ajeno = dict(number=1, title=a.TITULO, body="", state="open", user=dict(type="User"))
    b = Buzon(ajeno)
    monkeypatch.setattr(github, "pide", b.pide)
    uno, dos = dict(clave="datos/x", desde="2027-01-01", texto="INEGI, series abiertas: HTTP 503"), dict(clave="datos/y", desde="2027-01-02", texto="OCDE: HTTP 500.")
    a.avisa([], "corrida"); assert len(b.issues) == 1
    a.avisa([uno], "corrida")
    assert marca.NOMBRE in a.TITULO and f"{revisiones.SITIO}/autor" in b.issues[1]["body"]
    assert b.issues[1]["assignees"] == ["JoseShota"] and "- INEGI, series abiertas: HTTP 503. Desde el 1 de enero de 2027." in b.issues[1]["body"]
    a.avisa([uno], "otra corrida"); assert not b.comentarios and "otra corrida" in b.issues[1]["body"] and len(b.issues) == 2  # lo mismo no vuelve a mandar correo
    a.avisa([uno, dos], "corrida"); assert len(b.comentarios) == 1 and "OCDE: HTTP 500. Desde" in b.comentarios[0] and "INEGI" not in b.comentarios[0]
    a.avisa([], "corrida")
    assert b.issues[1]["state"] == "closed" and ajeno["state"] == "open" and ajeno["body"] == ""  # el que escribió otra persona no se toca


def test_el_programa_anota_y_luego_avisa(monkeypatch, tmp_path):
    b = Buzon()
    monkeypatch.setattr(github, "pide", b.pide)
    monkeypatch.setattr(a, "CARPETA", tmp_path / "avisos")
    for k, v in dict(PASOS=json.dumps(dict(pruebas=MAL, imss=bien("IMSS: Cerrado: 403"))), GITHUB_SERVER_URL="https://github.com", GITHUB_REPOSITORY="x/y", GITHUB_RUN_ID="7").items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(sys, "argv", ["avisos", "datos"])
    a.main()
    assert set(a.guardado()["datos"]) == {"pruebas", "imss/IMSS"} and not b.issues
    monkeypatch.setattr(sys, "argv", ["avisos", "datos", "--avisa"])
    with pytest.raises(SystemExit, match="no pasaron las pruebas"):
        a.main()
    assert "IMSS" not in b.issues[0]["body"] and "https://github.com/x/y/actions/runs/7" in b.issues[0]["body"]
    monkeypatch.setenv("PASOS", json.dumps(dict(pruebas=bien(), imss=bien("IMSS: Cerrado: 403"))))
    a.main()  # sin nada que atender termina en verde
    assert b.issues[0]["state"] == "closed"


# ---------------------------------------------------------------- los trabajos de GitHub
def _pasos(archivo):
    """{id: texto del paso} del último trabajo de un archivo de GitHub Actions."""
    texto = (revisiones.RAIZ / ".github" / "workflows" / archivo).read_text()
    return {m[1]: p for p in re.split(r"\n      - ", texto) if (m := re.search(r"(?:^|\n\s+)id: (\w+)", p))}


def test_cada_paso_de_los_trabajos_esta_vigilado():
    for origen, sueltos in (("datos", {"mira"}), ("pronosticos", set())):
        P = _pasos(f"{origen}.yml")
        assert set(P) - sueltos == set(a.PASOS[origen])
        solos = {k for k, p in P.items() if "continue-on-error: true" in p}
        assert solos == (set(a.PASOS["datos"]) - {"guardar", "lanzar"} if origen == "datos" else {"califica", "variables"})  # lo que se cae no detiene a lo demás


def test_los_datos_se_guardan_solo_si_pasan_las_pruebas():
    guardar = _pasos("datos.yml")["guardar"]
    assert 'if [ "$PASARON" = success ]; then git add datos web/datos; fi' in guardar and "steps.pruebas.outcome" in guardar


def test_lo_que_prueba_el_codigo_no_se_toma_por_un_aviso(monkeypatch, tmp_path):
    monkeypatch.delenv("GITHUB_OUTPUT", raising=False)
    a.entrega(["nada"])
    monkeypatch.setenv("GITHUB_OUTPUT", str(tmp_path / "x"))
    a.entrega(["dos\nrenglones", "otro"])
    assert (tmp_path / "x").read_text() == "avisos=dos renglones | otro\n" and "env -u GITHUB_OUTPUT" in _pasos("datos.yml")["pruebas"]


# ---------------------------------------------------------------- lo que antes fallaba
def test_el_primero_de_enero_se_usa_el_archivo_del_anio_anterior(monkeypatch):
    def trae(anios):
        def _(fuente, url):
            anio = re.search(r"csv/(\d+)/", url)[1]
            if int(anio) not in anios:
                raise RuntimeError("tesoro: HTTP 404 y no hay respaldo")
            return f'Date,"10 Yr"\n12/31/{anio},4.9\n'.encode()
        return _
    en = lambda *f: monkeypatch.setattr(fuentes.time, "gmtime", lambda: dt.datetime(*f).timetuple())
    monkeypatch.setattr(fuentes, "_traer", trae({2026}))
    en(2027, 1, 2); assert fuentes.tesoro_10() == {"2026-12-31": 4.9}
    en(2027, 2, 2)
    with pytest.raises(RuntimeError):  # en febrero ya es una falla
        fuentes.tesoro_10()
    monkeypatch.setattr(fuentes, "_traer", trae({2026, 2027}))
    en(2027, 1, 20); assert list(fuentes.tesoro_10()) == ["2027-12-31"]


def test_una_columna_que_cambio_no_detiene_a_las_demas(monkeypatch, tmp_path):
    copia = tmp_path / "m.json"
    copia.write_text(json.dumps(dict(enigh={}, gasto={}, enoe={"2026-Q2": {}})))
    def cambio(*c): raise StopIteration
    def falta(*c): raise httpx.HTTPError("404")
    for k, v in dict(SALIDA=copia, ENIGH=[2024], ENOE=[(2026, 3), (2026, 4)], enigh=falta, gasto=lambda *c: dict(x=1.0), enoe=cambio).items():
        monkeypatch.setattr(microdatos, k, v)
    monkeypatch.setenv("GITHUB_OUTPUT", str(tmp_path / "salida"))
    microdatos.main()
    assert json.loads(copia.read_text())["gasto"] and "enoe 2026-Q3: StopIteration" in (tmp_path / "salida").read_text() and "enigh" not in (tmp_path / "salida").read_text()


def test_una_subasta_no_se_corrige():
    fila = lambda antes: dict(capturado="2027-01-03", serie="mx_bono10", periodo="2004-01", antes=antes, ahora=8.46)
    dia = datos.cambios([fila(8.32), dict(fila(None), periodo="2026-12")])[0]
    assert len(dia["otros"]) == 1 and len(dia["nuevos"]) == 1 and not dia["corregidos"]


# ---------------------------------------------------------------- la clave y el reloj
@pytest.mark.parametrize("estado, vence, dice", [(200, "2027-01-20 06:00:00 UTC", "vence el 20 de enero de 2027"), (200, "2027-12-30 06:00:00 -0600", None), (200, None, None), (401, None, "ya no sirve (401)"), (500, None, None)])
def test_la_clave_de_github_avisa_antes_de_vencer(monkeypatch, estado, vence, dice):
    monkeypatch.setenv("CUADERNO_GITHUB", "x")
    monkeypatch.setattr(httpx, "request", lambda *x, **k: httpx.Response(estado, json={}, headers={"GitHub-Authentication-Token-Expiration": vence} if vence else {}))
    x = github.aviso_de_la_clave(HOY)
    assert dice in x and a.URGE.search(x) if dice else x is None
    monkeypatch.delenv("CUADERNO_GITHUB")
    assert github.aviso_de_la_clave(HOY) is None


def test_el_reloj_lanza_una_vez_y_solo_si_falta(monkeypatch):
    api, pedidos, falta = TestClient(main.app), [], [True]
    monkeypatch.setattr(httpx, "request", lambda metodo, url, **k: pedidos.append((metodo, url.split("/")[-1], k["json"])) or httpx.Response(204))
    monkeypatch.setattr(revisiones, "falta_hoy", lambda ahora: falta[0])
    monkeypatch.setattr(main, "_reloj", 0.0)
    monkeypatch.delenv("CUADERNO_GITHUB", raising=False)
    va = lambda: api.get("/api/reloj").json()["lanzado"]
    assert not va()  # sin clave no hace nada
    monkeypatch.setenv("CUADERNO_GITHUB", "x")
    falta[0] = False; assert not va()
    falta[0] = True; assert va() and not va()
    assert pedidos == [("POST", "dispatches", dict(event_type="datos"))]
    reloj = json.loads((revisiones.RAIZ / "vercel.json").read_text())["schedules"]["datos-diarios"]
    assert (reloj["path"], reloj["requestMethod"]) == ("/api/reloj", "GET") and "types: [datos]" in (revisiones.RAIZ / ".github/workflows/datos.yml").read_text()


def test_la_mesa_dice_que_necesita_atencion(monkeypatch):
    dia = dt.date.fromisoformat(autor_html._guardado()["datos"])
    monkeypatch.setattr(carta, "hoy", lambda: dia)
    pon = lambda x: monkeypatch.setattr(a, "guardado", lambda: dict(datos=x)) or autor_html.atencion()
    assert pon({}) == "<p>Nada necesita tu atención.</p>"
    reciente, vieja = dict(desde=dia.isoformat(), texto="OCDE: <b>HTTP 500"), dict(desde=(dia - dt.timedelta(5)).isoformat(), texto="IMSS: Cerrado")
    assert "quizá se arregle solo" in pon({"datos/o": reciente}) and "&lt;b&gt;" in pon({"datos/o": reciente})
    assert "Algo necesita atención" in pon({"datos/o": reciente, "imss/i": vieja}) and "OCDE" not in pon({"datos/o": reciente, "imss/i": vieja})
    monkeypatch.setattr(carta, "hoy", lambda: dia + dt.timedelta(3))
    assert "dejó de correr" in pon({})


def test_problemas_nombra_la_fuente_y_la_serie():
    ahora = dt.datetime(2027, 1, 2, 13, tzinfo=dt.timezone.utc)
    panel = dict(estado=dict(actualizado="2027-01-02T12:59:00+00:00", fuentes=dict(tesoro=dict(ok=False, error="HTTP 404"), bls=dict(ok=False, error="límite"), ocde=dict(ok=True, error=None), eia=dict(ok=None, error="falta EIA_KEY"))),
                 series=[dict(id="x", nombre="Una serie", avisos=["atrasada: el último dato es de mayo", "faltan datos antes de abril"])])
    assert revisiones.problemas(panel, ahora) == ["EUA, Departamento del Tesoro: HTTP 404", "EUA, Oficina de Estadísticas Laborales: límite", "Una serie: atrasada: el último dato es de mayo"]
