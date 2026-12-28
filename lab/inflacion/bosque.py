"""Bosque aleatorio para la inflación a 12 meses, como en Medeiros, Vasconcelos, Veiga y Zilberman (2021). La especificación está en README.md."""
import functools, os
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from sklearn.tree import DecisionTreeRegressor

from lab.inflacion import factores, modelos

ARBOLES, HOJA, PARTE, BLOQUE, SEMILLA = 500, 5, 1 / 3, 12, 0
FACTORES, REZAGOS = 4, 4  # rezagos en meses
CAMBIO, TASA = "usdmxn", "mx_tasa_objetivo"
USA = (modelos.GENERAL, *modelos.USA, factores.CLASES, CAMBIO, TASA)


def bosque(x, y, nuevo, arboles=ARBOLES):
    """Pronóstico para el renglón `nuevo`: promedio de árboles, cada uno con una muestra por bloques de observaciones seguidas."""
    x, nuevo, n = x.astype(np.float32), nuevo.astype(np.float32)[None], len(y)
    azar = np.random.default_rng(SEMILLA)
    inicios = azar.integers(0, n - BLOQUE + 1, (arboles, -(-n // BLOQUE)))
    muestras = (inicios[:, :, None] + np.arange(BLOQUE)).reshape(arboles, -1)[:, :n]

    def crece(i):
        arbol = DecisionTreeRegressor(max_features=PARTE, min_samples_leaf=HOJA, random_state=i)
        return arbol.fit(x[muestras[i]], y[muestras[i]], check_input=False).tree_.predict(nuevo)[0, 0]
    partes = np.array_split(np.arange(arboles), os.cpu_count())  # cada procesador lleva su parte; el orden no cambia el promedio
    with ThreadPoolExecutor(len(partes)) as hilos:
        return float(np.mean(np.concatenate(list(hilos.map(lambda parte: [crece(int(i)) for i in parte], partes)))))


def _dos(x):
    """Suma de cada quincena con la anterior."""
    return x[1:] + x[:-1]


@functools.lru_cache(maxsize=4000)
def _pronostica(precios, clases, cambio, tasa, ultima, falta):
    """`precios`: índices del INPC y sus subcomponentes, por quincena. `cambio` y `tasa`: por mes, hasta el de la última quincena.
    `falta`: quincenas entre la última conocida y la primera del mes que sirve de base, cero o una."""
    g, estacion, n = factores.cambios(precios, ultima)
    if not n:
        return None
    x, e, _ = factores.cambios(clases, ultima)
    f = factores.comunes(factores.sin_estacion(x, e, n)[0][-n:], FACTORES)
    todo = np.column_stack([factores.sin_estacion(g, estacion, n)[0][-n:], f])
    # Renglón por quincena: el cambio de los últimos cuatro pares de quincenas.
    pares, corre = _dos(todo), 2 * (REZAGOS - 1)
    pares = np.column_stack([pares[corre - 2 * i:len(pares) - 2 * i] for i in range(REZAGOS)])
    # El mes de cada renglón, contado desde el último: la primera quincena de un mes ya usa el tipo de cambio de ese mes completo.
    atras = np.arange(len(pares) - 1, -1, -1)
    mes = (atras + (0 if ultima.endswith("2") else 1)) // 2
    dolar, tasa = 100 * np.diff(np.log(cambio)), np.array(tasa)
    meses = np.column_stack([v[len(v) - 1 - mes - i] for v in (dolar, tasa) for i in range(REZAGOS)])
    x = np.column_stack([pares, meses])
    # Lo que se pronostica: cuánto sube el índice entre un mes, que son dos quincenas, y el mismo mes del año siguiente.
    nivel = np.log(_dos(np.array(precios)[-n:, 0]))
    y = 100 * (nivel[modelos.CICLO:] - nivel[:-modelos.CICLO])
    # El renglón que conoce hasta la quincena j de la ventana tiene de base el mes que empieza en j, si solo se conoce su primera quincena, o en j + 1.
    y = y[n - len(x) + falta:]
    return float((np.exp(bosque(x[:len(y)], y, x[-1]) / 100) - 1) * 100)


def anual(d, ronda):
    """Inflación anual 12 meses después de la ronda."""
    if not all(s in d for s in USA):
        return None
    ultima = next(reversed(d[modelos.GENERAL]))
    if next(reversed(d[factores.CLASES])) != ultima:
        return None
    meses = [m for m in d[CAMBIO] if m <= ultima[:7]]
    if any(m not in d[TASA] for m in meses):
        return None
    precios = tuple(zip(*(d[s].values() for s in (modelos.GENERAL, *modelos.USA))))
    return _pronostica(precios, tuple(d[factores.CLASES].values()), tuple(d[CAMBIO][m] for m in meses), tuple(d[TASA][m] for m in meses), ultima, 0 if ultima[:7] == ronda else 1)
