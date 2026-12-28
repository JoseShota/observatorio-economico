"""Qué se sabía en cada fecha.

Un pronóstico solo se puede juzgar con la información que existía cuando se hizo. `conocido(serie, fecha)` la reconstruye:

1. Inflación, encuesta de Banxico, tipo de cambio y tasa objetivo: no se corrigen, así que basta quitar lo que aún no se publicaba. Las quincenas del INPC las recorta lab/rivales.py.
2. Desde el 26 de diciembre de 2026: el registro propio (datos/revisiones.csv), deshaciendo los cambios posteriores.
3. Antes de esa fecha: las ediciones mensuales que guarda la OCDE desde febrero de 1999.

Si ninguna alcanza, avisa con `SinVersion`. Nunca entrega el dato de hoy como si fuera el de entonces.

    python -m lab.versiones mx_pib 2024-10-01
"""
import csv, datetime as dt, functools, io, json, sys

from app import fuentes as f, revisiones, transforma as t
from lab.inflacion import datos as inpc

INICIO_REGISTRO = "2026-12-26"
# Día del mes siguiente en que el dato ya es público, a más tardar. INPC: el Código Fiscal (art. 20) obliga a publicarlo en los
# primeros diez días. Encuesta: los calendarios de Banxico de 2025 a 2027 nunca pasan del día 4, salvo diciembre, que sale antes.
# Tipo de cambio y tasa objetivo: son diarios, así que el mes completo se conoce en cuanto termina.
REZAGO = {"mx_inflacion": 10, "mx_inflacion_mes": 10, "mx_esperada_mes": 5, "mx_esperada_mes_siguiente": 5, "mx_esperada_12m": 5, "usdmxn": 1, "mx_tasa_objetivo": 1}
OCDE = "https://sdmx.oecd.org/public/rest/data/OECD.SDD.STES,DSD_STES_REVISIONS@DF_STES_REVISIONS,4.0/{}?format=csvfile"
# Clave en la OCDE y a cuántos periodos se mide la variación (0: el dato ya es una tasa). El INPC se congeló en julio de 2024.
EDICIONES = {"mx_pib": ("MEX.Q.B1GQ_Q...", 4), "mx_industria": ("MEX.M.PRVM.IX.BTE.", 12), "mx_menudeo": ("MEX.M.TOVM...", 12),
             "mx_desempleo": ("MEX.M.UNEMP...", 0), "mx_inflacion": ("MEX.M.CP...", 12)}


class SinVersion(LookupError):
    """No hay registro de cómo se veía esa serie en esa fecha."""


def panel():
    return json.loads(revisiones.SEMILLA.read_text())


def series(p=None, componentes=None, clases=None):
    """Las series del sitio que no se calculan aquí, más las quincenales del INPC, sus subcomponentes y sus clases. Se puede pasar otra copia de cada archivo."""
    return {s["id"]: dict(s["datos"]) for s in (p or panel())["series"] if s["directa"] is not None} | inpc.series(componentes, clases)


@functools.cache
def publico(serie, periodo):
    """Fecha en que ese periodo ya es público, a más tardar. Solo para las series de REZAGO."""
    return f"{t.corre(periodo, -1)}-{REZAGO[serie]:02d}"


@functools.cache
def _empieza(periodo):
    if "Q" in periodo:
        return f"{periodo[:4]}-{int(periodo[-1]) * 3 - 2:02d}-01"
    if len(periodo) == 4:
        return periodo + "-01-01"
    return periodo[:7] + ("-16" if periodo.endswith("q2") else "-01")


def deshace(datos, cambios, fecha):
    """Revierte los cambios anotados después de `fecha`, del más nuevo al más viejo."""
    d = dict(datos)
    for r in reversed([r for r in cambios if r["capturado"] > fecha]):
        if r["antes"] is None:
            d.pop(r["periodo"], None)
        else:
            d[r["periodo"]] = r["antes"]
    # El registro no anota el mes en curso, que se va promediando día a día: se quita, porque podría traer días posteriores a la fecha.
    return {p: v for p, v in d.items() if p != fecha[:7] and _empieza(p) <= fecha}


@functools.lru_cache(8)
def ediciones(serie):
    """{edición AAAAMM: {periodo: valor}}, en la unidad que usa el sitio."""
    clave, pasos = EDICIONES[serie]
    crudas = {}
    for r in csv.DictReader(io.StringIO(f._traer("ocde", OCDE.format(clave)).decode())):
        if r["OBS_VALUE"]:
            crudas.setdefault(r["EDITION"], {})[r["TIME_PERIOD"]] = float(r["OBS_VALUE"])
    return {e: {p: round(v, 4) for p, v in sorted((t.variacion(d, pasos) if pasos else d).items())} for e, d in sorted(crudas.items())}


def conocido(serie, fecha, datos=None, cambios=None):
    """({periodo: valor}, origen) con lo que se sabía al cierre de `fecha` (AAAA-MM-DD). `datos` y `cambios` permiten pasar una copia ya leída."""
    dt.date.fromisoformat(fecha)
    if serie in REZAGO or fecha >= INICIO_REGISTRO:
        datos = series() if datos is None else datos
        if serie not in datos:
            raise SinVersion(f"{serie} no está en el sitio o se calcula con otras series: pide esas")
        cambios = revisiones.lee(serie) if cambios is None else [r for r in cambios if r["serie"] == serie]
        if serie in REZAGO:
            d = deshace(datos[serie], cambios, max(fecha, INICIO_REGISTRO))
            return {p: v for p, v in d.items() if publico(serie, p) <= fecha}, "serie sin correcciones, recortada por fecha de publicación"
        return deshace(datos[serie], cambios, fecha), "registro propio"
    if serie not in EDICIONES:
        raise SinVersion(f"no hay versiones de {serie} anteriores al {INICIO_REGISTRO}")
    # La edición solo dice el mes y a veces se cierra al final: se da por conocida hasta el mes siguiente.
    previas = [e for e in ediciones(serie) if e < fecha[:4] + fecha[5:7]]
    if not previas:
        raise SinVersion(f"la primera edición de {serie} en la OCDE es posterior a {fecha}")
    return dict(ediciones(serie)[previas[-1]]), f"OCDE, edición {previas[-1]}"


if __name__ == "__main__":
    d, origen = conocido(*sys.argv[1:3])
    print(origen, *list(d.items())[-6:], sep="\n")
