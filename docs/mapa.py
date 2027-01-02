"""Cómo se hizo datos/mapa_estados.json, el contorno de los 32 estados que usa /estados. Solo se corre si INEGI cambia un límite.

    pip install shapely && python docs/mapa.py

Baja el Marco Geoestadístico de INEGI, lo proyecta como INEGI (cónica conforme de Lambert, paralelos 17.5 y 29.5, centro en 102° oeste) y le quita detalle sin separar a
los vecinos: un límite compartido se simplifica una sola vez. Deja fuera las islas que en la pantalla medirían menos de un punto.
"""
import json, math, urllib.request
from pathlib import Path

import shapely
from shapely.geometry import shape

FUENTE = "https://gaia.inegi.org.mx/wscatgeo/v2/geo/mgee/"
SALIDA = Path(__file__).parent.parent / "datos" / "mapa_estados.json"
ANCHO, MARGEN, DETALLE, ISLA = 600, 4, 3.5, 25  # medidas del dibujo; el detalle y la isla más chica, en sus unidades


def lambert(lon, lat):
    r, p1, p2, l0 = math.radians, math.radians(17.5), math.radians(29.5), math.radians(-102)
    g = lambda p: math.tan(math.pi / 4 + p / 2)
    n = math.log(math.cos(p1) / math.cos(p2)) / math.log(g(p2) / g(p1))
    ro = math.cos(p1) * g(p1) ** n / n / g(r(lat)) ** n
    return ro * math.sin(n * (r(lon) - l0)), ro * math.cos(n * (r(lon) - l0))  # hacia abajo, como en la pantalla


def main():
    crudo = json.load(urllib.request.urlopen(FUENTE, timeout=300))
    filas = sorted((x["properties"]["cve_ent"], shape(x["geometry"])) for x in crudo["features"])
    formas = [shapely.transform(g, lambda a: [lambert(*q) for q in a]) for _, g in filas]
    x0, y0, x1, y1 = shapely.total_bounds(formas)
    k = (ANCHO - 2 * MARGEN) / (x1 - x0)
    formas = [shapely.transform(g, lambda a: (a - [x0, y0]) * k) for g in formas]
    formas = [shapely.set_precision(g, .01) for g in formas]
    formas = shapely.coverage_simplify(formas, DETALLE)
    partes = [[q for q in getattr(g, "geoms", [g]) if q.area >= ISLA or q.area == max(z.area for z in getattr(g, "geoms", [g]))] for g in formas]
    x0, y0, x1, y1 = shapely.total_bounds([q for p in partes for q in p])
    k = (ANCHO - 2 * MARGEN) / (x1 - x0)
    punto = lambda q: f"{(q[0] - x0) * k + MARGEN:.0f} {(q[1] - y0) * k + MARGEN:.0f}"  # a un punto entero caen juntos los vecinos, y la costa pierde lo que no se vería

    def anillo(a):
        q = [punto(x) for x in a.coords[:-1]]
        q = [x for i, x in enumerate(q) if x != q[i - 1]]
        return "M" + "L".join(q) + "Z" if len(q) > 2 else ""
    traza = lambda p: "".join(anillo(a) for z in p for a in (z.exterior, *z.interiors))
    d = dict(fuente=crudo["metadatos"]["Fuente_informacion_vectorial"], url=FUENTE, ancho=ANCHO, alto=math.ceil((y1 - y0) * k + 2 * MARGEN), estados={c: traza(p) for (c, _), p in zip(filas, partes)})
    SALIDA.write_text(json.dumps(d, ensure_ascii=False, indent=0) + "\n")
    print(SALIDA, SALIDA.stat().st_size, "bytes", d["ancho"], d["alto"])


if __name__ == "__main__":
    main()
