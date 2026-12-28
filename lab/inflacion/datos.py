"""Índices quincenales del INPC, del subyacente, de los nueve subcomponentes y de 70 clases de productos desde el año 2000: el insumo de los modelos propios.

    python -m lab.inflacion.datos    # guarda en datos/ las quincenas nuevas de INEGI

Los subcomponentes suman exactamente el INPC si se usan los pesos de su canasta (PESOS). Esa cuenta se comprueba en cada descarga:
si deja de cuadrar, INEGI cambió la canasta, se conserva la última copia y se avisa. Falta entonces agregar aquí los pesos nuevos.

Las clases son las de la clasificación por objeto del gasto que tienen índice en todas las quincenas desde 2000. La lista está en el propio archivo.
"""
import datetime as dt, json, os, time
import xml.etree.ElementTree as ET

import httpx

from app import canasta, transforma as t

SALIDA = canasta.DATOS / "inpc_componentes.json"
CLASES = canasta.DATOS / "inpc_clases.json"
CUADRO, CUADRO_CLASES, DESDE = "112001600020", "112001600030", 2000
GENERAL, COMPONENTES = "inpc", tuple(canasta.COMPONENTES)
# Número de serie de INEGI y el nombre con que la publica, para notar si un día cambian.
SERIES = {"821892": (GENERAL, "Precios al Consumidor (INPC)"), "821893": ("subyacente", "Subyacente"), "821895": ("alimentos", "Alimentos, bebidas y tabaco"), "821896": ("mercancias", "Mercancías no alimenticias"),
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


def lee_clases(texto=None):
    """{quincena: (los índices de todas las clases, siempre en el mismo orden)}"""
    d = json.loads(CLASES.read_text() if texto is None else texto)
    return dict(zip(d["periodos"], zip(*d["indices"].values())))


def series(componentes=None, clases=None):
    """Lo mismo, con los nombres que usan los modelos: q_inpc, q_alimentos… y q_clases."""
    return {f"q_{k}": v for k, v in lee(componentes).items()} | dict(q_clases=lee_clases(clases))


def _estructura(cuadro, nombres):
    """Los tres últimos datos de cada serie de `nombres`, {número: nombre}. El servicio a veces responde bien pero sin series: se vuelve a pedir."""
    for intento in range(4):
        time.sleep(3 * intento)
        r = httpx.get(f"{canasta.SERVICIO}/api/inp/datos/Estructura/{cuadro}", timeout=60)
        r.raise_for_status()
        nodos = {str(n["numeroSerie"]): n for n in (r.json().get("data") or {}).get("nodos") or []}
        if nodos:
            break
    distintas = [s for s, nombre in nombres.items() if s not in nodos or nodos[s]["descripcion"].strip() != nombre]
    if distintas:
        raise NoCuadra(f"INEGI ya no publica igual las series {', '.join(distintas[:3])}")
    return {s: canasta.ultimos(nodos[s]) for s in nombres}


def _baja(cuadro, nombres):
    """{número de serie: {quincena: índice}} con toda la historia."""
    ultimos, historia = _estructura(cuadro, nombres), canasta.exporta(cuadro, list(nombres), DESDE)
    return {s: dict(sorted((historia.get(s, {}) | ultimos[s]).items())) for s in nombres}


def descarga():
    d = _baja(CUADRO, {s: nombre for s, (_, nombre) in SERIES.items()})
    return revisa({SERIES[s][0]: v for s, v in d.items()})


def descarga_clases():
    return completas(_baja(CUADRO_CLASES, json.loads(CLASES.read_text())["nombres"]))


def completas(d):
    """Sin huecos y todas hasta la misma quincena."""
    periodos = [f"{DESDE}-01-q1"]
    while periodos[-1] < max(map(max, d.values())):
        periodos.append(t.corre(periodos[-1], -1))
    faltan = [k for k, v in d.items() if list(v) != periodos]
    if faltan:
        raise NoCuadra(f"la descarga de INEGI llegó incompleta en {', '.join(faltan[:3])}")
    return d


def revisa(d):
    """Completas y que sumen el INPC."""
    if error(completas(d)) > TOLERANCIA:
        raise NoCuadra("los subcomponentes ya no suman el INPC: INEGI pudo cambiar la canasta")
    return d


def escribe(d):
    filas = ",\n".join(f'"{k}":' + json.dumps([round(x, 6) for x in v.values()], separators=(",", ":")) for k, v in d.items())
    SALIDA.write_text('{"periodos":' + json.dumps(list(d[GENERAL]), separators=(",", ":")) + ',\n"indices":{\n' + filas + "\n}}\n")


def escribe_clases(d):
    nombres = json.loads(CLASES.read_text())["nombres"]
    filas = ",\n".join(f'"{k}":' + json.dumps([round(x, 4) for x in v.values()], separators=(",", ":")) for k, v in d.items())
    CLASES.write_text('{"nombres":' + json.dumps(nombres, ensure_ascii=False, indent=0) + ',\n"periodos":' + json.dumps(list(next(iter(d.values()))), separators=(",", ":"))
                      + ',\n"indices":{\n' + filas + "\n}}\n")


def main():
    avisos = []
    for que, archivo, baja, guarda in (("componentes", SALIDA, descarga, escribe), ("clases", CLASES, descarga_clases, escribe_clases)):
        previo = archivo.read_text()
        try:
            guarda(baja())
        except (httpx.HTTPError, NoCuadra, ET.ParseError, KeyError, ValueError, TypeError) as e:
            avisos.append(f"{que} del INPC: {type(e).__name__}: {e}")  # se conserva la última copia
        texto = archivo.read_text()
        ultimo = max(json.loads(texto)["periodos"])
        print(f"{que}: {'datos nuevos guardados' if texto != previo else 'sin quincenas nuevas'}, hasta {ultimo}")
        if (dt.date.today() - dt.date(int(ultimo[:4]), int(ultimo[5:7]), 15 if ultimo.endswith("1") else 28)).days > 45:
            avisos.append(f"{que} del INPC: el último dato es {ultimo}")
    print(*avisos, sep="\n")
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a") as fh:
            fh.write("avisos=" + " | ".join(" ".join(a.split()) for a in avisos) + "\n")


if __name__ == "__main__":
    main()
