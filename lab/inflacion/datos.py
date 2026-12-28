"""Índices quincenales del INPC y de sus nueve subcomponentes desde el año 2000: el insumo de los modelos propios.

    python -m lab.inflacion.datos    # guarda en datos/inpc_componentes.json las quincenas nuevas de INEGI

Los subcomponentes suman exactamente el INPC si se usan los pesos de su canasta (PESOS). Esa cuenta se comprueba en cada descarga:
si deja de cuadrar, INEGI cambió la canasta, se conserva la última copia y se avisa. Falta entonces agregar aquí los pesos nuevos.
"""
import datetime as dt, json, os, time
import xml.etree.ElementTree as ET

import httpx

from app import canasta, transforma as t

SALIDA = canasta.DATOS / "inpc_componentes.json"
CUADRO, DESDE = "112001600020", 2000
GENERAL, COMPONENTES = "inpc", tuple(canasta.COMPONENTES)
# Número de serie de INEGI y el nombre con que la publica, para notar si un día cambian.
SERIES = {"821892": (GENERAL, "Precios al Consumidor (INPC)"), "821895": ("alimentos", "Alimentos, bebidas y tabaco"), "821896": ("mercancias", "Mercancías no alimenticias"),
          "821898": ("vivienda", "Vivienda"), "821899": ("educacion", "Educación (colegiaturas)"), "821900": ("otros_servicios", "Otros servicios"),
          "821903": ("frutas_verduras", "Frutas y verduras"), "821904": ("pecuarios", "Pecuarios"), "821906": ("energeticos", "Energéticos"),
          "821907": ("tarifas", "Tarifas autorizadas por el gobierno")}
# Peso de cada subcomponente, en %, en la quincena en que se empalma cada canasta y en el orden de COMPONENTES. Son un cálculo propio: INEGI no
# publica los cinco juegos con la misma precisión, así que se despejaron por mínimos cuadrados del INPC y sus subcomponentes, que cuadran en todas
# las quincenas. Coinciden con los publicados de 2010, 2018 y 2024 (tests/test_inflacion.py). Cada canasta se anunció antes de entrar en vigor,
# así que sus pesos no son información del futuro.
PESOS = {k: dict(zip(COMPONENTES, v)) for k, v in {
    "2002-06-q2": (14.672, 22.428, 17.855, 5.205, 18.762, 3.271, 4.798, 7.772, 5.237),
    "2010-12-q2": (14.830, 19.709, 18.716, 5.142, 18.346, 3.660, 4.807, 9.506, 5.284),
    "2013-03-q2": (15.460, 19.276, 18.749, 5.156, 17.622, 3.626, 5.605, 9.484, 5.021),
    "2018-07-q2": (20.075, 19.148, 15.508, 3.605, 17.217, 4.579, 5.637, 9.966, 4.264),
    "2024-07-q2": (17.219, 20.322, 18.055, 2.521, 18.623, 4.779, 5.879, 8.047, 4.555),
}.items()}
TOLERANCIA = 20e-6  # diferencia relativa entre el INPC publicado y el que sale de sumar; la mayor desde 2002 es de 8 millonésimas


class NoCuadra(Exception):
    """Lo que publica INEGI no llegó completo o ya no suma el INPC con los pesos guardados."""


def canasta_en(quincena):
    """Quincena de empalme de la canasta vigente."""
    return max(k for k in PESOS if k <= quincena)


def suma(indices, quincena, empalme):
    """INPC que sale de los subcomponentes, como proporción del INPC en el empalme. `indices` es {componente: {quincena: índice}}."""
    return sum(w * indices[c][quincena] / indices[c][empalme] for c, w in PESOS[empalme].items()) / sum(PESOS[empalme].values())


def error(indices, desde=min(PESOS, default="")):
    """Mayor distancia relativa entre el INPC publicado y la suma, a partir de una quincena."""
    q = indices[GENERAL]
    return max(abs(suma(indices, p, canasta_en(p)) * q[canasta_en(p)] / q[p] - 1) for p in q if p >= desde)


def lee(texto=None):
    """{componente: {quincena: índice}} de la copia guardada, o de otra que se pase como texto."""
    d = json.loads(SALIDA.read_text() if texto is None else texto)
    return {k: dict(zip(d["periodos"], v)) for k, v in d["indices"].items()}


def series(texto=None):
    """Lo mismo, con los nombres que usan los modelos: q_inpc, q_alimentos…"""
    return {f"q_{k}": v for k, v in lee(texto).items()}


def _estructura():
    """Los tres últimos datos de cada serie. El servicio a veces responde bien pero sin series: se vuelve a pedir."""
    for intento in range(4):
        time.sleep(3 * intento)
        r = httpx.get(f"{canasta.SERVICIO}/api/inp/datos/Estructura/{CUADRO}", timeout=60)
        r.raise_for_status()
        nodos = {str(n["numeroSerie"]): n for n in (r.json().get("data") or {}).get("nodos") or []}
        if nodos:
            break
    distintas = [s for s, (_, nombre) in SERIES.items() if s not in nodos or nodos[s]["descripcion"].strip() != nombre]
    if distintas:
        raise NoCuadra(f"INEGI ya no publica igual las series {', '.join(distintas[:3])}")
    return {s: canasta.ultimos(nodos[s]) for s in SERIES}


def descarga():
    ultimos, historia = _estructura(), canasta.exporta(CUADRO, list(SERIES), DESDE)
    d = {nombre: dict(sorted((historia.get(s, {}) | ultimos[s]).items())) for s, (nombre, _) in SERIES.items()}
    return revisa(d)


def revisa(d):
    """Sin huecos, todas hasta la misma quincena y que sumen el INPC."""
    periodos = [f"{DESDE}-01-q1"]
    while periodos[-1] < max(d[GENERAL]):
        periodos.append(t.corre(periodos[-1], -1))
    faltan = [k for k, v in d.items() if list(v) != periodos]
    if faltan:
        raise NoCuadra(f"la descarga de INEGI llegó incompleta en {', '.join(faltan[:3])}")
    if error(d) > TOLERANCIA:
        raise NoCuadra("los subcomponentes ya no suman el INPC: INEGI pudo cambiar la canasta")
    return d


def escribe(d):
    filas = ",\n".join(f'"{k}":' + json.dumps([round(x, 6) for x in v.values()], separators=(",", ":")) for k, v in d.items())
    SALIDA.write_text('{"periodos":' + json.dumps(list(d[GENERAL]), separators=(",", ":")) + ',\n"indices":{\n' + filas + "\n}}\n")


def main():
    avisos = []
    try:
        d = descarga()
        previo = SALIDA.read_text() if SALIDA.exists() else ""
        escribe(d)
        print("Datos nuevos guardados" if SALIDA.read_text() != previo else "Sin quincenas nuevas")
    except (httpx.HTTPError, NoCuadra, ET.ParseError, KeyError, ValueError, TypeError) as e:
        avisos.append(f"componentes del INPC: {type(e).__name__}: {e}")  # se conserva la última copia
    ultimo = max(lee()[GENERAL])
    if (dt.date.today() - dt.date(int(ultimo[:4]), int(ultimo[5:7]), 15 if ultimo.endswith("1") else 28)).days > 45:
        avisos.append(f"componentes del INPC: el último dato es {ultimo}")
    print("Hasta", ultimo, *avisos, sep="\n  ")
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a") as fh:
            fh.write("avisos=" + " | ".join(" ".join(a.split()) for a in avisos) + "\n")


if __name__ == "__main__":
    main()
