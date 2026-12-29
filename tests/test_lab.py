"""Pruebas del banco de pronósticos: sin futuro, archivo cerrado y réplica."""
import copy, csv, datetime as dt, json, os, subprocess
from pathlib import Path

import pytest

from app import fuentes as f, revisiones, transforma as t
from lab import califica, metricas, rivales, sello, versiones
from lab.inflacion import datos as inpc
from lab.variables import motor

DATOS = versiones.series()
pytestmark = pytest.mark.usefixtures("ligeros")
COMPETIDORES = [(o, r) for o, x in rivales.OBJETIVOS.items() for r in x["rivales"]]
ANTES = [(o, r) for o, r in COMPETIDORES if "antes" in rivales.OBJETIVOS[o]["rivales"][r]["momentos"]]
# La ronda de diciembre de 2026, tal como estaba el sitio el día 27: ya salió la encuesta y falta el INPC, que se publica el 7 de enero.
AHORA = dt.datetime(2026, 12, 28, 14, 7, tzinfo=dt.timezone.utc)
CORRIDA = "https://github.com/JoseShota/observatorio-economico/actions/runs/1"


def quincenas(hasta):
    """El archivo de quincenas del INPC como estaría cuando lo último publicado es `hasta`. Lo que todavía no existe repite los cambios de un año antes."""
    d = {k: {p: v for p, v in x.items() if p <= min(hasta, "2026-12-q1")} for k, x in inpc.lee().items()}
    for x in d.values():
        while max(x) < hasta:
            u = max(x)
            x[t.corre(u, -1)] = x[u] * x[t.corre(u, 23)] / x[t.corre(u, 24)]
    return json.dumps(dict(periodos=list(d["inpc"]), indices={k: list(x.values()) for k, x in d.items()}))


def clases(hasta):
    """Lo mismo, con las clases de productos."""
    d = {p: v for p, v in inpc.lee_clases().items() if p <= min(hasta, "2026-12-q1")}
    while max(d) < hasta:
        u = max(d)
        d[t.corre(u, -1)] = tuple(a * b / c for a, b, c in zip(d[u], d[t.corre(u, 23)], d[t.corre(u, 24)]))
    return json.dumps(dict(periodos=list(d), indices=dict(enumerate(zip(*d.values())))))


def copias(hasta):
    return dict(componentes=quincenas(hasta), clases=clases(hasta))


def panel_de_diciembre(**calendario):
    p = copy.deepcopy(versiones.panel())
    tope = {"mx_inflacion": "2026-11", "mx_inflacion_mes": "2026-11", "mx_esperada_mes": "2026-12", "mx_esperada_mes_siguiente": "2026-12", "mx_esperada_12m": "2026-12",
            "usdmxn": "2026-12", "mx_tasa_objetivo": "2026-12"}
    for s in p["series"]:
        s["datos"] = [x for x in s["datos"] if x[0] <= tope.get(s["id"], "9")]
    p["calendario"] = [dict(fecha="2027-01-07", nombres=["Inflación quincenal", "Inflación del mes"]), dict(fecha="2027-02-09", nombres=["Inflación del mes"])]
    return p | calendario


# ---------------------------------------------------------------- qué se sabía en cada fecha
def test_deshace_los_cambios_posteriores_a_la_fecha():
    datos = {"2026-10": 3.2, "2026-11": 2.9, "2026-12": 2.5, "2027-01": 9.9}
    fila = lambda dia, periodo, antes: dict(capturado=dia, serie="a", periodo=periodo, antes=antes)
    cambios = [fila("2026-12-26", "2026-10", 3.0), fila("2027-01-10", "2026-10", 3.1), fila("2027-01-10", "2026-12", None), fila("2027-01-20", "2026-10", 3.15)]
    assert versiones.deshace(datos, cambios, "2027-01-09") == {"2026-10": 3.1, "2026-11": 2.9}
    assert versiones.deshace(datos, cambios, "2027-01-10") == {"2026-10": 3.15, "2026-11": 2.9, "2026-12": 2.5}


def test_deshace_quita_el_mes_en_curso_y_lo_que_aun_no_empieza():
    """El promedio parcial de un mes no se anota en el registro: podría traer días posteriores a la fecha."""
    assert versiones.deshace({"2026-12": 1, "2027-01": 2, "2027-02": 3}, [], "2027-01-31") == {"2026-12": 1}
    assert versiones.deshace({"2027-01-q1": 1, "2027-01-q2": 2, "2027-Q1": 3, "2027-Q2": 4}, [], "2027-01-10") == {"2027-01-q1": 1, "2027-Q1": 3}


@pytest.mark.parametrize("fecha, inpc, encuesta", [("2026-12-04", "2026-10", "2026-10"), ("2026-12-05", "2026-10", "2026-11"), ("2026-12-10", "2026-11", "2026-11")])
def test_inflacion_y_encuesta_se_conocen_hasta_que_se_publican(fecha, inpc, encuesta):
    assert max(versiones.conocido("mx_inflacion", fecha)[0]) == inpc and max(versiones.conocido("mx_esperada_mes", fecha)[0]) == encuesta


def test_avisa_si_no_hay_version_de_esa_fecha():
    for serie, fecha in (("mx_igae", "2020-01-01"), ("mx_tasa_real", "2027-01-01"), ("no_existe", "2027-01-01")):
        with pytest.raises(versiones.SinVersion):
            versiones.conocido(serie, fecha)


def test_una_edicion_de_la_ocde_se_conoce_hasta_el_mes_siguiente(monkeypatch):
    """Con el formato de la OCDE, sin red. Falta la edición de abril, como en 2026: se usa la anterior."""
    filas = [("202402", "2023-Q1", 100), ("202403", "2023-Q1", 100), ("202402", "2024-Q1", 102), ("202403", "2024-Q1", 103), ("202405", "2023-Q1", 100), ("202405", "2024-Q1", 104)]
    monkeypatch.setattr(f, "_traer", lambda *a, **k: ("EDITION,TIME_PERIOD,OBS_VALUE\n" + "\n".join(",".join(map(str, x)) for x in filas)).encode())
    versiones.ediciones.cache_clear()
    ve = lambda fecha: (versiones.conocido("mx_pib", fecha)[0]["2024-Q1"], versiones.conocido("mx_pib", fecha)[1][-6:])
    try:
        assert [ve("2024-03-31"), ve("2024-04-01"), ve("2024-05-31"), ve("2024-06-01")] == [(2.0, "202402"), (3.0, "202403"), (3.0, "202403"), (4.0, "202405")]
        with pytest.raises(versiones.SinVersion):
            versiones.conocido("mx_pib", "2024-02-29")
    finally:
        versiones.ediciones.cache_clear()


# ---------------------------------------------------------------- sin futuro
def pronosticos(datos, ronda, momento="encuesta", **k):
    """Los de todos los competidores en una ronda, sin el dato observado."""
    filas = rivales.recorre_varios(rivales.compiten(momento), datos, momento=momento, **k)
    return {q: {c: x for c, x in next(x for x in v if x["ronda"] == ronda).items() if c != "observado"} for q, v in filas.items()}


def falsea(v):
    return tuple(x + 99 for x in v) if isinstance(v, tuple) else v + 99


@pytest.mark.filterwarnings("ignore:overflow")  # los datos falseados hacen explotar los pronósticos de las rondas que siguen
@pytest.mark.parametrize("ronda", ["2012-06", "2021-03", "2023-12", "2026-11"])
def test_borrar_o_alterar_el_futuro_no_cambia_el_pronostico(ronda):
    """En el corte se conocen la encuesta de la ronda y el INPC del mes anterior. Aquí se quita y se falsea todo lo demás, sin usar el lector."""
    quincena = f"{t.corre(ronda, 1)}-q2" if ronda.endswith("-12") else f"{ronda}-q1"  # la encuesta de diciembre sale antes que la primera quincena
    ultimo = lambda s: quincena if s.startswith("q_") else quincena[:7] if s in rivales.MENSUALES else ronda if s.startswith("mx_esperada") else t.corre(ronda, 1)
    todas = rivales.INSUMOS + rivales.QUINCENALES + rivales.MENSUALES
    borrado = {s: {p: v for p, v in DATOS[s].items() if p <= ultimo(s)} for s in todas}
    alterado = {s: {p: v if p <= ultimo(s) else falsea(v) for p, v in DATOS[s].items()} for s in todas}
    completo, sin_futuro, falseado = pronosticos(DATOS, ronda), pronosticos(borrado, ronda, ahora=ronda), pronosticos(alterado, ronda)
    assert list(completo) == COMPETIDORES and all(x["bandas"] for x in completo.values()) and completo == falseado == sin_futuro


def test_antes_de_la_quincena_tampoco_ve_el_futuro():
    """En ese momento ni siquiera se conoce la encuesta de la ronda."""
    ronda, visto = "2026-11", {}
    todas = rivales.INSUMOS + rivales.QUINCENALES + rivales.MENSUALES
    alterado = {s: {p: v if p < ronda else falsea(v) for p, v in DATOS[s].items()} for s in todas}
    mira = lambda d, m: visto.update({m: max(max(d.get(s, ()), default="")[:7] for s in todas)})  # anota lo más nuevo que ve y no pronostica
    with pytest.MonkeyPatch.context() as mp:
        mp.setitem(rivales.OBJETIVOS["inflacion_mes"]["rivales"], "mirón", dict(calcula=mira))
        rivales.recorre("inflacion_mes", "mirón", DATOS, momento="antes")
    assert visto[ronda] == "2026-10" and all(v < m for m, v in visto.items() if m > "2000-01")
    assert pronosticos(DATOS, ronda, "antes") == pronosticos(alterado, ronda, "antes")


def test_un_competidor_tramposo_no_encuentra_el_dato(monkeypatch):
    trampa = dict(nombre="Tramposo", usa="mx_inflacion_mes", calcula=lambda d, m: d["mx_inflacion_mes"].get(m))
    monkeypatch.setitem(rivales.OBJETIVOS["inflacion_mes"]["rivales"], "trampa", trampa)
    assert rivales.recorre("inflacion_mes", "trampa", DATOS) == []


# ---------------------------------------------------------------- métricas
def test_resumen_y_banda():
    filas = [dict(observado=3.0, valor=2.0, bandas={"50": [1.5, 2.5], "80": [1, 3]}), dict(observado=1.0, valor=3.0, bandas={"50": [2.5, 3.5], "80": [2, 4]}), dict(observado=2.0, valor=2.0, bandas=None)]
    assert metricas.resumen(filas) == dict(n=3, recm=round((5 / 3) ** .5, 4), eam=1.0, sesgo=round(-1 / 3, 4), cobertura50=0.0, cobertura80=50.0, n_banda=2)
    errores = [(-1) ** k * k / 100 for k in range(1, 100)]  # 0.01 a 0.99 con signo alternado
    assert metricas.banda(1, errores, 80) == [0.2, 1.8] and metricas.banda(1, errores[:59], 80) is None


def test_t_de_student_contra_las_tablas():
    """Valores críticos de dos colas al 5 y 1 %, de cualquier tabla."""
    for gl, x, p in ((1, 12.706, .05), (2, 4.303, .05), (10, 2.228, .05), (10, 3.169, .01), (30, 2.042, .05), (120, 2.617, .01)):
        assert metricas.p_t(x, gl) == pytest.approx(p, abs=1e-4) and metricas.p_t(-x, gl) == metricas.p_t(x, gl)


def test_diebold_mariano_coincide_con_una_implementacion_independiente():
    """Referencia: regresión del diferencial sobre una constante con varianza HAC uniforme (statsmodels 0.15), la corrección de Harvey,
    Leybourne y Newbold a mano y la t de scipy, con los mismos 263 meses."""
    for objetivo, x, p in (("inflacion_mes", -7.280584, 0.0), ("inflacion_12m", -0.838674, 0.402417)):
        a, b = ({y["periodo"]: (y["observado"] - y["valor"]) ** 2 for y in rivales.recorre(objetivo, r, DATOS) if "2005" <= y["periodo"] <= "2026-11"} for r in ("encuesta", rivales.OBJETIVOS[objetivo]["regla"]))
        dm = metricas.diebold_mariano({q: a[q] - b[q] for q in a if q in b}, rivales.OBJETIVOS[objetivo]["pasos"])
        assert (dm["estadistico"], dm["p"], dm["nucleo"]) == (pytest.approx(x, abs=1e-3), pytest.approx(p, abs=1e-3), "uniforme")


def test_diebold_mariano_no_junta_los_extremos_de_un_hueco():
    """Un signo alternado tiene autocovarianza negativa con el vecino. Al quitar meses de en medio, el par que quedaría pegado no cuenta."""
    d = {t.corre("2020-01", -k): (1 if k % 2 else -1) + .3 for k in range(60) if not 20 <= k < 31}
    n, media = len(d), sum(d.values()) / len(d)
    g1 = sum((d[p] - media) * (d[t.corre(p, 1)] - media) for p in d if t.corre(p, 1) in d) / n
    pares = sum(t.corre(p, 1) in d for p in d)
    assert pares == n - 2 and g1 < 0 and metricas.diebold_mariano(d, 2)["nucleo"] == "Bartlett"
    assert metricas.diebold_mariano({p: 0.0 for p in d}, 1) is None and metricas.diebold_mariano(dict(list(d.items())[:10]), 1) is None


# ---------------------------------------------------------------- réplica
def test_replica_la_evaluacion_publicada_de_la_encuesta():
    """Capistrán y López-Moctezuma, Banco de México, documento 2008-11, cuadro 2, a partir de 2002: error medio, RECM y 76 meses.
    Ellos usan el promedio de los especialistas y aquí está la mediana, así que se admite una diferencia pequeña."""
    for objetivo, medio, recm, tolerancia in (("inflacion_mes", -.008, .102, .01), ("inflacion_12m", -.055, .970, .04)):
        r = metricas.resumen([x for x in rivales.recorre(objetivo, "encuesta", DATOS) if "2002-01" <= x["periodo"] <= "2008-04"])
        assert r["n"] == 76 and r["sesgo"] == pytest.approx(medio, abs=tolerancia) and r["recm"] == pytest.approx(recm, abs=tolerancia)


def test_los_resultados_publicados_se_repiten():
    """calificaciones.json sale del código y los datos de este repositorio. El INPC no se corrige, así que basta cortar en su último mes."""
    guardado = json.loads((califica.SALIDA / "calificaciones.json").read_text())
    datos = {s: {p: v for p, v in d.items() if s not in ("mx_inflacion", "mx_inflacion_mes") or p <= guardado["hasta"]} for s, d in DATOS.items()}
    nuevo, _ = califica.califica(datos)
    casi_igual([o["historial"] for o in nuevo["objetivos"]], [o["historial"] for o in guardado["objetivos"]])


def casi_igual(a, b):
    """Otro procesador puede mover el último decimal de un pronóstico; todo lo demás debe ser idéntico."""
    if isinstance(a, dict):
        assert a.keys() == b.keys()
        for k in a:
            casi_igual(a[k], b[k])
    elif isinstance(a, list):
        assert len(a) == len(b)
        for x, y in zip(a, b):
            casi_igual(x, y)
    else:
        assert a == (pytest.approx(b, abs=2e-3, rel=2e-3) if isinstance(b, float) else b)


# ---------------------------------------------------------------- el sello
def test_sella_a_todos_los_competidores_antes_del_dato(monkeypatch, tmp_path):
    monkeypatch.setattr(sello, "CARPETA", tmp_path)
    sellos = sello.arma(panel_de_diciembre(), AHORA, "abc", CORRIDA)
    assert len(sellos) == len(COMPETIDORES) and sello.guarda(sellos) == list(sellos) and sello.invalidos() == []
    x = json.loads((tmp_path / "2026-12" / "inflacion_mes--encuesta.json").read_text())
    assert (x["valor"], x["periodo"], x["dato_desde"], x["insumos"]["mx_inflacion_mes"]["ultimo"]) == (.41, "2026-12", "2027-01-07", "2026-11")
    assert json.loads((tmp_path / "2026-12" / "inflacion_12m--sin_cambio.json").read_text())["periodo"] == "2027-12"
    otros = {r: y | dict(valor=9.9) for r, y in sellos.items()}
    assert sello.guarda(otros) == [] and json.loads((tmp_path / "2026-12" / "inflacion_mes--encuesta.json").read_text()) == x


def test_no_sella_si_el_dato_pudo_haber_salido():
    p = panel_de_diciembre()
    con_dato = copy.deepcopy(p)
    next(s for s in con_dato["series"] if s["id"] == "mx_inflacion_mes")["datos"].append(["2026-12", 0.4])
    # El día de la publicación, y después con una copia vieja del sitio: el siguiente INPC del calendario ya es de otro mes.
    tarde = [sello.arma(p, dt.datetime(2027, 1, dia, tzinfo=dt.timezone.utc)) for dia in (7, 8, 20)]
    assert tarde == [{}, {}, {}] and sello.arma(con_dato, AHORA) == {} and sello.arma(panel_de_diciembre(calendario=None), AHORA) == {}


def panel_de_enero(**mas):
    """Ya salió el INPC de diciembre, el día 7; la primera quincena de enero se publica el 22. Las cifras de diciembre son de la prueba."""
    p = panel_de_diciembre(calendario=[dict(fecha="2027-01-22", nombres=["Inflación quincenal"]), dict(fecha="2027-02-09", nombres=["Inflación quincenal", "Inflación del mes"])])
    for s in p["series"]:
        s["datos"] = [x for x in s["datos"] if x[0] < "2027"] if s["id"] == "mx_inflacion_q" else s["datos"]
        s["datos"] += [[k, v] for k, v in dict(mx_inflacion={"2026-12": 4.5}, mx_inflacion_mes={"2026-12": .5}).get(s["id"], {}).items()] + mas.get(s["id"], [])
    return p


def test_sella_antes_de_la_primera_quincena(monkeypatch, tmp_path):
    """La meta de enero: guardar el pronóstico antes del 22, sin esperar a la encuesta, que sale el 2 de febrero."""
    monkeypatch.setattr(sello, "CARPETA", tmp_path)
    dia = lambda d, mes=1: dt.datetime(2027, mes, d, 14, tzinfo=dt.timezone.utc)
    atrasado, al_dia = copias("2026-12-q1"), copias("2026-12-q2")
    assert list(sello.arma(panel_de_enero(), dia(8), **atrasado)) == [f"2027-01/{o}--{x['regla']}--antes.json" for o, x in rivales.OBJETIVOS.items()]
    sellos = sello.arma(panel_de_enero(), dia(8), "abc", CORRIDA, **al_dia)
    assert list(sellos) == [f"2027-01/{o}--{r}--antes.json" for o, r in ANTES] and len(ANTES) == 17
    y = sellos["2027-01/inflacion_mes--promedio--antes.json"]
    assert y["insumos"]["q_energeticos"]["ultimo"] == "2026-12-q2" and y["bandas"]["80"][0] < y["valor"] < y["bandas"]["80"][1]
    x = sellos["2027-01/inflacion_mes--mismo_mes--antes.json"]
    assert (x["periodo"], x["dato_desde"], x["insumos"]["mx_inflacion_mes"]["ultimo"]) == ("2027-01", "2027-01-22", "2026-12")
    z = sellos["2027-01/inflacion_mes_siguiente--factores--antes.json"]
    assert (z["periodo"], z["dato_desde"]) == ("2027-02", "2027-02-16") and isinstance(z["insumos"]["q_clases"]["valor"], float)
    sello.guarda(sellos)
    assert sello.invalidos() == [] and sello.arma(panel_de_enero(), dia(21)) and sello.arma(panel_de_enero(), dia(22)) == {}
    assert sello.arma(panel_de_enero(mx_inflacion_q=[["2027-01-q1", 4.4]]), dia(21)) == {}
    con_encuesta = sello.arma(panel_de_enero(mx_esperada_mes=[["2027-01", .4]], mx_esperada_mes_siguiente=[["2027-01", .3]], mx_esperada_12m=[["2027-01", 3.8]],
                                            usdmxn=[["2027-01", 18.]], mx_tasa_objetivo=[["2027-01", 7.]]), dia(3, 2), "abc", CORRIDA, **copias("2027-01-q1"))
    assert len(con_encuesta) == len(COMPETIDORES) and not set(con_encuesta) & set(sellos)


def test_un_sello_se_repite_con_el_codigo_de_entonces(tmp_path, capfd):
    """El código de hoy puede pedir una serie que aquel día no existía: así falló con los primeros diez sellos."""
    repo = tmp_path / "repo"
    git = lambda *a: subprocess.run(["git", "-C", str(repo), "-c", "user.name=p", "-c", "user.email=p@p", "-c", "commit.gpgsign=false", *a], check=True, capture_output=True, text=True).stdout.strip()
    modulo = repo / "lab" / "sello.py"
    modulo.parent.mkdir(parents=True)
    git("init", "-q")
    for version, salida in (("de entonces", 0), ("de hoy", 1)):
        modulo.write_text(f"import os, sys\nprint('código {version}', os.environ['SELLO_AQUI'], sys.argv[-1])\nsys.exit({salida})\n")
        git("add", "."); git("commit", "-qm", version)
    archivo = tmp_path / "a.json"
    archivo.write_text(json.dumps(dict(codigo=git("rev-parse", "HEAD~1"))))
    assert sello.repite_como_entonces(archivo, repo) == 0 and capfd.readouterr().out == f"código de entonces 1 {archivo}\n"
    assert len(git("worktree", "list").splitlines()) == 1  # la copia temporal se borra
    archivo.write_text(json.dumps(dict(codigo="0" * 40)))
    with pytest.raises(SystemExit, match="Falta el commit"):
        sello.repite_como_entonces(archivo, repo)


def test_un_sello_sin_momento_se_sigue_leyendo(monkeypatch, tmp_path):
    """Los primeros se guardaron antes de que hubiera dos momentos, y un sello no se reescribe."""
    monkeypatch.setattr(sello, "CARPETA", tmp_path)
    sello.guarda({r: {k: v for k, v in x.items() if k != "momento"} for r, x in sello.arma(panel_de_diciembre(), AHORA, "abc", CORRIDA).items()})
    assert sello.invalidos() == [] and {x["momento"] for x in sello.lee()} == {"encuesta"}


def test_solo_github_actions_guarda(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(sello, "CARPETA", tmp_path / "s")
    monkeypatch.setattr(sello.sys, "argv", ["sello"])
    diciembre = panel_de_diciembre()
    monkeypatch.setattr(versiones, "panel", lambda: diciembre)
    monkeypatch.setattr(sello, "ventanas", lambda p, hoy: [("2026-12", "encuesta", "2027-01-07")])
    monkeypatch.setattr(motor, "arma", lambda *a: {})  # los del dólar, Banxico y el PIB se prueban en test_variables.py
    entorno = dict(GITHUB_ACTIONS="true", GITHUB_REF="refs/heads/otra", GITHUB_SERVER_URL="https://github.com", GITHUB_REPOSITORY="JoseShota/observatorio-economico",
                   GITHUB_RUN_ID="1", GITHUB_SHA="abc", GITHUB_OUTPUT=str(tmp_path / "salida"))
    for k, v in entorno.items():
        monkeypatch.setenv(k, v)
    sello.main()
    assert not (tmp_path / "s").exists() and "Vista previa" in capsys.readouterr().out
    monkeypatch.setenv("GITHUB_REF", "refs/heads/main")
    sello.main()
    assert len(sello.lee()) == len(COMPETIDORES) and sello.lee()[0]["corrida"] == CORRIDA and (tmp_path / "salida").read_text() == "\n".join(["nuevos<<FIN", *(f"pronosticos/sellados/{r}" for r in dict.fromkeys(f"2026-12/{o}--{r}.json" for o, r in COMPETIDORES)), "FIN", "avisos=", ""])


def test_detecta_un_sello_mal_hecho(tmp_path):
    ruta, x = next(iter(sello.arma(panel_de_diciembre(), AHORA, "abc", None).items()))
    a = tmp_path / "2026-11" / ruta.split("/")[1]
    a.parent.mkdir()
    a.write_text(json.dumps(x | dict(sellado="2027-01-07T12:30:00+00:00")))
    assert [m.split(": ")[1][:20] for m in sello.invalidos(tmp_path)] == ["la ruta no coincide ", "no trae la corrida d", "se selló cuando el d"]


def test_archivo_cerrado(tmp_path):
    """Cambiar o borrar un sello hace fallar la revisión, también si el cambio ya está en un commit. Restaurarlo la arregla."""
    git = lambda *a: subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=p", "-c", "user.email=p@p", "-c", "commit.gpgsign=false", *a], check=True, capture_output=True)
    a, b = tmp_path / "pronosticos/sellados/2026-12/a.json", tmp_path / "pronosticos/sellados/2027-01/b.json"
    revisa = lambda: [m.split("/")[-1] for m in sello.alterados(tmp_path)]
    git("init", "-q")
    for x in (a, b):
        x.parent.mkdir(parents=True)
        x.write_text('{"valor": 0.41}\n')
        git("add", "."); git("commit", "-qm", x.name)
    assert revisa() == []
    a.write_text('{"valor": 0.40}\n')
    assert revisa() == ["a.json: cambió después de sellarse"]
    git("commit", "-qam", "trampa")
    assert revisa() == ["a.json: cambió después de sellarse"]
    a.write_text('{"valor": 0.41}\n')
    b.rename(tmp_path / "pronosticos/sellados/2026-12/b.json")
    git("add", "-A"); git("commit", "-qm", "restaura uno y mueve otro")
    assert revisa() == ["b.json: se borró"]


@pytest.mark.skipif(not (revisiones.RAIZ / ".git").exists(), reason="sin historia de git")
def test_los_sellos_del_repositorio_estan_intactos():
    assert sello.alterados() + sello.invalidos() == []


def test_califica_lo_sellado_cuando_sale_el_dato(monkeypatch):
    monkeypatch.setattr(califica, "historial", lambda datos, cambios: {o: {k: {} for k in rivales.MOMENTOS} for o in rivales.OBJETIVOS})
    sellos = list(sello.arma(panel_de_diciembre(), AHORA, "abc", CORRIDA).values())
    antes = versiones.series(panel_de_diciembre())
    despues = copy.deepcopy(antes)
    despues["mx_inflacion_mes"]["2026-12"] = 0.51
    c = {k: califica.califica(d, sellos=sellos)[0]["objetivos"][0]["sellados"][1] for k, d in dict(antes=antes, despues=despues).items()}
    assert c["antes"] == dict(momento="encuesta", nombre="Con la encuesta ya publicada", guardados=6, n=0) and c["despues"]["n"] == 1
    assert c["despues"]["rivales"]["encuesta"]["sesgo"] == pytest.approx(.10)
    assert all(x["diebold_mariano"] is None and not x["distinguible"] for x in c["despues"]["comparaciones"])


def test_un_competidor_nuevo_no_borra_los_meses_de_los_demas():
    """En los sellados cada uno se califica con sus meses, y se comparan solo en los que comparten. En el historial todos usan los mismos."""
    fila = lambda p, v: dict(periodo=p, valor=v, observado=.5, bandas=None)
    filas = dict(mismo_mes=[fila("2026-12", .4), fila("2027-01", .3)], encuesta=[fila("2026-12", .45), fila("2027-01", .5)], estacional=[fila("2027-01", .6)])
    c = califica.compara("inflacion_mes", filas, mismos_meses=False)
    assert c["n"] == 2 and {r: x["n"] for r, x in c["rivales"].items()} == dict(mismo_mes=2, encuesta=2, estacional=1)
    assert [(x["rival"], x["contra"], x["n"], x["menor_error"]) for x in c["comparaciones"]] == [
        ("encuesta", "mismo_mes", 2, "encuesta"), ("estacional", "mismo_mes", 1, "estacional"), ("estacional", "encuesta", 1, "encuesta")]
    assert {x["n"] for x in califica.compara("inflacion_mes", filas)["rivales"].values()} == {1}


# ---------------------------------------------------------------- contra la OCDE
@pytest.mark.red
@pytest.mark.parametrize("fecha, trimestre, publicado", [("2024-07-01", "2024-Q1", 1.9), ("2024-10-01", "2024-Q2", 1.0), ("2025-01-01", "2024-Q3", 1.6)])
def test_el_pib_conocido_coincide_con_el_boletin_de_entonces(fecha, trimestre, publicado):
    """Variación anual desestacionalizada. INEGI, comunicados 309/24, 490/24 y 677/24. Hoy esas cifras ya son otras."""
    assert round(versiones.conocido("mx_pib", fecha)[0][trimestre], 1) == publicado != round(DATOS["mx_pib"][trimestre], 1)


@pytest.mark.red
def test_el_inpc_no_se_corrige():
    """Es lo que permite evaluar la inflación con los datos de hoy: la primera cifra de cada mes es la de ahora, salvo redondeo."""
    primera = {}
    for d in versiones.ediciones("mx_inflacion").values():
        for p, v in d.items():
            primera.setdefault(p, v)
    comunes = [p for p in primera if p >= "2006" and p in DATOS["mx_inflacion"]]
    assert len(comunes) > 200 and max(abs(primera[p] - DATOS["mx_inflacion"][p]) for p in comunes) < .02
