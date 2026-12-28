"""Los modelos propios de inflación. La especificación y sus razones están en lab/inflacion/README.md; se fijó antes de ver resultados.

    g(t) = d(quincena del año) + f1·g(t−1) + … + fp·g(t−p) + error,   con g = 100·cambio del logaritmo del índice

Cada función pública es un competidor de lab/rivales.py: recibe lo que se sabía en el corte y el mes de la ronda.
"""
import functools

import numpy as np

from app import transforma as t
from lab.inflacion import datos

REZAGOS, CICLO, VENTANA, MINIMO, INICIO = 6, 24, 240, 72, "2001-01-q1"
GENERAL = f"q_{datos.GENERAL}"
USA = tuple(f"q_{c}" for c in datos.COMPONENTES)


def estima(g, estacion, n):
    """Mínimos cuadrados con las últimas `n` quincenas de `g`: (24 constantes, coeficientes de los rezagos).
    El número de rezagos es el de menor BIC. Las observaciones previas a la muestra solo sirven como rezagos."""
    y = np.column_stack([g[len(g) - n - i:len(g) - i] for i in range(REZAGOS + 1)])  # la primera columna es g(t); las demás, sus rezagos
    s = estacion[len(g) - n:]
    medias = np.zeros((CICLO, REZAGOS + 1))
    np.add.at(medias, s, y)
    medias /= np.bincount(s, minlength=CICLO)[:, None]
    x = y - medias[s]  # quitar la media de cada quincena del año equivale a incluir las 24 constantes
    c = x.T @ x
    mejor = None
    for p in range(REZAGOS + 1):
        f = np.linalg.lstsq(c[1:p + 1, 1:p + 1], c[1:p + 1, 0], rcond=None)[0] if p else np.zeros(0)
        residuo = max(c[0, 0] - c[0, 1:p + 1] @ f, 1e-12)
        bic = n * np.log(residuo / n) + (CICLO + p) * np.log(n)
        if mejor is None or bic < mejor[0] - 1e-9:
            mejor = bic, f
    f = mejor[1]
    return medias[:, 0] - medias[:, 1:len(f) + 1] @ f, f


@functools.lru_cache(maxsize=40_000)
def _camino(valores, ultima, pasos):
    """Las `pasos` quincenas que siguen a un índice que termina en `ultima`. Devuelve None si no hay historia suficiente."""
    g = 100 * np.diff(np.log(valores))
    fin = (int(ultima[5:7]) - 1) * 2 + int(ultima[-1]) - 1
    estacion = (fin - np.arange(len(g) - 1, -1, -1)) % CICLO
    desde = (int(ultima[:4]) - int(INICIO[:4])) * CICLO + fin + 1  # quincenas entre INICIO y la última
    n = min(VENTANA, desde, len(g) - REZAGOS)
    if n < MINIMO:
        return None
    d, f = estima(g, estacion, n)
    g, nivel, camino = list(g[-REZAGOS:]), np.log(valores[-1]), []
    for h in range(1, pasos + 1):
        g.append(d[(fin + h) % CICLO] + sum(a * g[-1 - i] for i, a in enumerate(f)))
        nivel += g[-1] / 100
        camino.append(float(np.exp(nivel)))
    return camino


def proyecta(indice, hasta):
    """El índice conocido, en orden y sin huecos, más su pronóstico, quincena por quincena, hasta `hasta`."""
    ultima = next(reversed(indice))
    nuevas = []
    while (nuevas or [ultima])[-1] < hasta:
        nuevas.append(t.corre((nuevas or [ultima])[-1], -1))
    camino = _camino(tuple(indice.values()), ultima, len(nuevas))
    return camino and indice | dict(zip(nuevas, camino))


def _tasa(indice, mes, meses):
    """Variación en `meses` meses del índice mensual, que es el promedio de sus dos quincenas."""
    nivel = lambda m: (indice[f"{m}-q1"] + indice[f"{m}-q2"]) / 2
    return (nivel(mes) / nivel(t.corre(mes, meses)) - 1) * 100


def _general(d, ronda):
    return GENERAL in d and proyecta(d[GENERAL], f"{t.corre(ronda, -12)}-q2")


def _sumado(d, ronda):
    """El INPC que sale de pronosticar cada subcomponente. Se enlaza con el último INPC conocido."""
    if not all(s in d for s in (GENERAL, *USA)):
        return None
    caminos = {s[2:]: proyecta(d[s], f"{t.corre(ronda, -12)}-q2") for s in USA}
    if not all(caminos.values()):
        return None
    q, ultima = d[GENERAL], max(d[GENERAL])
    empalme = datos.canasta_en(ultima)
    base = q[ultima] / datos.suma(caminos, ultima, empalme)
    return q | {p: base * datos.suma(caminos, p, empalme) for p in caminos[datos.COMPONENTES[0]] if p > ultima}


def _competidor(camino, adelante, meses):
    def calcula(d, ronda):
        x = camino(d, ronda)
        return _tasa(x, t.corre(ronda, -adelante), meses) if x else None
    return calcula


estacional_mes, estacional_12m = _competidor(_general, 0, 1), _competidor(_general, 12, 12)
componentes_mes, componentes_12m = _competidor(_sumado, 0, 1), _competidor(_sumado, 12, 12)


def promedio(*modelos):
    """Promedio simple. Si a uno le falta un dato no hay promedio: sería otro pronóstico con el mismo nombre."""
    def calcula(d, ronda):
        v = [m(d, ronda) for m in modelos]
        return None if None in v else sum(v) / len(v)
    return calcula
