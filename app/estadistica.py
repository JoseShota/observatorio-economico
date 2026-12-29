"""Las cuentas de estadística que usan las herramientas, sin numpy: la página corre con lo mínimo. Cada una se compara en las pruebas con un resultado conocido.

Todas reciben listas de números sin huecos; juntar periodos y decidir qué hacer si falta uno le toca a quien llama.
"""
import math

LAMBDA_MENSUAL = 129600  # Ravn y Uhlig (2002): 1600 × 3⁴, lo que corresponde a 1600 en datos trimestrales


def media(x):
    return sum(x) / len(x)


def desviacion(x):
    m = media(x)
    return math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1))


def tendencia(y, suave=LAMBDA_MENSUAL):
    """La tendencia de Hodrick y Prescott: la línea más cercana a los datos que no cambia de rumbo de golpe. Resuelve (I + λK'K)τ = y, que solo tiene cinco diagonales."""
    n = len(y)
    if n < 4:
        return list(y)
    A = [[1.0, 0.0, 0.0] for _ in range(n)]
    for i in range(n - 2):
        for a, x in enumerate((1, -2, 1)):
            for b, z in enumerate((1, -2, 1)):
                if b >= a:
                    A[i + a][b - a] += suave * x * z
    d, u, w = [0.0] * n, [0.0] * n, [0.0] * n  # A = L D L', con dos diagonales debajo de la principal
    for i in range(n):
        d[i] = A[i][0] - (u[i - 1] ** 2 * d[i - 1] if i else 0) - (w[i - 2] ** 2 * d[i - 2] if i > 1 else 0)
        u[i] = (A[i][1] - (u[i - 1] * w[i - 1] * d[i - 1] if i else 0)) / d[i] if i + 1 < n else 0
        w[i] = A[i][2] / d[i] if i + 2 < n else 0
    z, x = [0.0] * n, [0.0] * n
    for i in range(n):
        z[i] = y[i] - (u[i - 1] * z[i - 1] if i else 0) - (w[i - 2] * z[i - 2] if i > 1 else 0)
    for i in reversed(range(n)):
        x[i] = z[i] / d[i] - (u[i] * x[i + 1] if i + 1 < n else 0) - (w[i] * x[i + 2] if i + 2 < n else 0)
    return x


def correlacion(x, y):
    """De −1 a 1. None si una de las dos no se mueve."""
    a, b = media(x), media(y)
    sxx, syy = sum((v - a) ** 2 for v in x), sum((v - b) ** 2 for v in y)
    return sum((v - a) * (w - b) for v, w in zip(x, y)) / math.sqrt(sxx * syy) if sxx > 1e-12 and syy > 1e-12 else None


def recta(x, y):
    """Pendiente y ordenada de la recta de mínimos cuadrados."""
    a, b = media(x), media(y)
    p = sum((v - a) * (w - b) for v, w in zip(x, y)) / sum((v - a) ** 2 for v in x)
    return p, b - p * a


def datos_utiles(x, y, tope=None):
    """Cuántos datos independientes valen los que hay. Un mes se parece al anterior, así que 300 meses informan menos que 300 datos sueltos.
    Es la corrección de Bartlett: n / (1 + 2 Σ ρx(k)ρy(k)), con la suma hasta donde las dos autocorrelaciones siguen siendo positivas."""
    n, suma = len(x), 0.0
    for k in range(1, min(tope or n // 4, n - 3) + 1):
        a, b = correlacion(x[k:], x[:-k]), correlacion(y[k:], y[:-k])
        if a is None or b is None or a <= 0 or b <= 0:
            break
        suma += (1 - k / n) * a * b
    return max(3.0, n / (1 + 2 * suma))


def cota(n):
    """La correlación que hace falta para que sea difícil que salga por azar (95 de cada 100 veces), con `n` datos útiles."""
    return 1.0 if n <= 3 else min(1.0, 1.96 / math.sqrt(n))
