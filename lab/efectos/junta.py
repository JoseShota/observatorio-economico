"""Cómo reacciona Banxico: su tasa se explica con la de antes, la inflación, la holgura y la tasa de la Reserva Federal."""
import numpy as np

from app import transforma as t

from . import modelos as m
from .dolar import ULTIMA, holgura

SORTEOS = 5000


def trimestral(d, como):
    """{trimestre: promedio o cierre}, solo de los trimestres con sus tres meses."""
    g = {}
    for p, v in sorted(d.items()):
        g.setdefault(f"{p[:4]}-Q{(int(p[5:7]) + 2) // 3}", []).append(v)
    return {q: float(np.mean(v)) if como == "promedio" else v[-1] for q, v in g.items() if len(v) == 3}


def regla(d, inflacion="subyacente", hasta="9999"):
    h = trimestral(holgura(d["holgura"], ULTIMA)[0], "promedio")
    tasa, fed = trimestral(d["objetivo"], "cierre"), trimestral(d["fed"], "cierre")
    precio = trimestral(d["esperada"] if inflacion == "esperada" else t.variacion(d[inflacion], 12), "promedio")
    qs = [q for q in tasa if q <= hasta and t.corre(q, 1) in tasa and q in h and q in precio and q in fed]
    X = np.array([[1, tasa[t.corre(q, 1)], precio[q], h[q], fed[q]] for q in qs])
    y = np.array([tasa[q] for q in qs])
    b, V = m.regresion(y, X, 4)
    B = np.random.default_rng(3).multivariate_normal(b, V, SORTEOS)
    un_ano = lambda b, k: b[..., k] * sum(b[..., 1] ** i for i in range(4))
    largo = lambda b, k: b[..., k] / (1 - b[..., 1])
    r = lambda f, k: dict(centro=float(f(b, k)), banda=[float(v) for v in m.banda(f(B, k))])
    return dict(n=len(qs), desde=qs[0], hasta=qs[-1], persistencia=float(b[1]), ajuste=float(np.std(y - X @ b)),
                inflacion=dict(un_ano=r(un_ano, 2), largo=r(largo, 2)), holgura=dict(un_ano=r(un_ano, 3)), fed=dict(un_ano=r(un_ano, 4), largo=r(largo, 4)))


def todo(d):
    return dict(central=regla(d), variantes=dict(esperada=regla(d, "esperada"), hasta_2019=regla(d, hasta="2019-Q4")))
