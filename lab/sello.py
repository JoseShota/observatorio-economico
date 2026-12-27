"""El sello: cada pronóstico se guarda en un archivo antes de que salga el dato, y ese archivo ya no cambia.

    python -m lab.sello            # arma los pronósticos de la ronda abierta; solo los guarda dentro de GitHub Actions
    python -m lab.sello --revisa   # falla si algún archivo sellado cambió o se borró
    python -m lab.sello --repite pronosticos/sellados/2026-12/inflacion_mes--encuesta.json   # vuelve a calcularlo con los datos de entonces

Una ronda se abre cuando Banxico publica su encuesta y se cierra el día que INEGI publica el INPC de ese mes. Una ronda
que se pasó no se sella después: queda el hueco.
"""
import datetime as dt, json, os, re, subprocess, sys

from app import revisiones, transforma as t
from lab import rivales, versiones

CARPETA = revisiones.RAIZ / "pronosticos" / "sellados"


def ronda_abierta(panel, hoy):
    """(ronda, fecha en que INEGI publica el INPC de ese mes), o (None, motivo)."""
    d = versiones.series(panel)
    m = max(d["mx_esperada_mes"])
    if m in d["mx_inflacion_mes"] or m in d["mx_inflacion"]:
        return None, f"el INPC de {m} ya se publicó y todavía no sale la encuesta siguiente"
    if t.corre(m, 1) not in d["mx_inflacion"]:
        return None, f"falta el INPC de {t.corre(m, 1)}"
    # La fecha debe ser futura y del mes que toca. Así, una copia vieja del sitio no permite sellar después de la publicación.
    fechas = [x["fecha"] for x in panel["calendario"] or [] if "Inflación del mes" in x["nombres"] and x["fecha"] > hoy and x["fecha"][:7] == t.corre(m, -1)]
    return (m, fechas[0]) if fechas else (None, f"el calendario no confirma que el INPC de {m} siga sin publicarse")


def arma(panel, ahora, codigo=None, corrida=None, cambios=None):
    """Los pronósticos de la ronda abierta, como {ruta: contenido}."""
    ronda, fecha = ronda_abierta(panel, ahora.date().isoformat())
    if not ronda:
        return {}, fecha
    datos, cambios, sellos = versiones.series(panel), revisiones.lee() if cambios is None else cambios, {}
    for objetivo, o in rivales.OBJETIVOS.items():
        for rival, r in o["rivales"].items():
            x = rivales.recorre(objetivo, rival, datos, cambios, ahora=ronda)[-1]
            if x["ronda"] != ronda:  # a este competidor le faltó un dato
                continue
            usadas = sorted({r["usa"], o["serie"]})
            sellos[f"{ronda}/{objetivo}--{rival}.json"] = dict(
                objetivo=objetivo, rival=rival, ronda=ronda, serie=o["serie"], periodo=x["periodo"], unidad=o["unidad"], valor=x["valor"], bandas=x["bandas"],
                sellado=ahora.isoformat(timespec="seconds"), dato_desde=fecha if x["periodo"] == ronda else f"{t.corre(x['periodo'], -1)}-01",
                insumos={s: dict(ultimo=max(datos[s]), valor=datos[s][max(datos[s])]) for s in usadas},
                datos_del_sitio=panel["estado"]["actualizado"], codigo=codigo, corrida=corrida)
    return sellos, f"ronda {ronda}, el INPC se publica el {fecha}"


def guarda(sellos):
    """Escribe solo los que no existen. Un sello guardado nunca se reescribe."""
    nuevos = []
    for ruta, x in sellos.items():
        destino = CARPETA / ruta
        if destino.exists():
            continue
        destino.parent.mkdir(parents=True, exist_ok=True)
        with destino.open("x") as fh:
            fh.write(json.dumps(x, ensure_ascii=False, indent=1) + "\n")
        nuevos.append(ruta)
    return nuevos


def lee():
    return [json.loads(a.read_text()) for a in sorted(CARPETA.glob("*/*.json"))]


def alterados(raiz=revisiones.RAIZ, carpeta="pronosticos/sellados"):
    """Archivos sellados cuyo contenido no es el del commit que los agregó. Necesita la historia completa de git."""
    git = lambda *a: subprocess.run(["git", "-C", str(raiz), "-c", "core.quotepath=off", *a], capture_output=True, text=True, check=True).stdout
    primero, commit = {}, None
    for linea in git("log", "-m", "--reverse", "--no-renames", "--diff-filter=A", "--format=commit %H", "--name-only", "--", carpeta).splitlines():
        if linea.startswith("commit "):
            commit = linea[7:]
        elif linea.endswith(".json"):
            primero.setdefault(linea, commit)
    malos = []
    for ruta, c in primero.items():
        if not (raiz / ruta).exists():
            malos.append(f"{ruta}: se borró")
        elif git("hash-object", ruta) != git("rev-parse", f"{c}:{ruta}"):
            malos.append(f"{ruta}: cambió después de sellarse")
    return malos


def invalidos(carpeta=None):
    """Sellos mal hechos: en otra ruta, sin corrida de GitHub Actions o con fecha igual o posterior a la del dato."""
    malos = []
    for a in sorted((carpeta or CARPETA).glob("*/*.json")):
        x = json.loads(a.read_text())
        if a.parent.name != x["ronda"] or a.stem != f"{x['objetivo']}--{x['rival']}":
            malos.append(f"{a.name}: la ruta no coincide con su contenido")
        if not re.fullmatch(r"https://github\.com/[^/]+/[^/]+/actions/runs/\d+", x["corrida"] or ""):
            malos.append(f"{a.name}: no trae la corrida de GitHub Actions que lo guardó")
        if x["sellado"][:10] >= x["dato_desde"]:
            malos.append(f"{a.name}: se selló cuando el dato ya podía conocerse")
    return malos


def repite(x, raiz=revisiones.RAIZ):
    """El mismo pronóstico, recalculado con la copia de los datos que había en el commit que lo selló."""
    copia = subprocess.run(["git", "-C", str(raiz), "show", f"{x['codigo']}:web/datos/panel.json"], capture_output=True, text=True, check=True).stdout
    cambios = [r for r in revisiones.lee() if r["capturado"] <= x["sellado"][:10]]
    return arma(json.loads(copia), dt.datetime.fromisoformat(x["sellado"]), cambios=cambios)[0][f"{x['ronda']}/{x['objetivo']}--{x['rival']}.json"]


def main():
    if "--repite" in sys.argv:
        x = json.loads(open(sys.argv[-1]).read())
        y = repite(x)
        igual = (x["valor"], x["bandas"]) == (y["valor"], y["bandas"])
        print(f"sellado: {x['valor']} {x['bandas']}", f"repetido: {y['valor']} {y['bandas']}", "coinciden" if igual else "NO coinciden", sep="\n")
        sys.exit(not igual)
    if "--revisa" in sys.argv:
        malos = alterados() + invalidos()
        print(*malos or [f"{len(lee())} sellos intactos"], sep="\n")
        sys.exit(bool(malos))
    env = os.environ
    en_actions = env.get("GITHUB_ACTIONS") == "true" and env.get("GITHUB_REF") == "refs/heads/main"
    corrida = f"{env['GITHUB_SERVER_URL']}/{env['GITHUB_REPOSITORY']}/actions/runs/{env['GITHUB_RUN_ID']}" if en_actions else None
    sellos, nota = arma(versiones.panel(), dt.datetime.now(dt.timezone.utc), env.get("GITHUB_SHA") if en_actions else None, corrida)
    print(nota)
    for ruta, x in sellos.items():
        print(f"  {ruta}: {x['valor']} {x['unidad']} para {x['periodo']}", f"80 %: {x['bandas']['80']}" if x["bandas"] else "sin banda")
    if not en_actions:
        print("Vista previa: los sellos solo se guardan desde GitHub Actions en main.")
        return
    nuevos = guarda(sellos)
    print(f"{len(nuevos)} sellos nuevos")
    if nuevos and "GITHUB_OUTPUT" in env:
        with open(env["GITHUB_OUTPUT"], "a") as fh:
            fh.write(f"ronda={nuevos[0].split('/')[0]}\n")


if __name__ == "__main__":
    main()
