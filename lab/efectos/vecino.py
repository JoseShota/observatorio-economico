"""Cuánto pesa Estados Unidos: por cada punto que crece de más en un año, cuántos puntos de más crece México."""
import numpy as np

from . import modelos as m


def _previos(x, cuantos):
    c = np.r_[np.nan, np.diff(x)]
    return [np.r_[np.full(k, np.nan), c[:-k]] for k in range(1, cuantos + 1)]


def peso(d, mexico, eua, desde, ventana, rezagos, sin):
    """`ventana` es cuántos periodos tiene un año y `sin`, de cuándo a cuándo no puede tocar."""
    ps = m.periodos(desde, max(set(d[mexico]) & set(d[eua])))
    y, x = (100 * np.log(m.columna(d[k], ps)) for k in (mexico, eua))
    fuera = np.array([bool(sin) and sin[0] <= p <= sin[1] for p in ps])
    b, error, n, fuerza = m.proyeccion(y, x, ventana - 1, np.column_stack(_previos(y, rezagos) + _previos(x, rezagos)), fuera)
    return dict(centro=b, banda=[b - 1.645 * error, b + 1.645 * error], n=n, fuerza=fuerza, desde=desde, hasta=ps[-1])


PANDEMIA = ("2020-Q1", "2021-Q2")


def todo(d):
    return dict(central=peso(d, "pib", "pib_eua", "1995-Q4", 4, 2, PANDEMIA), variantes=dict(
        con_pandemia=peso(d, "pib", "pib_eua", "1995-Q4", 4, 2, None), desde_2008=peso(d, "pib", "pib_eua", "2008-Q1", 4, 2, PANDEMIA),
        mensual=peso(d, "igae", "industria_eua", "1995-12", 12, 3, ("2020-03", "2021-06"))))
