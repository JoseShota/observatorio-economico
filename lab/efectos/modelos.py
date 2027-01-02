"""Las cuentas: vector autorregresivo con variables de fuera, impulso-respuesta, proyecciones locales y errores de Newey y West. Solo numpy."""
import numpy as np

from app import transforma as t

SORTEOS, CONFIANZA = 1000, (5, 95)


def periodos(desde, hasta):
    d = [desde]
    while d[-1] < hasta:
        d.append(t.corre(d[-1], -1))
    return d


def columna(serie, ps):
    return np.array([serie.get(p, np.nan) for p in ps], float)


# ---------------------------------------------------------------- vector autorregresivo
def _matrices(Y, X, p, fuera, constante):
    """La de los datos y la de los rezagos, con las filas que se pueden ajustar: completas y que no estén en `fuera`."""
    T = len(Y)
    Z = np.column_stack([np.ones(T)] * constante + [np.vstack([np.full((k, Y.shape[1]), np.nan), Y[:-k]]) for k in range(1, p + 1)] + ([X] if X.size else []))
    return Z, np.isfinite(Z).all(1) & np.isfinite(Y).all(1) & ~fuera


def _ajusta(Y, Z, sirve):
    B, *_ = np.linalg.lstsq(Z[sirve], Y[sirve], rcond=None)
    E = Y[sirve] - Z[sirve] @ B
    return B, E


def rezagos(Y, X, fuera, constante=True, maximo=12):
    """Schwarz entre 1 y `maximo`, con los mismos meses para todos."""
    comun = _matrices(Y, X, maximo, fuera, constante)[1]
    n = comun.sum()

    def schwarz(p):
        Z = _matrices(Y, X, p, fuera, constante)[0]
        E = _ajusta(Y, Z, comun)[1]
        return np.linalg.slogdet(E.T @ E / n)[1] + np.log(n) / n * Z.shape[1] * Y.shape[1]
    return min(range(1, maximo + 1), key=schwarz)


def respuesta(B, S, p, choque, horizonte, orden=False, constante=True):
    """Respuesta de todas las variables, del mes 0 al `horizonte`. Por omisión es la generalizada de Pesaran y Shin (1998), que no depende del orden;
    con `orden`, la de Cholesky. Las dos se escalan para que la variable que se mueve lo haga en 1 el primer mes."""
    n = len(S)
    A = [B[constante + n * k:constante + n * (k + 1)].T for k in range(p)]
    v = np.linalg.cholesky(S)[:, choque] if orden else S[:, choque]
    r = [v / v[choque]]
    for h in range(1, horizonte + 1):
        r.append(sum(A[k] @ r[h - 1 - k] for k in range(min(p, h))))
    return np.array(r)


def var(Y, X, horizonte, choque, fuera=None, orden=False, constante=True, p=None, sorteos=SORTEOS, semilla=1):
    """Estima, y devuelve (rezagos, meses ajustados, respuesta, [respuesta de cada sorteo]). Los sorteos remuestrean residuos; las filas que no se ajustan conservan lo observado."""
    fuera = np.zeros(len(Y), bool) if fuera is None else fuera
    p = p or rezagos(Y, X, fuera, constante)
    Z, sirve = _matrices(Y, X, p, fuera, constante)
    B, E = _ajusta(Y, Z, sirve)
    grados = sirve.sum() - Z.shape[1]
    centro = respuesta(B, E.T @ E / grados, p, choque, horizonte, orden, constante)
    azar, n, filas = np.random.default_rng(semilla), Y.shape[1], np.flatnonzero(sirve)
    Ec, salidas = (E - E.mean(0)) * np.sqrt(sirve.sum() / grados), []
    for _ in range(sorteos):
        Ys, golpes = Y.copy(), Ec[azar.integers(len(Ec), size=len(Ec))]
        for i, g in zip(filas, golpes):
            z = np.concatenate([[1.0] * constante, Ys[i - p:i][::-1].ravel(), X[i] if X.size else []])
            Ys[i] = z @ B + g
        Zs = _matrices(Ys, X, p, fuera, constante)[0]
        Bs, Es = _ajusta(Ys, Zs, sirve)
        salidas.append(respuesta(Bs, Es.T @ Es / grados, p, choque, horizonte, orden, constante))
    return p, int(sirve.sum()), centro, np.array(salidas)


def nivel(anual):
    """De la respuesta de una variación anual a la del nivel: la del mes, más la de hace doce, más la de hace veinticuatro."""
    r = np.array(anual, float)
    for h in range(12, r.shape[-1]):
        r[..., h] += r[..., h - 12]
    return r


def elasticidad(precios, dolar, sumas=False):
    """Cambio del nivel de precios entre cambio del nivel del dólar, mes por mes. Con `sumas`, el cociente de las sumas corridas de las dos respuestas."""
    return np.cumsum(precios, -1) / np.cumsum(dolar, -1) if sumas else nivel(precios) / nivel(dolar)


def banda(sorteos):
    return np.percentile(sorteos, CONFIANZA, axis=0)


# ---------------------------------------------------------------- mínimos cuadrados, con instrumento y con errores de Newey y West
def newey_west(W, e, rezagos):
    """Suma de las covarianzas de W*e, con pesos que bajan hasta cero."""
    G = W * e[:, None]
    S = G.T @ G
    for k in range(1, rezagos + 1):
        C = G[k:].T @ G[:-k]
        S += (1 - k / (rezagos + 1)) * (C + C.T)
    return S


def regresion(y, X, rezagos, instrumentos=None):
    """(coeficientes, covarianza). Con `instrumentos`, mínimos cuadrados en dos etapas con tantos instrumentos como variables."""
    Q = X if instrumentos is None else instrumentos
    M = np.linalg.inv(Q.T @ X)
    b = M @ Q.T @ y
    n, k = X.shape
    return b, M @ newey_west(Q, y - X @ b, rezagos) @ M.T * n / (n - k)


def proyeccion(y, x, horizonte, controles, fuera):
    """Por cada punto que `x` cambia entre t-1 y t+h, cuántos cambia `y`, con el cambio de x en t como instrumento (las dos en nivel, en 100 por logaritmo).
    `controles` es una matriz conocida en t-1 o que viene de fuera; `fuera` marca los periodos que no pueden tocar la ventana. Devuelve (coeficiente, error, observaciones, fuerza del instrumento)."""
    T, filas = len(y), []
    for i in range(1, T - horizonte):
        if np.isfinite(controles[i]).all() and np.isfinite([y[i - 1], y[i + horizonte], x[i - 1], x[i], x[i + horizonte]]).all() and not fuera[max(0, i - 2):i + horizonte + 1].any():
            filas.append(i)
    i = np.array(filas)
    Yh, Xh, z = y[i + horizonte] - y[i - 1], x[i + horizonte] - x[i - 1], x[i] - x[i - 1]
    C = np.column_stack([np.ones(len(i)), controles[i]])
    b, V = regresion(Yh, np.column_stack([Xh, C]), horizonte + 1, np.column_stack([z, C]))
    b1, V1 = regresion(Xh, np.column_stack([z, C]), horizonte + 1)
    return float(b[0]), float(V[0, 0] ** 0.5), len(i), float(b1[0] ** 2 / V1[0, 0])
