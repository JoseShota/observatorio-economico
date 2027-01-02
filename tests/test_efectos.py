"""Cuánto pega cada cosa: la réplica de Banxico, las cuentas y la página.

datos/banxico_traspaso.json es copia textual de la tabla de Banxico. Las cifras de PUBLICADO están copiadas a mano del texto y las gráficas de sus recuadros.
"""
import copy, datetime as dt, json
from pathlib import Path

import numpy as np
import pytest

from app import carta, efectos, panel as p
from lab.efectos import __main__ as motor, datos, dolar, inversion, junta, modelos as m, vecino

INSUMOS, TABLA, HECHO = (json.loads(x.read_text()) for x in (datos.SALIDA, datos.TRASPASO, datos.SALIDA.parent / "efectos.json"))
PANEL = json.loads((Path(__file__).parent / "panel_2026-12-28.json").read_text())
# Elasticidad a 12 meses: «a los 12 meses, un traspaso de 5 puntos base a la inflación general y de 7 a la subyacente», y 7 y 6 con la muestra hasta 2019.
PUBLICADO = {"2024-05": dict(general=.05, subyacente=.07), "2019-12": dict(general=.07, subyacente=.06)}


# ---------------------------------------------------------------- contra lo publicado
def test_la_tabla_guardada_es_la_de_banxico():
    assert {k: {i: TABLA[k][i][12][1] for i in v} for k, v in PUBLICADO.items()} == PUBLICADO
    assert all(len(c) == 49 and all(a <= b <= d for a, b, d in c) for k in PUBLICADO for c in TABLA[k].values())


@pytest.mark.parametrize("hasta", PUBLICADO)
def test_con_los_datos_de_banxico_sale_lo_mismo_que_a_banxico(hasta):
    """Las dos condiciones que se fijaron antes de estimar (lab/efectos/README.md)."""
    for i in dolar.INDICES:
        c = dolar.traspaso(INSUMOS, i, hasta, dolar.MUESTRAS[hasta], sorteos=0)["centro"]
        x = motor.parecido(c, TABLA[hasta][i])
        assert x["dentro"] >= motor.DENTRO and (i == "no_subyacente" or abs(c[12] - PUBLICADO[hasta][i]) <= motor.CERCA), (hasta, i, x)


def test_estados_unidos_pesa_parecido_a_lo_que_dice_banxico():
    """Recuadro 5 del informe de julio a septiembre de 2022: a los 12 meses, 0.24 puntos en México por 0.18 allá."""
    x, (us, mx) = HECHO["eua"]["central"], efectos.PUBLICADO["eua"]
    assert x["banda"][0] < mx / us < x["banda"][1]


def test_lo_guardado_se_repite():
    """Con los mismos insumos salen las mismas cifras. Los sorteos, que tardan, no se repiten aquí."""
    D = HECHO["dolar"]
    for i in dolar.INDICES:
        assert np.allclose(dolar.traspaso(INSUMOS, i, D["hasta"], dolar.ULTIMA, sorteos=0)["centro"], D["indices"][i]["centro"], atol=1e-4)
    assert all(x["dentro"] >= .9 for v in D["replica"]["muestras"].values() for x in v.values()) and D["replica"]["cumple"] is True
    assert vecino.todo(INSUMOS)["central"]["centro"] == pytest.approx(HECHO["eua"]["central"]["centro"], abs=1e-4)
    assert junta.regla(INSUMOS)["inflacion"]["un_ano"]["centro"] == pytest.approx(HECHO["banxico"]["central"]["inflacion"]["un_ano"]["centro"], abs=1e-4)
    assert np.allclose(inversion.freno(INSUMOS, sorteos=0)["centro"], HECHO["inversion"]["central"]["centro"], atol=1e-4)
    for x in (*D["indices"].values(), HECHO["inversion"]["central"]):
        assert all(a <= b <= c for a, b, c in list(zip(x["banda"][0], x["centro"], x["banda"][1]))[1:])


# ---------------------------------------------------------------- las cuentas
def _proceso(T=4000):
    """Un sistema de dos variables con coeficientes conocidos. Es una prueba de la cuenta: no es un dato de nada."""
    azar, A, c, L = np.random.default_rng(5), np.array([[.6, .2], [0, .8]]), np.array([1., -.5]), np.array([[1, 0], [.5, 1]])
    Y, X = np.zeros((T, 2)), azar.normal(size=(T, 1))
    for i in range(1, T):
        Y[i] = c + A @ Y[i - 1] + X[i] * .7 + L @ azar.normal(size=2)
    return Y, X, A


def test_el_var_recupera_un_sistema_conocido():
    Y, X, A = _proceso()
    pasos, n, r, s = m.var(Y, X, 6, 0, sorteos=20)
    assert pasos == 1 and n == len(Y) - 1 and s.shape == (20, 7, 2)
    assert np.allclose(r[0], [1, .5], atol=.05) and np.allclose(r[3], np.linalg.matrix_power(A, 3) @ [1, .5], atol=.06)
    assert np.allclose(m.var(Y, X, 6, 1, orden=True, sorteos=0)[2][0], [0, 1], atol=1e-9)  # en el orden de Cholesky, la segunda no mueve a la primera el mismo mes


def test_lo_que_no_se_ajusta_se_queda_como_se_observo():
    Y, X, _ = _proceso(300)
    fuera = np.zeros(300, bool)
    fuera[100:110] = True
    Y[200] = np.nan
    assert m.var(Y, X, 2, 0, fuera, p=1, sorteos=0)[1] == 299 - 10 - 2  # diez apagadas, la que falta y la que la necesita de rezago


def test_el_nivel_suma_las_variaciones_de_cada_doce_meses():
    assert list(m.nivel(np.ones(25))[[0, 11, 12, 24]]) == [1, 1, 2, 3]
    assert np.allclose(m.elasticidad(np.full(20, .5), np.ones(20), True), .5) and np.allclose(m.elasticidad(np.full(20, .5), np.ones(20)), .5)


def test_los_errores_de_newey_y_west():
    """Sin rezagos son los de White, y con instrumentos iguales a las variables son mínimos cuadrados."""
    azar = np.random.default_rng(2)
    X = np.column_stack([np.ones(200), azar.normal(size=200)])
    y = X @ [1, 2] + azar.normal(size=200)
    b, V = m.regresion(y, X, 0)
    e, M = y - X @ b, np.linalg.inv(X.T @ X)
    assert np.allclose(V, M @ (X.T * e ** 2 @ X) @ M * 200 / 198) and np.allclose(m.regresion(y, X, 3, X)[0], b)


def test_el_empalme_de_la_holgura_conserva_la_edicion_nueva():
    h, r = dolar.holgura(INSUMOS["holgura"], "2026-T3")
    assert h["2026-08"] == INSUMOS["holgura"]["2026-T3"]["2026-08"] and min(h) == "2007-01" and r > .95
    assert dolar.holgura(INSUMOS["holgura"], None) == (INSUMOS["holgura"]["2021-T3"], None)


# ---------------------------------------------------------------- los lectores
def test_un_hueco_no_pasa_salvo_el_que_dejo_la_fuente():
    assert "2025-10" not in INSUMOS["precios_eua"]
    datos.revisa(INSUMOS)
    for cambia in (lambda d: d["cetes"].pop("2015-06"), lambda d: d["precios_eua"].update({"2025-10": 324.5}), lambda d: d["igae"].update({"2015-06": float("nan")})):
        d = copy.deepcopy(INSUMOS)
        cambia(d)
        with pytest.raises(datos.NoCuadra):
            datos.revisa(d)


def test_lee_la_holgura_y_avisa_si_cambia_la_tabla():
    fila = lambda *c: "<tr>" + "".join(f"<td>{x}</td>" for x in c) + "</tr>"
    bien = fila("Años", "Meses", "Indicador Mensual", "Consumo") + fila("2026", "Julio", "-0.736", "1") + fila("2026", "Agosto", "-0.595", "1")
    assert datos.lee_holgura(bien) == {"2026-07": -.736, "2026-08": -.595}
    with pytest.raises(datos.NoCuadra):
        datos.lee_holgura(bien.replace("Indicador Mensual", "Consumo"))
    with pytest.raises(datos.NoCuadra):
        datos.lee_traspaso(bien)
    assert datos.lee_industria('"B50001: Total index"\n"B50001"        2026     100.3329  101.0208\n') == {"2026-01": 100.3329, "2026-02": 101.0208}


# ---------------------------------------------------------------- la página
def x(centro, a, b):
    return dict(centro=centro, banda=[a, b])


def test_los_titulos_siguen_sus_reglas():
    E = dict(general=x(.67, .2, 1.3), pib=x(-1.14, -1.5, -.8))
    N = efectos.N
    assert efectos.titulo(16, -1, E) == f"Si el dólar se queda 16{N}% más caro, sumaría 0.7 puntos a la inflación en un año"
    assert efectos.titulo(-10, 0, dict(general=x(-1, -2, -.1))) == f"Si el dólar se queda 10{N}% más barato, restaría 1 punto a la inflación en un año"
    assert "no se distingue" in efectos.titulo(16, 0, dict(general=x(.67, -.2, 1.3))) and "casi no se movería" in efectos.titulo(1, 0, dict(general=x(.04, .01, .08)))
    assert efectos.titulo(0, -1, E) == "Si Estados Unidos crece 1 punto menos, México crecería 1.1 puntos menos"
    assert "no se distingue" in efectos.titulo(0, 1, dict(pib=x(1, -1, 3))) and efectos.titulo(0, 0, {}).startswith("Mueve")


def test_el_titulo_de_las_otras_maneras():
    si, no = x(.04, .01, .08), x(.01, -.02, .04)
    V = dict.fromkeys(efectos.OTRAS, si)
    assert efectos.titulo_otras(V) == "Con otras maneras de medirlo va de 0.4 a 0.4 puntos"
    assert efectos.titulo_otras(V | dict(otra_manera=no)) == "Con otro método, el efecto no se distingue de cero"
    assert efectos.titulo_otras(V | dict(otra_manera=no, constante=no)).startswith("En 2 de las 4")
    assert efectos.titulo_inversion(no) == "No se distingue que la incertidumbre frene a la inversión" and "frena" in efectos.titulo_inversion(x(-1, -2, -.5))


def test_el_escenario_multiplica_y_ordena_el_margen():
    a, b = efectos.escenario(10, 1), efectos.escenario(-10, -1)
    for k in a:
        assert a[k]["centro"] == pytest.approx(-b[k]["centro"]) and a[k]["banda"] == pytest.approx([-v for v in reversed(b[k]["banda"])]) and b[k]["banda"][0] <= b[k]["centro"] <= b[k]["banda"][1]
    assert a["general"]["centro"] == pytest.approx(10 * HECHO["dolar"]["indices"]["general"]["centro"][12])
    assert a["tasa"]["centro"] == pytest.approx(a["subyacente"]["centro"] * HECHO["banxico"]["central"]["inflacion"]["un_ano"]["centro"])


def test_la_pagina_avisa_lo_que_no_se_ha_visto_y_no_usa_el_verde():
    lejos, cerca = efectos.pagina(PANEL, dict(dolar="40")), efectos.pagina(PANEL, dict(dolar="10"))
    assert "lo más que ha subido el dólar" in lejos and "lo más que ha" not in cerca
    assert 'class="u0"' not in cerca and "no se distingue de cero" in cerca  # el verde es para el último dato, y esto es una estimación
    nada = efectos.pagina(PANEL, dict(dolar="0", eua="0"))
    assert "Qué cambiaría en un año" not in nada and "<svg viewBox=\"0 0 100 100\"" not in nada


def test_la_carta_dice_cuanto_llega_desde_que_se_estimo(monkeypatch):
    """Una Carta anterior a la estimación no la lleva, porque ese día no se sabía, y una con el margen pegado al cero tampoco."""
    def dice(hecho, abajo=None):
        d = copy.deepcopy(HECHO) | dict(hecho=hecho)
        if abajo is not None:
            d["dolar"]["indices"]["general"]["banda"][0][12] = abajo
        monkeypatch.setattr(efectos, "guardado", lambda: d)
        x = carta.arma(PANEL, dt.date(2026, 12, 28))
        return [carta.llano(f["texto"]) for q in x["partes"] if q["id"] == "dolar" for f in q["frases"] if "suma en promedio" in f["texto"]], [o for o in x["omitidas"] if "efecto" in o or "traspaso" in o]
    assert dice("2026-12-28") == (["Desde 2007, cuando el dólar se encarece un diez por ciento, la inflación suma en promedio 0.4 puntos en un año, con un margen de 0.1 a 0.8."], [])
    assert dice("2026-12-29") == ([], []) and dice("2026-12-28", -.01) == ([], [])
    monkeypatch.undo()
    c = HECHO["dolar"]["indices"]["general"]
    assert [carta.valor(f"efecto dolar {k}", {}) for k in ("centro", "abajo", "arriba")] == pytest.approx([10 * c["centro"][12], 10 * c["banda"][0][12], 10 * c["banda"][1][12]])
    assert "estimación propia" in carta.describe("efecto dolar centro", {})
