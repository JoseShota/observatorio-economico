"""Pruebas de los modelos propios de inflación: insumos, recuperación de parámetros, réplica y sello."""
import csv, datetime as dt, json, math, subprocess
from pathlib import Path

import numpy as np
import pytest

from app import canasta, transforma as t
from lab import rivales, sello, versiones
from lab.inflacion import datos, modelos
from tests.test_lab import AHORA, CORRIDA, clases, copias, panel_de_diciembre, quincenas

pytestmark = pytest.mark.usefixtures("ligeros")
AQUI = Path(__file__).parent
INDICES = datos.lee()
CLASES = datos.CLASES.read_text()


def por_clase():
    """{número de serie: {quincena: índice}}, como lo entrega la descarga."""
    d = json.loads(CLASES)
    return {k: dict(zip(d["periodos"], v)) for k, v in d["indices"].items()}


estacion = lambda q: (int(q[5:7]) - 1) * 2 + int(q[-1]) - 1


# ---------------------------------------------------------------- insumos
def test_los_subcomponentes_suman_el_inpc():
    """En todas las quincenas desde 2002 y con las cinco canastas."""
    assert datos.error(INDICES) < 10e-6 and all(sum(w.values()) == pytest.approx(100, abs=.01) for w in datos.PESOS.values())


def test_los_pesos_coinciden_con_los_publicados():
    """INEGI: documento metodológico de 2013, cuadro 18 (canasta de 2010), y presentación de la canasta 2024, lámina 17 (2018 y 2024).
    Para 2024, además, la suma de los 292 productos."""
    publicados = {"2010-12-q2": (14.8152, 19.7031, 18.7364, 5.1327, 18.3551, 3.6575, 4.8157, 9.5065, 5.2777), "2018-07-q2": (20.07, 19.15, 15.51, 3.61, 17.22, 4.58, 5.64, 9.97, 4.26),
                  "2024-07-q2": (17.21, 20.32, 18.05, 2.52, 18.63, 4.78, 5.88, 8.05, 4.55)}
    for empalme, v in publicados.items():
        assert list(datos.PESOS[empalme].values()) == pytest.approx(v, abs=.025), empalme
    suma = {c: sum(x["ponderador"] for x in canasta.catalogo().values() if x["componente"] == c) for c in datos.COMPONENTES}
    assert datos.PESOS["2024-07-q2"] == pytest.approx(suma, abs=.01)


def test_los_pesos_reproducen_las_incidencias_oficiales():
    """Incidencias de los nueve subcomponentes que publica INEGI, todas las quincenas de la canasta vigente."""
    with (AQUI / "inpc_incidencias.csv").open() as fh:
        filas = [r for r in csv.DictReader(fh) if r["horizonte"] == "periodo" and "q" in r["periodo"] and r["componente"] in datos.COMPONENTES]
    empalme, general = "2024-07-q2", INDICES["inpc"]
    for r in filas:
        x, p = INDICES[r["componente"]], r["periodo"]
        antes = t.corre(p, 1)
        incidencia = datos.PESOS[empalme][r["componente"]] * (x[p] - x[antes]) / x[empalme] / (general[antes] / general[empalme])
        assert incidencia == pytest.approx(float(r["incidencia"]), abs=6e-4), (r["componente"], p)
    assert len(filas) > 400


def test_el_promedio_de_las_quincenas_da_la_inflacion_publicada():
    d = versiones.series()
    for serie, meses in (("mx_inflacion_mes", 1), ("mx_inflacion", 12)):
        for p, v in d[serie].items():
            if p >= "2001-02" and f"{p}-q2" in INDICES["inpc"]:
                assert modelos.tasa(INDICES["inpc"], p, meses) == pytest.approx(v, abs=.006), (serie, p)


@pytest.mark.parametrize("cambia, aviso", [
    (lambda d: d["tarifas"].pop("2015-03-q1"), "incompleta en tarifas"),
    (lambda d: d["energeticos"].popitem(), "incompleta en energeticos"),
    (lambda d: d["vivienda"].update({max(d["vivienda"]): 200.0}), "ya no suman el INPC")])
def test_si_no_cuadra_conserva_la_copia_y_avisa(monkeypatch, tmp_path, capsys, cambia, aviso):
    copia = tmp_path / "c.json"
    copia.write_text(datos.SALIDA.read_text())
    monkeypatch.setattr(datos, "SALIDA", copia)
    monkeypatch.setenv("GITHUB_OUTPUT", str(tmp_path / "salida"))
    malo = datos.lee()
    cambia(malo)
    monkeypatch.setattr(datos, "descarga", lambda: datos.revisa(malo))
    monkeypatch.setattr(datos, "descarga_clases", lambda: datos.completas(por_clase()))
    monkeypatch.setattr(datos, "CLASES", tmp_path / "clases.json")
    datos.CLASES.write_text(CLASES)
    datos.main()
    assert datos.CLASES.read_text() == CLASES and copia.read_text() == datos.canasta.DATOS.joinpath("inpc_componentes.json").read_text()
    assert aviso in capsys.readouterr().out and aviso in (tmp_path / "salida").read_text()


def test_si_falta_una_clase_se_conservan_todas_y_lo_demas_se_guarda(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(datos, "CLASES", tmp_path / "clases.json")
    monkeypatch.setattr(datos, "SALIDA", tmp_path / "c.json")
    datos.CLASES.write_text(CLASES)
    datos.SALIDA.write_text('{"periodos":["2000-01-q1"],"indices":{}}')
    malo = por_clase()
    malo["821912"].popitem()
    monkeypatch.setattr(datos, "descarga", lambda: INDICES)
    monkeypatch.setattr(datos, "descarga_clases", lambda: datos.completas(malo))
    datos.main()
    assert datos.CLASES.read_text() == CLASES and datos.lee() == INDICES and "clases del INPC: NoCuadra" in capsys.readouterr().out


def test_guarda_y_lee_lo_mismo(monkeypatch, tmp_path):
    monkeypatch.setattr(datos, "CLASES", tmp_path / "clases.json")
    datos.CLASES.write_text(CLASES)
    datos.escribe_clases(por_clase())
    assert datos.CLASES.read_text() == CLASES and len(por_clase()) == 70 and {len(v) for v in datos.lee_clases().values()} == {70}
    monkeypatch.setattr(datos, "SALIDA", tmp_path / "c.json")
    datos.escribe(datos.revisa(INDICES))
    assert datos.lee() == INDICES and set(datos.series()) == set(rivales.QUINCENALES)


# ---------------------------------------------------------------- recuperación: series generadas aquí, que nunca se guardan
def genera(rezagos, n=1300, semilla=0, ruido=.15):
    azar = np.random.default_rng(semilla)
    normal, periodos = azar.normal(.2, .3, 24), [t.corre("2026-11-q2", n - 1 - i) for i in range(n)]
    g = [.2] * 6
    for q in periodos:
        g.append(normal[estacion(q)] + sum(a * g[-1 - i] for i, a in enumerate(rezagos)) + azar.normal(0, ruido))
    return normal, periodos, np.array(g[6:])


@pytest.mark.parametrize("rezagos", [[], [.4], [.3, .25], [.2, 0, 0, .3]])
def test_recupera_parametros_conocidos(rezagos):
    for semilla in range(3):
        normal, periodos, g = genera(rezagos, semilla=semilla)
        d, f = modelos.estima(g, np.array([estacion(q) for q in periodos]), 1200)
        assert len(f) == len(rezagos) and f == pytest.approx(rezagos, abs=.08) and d == pytest.approx(normal, abs=.12)


def test_pronostica_bien_una_serie_que_sigue_su_ecuacion():
    """Con los parámetros verdaderos y sin sorpresas, el índice sigue un camino exacto; el modelo debe quedar cerca."""
    normal, periodos, g = genera([.4], semilla=7, ruido=.02)
    indice = dict(zip(periodos, np.exp(np.cumsum(g) / 100).tolist()))
    camino, ultimo, nivel = modelos.proyecta(indice, "2026-11"), g[-1], indice["2026-11-q2"]
    for q in sorted(p for p in camino if p > "2026-11-q2"):
        ultimo = normal[estacion(q)] + .4 * ultimo
        nivel *= math.exp(ultimo / 100)
        assert camino[q] == pytest.approx(nivel, rel=1e-3)
    assert len(camino) - len(indice) == 24


# ---------------------------------------------------------------- la misma cuenta, hecha de otra manera
def a_mano(indice, corte, hasta):
    """La especificación escrita paso por paso, con las 24 constantes a la vista y sin los atajos de modelos.py."""
    q = [p for p in sorted(indice) if p <= corte]
    g = {b: 100 * math.log(indice[b] / indice[a]) for a, b in zip(q, q[1:])}
    muestra = [p for p in g if p >= "2001-01-q1"][-240:]
    mejor = None
    for k in range(7):
        x = np.array([[float(estacion(p) == e) for e in range(24)] + [g[t.corre(p, i)] for i in range(1, k + 1)] for p in muestra])
        y = np.array([g[p] for p in muestra])
        b = np.linalg.lstsq(x, y, rcond=None)[0]
        bic = len(y) * math.log(((y - x @ b) ** 2).sum() / len(y)) + (24 + k) * math.log(len(y))
        if mejor is None or bic < mejor[0]:
            mejor = bic, k, b
    _, k, b = mejor
    camino, p = {x: indice[x] for x in q}, corte
    while p < hasta:
        p = t.corre(p, -1)
        g[p] = b[estacion(p)] + sum(b[23 + i] * g[t.corre(p, i)] for i in range(1, k + 1))
        camino[p] = camino[t.corre(p, 1)] * math.exp(g[p] / 100)
    return camino


@pytest.mark.parametrize("ronda, momento, corte", [("2004-01", "antes", "2003-12-q2"), ("2013-04", "encuesta", "2013-04-q1"), ("2024-12", "encuesta", "2024-11-q2"), ("2026-11", "antes", "2026-10-q2")])
def test_los_modelos_siguen_la_especificacion(ronda, momento, corte):
    d, fin = rivales.visto(versiones.series(), [], ronda, momento), f"{t.corre(ronda, -12)}-q2"
    general = a_mano(INDICES["inpc"], corte, fin)
    partes = {c: a_mano(INDICES[c], corte, fin) for c in datos.COMPONENTES}
    empalme = max(k for k in datos.PESOS if k <= corte)
    nivel = lambda p: sum(w * partes[c][p] / INDICES[c][empalme] for c, w in datos.PESOS[empalme].items())
    sumado = {p: INDICES["inpc"][p] if p <= corte else INDICES["inpc"][corte] * nivel(p) / nivel(corte) for p in general}
    mes = lambda x, m: (x[f"{m}-q1"] + x[f"{m}-q2"]) / 2
    for camino, m1, m12 in ((general, modelos.estacional_mes, modelos.estacional_12m), (sumado, modelos.componentes_mes, modelos.componentes_12m)):
        assert m1(d, ronda) == pytest.approx((mes(camino, ronda) / mes(camino, t.corre(ronda, 1)) - 1) * 100, abs=1e-6)
        assert m12(d, ronda) == pytest.approx((mes(camino, t.corre(ronda, -12)) / mes(camino, ronda) - 1) * 100, abs=1e-6)


def test_el_promedio_no_se_calcula_con_un_modelo_menos():
    assert modelos.promedio(lambda d, m: 1.0, lambda d, m: 2.0)({}, "2026-11") == 1.5 and modelos.promedio(lambda d, m: 1.0, lambda d, m: None)({}, "2026-11") is None
    assert modelos.estacional_mes({}, "2026-11") is None and modelos.componentes_12m({modelos.GENERAL: INDICES["inpc"]}, "2026-11") is None


def test_no_pronostica_con_menos_de_tres_anios():
    filas = rivales.recorre("inflacion_mes", "estacional", versiones.series(), momento="antes")
    assert filas[0]["ronda"] == "2004-01"


# ---------------------------------------------------------------- réplica
def test_replica_el_modelo_estacional_de_banco_de_mexico():
    """Capistrán, Constandse y Ramos-Francia, documento 2009-05, cuadro 2, inflación general: raíz del error de pronosticar 12 meses, en 24 cortes
    de enero de 2005 a diciembre de 2006, con datos mensuales desde junio de 2002. Modelo 4, con tendencia: 0.725. Modelo 3, en diferencias: 1.121."""
    q = INDICES["inpc"]
    nivel = {p[:7]: (q[p[:7] + "-q1"] + q[p]) / 2 for p in q if p.endswith("q2")}
    pi = t.variacion(nivel, 1)
    cambio = t.diferencia(pi)

    def pronostica(fin, diferencias):
        y, muestra = cambio if diferencias else pi, [p for p in pi if "2002-06" <= p <= fin]
        tiempo = lambda p: [] if diferencias else [float(int(p[:4]) * 12 + int(p[5:]) - 24000)]
        fila = lambda p, k, v: [float(int(p[5:]) == e) for e in range(1, 13)] + tiempo(p) + [v[t.corre(p, i)] for i in range(1, k + 1)]
        mejor = None
        for k in range(7):
            x, z = np.array([fila(p, k, y) for p in muestra]), np.array([y[p] for p in muestra])
            b = np.linalg.lstsq(x, z, rcond=None)[0]
            bic = len(z) * math.log(((z - x @ b) ** 2).sum() / len(z)) + x.shape[1] * math.log(len(z))
            if mejor is None or bic < mejor[0]:
                mejor = bic, k, b
        v, p, acumulado, salida = {a: c for a, c in y.items() if a <= fin}, fin, pi[fin], {}
        for _ in range(12):
            p = t.corre(p, -1)
            v[p] = float(np.dot(fila(p, mejor[1], v), mejor[2]))
            acumulado = acumulado + v[p] if diferencias else v[p]
            salida[p] = acumulado
        return salida

    cortes = [t.corre("2006-12", i) for i in range(24)]
    for diferencias, publicado in ((False, .725), (True, 1.121)):
        error = math.sqrt(sum(sum((pi[p] - v) ** 2 for p, v in pronostica(c, diferencias).items()) for c in cortes) / 24)
        assert error == pytest.approx(publicado, rel=.02)


# ---------------------------------------------------------------- el sello
def test_un_sello_se_repite_con_las_copias_de_entonces(tmp_path):
    """Aunque los archivos de datos cambien después, el pronóstico sale igual con los del commit que lo selló."""
    git = lambda *a: subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=p", "-c", "user.email=p@p", "-c", "commit.gpgsign=false", *a], check=True, capture_output=True, text=True).stdout.strip()
    git("init", "-q")
    archivos = {"web/datos/panel.json": json.dumps(panel_de_diciembre()), "datos/inpc_componentes.json": quincenas("2026-11-q2"), "datos/inpc_clases.json": clases("2026-11-q2")}
    for ruta, texto in archivos.items():
        (tmp_path / ruta).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / ruta).write_text(texto)
    git("add", "."); git("commit", "-qm", "datos")
    x = sello.arma(json.loads(archivos["web/datos/panel.json"]), AHORA, git("rev-parse", "HEAD"), CORRIDA, componentes=archivos["datos/inpc_componentes.json"],
                   clases=archivos["datos/inpc_clases.json"])["2026-12/inflacion_mes--promedio.json"]
    for ruta in ("datos/inpc_componentes.json", "datos/inpc_clases.json"):
        (tmp_path / ruta).write_text('{"periodos":[],"indices":{}}')
    git("commit", "-qam", "otros datos")
    y = sello.repite(x, tmp_path)
    assert (x["valor"], x["bandas"], x["insumos"]) == (y["valor"], y["bandas"], y["insumos"]) and x["bandas"]


def test_en_diciembre_no_usa_la_primera_quincena():
    """La encuesta de diciembre se publica antes que la primera quincena; los modelos propios se atienen a lo mismo aunque el dato ya esté guardado."""
    con, sin = (sello.arma(panel_de_diciembre(), AHORA, "abc", CORRIDA, **copias(q)) for q in ("2026-12-q1", "2026-11-q2"))
    assert con == sin and con["2026-12/inflacion_mes--promedio.json"]["insumos"]["q_inpc"]["ultimo"] == "2026-11-q2"


@pytest.mark.red
def test_inegi_publica_las_mismas_clases():
    d, guardadas = datos.descarga_clases(), por_clase()
    assert d.keys() == guardadas.keys() and max(abs(d[k][p] / v - 1) for k, x in guardadas.items() for p, v in x.items()) < 1e-5


@pytest.mark.red
def test_inegi_publica_lo_mismo_que_la_copia():
    d = datos.descarga()
    comunes = [p for p in INDICES["inpc"] if p in d["inpc"]]
    assert len(comunes) == len(INDICES["inpc"]) and max(abs(d[k][p] / v[p] - 1) for k, v in INDICES.items() for p in comunes) < 1e-6
