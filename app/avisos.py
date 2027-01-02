"""Qué falló en lo que corre solo, desde cuándo y si ya hay que hacer algo.

El trabajo diario consulta unas veinte fuentes y casi siempre alguna tarda en responder. Si cada tropiezo avisa, se aprende a no leer los avisos. Por eso una
falla se anota con su fecha en datos/avisos/ y solo se avisa si lleva DURA días o si no se va a arreglar sola. El aviso es uno, en GitHub y asignado al
autor: se abre, se corrige y se cierra solo. /autor dice lo mismo. docs/autor.md lo explica.

    python -m app.avisos datos            # anota lo que dejó cada paso del trabajo, que llega en la variable PASOS
    python -m app.avisos datos --avisa    # abre, corrige o cierra el aviso, y termina en rojo si algo necesita atención
"""
import datetime as dt, json, os, re, sys
from pathlib import Path

CARPETA = Path(__file__).parent.parent / "datos" / "avisos"
DURA = 2  # días seguidos fallando
TITULO = "Algo de Oferta y Mirada necesita atención"
# El identificador de cada paso en su archivo de .github/workflows/ y qué decir si se detuvo antes de terminar.
PASOS = dict(
    datos=dict(microdatos="No se pudieron leer las encuestas de INEGI (ENOE y ENIGH)", canasta="No se pudieron actualizar los productos del INPC", componentes="No se pudieron actualizar los componentes del INPC",
               decisiones="No se pudieron actualizar las decisiones de Banxico", imss="No se pudo actualizar el empleo del IMSS",
               estados="No se pudieron actualizar las remesas y el crédito por estado", externos="No se pudieron actualizar los aranceles ni los índices de incertidumbre, riesgo y condiciones financieras", variables="No se pudo actualizar lo que usan los pronósticos del dólar, Banxico y el PIB",
               boletines="No se pudieron leer los boletines de INEGI que usa el pronóstico del IGAE",
               datos="No se pudieron copiar las series del sitio ni anotar sus cambios", pruebas="Los datos de hoy no pasaron las pruebas, así que no se guardaron", guardar="No se pudieron guardar los datos en el repositorio",
               lanzar="No se pudieron lanzar los pronósticos"),
    pronosticos=dict(sello="No se pudieron sellar los pronósticos", intactos="Un pronóstico ya sellado cambió", califica="No se pudieron calificar los pronósticos de inflación",
                     variables="No se pudieron calificar el dólar, Banxico, el PIB y el IGAE", guardar="No se pudieron guardar los pronósticos en el repositorio", firma="No se pudieron firmar los sellos nuevos"))
# Lo que no se arregla esperando, o no puede esperar: un pronóstico que no se sella antes del dato ya no se sella.
URGENTES = {"pruebas", "guardar", "sello", "intactos", "firma"}
URGE = re.compile(r"^Carta: |CambioDeCanasta|^La clave de GitHub")


def entrega(avisos):
    """Deja los avisos de un paso donde los lee el resto del trabajo de GitHub. Fuera de ahí no hace nada."""
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a") as fh:
            fh.write("avisos=" + " | ".join(" ".join(a.split()) for a in avisos) + "\n")


def de_los_pasos(origen, pasos):
    """{clave: texto} de lo que salió mal. La clave no lleva números, para que la misma falla se reconozca al día siguiente aunque cambie su fecha."""
    x = {}
    for id, dice in PASOS[origen].items():
        p = pasos.get(id) or {}
        if p.get("outcome") == "failure":
            x[id] = dice
        for texto in filter(None, ((p.get("outputs") or {}).get("avisos") or "").split(" | ")):
            clave = f"{id}/" + re.sub(r"\d+", "#", texto.split(": ")[0])
            x[clave] = f"{x[clave]}; {texto}" if clave in x else texto
    return x


def al_dia(antes, ahora, hoy):
    """Lo que falla hoy, con el día en que empezó. Lo que ya no falla se olvida."""
    return {k: dict(desde=antes.get(k, {}).get("desde", hoy.isoformat()), texto=v) for k, v in ahora.items()}


def guardado():
    return {o: json.loads(a.read_text()) if (a := CARPETA / f"{o}.json").exists() else {} for o in PASOS}


def escribe(origen, x):
    CARPETA.mkdir(parents=True, exist_ok=True)
    (CARPETA / f"{origen}.json").write_text(json.dumps(x, ensure_ascii=False, indent=1) + "\n")


def separa(estado, hoy):
    """(lo que necesita atención, lo que se está viendo si se arregla solo): dos listas de {clave, desde, texto}, de lo más viejo a lo más nuevo."""
    todo = sorted((dict(clave=f"{o}/{k}", **v) for o, x in estado.items() for k, v in x.items()), key=lambda a: (a["desde"], a["clave"]))
    urge = lambda a: a["clave"].split("/")[1] in URGENTES or bool(URGE.search(a["texto"])) or (hoy - dt.date.fromisoformat(a["desde"])).days >= DURA
    return [a for a in todo if urge(a)], [a for a in todo if not urge(a)]


# ---------------------------------------------------------------- el aviso en GitHub
def _claves(cuerpo):
    m = re.search(r"<!-- claves: (.*?) -->", cuerpo or "")
    return set(json.loads(m[1])) if m else set()


def _renglon(a):
    from app import transforma as t
    return f"- {a['texto'].rstrip('.')}. Desde el {t.periodo(a['desde'])}."


def cuerpo(lista, corrida):
    from app.revisiones import SITIO
    return "\n".join(["Algo de lo que corre solo lleva días fallando o no se va a arreglar solo:", "", *map(_renglon, lista), "",
                      "**Qué hacer:** pídele a Claude que revise este aviso. Mientras tanto el sitio sigue en línea con la última copia buena de cada dato.", "",
                      f"[La corrida que lo encontró]({corrida}) · [La mesa del autor]({SITIO}/autor)", "", "Este aviso se corrige y se cierra solo cuando todo vuelve a funcionar.", "",
                      f"<!-- claves: {json.dumps([a['clave'] for a in lista], ensure_ascii=False)} -->"])


def avisa(lista, corrida):
    """Deja un solo aviso abierto con lo que hay en `lista`, o ninguno. Corregir el texto no manda correo; algo nuevo sí, con un comentario."""
    from app import github
    abiertos = github.pide("GET", "issues", params=dict(state="open", per_page=100))
    a = next((x for x in abiertos if x["title"] == TITULO and x["user"]["type"] == "Bot" and "pull_request" not in x), None)  # cualquiera puede escribir otro con el mismo título
    if not lista:
        if a:
            github.pide("POST", f"issues/{a['number']}/comments", body="Todo volvió a funcionar.")
            github.pide("PATCH", f"issues/{a['number']}", state="closed")
        return
    texto = cuerpo(lista, corrida)
    if not a:
        github.pide("POST", "issues", title=TITULO, body=texto, assignees=[github.REPOSITORIO.split("/")[-2]])
        return
    nuevos = [x for x in lista if x["clave"] not in _claves(a["body"])]
    github.pide("PATCH", f"issues/{a['number']}", body=texto)
    if nuevos:
        github.pide("POST", f"issues/{a['number']}/comments", body="\n".join(["También falla esto:", "", *map(_renglon, nuevos)]))


def main():
    origen, pasos, hoy, e = sys.argv[1], json.loads(os.environ["PASOS"]), dt.datetime.now(dt.timezone.utc).date(), os.environ
    estado = guardado()
    estado[origen] = al_dia(estado[origen], de_los_pasos(origen, pasos), hoy)
    atender, mirar = separa(estado, hoy)
    print("Necesita atención:", *([a["texto"] for a in atender] or ["nada"]), "Se está viendo si se arregla solo:", *([a["texto"] for a in mirar] or ["nada"]), sep="\n  ")
    if "--avisa" not in sys.argv:
        escribe(origen, estado[origen])
        return
    avisa(atender, f"{e['GITHUB_SERVER_URL']}/{e['GITHUB_REPOSITORY']}/actions/runs/{e['GITHUB_RUN_ID']}")
    if atender:
        sys.exit("::error::" + " | ".join(a["texto"] for a in atender))


if __name__ == "__main__":
    main()
