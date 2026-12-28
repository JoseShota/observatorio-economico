"""Factores, bosque aleatorio y VAR bayesiano: recuperan lo que se generó aquí mismo y sus insumos están bien alineados con lo publicado.

Las series inventadas viven solo dentro de cada prueba."""
import itertools, math

import numpy as np
import pytest
from scipy.stats import t as student

from app import transforma as t
from lab import rivales, versiones
from lab.inflacion import bosque, bvar, datos, factores, modelos

DATOS = versiones.series()


def visto(ronda, momento):
    return rivales.visto(DATOS, [], ronda, momento)


# ---------------------------------------------------------------- factores
def _con_factores(n=240, clases=70, semilla=3):
    """Dos factores persistentes que mueven a todas las clases y anticipan la serie una quincena."""
    azar = np.random.default_rng(semilla)
    f = np.zeros((n, 2))
    for i in range(1, n):
        f[i] = [.8, .5] * f[i - 1] + azar.normal(size=2)
    z = np.zeros(n)
    z[1:] = .7 * f[:-1, 0] - .5 * f[:-1, 1] + .2 * azar.normal(size=n - 1)
    return f, f @ azar.normal(size=(2, clases)) + .5 * azar.normal(size=(n, clases)), z


def test_los_componentes_principales_recuperan_los_factores():
    f, x, _ = _con_factores()
    estimados = np.column_stack([np.ones(len(f)), factores.comunes(x, 2)])
    for real in f.T:
        ajuste = estimados @ np.linalg.lstsq(estimados, real, rcond=None)[0]
        assert np.corrcoef(ajuste, real)[0, 1] > .98


def test_un_valor_extremo_no_se_lleva_los_factores():
    _, x, _ = _con_factores()
    sucio = x.copy()
    sucio[100, 5] = 1e6
    a, b = factores.comunes(x, 2), factores.comunes(sucio, 2)
    assert all(abs(np.corrcoef(a[:, i], b[:, i])[0, 1]) > .999 for i in range(2))


def test_el_pronostico_directo_usa_lo_que_anticipan_los_factores():
    f, x, z = _con_factores()
    assert factores.directo(z, factores.comunes(x[-200:], 3), 1)[0] == pytest.approx(.7 * f[-1, 0] - .5 * f[-1, 1], abs=.15)


def test_el_pronostico_directo_es_la_regresion_de_menor_bic():
    """El mismo cálculo, combinación por combinación, con mínimos cuadrados de numpy."""
    _, x, z = _con_factores(120)
    f, z = factores.comunes(x[-100:], 3), z + 1
    for h, valor in zip((1, 2, 9), factores.directo(z, f, 9)[[0, 1, 8]]):
        opciones = []
        for p, k in itertools.product(range(7), range(4)):
            fila = lambda i: [1, *(z[i - j] for j in range(p)), *f[i - 20][:k]]
            a, y = np.array([fila(i) for i in range(20, 120 - h)]), z[20 + h:]
            c = np.linalg.lstsq(a, y, rcond=None)[0]
            opciones.append((len(y) * math.log(((y - a @ c) ** 2).mean()) + (1 + p + k) * math.log(len(y)), c @ fila(119)))
        assert valor == pytest.approx(min(opciones)[1], abs=1e-9)


def test_quitar_la_estacionalidad_deja_cada_quincena_en_cero():
    g, estacion, n = factores.cambios(tuple(datos.lee()["inpc"].values()), "2026-12-q1")
    z, normal = factores.sin_estacion(g, estacion, n)
    assert n == 240 and estacion[-1] == 22 and all(abs(z[-n:][estacion[-n:] == s].mean()) < 1e-12 for s in range(24))
    assert normal[22] == pytest.approx(g[-n:][estacion[-n:] == 22].mean())


# ---------------------------------------------------------------- bosque aleatorio
def test_el_bosque_encuentra_un_escalon():
    azar = np.random.default_rng(1)
    x = azar.normal(size=(200, 6))
    y = np.where(x[:, 2] > 0, 6., 3.) + .1 * azar.normal(size=200)
    alto, bajo = np.zeros(6), np.zeros(6)
    alto[2], bajo[2] = 1, -1
    a, b = bosque.bosque(x, y, alto), bosque.bosque(x, y, bajo)
    assert 5.2 < a < 6.1 and 2.9 < b < 3.8 and a == bosque.bosque(x, y, alto)  # la semilla fija lo hace repetible


@pytest.mark.parametrize("ronda, momento, renglon, base", [("2026-12", "antes", -1, "2025-11"), ("2026-11", "encuesta", -2, "2025-10"), ("2026-12", "encuesta", -1, "2025-11")])
def test_el_bosque_aprende_de_la_inflacion_anual_publicada(monkeypatch, ronda, momento, renglon, base):
    """El último mes completo con que se entrena es una inflación anual ya publicada, y sus variables son las que se conocían un año antes."""
    guardado = {}
    monkeypatch.setattr(bosque, "bosque", lambda x, y, nuevo: guardado.update(x=x, y=y, nuevo=nuevo) or 0.)
    bosque._pronostica.cache_clear()
    assert bosque.anual(visto(ronda, momento), ronda) == 0
    bosque._pronostica.cache_clear()
    x, y = guardado["x"], guardado["y"]
    assert x.shape == (len(y), 64) and (math.exp(y[renglon] / 100) - 1) * 100 == pytest.approx(DATOS["mx_inflacion"][t.corre(base, -12)], abs=.006)
    # Lo que se sabía al pronosticar desde `base`: la primera quincena de ese mes con la encuesta; el mes anterior sin ella.
    conocido = base if (ronda, momento) == ("2026-11", "encuesta") else t.corre(base, 1)
    dolar, tasa = DATOS["usdmxn"], DATOS["mx_tasa_objetivo"]
    meses = [t.corre(conocido, i) for i in range(4)]
    assert x[renglon, 56:] == pytest.approx([100 * math.log(dolar[m] / dolar[t.corre(m, 1)]) for m in meses] + [tasa[m] for m in meses])
    ultimo = rivales.quincena(ronda, momento)[:7]
    assert guardado["nuevo"][56] == pytest.approx(100 * math.log(dolar[ultimo] / dolar[t.corre(ultimo, 1)])) and guardado["nuevo"][60] == tasa[ultimo]


# ---------------------------------------------------------------- VAR bayesiano
def test_la_verosimilitud_marginal_es_el_producto_de_los_pronosticos_de_a_uno():
    """Identidad independiente de la fórmula: la probabilidad de la muestra es el producto de las de cada dato según los anteriores."""
    azar = np.random.default_rng(5)
    m, psi = 9, np.array([.7])
    x, omega = np.column_stack([np.ones(m), azar.normal(size=(m, 2))]), np.array([4., .5, .2])
    y = azar.normal(size=(m, 1))
    suma = 0
    for i in range(m):
        # Con i datos, el siguiente sigue una t de Student: se arma con las fórmulas de la regresión bayesiana de una ecuación.
        precision = np.diag(1 / omega) + x[:i].T @ x[:i]
        previa = np.array([0, 1, 0])
        b = np.linalg.solve(precision, previa / omega + x[:i].T @ y[:i, 0])
        s = psi[0] + y[:i, 0] @ y[:i, 0] + previa @ (previa / omega) - b @ precision @ b
        gl = 3 + i
        suma += student.logpdf(y[i, 0], gl, x[i] @ b, math.sqrt(s / gl * (1 + x[i] @ np.linalg.solve(precision, x[i]))))
    assert bvar.verosimilitud(y, x, psi, omega)[0] == pytest.approx(suma, abs=1e-9)


def test_el_var_recupera_sus_coeficientes_y_su_media():
    """Con muchos datos, los hiperparámetros sueltan la previa y quedan los coeficientes con que se generó."""
    azar, b = np.random.default_rng(8), np.array([[.6, .2], [-.1, .8]])
    y = [np.array([.05, .05])]
    for _ in range(3000):
        y.append(np.array([.01, .02]) + b @ y[-1] + .02 * azar.normal(size=2))
    y = np.array(y)
    estimado, hiper = bvar.estima(y, 2)
    assert estimado[1:3].T == pytest.approx(b, abs=.06) and abs(estimado[3:]).max() < .06 and hiper[0] > .1
    assert bvar.sigue(y, estimado, 400)[-1] == pytest.approx(np.linalg.solve(np.eye(2) - b, [.01, .02]), abs=.01)


def test_con_la_previa_apretada_queda_un_paseo_aleatorio():
    azar = np.random.default_rng(2)
    y = azar.normal(size=(60, 2)).cumsum(0) / 50
    ys, xs = bvar.rezagadas(y, 3)
    b = bvar.verosimilitud(ys, xs, np.array([1e-3] * 2), np.concatenate([[1e6], np.full(6, 1e-12)]))[1]
    assert b[1:3] == pytest.approx(np.eye(2), abs=1e-6) and abs(b[3:]).max() < 1e-6


def test_quitar_la_estacionalidad_no_cambia_la_inflacion_de_doce_meses():
    meses = [m for m in DATOS["usdmxn"] if "2016-11" <= m <= "2026-11"]
    q = datos.lee()["inpc"]
    nivel = [(q[f"{m}-q1"] + q[f"{m}-q2"]) / 2 for m in meses]
    x = bvar._sin_estacion(nivel, meses)
    for i in (12, 24, 120):  # años completos
        assert x[-1] - x[-1 - i] == pytest.approx(math.log(nivel[-1] / nivel[-1 - i]))
    assert abs(x[-1] - x[-6] - math.log(nivel[-1] / nivel[-6])) > 1e-4
    g, mes = np.diff(np.log(nivel)), [int(m[5:]) for m in meses[1:]]
    normal = {k: np.mean([v for v, w in zip(g, mes) if w == k]) for k in range(1, 13)}
    assert np.diff(x) - g == pytest.approx([np.mean(list(normal.values())) - normal[w] for w in mes])


# ---------------------------------------------------------------- los tres
@pytest.mark.parametrize("ronda, momento", [("2004-01", "antes"), ("2015-06", "encuesta"), ("2026-12", "encuesta")])
def test_borrar_o_alterar_el_futuro_no_los_cambia(ronda, momento):
    q = rivales.quincena(ronda, momento)
    corta = lambda s, d: {p: v for p, v in d.items() if p <= (q if "-q" in p else q[:7])}
    altera = lambda s, d: {p: v if p <= (q if "-q" in p else q[:7]) else (tuple(2 * x for x in v) if isinstance(v, tuple) else 2 * v) for p, v in d.items()}
    propias = (*rivales.QUINCENALES, *rivales.MENSUALES)
    for f in (factores.mes, factores.siguiente, factores.anual, bvar.anual, bosque.anual):
        original = f(visto(ronda, momento), ronda)
        assert original is not None
        for cambia in (corta, altera):
            otros = DATOS | {s: cambia(s, DATOS[s]) for s in propias}
            assert f(rivales.visto(otros, [], ronda, momento), ronda) == original


def test_sin_un_insumo_no_hay_pronostico():
    d = visto("2026-11", "encuesta")
    sin = lambda s: {k: v for k, v in d.items() if k != s}
    assert factores.anual(sin("q_clases"), "2026-11") is None and bosque.anual(sin("usdmxn"), "2026-11") is None and bvar.anual(sin("mx_tasa_objetivo"), "2026-11") is None
    # Una copia atrasada de las clases o del tipo de cambio tampoco se ofrece.
    atrasada = DATOS | dict(q_clases=dict(list(DATOS["q_clases"].items())[:-3]), usdmxn={p: v for p, v in DATOS["usdmxn"].items() if p < "2026-11"})
    d = rivales.visto(atrasada, [], "2026-11", "encuesta")
    assert "q_clases" not in d and "usdmxn" not in d and "mx_tasa_objetivo" in d
    assert factores.mes(visto("2003-12", "antes"), "2003-12") is None and bvar.anual(visto("2003-12", "antes"), "2003-12") is None
