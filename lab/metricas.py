"""Calificación de pronósticos, sin dependencias. El error es siempre lo observado menos lo pronosticado."""
import math

from app import transforma as t

NIVELES = (50, 80)
VENTANA, MINIMO = 120, 60  # la banda sale de los últimos diez años de errores y exige al menos cinco


def banda(valor, errores, nivel, ventana=VENTANA, minimo=MINIMO):
    """Intervalo que habría contenido `nivel` % de los errores pasados. Con menos de `minimo` errores no hay banda."""
    e = sorted(abs(x) for x in errores[-ventana:])
    if len(e) < minimo:
        return None
    ancho = e[min(math.ceil((len(e) + 1) * nivel / 100), len(e)) - 1]
    return [round(valor - ancho, 4), round(valor + ancho, 4)]


def resumen(filas):
    """Error, sesgo y cobertura de una lista de pronósticos ya calificables."""
    e, n = [x["observado"] - x["valor"] for x in filas], len(filas)
    r = dict(n=n, recm=math.sqrt(sum(x * x for x in e) / n), eam=sum(map(abs, e)) / n, sesgo=sum(e) / n)
    for nivel in NIVELES:
        b = [x["bandas"][str(nivel)][0] - 1e-9 <= x["observado"] <= x["bandas"][str(nivel)][1] + 1e-9 for x in filas if x["bandas"]]
        r[f"cobertura{nivel}"] = 100 * sum(b) / len(b) if b else None
    return {k: v if v is None or k == "n" else round(v, 4) for k, v in r.items()} | dict(n_banda=sum(bool(x["bandas"]) for x in filas))


def p_t(x, gl):
    """Probabilidad de dos colas de la t de Student con `gl` grados de libertad enteros (Abramowitz y Stegun, 26.7.3 y 26.7.4)."""
    a = math.atan(abs(x) / math.sqrt(gl))
    s, c = math.sin(a), math.cos(a)
    suma = termino = c if gl % 2 else 1.0
    for k in range(3 if gl % 2 else 2, gl - 1, 2):
        termino *= (k - 1) / k * c * c
        suma += termino
    dentro = 2 / math.pi * (a + (s * suma if gl > 1 else 0)) if gl % 2 else s * suma
    return min(max(1 - dentro, 0.0), 1.0)


def diebold_mariano(dif, pasos):
    """Prueba de que dos pronósticos se equivocan lo mismo (Diebold y Mariano 1995), con la corrección para muestras pequeñas de
    Harvey, Leybourne y Newbold (1997). `dif` es {periodo: pérdida de uno menos pérdida del otro}; negativo favorece al primero.
    `pasos` es a cuántos periodos del último dato conocido se pronostica: con más de uno, los errores vecinos comparten sorpresas.
    Las autocovarianzas solo usan pares separados exactamente k periodos, así que quitar años de en medio no junta los extremos."""
    n = len(dif)
    if n < max(20, 2 * pasos):
        return None
    media = sum(dif.values()) / n
    g = [sum((v - media) * (dif[t.corre(p, k)] - media) for p, v in dif.items() if t.corre(p, k) in dif) / n for k in range(pasos)]
    if g[0] < 1e-18:
        return None
    var, nucleo = g[0] + 2 * sum(g[1:]), "uniforme"
    if var <= 0:  # puede pasar con el núcleo uniforme; el de Bartlett nunca da una varianza negativa si no hay huecos
        var, nucleo = g[0] + 2 * sum((1 - k / pasos) * g[k] for k in range(1, pasos)), "Bartlett"
    if var <= 0:
        return None
    x = media / math.sqrt(var / n) * math.sqrt((n + 1 - 2 * pasos + pasos * (pasos - 1) / n) / n)
    return dict(estadistico=round(x, 4), p=round(p_t(x, n - 1), 6), nucleo=nucleo)
