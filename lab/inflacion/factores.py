"""Pronóstico con factores comunes: lo que se mueve junto en 70 clases de productos del INPC, como en Ibarra (Banco de México, 2010-01).

Cada quincena futura tiene su propia regresión del cambio del INPC contra sus rezagos y los factores de hoy. La especificación está en README.md.
"""
import functools, itertools

import numpy as np

from lab.inflacion import modelos

MAXIMO, RECORTE = 3, 6
CLASES = "q_clases"
USA = (modelos.GENERAL, CLASES)


def cambios(indices, ultima):
    """(cambio quincenal en logaritmos y por cien, quincena del año de cada uno, tamaño de la ventana). `indices` puede traer varias columnas."""
    g = 100 * np.diff(np.log(np.array(indices)), axis=0)
    fin = modelos.lugar(ultima)
    return g, (fin - np.arange(len(g) - 1, -1, -1)) % modelos.CICLO, modelos.ventana(ultima, len(g))


def sin_estacion(g, estacion, n):
    """(cambios menos lo normal de su quincena del año, lo normal), medido en las últimas `n` quincenas."""
    normal = np.zeros((modelos.CICLO, *g.shape[1:]))
    np.add.at(normal, estacion[-n:], g[-n:])
    cuantas = np.bincount(estacion[-n:], minlength=modelos.CICLO)
    normal /= cuantas.reshape(-1, *[1] * (g.ndim - 1))
    return g - normal[estacion], normal


def comunes(x, k):
    """Los `k` primeros componentes principales de las columnas de `x`, con varianza uno."""
    bajo, centro, alto = np.percentile(x, (25, 50, 75), axis=0)
    tope = np.where(alto > bajo, RECORTE * (alto - bajo), np.inf)
    x = np.clip(x, centro - tope, centro + tope)
    x = (x - x.mean(0)) / np.where(x.std(0) > 1e-12, x.std(0), np.inf)
    _, _, v = np.linalg.svd(x, full_matrices=False)
    v = v[:k] * np.sign(v[np.arange(k), np.abs(v[:k]).argmax(1)])[:, None]  # el signo de un factor es arbitrario: se fija para que el cálculo se repita igual
    f = x @ v.T
    return f / f.std(0)


def directo(z, factores, pasos):
    """Pronóstico de z a 1, 2… `pasos` quincenas. `factores` cubre las últimas quincenas de z. En cada plazo el BIC escoge rezagos y factores."""
    n, k, p = len(factores), factores.shape[1], modelos.REZAGOS
    x = np.column_stack([*(z[len(z) - n - i:len(z) - i] for i in range(p)), factores])
    z = z[-n:]
    usa = np.array([[i < a for i in range(p)] + [i < b for i in range(k)] for a, b in itertools.product(range(p + 1), range(k + 1))])
    fijo = np.einsum("ij,jl->ijl", ~usa, np.eye(p + k))  # un regresor que no entra se cambia por una ecuación que lo deja en cero
    salida = []
    for h in range(1, pasos + 1):
        a, y, m = x[:n - h], z[h:], n - h
        ma, my = a.mean(0), y.mean()
        a, y = a - ma, y - my
        c, b = a.T @ a, a.T @ y
        coef = np.linalg.solve(c * usa[:, :, None] * usa[:, None, :] + fijo, (b * usa)[:, :, None])[:, :, 0]
        residuo = np.maximum(y @ y - coef @ b, 1e-12)
        mejor = np.argmin(m * np.log(residuo / m) + (1 + usa.sum(1)) * np.log(m))
        salida.append(my + coef[mejor] @ (x[-1] - ma))
    return np.array(salida)


@functools.lru_cache(maxsize=4000)
def _camino(general, clases, ultima, pasos):
    """Las `pasos` quincenas que siguen del INPC, o None si no hay historia suficiente."""
    g, estacion, n = cambios(general, ultima)
    if not n:
        return None
    z, normal = sin_estacion(g, estacion, n)
    x, e, _ = cambios(clases, ultima)
    f = comunes(sin_estacion(x, e, n)[0][-n:], MAXIMO)
    futuro = (modelos.lugar(ultima) + np.arange(1, pasos + 1)) % modelos.CICLO
    return [float(v) for v in general[-1] * np.exp(np.cumsum(directo(z, f, pasos) + normal[futuro]) / 100)]


def camino(d, ronda):
    if not all(s in d for s in USA) or next(reversed(d[CLASES])) != next(reversed(d[modelos.GENERAL])):
        return None
    return modelos.extiende(d[modelos.GENERAL], ronda, lambda ultima, pasos: _camino(tuple(d[modelos.GENERAL].values()), tuple(d[CLASES].values()), ultima, pasos))


mes, siguiente, anual = modelos.competidor(camino, 0, 1), modelos.competidor(camino, 1, 1), modelos.competidor(camino, 12, 12)
