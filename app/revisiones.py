"""Historial de cambios de los datos: qué cifra es nueva y cuál fue corregida por su fuente.

Las estadísticas se revisan. Para juzgar una decisión, o probar un pronóstico sin hacer trampa, hay que saber
qué se conocía en cada fecha. Este módulo compara el sitio en línea con la última copia guardada y anota cada
cambio en datos/revisiones.csv. Lo corre cada día .github/workflows/datos.yml.

    python -m app.revisiones
    python -m app.revisiones --toca   # ¿falta guardar los datos de hoy? Lo pregunta datos.yml antes de trabajar; no necesita instalar nada
"""
import csv, datetime as dt, json, os, sys
from pathlib import Path

from app.avisos import entrega

RAIZ = Path(__file__).parent.parent
SEMILLA, REGISTRO = RAIZ / "web" / "datos" / "panel.json", RAIZ / "datos" / "revisiones.csv"
SITIO = os.environ.get("SITIO", "https://www.ofertaymirada.com")  # con www: la corta redirige aquí, y un conector puede no seguir la redirección
COLUMNAS = ["capturado", "serie", "periodo", "antes", "ahora"]


def compara(viejo, nuevo, hoy):
    """Filas (capturado, serie, periodo, antes, ahora). `antes` vacío significa dato nuevo.
    Se omiten las series calculadas aquí, las que aparecen por primera vez, el mes en curso de los promedios
    mensuales y los cambios que no se notan con los decimales que muestra la página."""
    anteriores, filas = {s["id"]: s for s in viejo["series"]}, []
    for s in nuevo["series"]:
        if s["directa"] is None or s["id"] not in anteriores:
            continue
        antes = dict(anteriores[s["id"]]["datos"])
        for p, v in s["datos"]:
            if p == hoy[:7]:
                continue
            if p not in antes:
                if p > max(antes, default=""):
                    filas.append([hoy, s["id"], p, "", v])
            elif round(antes[p], s["dec"]) != round(v, s["dec"]):
                filas.append([hoy, s["id"], p, antes[p], v])
    return filas


def lee(serie=None):
    if not REGISTRO.exists():
        return []
    with REGISTRO.open() as fh:
        return [dict(r, antes=float(r["antes"]) if r["antes"] else None, ahora=float(r["ahora"])) for r in csv.DictReader(fh) if serie in (None, r["serie"])]


def ultimas(n):
    return lee()[-n:][::-1]


def escribe(panel):
    """Copia del panel con una serie por línea, para que los cambios se lean bien en git."""
    partes = ['"series":[\n' + ",\n".join(json.dumps(s, ensure_ascii=False, separators=(",", ":")) for s in panel["series"]) + "\n]"]
    partes += [f'"{k}":' + json.dumps(v, ensure_ascii=False) for k, v in panel.items() if k != "series"]
    SEMILLA.parent.mkdir(exist_ok=True)
    SEMILLA.write_text("{" + ",\n".join(partes) + "}\n")


def problemas(panel, ahora):
    """Lo que no salió bien al leer las fuentes. app/avisos.py decide si ya hay que avisar."""
    from app.datos import FUENTES  # esa página usa este módulo
    edad = (ahora - dt.datetime.fromisoformat(panel["estado"]["actualizado"])).total_seconds() / 60
    lista = [f"el sitio entregó datos de hace {edad:.0f} minutos"] if edad > 30 else []
    lista += [f"{FUENTES.get(k, (k,))[0]}: {v['error']}" for k, v in panel["estado"]["fuentes"].items() if v["ok"] is False]
    lista += [f"{s['nombre']}: {a}" for s in panel["series"] for a in s["avisos"] if a.startswith("atrasada")]
    return lista


def de_la_carta(panel):
    """Oraciones de la Carta de hoy que no salieron porque una cifra no coincidió o faltó una serie."""
    from app import carta  # la Carta usa este módulo
    try:
        return [f"Carta: {x}" for x in carta.arma(panel)["omitidas"]]
    except Exception as e:
        return [f"Carta: no se pudo armar, {type(e).__name__}: {e}"]


def toca(actualizado, ahora):
    """¿Falta guardar los datos de hoy? INEGI publica a las 6:00 del centro de México, 12:00 UTC: antes no hay nada nuevo, y después basta con una vez."""
    sale = ahora.replace(hour=12, minute=5, second=0, microsecond=0)
    return ahora >= sale > dt.datetime.fromisoformat(actualizado)


def falta_hoy(ahora):
    return toca(json.loads(SEMILLA.read_text())["estado"]["actualizado"], ahora)


def main():
    import httpx  # aquí, para que --toca corra sin instalar nada
    ahora = dt.datetime.now(dt.timezone.utc)
    r = httpx.get(f"{SITIO}/api/panel", params=dict(revision=int(ahora.timestamp())), timeout=290, follow_redirects=True)
    r.raise_for_status()
    nuevo, viejo = r.json(), json.loads(SEMILLA.read_text())
    if len(nuevo["series"]) < len(viejo["series"]) * 0.9:
        sys.exit(f"El sitio entregó {len(nuevo['series'])} series y había {len(viejo['series'])}. No se guarda nada.")
    filas = compara(viejo, nuevo, ahora.date().isoformat())
    primera = not REGISTRO.exists()
    with REGISTRO.open("a", newline="") as fh:
        w = csv.writer(fh)
        if primera:
            w.writerow(COLUMNAS)
        w.writerows(filas)
    nuevo["revisiones"] = ultimas(60)
    escribe(nuevo)
    print(f"{sum(f[3] == '' for f in filas)} datos nuevos y {sum(f[3] != '' for f in filas)} corregidos")
    for f in filas[:40]:
        print("  ", *f[1:3], f[3] if f[3] != "" else "nuevo", "->", f[4])
    avisos = problemas(nuevo, ahora) + de_la_carta(nuevo)
    try:
        avisos += httpx.get(f"{SITIO}/api/vigila", params=dict(revision=int(ahora.timestamp())), timeout=60).raise_for_status().json()["avisos"]
    except (httpx.HTTPError, ValueError, KeyError) as e:
        avisos.append(f"el sitio no dijo cómo está su clave: {type(e).__name__}")
    if avisos:
        print("Revisar:", *avisos, sep="\n  ")
    entrega(avisos)


if __name__ == "__main__":
    if "--toca" in sys.argv:
        print("si" if falta_hoy(dt.datetime.now(dt.timezone.utc)) else "no")
    else:
        main()
