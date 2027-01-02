"""El sello: cada pronóstico se guarda en un archivo antes de que salga el dato, y ese archivo ya no cambia.

    python -m lab.sello            # arma los pronósticos que toca sellar hoy; solo los guarda dentro de GitHub Actions
    python -m lab.sello --revisa   # falla si algún archivo sellado cambió o se borró
    python -m lab.sello --repite pronosticos/sellados/2026-12/inflacion_mes--encuesta.json   # vuelve a calcularlo con el código y los datos de entonces

La inflación tiene dos ventanas al mes. La primera va del INPC del mes anterior a la primera quincena; la segunda, de la encuesta
de Banxico al INPC del mes. Las del dólar, Banxico, el PIB y el IGAE están en lab/variables/. Una ventana que se pasó no se sella después: queda el hueco.
"""
import datetime as dt, json, os, re, subprocess, sys, tempfile, traceback
from pathlib import Path

from app import revisiones, transforma as t
from lab import rivales, versiones

CARPETA = revisiones.RAIZ / "pronosticos" / "sellados"


def ventanas(panel, hoy):
    """Lo que se puede sellar hoy: [(ronda, momento, fecha en que INEGI publica lo que cierra la ventana)].
    La fecha debe ser futura y del mes que toca. Así, una copia vieja del sitio no permite sellar después de la publicación."""
    d, calendario = versiones.series(panel), panel["calendario"] or []
    m = t.corre(max(d["mx_inflacion"]), -1)  # el primer mes sin INPC
    if m in d["mx_inflacion_mes"] or t.corre(m, 1) not in d["mx_inflacion_mes"]:  # las dos series salen juntas: si no coinciden, algo falló
        return []
    fecha = lambda mes, sirve: next((x["fecha"] for x in calendario if x["fecha"] > hoy and x["fecha"][:7] == mes and sirve(x["nombres"])), None)
    abiertas = [(m, "antes", fecha(m, lambda n: "Inflación quincenal" in n and "Inflación del mes" not in n) if f"{m}-q1" not in d["mx_inflacion_q"] else None),
                (m, "encuesta", fecha(t.corre(m, -1), lambda n: "Inflación del mes" in n) if m in d["mx_esperada_mes"] else None)]
    return [x for x in abiertas if x[2]]


def nombre(x):
    return f"{x['ronda']}/{x['objetivo']}--{x['rival']}{'--antes' if x['momento'] == 'antes' else ''}.json"


def _valor(x):
    """Las clases del INPC vienen juntas: de ellas se anota el promedio."""
    return round(sum(x) / len(x), 6) if isinstance(x, tuple) else x


def _dato_desde(ronda, periodo, fecha):
    """Cuándo empieza a conocerse el dato. Con la primera quincena ya se sabe la mitad del mes, y no sale antes de que esa quincena termine."""
    return fecha if periodo == ronda else f"{periodo}-16"


def arma(panel, ahora, codigo=None, corrida=None, cambios=None, componentes=None, clases=None):
    """Los pronósticos que se pueden sellar en este momento, como {ruta: contenido}. `componentes` y `clases` son otras copias de los índices quincenales."""
    datos, cambios, sellos = versiones.series(panel, componentes, clases), revisiones.lee() if cambios is None else cambios, {}
    for ronda, momento, fecha in ventanas(panel, ahora.date().isoformat()):
        conocido = rivales.visto(datos, cambios, ronda, momento, ahora=True)
        for (objetivo, rival), filas in rivales.recorre_varios(rivales.compiten(momento), datos, cambios, ahora=ronda, momento=momento).items():
            if not filas or filas[-1]["ronda"] != ronda:  # a este competidor le faltó un dato
                continue
            o, x = rivales.OBJETIVOS[objetivo], filas[-1]
            usa = o["rivales"][rival]["usa"]
            usadas = sorted({*([usa] if isinstance(usa, str) else usa), o["serie"]})
            s = dict(objetivo=objetivo, rival=rival, ronda=ronda, momento=momento, serie=o["serie"], periodo=x["periodo"], unidad=o["unidad"], valor=x["valor"],
                     bandas=x["bandas"], sellado=ahora.isoformat(timespec="seconds"), dato_desde=_dato_desde(ronda, x["periodo"], fecha),
                     insumos={i: dict(ultimo=max(conocido[i]), valor=_valor(conocido[i][max(conocido[i])])) for i in usadas},
                     datos_del_sitio=panel["estado"]["actualizado"], codigo=codigo, corrida=corrida)
            sellos[nombre(s)] = s
    return sellos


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
    return [_abre(a) for a in sorted(CARPETA.glob("*/*.json"))]


def _abre(archivo):
    return dict(momento="encuesta") | json.loads(archivo.read_text())  # los primeros sellos no traían el momento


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
        x = _abre(a)
        if f"{a.parent.name}/{a.name}" != nombre(x):
            malos.append(f"{a.name}: la ruta no coincide con su contenido")
        if not re.fullmatch(r"https://github\.com/[^/]+/[^/]+/actions/runs/\d+", x["corrida"] or ""):
            malos.append(f"{a.name}: no trae la corrida de GitHub Actions que lo guardó")
        if x["sellado"][:10] >= x["dato_desde"]:
            malos.append(f"{a.name}: se selló cuando el dato ya podía conocerse")
    return malos


def repite(x, raiz=revisiones.RAIZ):
    """El mismo pronóstico, recalculado con la copia de los datos que había en el commit que lo selló."""
    copia = lambda ruta, **k: subprocess.run(["git", "-C", str(raiz), "show", f"{x['codigo']}:{ruta}"], capture_output=True, text=True, **k).stdout
    if x["objetivo"] not in rivales.OBJETIVOS:
        archivos = {k: copia(f"datos/{a}.json", check=True) for k, a in dict(variables="variables", fotos="pib_fotos", decisiones="decisiones", boletines="boletines").items()}
        return _motor().arma(json.loads(copia("web/datos/panel.json", check=True)), dt.datetime.fromisoformat(x["sellado"]), **archivos)[nombre(x)]
    # Los sellos anteriores a cada modelo no tenían su archivo y no lo usan.
    vacio = '{"periodos":[],"indices":{}}'
    componentes, clases = copia("datos/inpc_componentes.json") or vacio, copia("datos/inpc_clases.json") or vacio
    cambios = [r for r in revisiones.lee() if r["capturado"] <= x["sellado"][:10]]
    return arma(json.loads(copia("web/datos/panel.json", check=True)), dt.datetime.fromisoformat(x["sellado"]), cambios=cambios, componentes=componentes, clases=clases)[nombre(x)]


def repite_como_entonces(archivo, raiz=revisiones.RAIZ):
    """Corre `--repite` con la versión del código que selló, en una copia temporal, y devuelve su código de salida: 0 si coincide.
    El código de hoy no sirve para eso: un modelo cambia, o pide una serie que aquel día no existía."""
    git = lambda *a: subprocess.run(["git", "-C", str(raiz), *a], capture_output=True, text=True)
    commit = _abre(archivo)["codigo"]
    if git("cat-file", "-e", f"{commit}^{{commit}}").returncode:
        sys.exit(f"Falta el commit {commit}. Baja la historia completa con: git fetch --unshallow")
    with tempfile.TemporaryDirectory() as carpeta:
        copia = Path(carpeta) / "entonces"
        try:
            git("worktree", "add", "--detach", str(copia), commit).check_returncode()
            return subprocess.run([sys.executable, "-m", "lab.sello", "--repite", str(archivo.resolve())], cwd=copia, env=os.environ | {"SELLO_AQUI": "1"}).returncode
        finally:
            git("worktree", "remove", "--force", str(copia))


def _motor():
    from lab.variables import motor  # él importa este archivo
    return motor


def numeros(x):
    """Todas las cifras de un pronóstico: el punto y sus bandas, o las tres probabilidades de una decisión."""
    return [*(x["valor"].values() if isinstance(x["valor"], dict) else [x["valor"]]), *(v for b in (x["bandas"] or {}).values() for v in b)]


def main():
    if "--repite" in sys.argv:
        archivo = Path(sys.argv[-1])
        if "SELLO_AQUI" not in os.environ:
            sys.exit(repite_como_entonces(archivo))
        x = _abre(archivo)
        y = repite(x)
        igual = len(numeros(x)) == len(numeros(y)) and all(abs(a - b) < 2e-4 for a, b in zip(numeros(x), numeros(y)))  # otro procesador puede mover el cuarto decimal
        print(f"sellado: {x['valor']} {x['bandas']}", f"repetido: {y['valor']} {y['bandas']}", "coinciden" if igual else "NO coinciden", sep="\n")
        sys.exit(not igual)
    if "--revisa" in sys.argv:
        malos = alterados() + invalidos()
        print(*malos or [f"{len(lee())} sellos intactos"], sep="\n")
        sys.exit(bool(malos))
    env = os.environ
    en_actions = env.get("GITHUB_ACTIONS") == "true" and env.get("GITHUB_REF") == "refs/heads/main"
    corrida = f"{env['GITHUB_SERVER_URL']}/{env['GITHUB_REPOSITORY']}/actions/runs/{env['GITHUB_RUN_ID']}" if en_actions else None
    panel, ahora, sellos, fallas = versiones.panel(), dt.datetime.now(dt.timezone.utc), {}, []
    for que, f in (("inflación", arma), ("dólar, Banxico, PIB e IGAE", _motor().arma)):
        try:
            sellos |= f(panel, ahora, env.get("GITHUB_SHA") if en_actions else None, corrida)
        except Exception as e:  # una falla en unos no debe dejar sin sello a los otros: la ventana puede cerrarse mañana
            traceback.print_exc()
            fallas.append(f"No se pudo armar el sello de {que}: {type(e).__name__}: {e}.")
    print("Se puede sellar:" if sellos else "Hoy no hay ninguna ventana abierta.")
    for ruta, x in sellos.items():
        print(f"  {ruta}: {x['valor']} {x['unidad']} para {x['periodo']}", f"80 %: {x['bandas']['80']}" if x["bandas"] else "sin banda")
    nuevos = guarda(sellos) if en_actions else []
    print(f"{len(nuevos)} sellos nuevos" if en_actions else "Vista previa: los sellos solo se guardan desde GitHub Actions en main.")
    if en_actions and "GITHUB_OUTPUT" in env:
        with open(env["GITHUB_OUTPUT"], "a") as fh:
            if nuevos:
                fh.write("\n".join(["nuevos<<FIN", *(f"pronosticos/sellados/{r}" for r in nuevos), "FIN", ""]))
            fh.write(f"avisos={' '.join(' '.join(fallas).split())}\n")
    if fallas and not en_actions:
        sys.exit("\n".join(fallas))


if __name__ == "__main__":
    main()
