"""Del dólar a los precios: el modelo de coeficientes fijos de Banxico, primero con sus muestras y después con la nuestra."""
import numpy as np

from app import transforma as t

from . import modelos as m

INDICES = ("general", "subyacente", "no_subyacente")
MUESTRAS = {"2019-12": None, "2024-05": "2024-T2"}  # hasta cuándo, y la edición de la holgura que se empalma con la de 2021
ULTIMA = "2026-T3"
HORIZONTE = 48
CIERRE = ("2020-03", "2021-02")  # lo que quita la variante sin pandemia


def holgura(ediciones, nueva):
    """La edición nueva completa, y antes la de 2021 llevada a su escala. Devuelve la serie y la correlación en los meses que comparten."""
    vieja = ediciones["2021-T3"]
    if nueva is None:
        return vieja, None
    reciente = ediciones[nueva]
    comunes = sorted(set(vieja) & set(reciente))
    x, y = (np.array([e[p] for p in comunes]) for e in (vieja, reciente))
    pendiente, base = np.polyfit(x, y, 1)
    return {p: base + pendiente * v for p, v in vieja.items() if p < min(reciente)} | reciente, float(np.corrcoef(x, y)[0, 1])


def matrices(d, indice, hasta, edicion):
    h, r = holgura(d["holgura"], edicion)
    ps = m.periodos("2007-01", min(hasta, max(h)))
    anual = lambda k: m.columna(t.variacion(d[k], 12), ps)
    Y = np.column_stack([m.columna(h, ps), m.columna(d["cetes"], ps), anual("dolar"), anual(indice)])
    X = np.column_stack([anual("industria_eua"), anual("precios_eua"), m.columna(d["fondos"], ps), anual("materias")])
    return ps, Y, X, r


def traspaso(d, indice, hasta, edicion, sin_cierre=False, constante=False, sumas=True, **k):
    """Sin constante y con las sumas corridas, que es como sale la tabla de Banxico (README.md, cambio del 2 de enero de 2027)."""
    ps, Y, X, r = matrices(d, indice, hasta, edicion)
    fuera = np.array([sin_cierre and CIERRE[0] <= p <= CIERRE[1] for p in ps])
    p, n, centro, sorteos = m.var(Y, X, HORIZONTE, 2, fuera, constante=constante, **k)
    e = m.elasticidad(centro[:, 3], centro[:, 2], sumas)
    return dict(rezagos=p, meses=n, hasta=ps[-1], centro=e, banda=m.banda(m.elasticidad(sorteos[:, :, 3], sorteos[:, :, 2], sumas)) if len(sorteos) else None, empalme=r)


def otra_manera(d, indice, hasta, edicion):
    """La variante con proyecciones locales: doce meses de precios contra doce meses de dólar, en 100 por logaritmo."""
    h, _ = holgura(d["holgura"], edicion)
    ps = m.periodos("2007-01", min(hasta, max(h)))
    nivel = lambda k: 100 * np.log(m.columna(d[k], ps))
    previo = lambda x, k: np.r_[np.full(k, np.nan), x[:-k]]
    y, x = nivel(indice), nivel("dolar")
    cambios = [np.r_[np.nan, np.diff(v)] for v in (y, x, m.columna(h, ps))]
    X = matrices(d, indice, hasta, edicion)[2]
    return m.proyeccion(y, x, 11, np.column_stack([previo(c, k) for c in cambios for k in (1, 2)] + [X]), np.zeros(len(ps), bool))
