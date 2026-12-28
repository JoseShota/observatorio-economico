"""VAR bayesiano con previas jerárquicas, como en Giannone, Lenza y Primiceri (2015). La especificación está en README.md.

    y(t) = c + B1·y(t−1) + … + Bp·y(t−p) + error

La previa de Minnesota parte de que cada serie es un paseo aleatorio. λ dice cuánto se aprieta; μ y δ, cuánto pesan las previas de suma de
coeficientes y de observación inicial; ψ, la varianza de cada error. Los escoge la verosimilitud marginal más sus propias previas.
"""
import functools

import numpy as np
from scipy import optimize
from scipy.special import gammaln

from lab.inflacion import modelos

REZAGOS, MESES, INICIO = 12, 120, "2000-12"  # el primer cambio mensual es el de enero de 2001
SUBYACENTE, CAMBIO, TASA = "q_subyacente", "usdmxn", "mx_tasa_objetivo"
USA = (modelos.GENERAL, *modelos.USA, SUBYACENTE, CAMBIO, TASA)
MODA, DESVIACION = np.array([.2, 1, 1]), np.array([.4, 1, 1])  # de las previas gamma de λ, μ y δ
ESCALA = .02 ** 2  # de la previa gamma inversa de ψ, con los datos en logaritmos anualizados
_theta = (np.sqrt(MODA ** 2 + 4 * DESVIACION ** 2) - MODA) / 2


def rezagadas(y, p):
    """(Y, X): cada renglón de X tiene la constante y los p rezagos de todas las series."""
    return y[p:], np.column_stack([np.ones(len(y) - p), *(y[p - i:len(y) - i] for i in range(1, p + 1))])


def _logdet(a):
    signo, tamano = np.linalg.slogdet(a)
    return tamano + np.log(signo)  # con números reales el signo es uno; con complejos lleva la derivada


def verosimilitud(y, x, psi, omega):
    """(logaritmo de la verosimilitud marginal, coeficientes más probables) con previa normal e inversa de Wishart.
    `omega` es la varianza previa de cada coeficiente; la media previa es un paseo aleatorio."""
    m, n = y.shape
    d, previa = n + 2, np.zeros((x.shape[1], n))
    previa[1:n + 1] = np.eye(n)
    a = x.T @ x + np.diag(1 / omega)
    b = np.linalg.solve(a, x.T @ y + previa / omega[:, None])
    e, dif = y - x @ b, b - previa
    s = np.diag(psi) + e.T @ e + dif.T @ (dif / omega[:, None])
    i = np.arange(n)
    return (-n * m / 2 * np.log(np.pi) + (gammaln((m + d - i) / 2) - gammaln((d - i) / 2)).sum() + d / 2 * np.log(psi).sum()
            - n / 2 * (np.log(omega).sum() + _logdet(a)) - (m + d) / 2 * _logdet(s)), b


def artificiales(inicio, mu, delta, p):
    """Las observaciones que agregan las previas de suma de coeficientes y de observación inicial. `inicio` es el promedio de los primeros p datos."""
    n = len(inicio)
    suma, primera = np.diag(inicio / mu), inicio[None] / delta
    return (np.vstack([suma, primera]),
            np.vstack([np.column_stack([np.zeros(n), *[suma] * p]), np.column_stack([[1 / delta], *[primera] * p])]))


def estima(y, p=REZAGOS):
    """Coeficientes del VAR, con los hiperparámetros que hacen más probables a los datos."""
    ys, xs = rezagadas(y, p)
    n, inicio, lejania = y.shape[1], y[:p].mean(0), np.repeat(np.arange(1, p + 1), y.shape[1])
    # Varianza de un modelo de un rezago por serie: solo sirve de punto de partida y para fijar los límites de ψ.
    base = np.array([np.var(v[1:] - np.polyval(np.polyfit(v[:-1], v[1:], 1), v[:-1])) for v in y.T])

    def evalua(log):
        lam, mu, delta, psi = *np.exp(log[:3]), np.exp(log[3:])
        omega = np.concatenate([[1e6], lam ** 2 / (lejania ** 2 * np.tile(psi, p))])
        ya, xa = artificiales(inicio, mu, delta, p)
        todo, b = verosimilitud(np.vstack([ya, ys]), np.vstack([xa, xs]), psi, omega)
        h = np.exp(log[:3])
        previas = (MODA / _theta * np.log(h) - h / _theta).sum() - ((ESCALA + 1) * np.log(psi) + ESCALA / psi).sum()
        return -(todo - verosimilitud(ya, xa, psi, omega)[0] + previas), b

    def con_gradiente(log):
        """Derivadas por paso complejo, exactas a la precisión de la máquina: así el máximo no depende del procesador en que se busque."""
        v = np.array([evalua(log + 1e-30j * e)[0] for e in np.eye(len(log))])
        return v[0].real, v.imag / 1e-30

    limites = [(np.log(1e-4), np.log(5)), *[(np.log(1e-4), np.log(50))] * 2, *((np.log(v / 100), np.log(v * 100)) for v in base)]
    r = optimize.minimize(con_gradiente, np.log([*MODA, *base]), jac=True, method="L-BFGS-B", bounds=limites, options=dict(ftol=1e-15, gtol=1e-7))
    return evalua(r.x)[1], np.exp(r.x)


def sigue(y, b, pasos):
    """El camino de todas las series si no hay más sorpresas."""
    p, y = (len(b) - 1) // y.shape[1], list(y)
    for _ in range(pasos):
        y.append(np.concatenate([[1], *y[:-p - 1:-1]]) @ b)
    return np.array(y)


def _sin_estacion(indice, meses):
    """Logaritmo del índice mensual con el cambio normal de cada mes del año repartido por igual. En 12 meses el reparto no quita ni pone nada."""
    g, mes = np.diff(np.log(indice)), np.array([int(m[5:]) - 1 for m in meses[1:]])
    normal = np.bincount(mes, g, 12) / np.bincount(mes, minlength=12)
    return np.concatenate([[0], np.cumsum(g - normal[mes] + normal.mean())])


@functools.lru_cache(maxsize=4000)
def _pronostica(general, subyacente, cambio, tasa, meses, pasos):
    y = np.column_stack([12 * _sin_estacion(general, meses), 12 * _sin_estacion(subyacente, meses), 12 * np.log(cambio), np.array(tasa) / 100])
    x = sigue(y, estima(y)[0], pasos)[:, 0] / 12
    return float((np.exp(x[-1] - x[-13]) - 1) * 100)


def anual(d, ronda):
    """Inflación anual 12 meses después de la ronda."""
    if not all(s in d for s in USA):
        return None
    ultima = next(reversed(d[modelos.GENERAL]))
    hasta = ultima[:7]  # el último mes con tipo de cambio y tasa conocidos: el de la última quincena
    # Si de ese mes solo se conoce la primera quincena, la segunda se completa con los modelos que ya la usan.
    general, subyacente = modelos.sumado(d, ronda), modelos.proyecta(d[SUBYACENTE], ronda)
    meses = [m for m in d[CAMBIO] if INICIO <= m <= hasta][-(MESES + REZAGOS):]
    if not general or not subyacente or not modelos.ventana(ultima, len(d[modelos.GENERAL]) - 1) or any(m not in d[TASA] for m in meses):
        return None
    nivel = lambda x: tuple((x[f"{m}-q1"] + x[f"{m}-q2"]) / 2 for m in meses)
    pasos = 12 if hasta == ronda else 13
    return _pronostica(nivel(general), nivel(subyacente), tuple(d[CAMBIO][m] for m in meses), tuple(d[TASA][m] for m in meses), tuple(meses), pasos)
