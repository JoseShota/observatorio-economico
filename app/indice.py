"""El INPC como nivel, no como cambio: cuánto cuesta la canasta en cada fecha. De aquí salen las cuentas de /camino, /bolsillo y /tu-inflacion.

Lee los índices quincenales de INEGI, desde 2000, que guarda lab.inflacion.datos. El mes es el promedio de sus dos quincenas y el trimestre, el de sus tres
meses, igual que en INEGI y en Banxico; las dos cosas se comprueban en tests/test_herramientas.py contra lo que ellos publican.
"""
import functools, json

from app import canasta, transforma as t

URL = canasta.URL


@functools.cache
def quincenas(nombre="inpc"):
    x = json.loads((canasta.DATOS / "inpc_componentes.json").read_text())
    return {p: v for p, v in zip(x["periodos"], x["indices"][nombre]) if v is not None}


def _junta(d, clave, cuantos):
    g = {}
    for p, v in d.items():
        g.setdefault(clave(p), []).append(v)
    return {k: sum(v) / cuantos for k, v in g.items() if len(v) == cuantos}  # un mes o un trimestre a medias no cuenta


def a_meses(q):
    return _junta(q, lambda p: p[:7], 2)


def a_trimestres(m):
    return _junta(m, trimestre, 3)


def trimestre(p):
    """El trimestre en que cae un mes, una quincena o un día."""
    return f"{p[:4]}-Q{(int(p[5:7]) + 2) // 3}"


@functools.cache
def meses(nombre="inpc"):
    return a_meses(quincenas(nombre))


def anual(d):
    """Cambio en un año, en %, de un índice por quincena, mes o trimestre."""
    p = next(iter(d))
    return t.variacion(d, 4 if "Q" in p else 24 if "q" in p else 12)
