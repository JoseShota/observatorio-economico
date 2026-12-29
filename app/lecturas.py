"""Las lecturas propias: lo que el autor concluye de un dato y la apuesta con que pone a prueba su intuición.

La Carta la escriben reglas y termina con una pregunta. La respuesta la escribe una persona en /cuaderno/escribir y se guarda en un archivo por día,
lecturas/AAAA-MM-DD.md. Al quedar en el repositorio, el historial guarda la fecha: una apuesta no se puede cambiar después de conocer el dato sin que se
note. El formato está en lecturas/README.md.

    python -m app.lecturas        # comprueba que cada archivo se entiende y que ninguna apuesta cambió desde que se guardó
"""
import base64, datetime as dt, os, re, subprocess, sys
from pathlib import Path
from urllib.parse import urlencode

import httpx

from app import apuestas, pronosticos, transforma as t

CARPETA = Path(__file__).parent.parent / "lecturas"
CAMPOS = {"Dato": "dato", "Pregunta": "pregunta", "Mis respuestas": "respuestas", "Mi lectura": "lectura", "Qué me haría cambiar de opinión": "cambio", "Mi apuesta": "apuesta", "Cómo se califica": "regla",
          "Probabilidad": "probabilidad", "Lo que suele pasar": "habitual", "Se comprueba el": "comprueba", "Se cumplió": "cumplio", "Qué aprendí": "aprendi"}
TITULOS = {v: k for k, v in CAMPOS.items()}
SELLADOS = ("apuesta", "regla", "probabilidad", "habitual", "comprueba")  # lo que no puede cambiar después de guardarse
PALABRAS = 80
LARGO = 7500  # una dirección más larga que esto GitHub la rechaza
RAMA = "main"


# ---------------------------------------------------------------- leer
def _por_ciento(x):
    n = re.fullmatch(r"(\d{1,3}) ?%?", x)
    if not n or not 0 <= int(n[1]) <= 100:
        raise ValueError("la probabilidad va de 0 a 100 %")
    return int(n[1])


def _respuestas(texto):
    """[{pregunta, ojo, era, texto}]. La línea «A ojo: alto. Con el dato: normal.» es lo que contestó antes de verlo."""
    partes, lista = re.split(r"^### +(.+?) *$", texto, flags=re.M), []
    for titulo, x in zip(partes[1::2], partes[2::2]):
        m = re.match(r"A ojo: (.+?)\. Con el dato: (.+?)\.\s*", x.strip())
        lista.append(dict(pregunta=titulo, ojo=m and m[1], era=m and m[2], texto=x.strip()[m.end() if m else 0:].strip()))
    return lista


def lee(texto, fecha):
    """Un archivo en sus partes. Lo que va entre <!-- y --> son indicaciones y no se publica. None si falta la lectura."""
    partes = re.split(r"^## +(.+?) *$", re.sub(r"<!--.*?-->", "", texto, flags=re.S), flags=re.M)
    d = {CAMPOS[k.strip()]: v.strip() for k, v in zip(partes[1::2], partes[2::2]) if k.strip() in CAMPOS and v.strip()}
    if "lectura" not in d:
        return None
    for k in {"probabilidad", "habitual"} & set(d):
        d[k] = _por_ciento(d[k])
    if "comprueba" in d:
        dt.date.fromisoformat(d["comprueba"])
    if "regla" in d:
        d["regla"] = apuestas.lee(d["regla"])
        if "apuesta" not in d or "probabilidad" not in d:
            raise ValueError("una apuesta que se califica sola necesita su oración y su probabilidad")
    if "cumplio" in d:
        if d["cumplio"].lower().rstrip(".") not in ("sí", "si", "no"):
            raise ValueError("«Se cumplió» se contesta con sí o no")
        d["cumplio"] = d["cumplio"].lower()[0] == "s"
    if "respuestas" in d:
        d["respuestas"] = _respuestas(d["respuestas"])
    return dict(fecha=fecha) | d


def todas():
    """De la más nueva a la más vieja. Un archivo mal escrito se salta aquí y falla en las pruebas."""
    lista = []
    for a in sorted(CARPETA.glob("????-??-??.md"), reverse=True):
        try:
            x = lee(a.read_text(), a.stem)
        except ValueError:
            continue
        if x:
            lista.append(x)
    return lista


def resultado(x, panel):
    """Cómo va la apuesta de una lectura. None si no lleva. La que se escribió con palabras propias la califica su autor en «Se cumplió»."""
    if "regla" in x:
        return apuestas.califica(x["regla"], panel, x["fecha"])
    if "apuesta" in x:
        return dict(estado="abierta" if "cumplio" not in x else "cumplida" if x["cumplio"] else "fallida", valor=None, cifra=None)


def marcador(lista, panel):
    """El puntaje de todas las apuestas con probabilidad que ya se pueden calificar."""
    pares = [(x, resultado(x, panel)) for x in lista if "probabilidad" in x]
    return apuestas.marcador([dict(probabilidad=x["probabilidad"], paso=y["estado"] == "cumplida", habitual=x.get("habitual")) for x, y in pares if y and y["estado"] in ("cumplida", "fallida")])


def a_ojo(lista):
    """Por pregunta, cuántas veces acertó antes de ver el dato: {pregunta: (aciertos, veces)}."""
    d = {}
    for x in lista:
        for q in x.get("respuestas", []):
            if q["ojo"]:
                a, n = d.get(q["pregunta"], (0, 0))
                d[q["pregunta"]] = (a + (q["ojo"] == q["era"]), n + 1)
    return d


# ---------------------------------------------------------------- escribir
def limpia(x):
    """Un texto que se puede guardar sin que rompa el archivo: sin títulos ni comentarios de Markdown y sin renglones vacíos de más."""
    x = re.sub(r"^[ \t]*#+[ \t]*", "", x.replace("\r", ""), flags=re.M).replace("<!--", "").replace("-->", "")
    return re.sub(r"\n{3,}", "\n\n", x).strip()


def arma(fecha, campos):
    """El archivo de un día. `campos` usa los nombres de CAMPOS; los que faltan no salen. `respuestas` es la misma lista que da `lee`."""
    def pon(k, v):
        if k == "respuestas":
            return "\n\n".join(f"### {q['pregunta']}\n\n" + "\n\n".join(x for x in (f"A ojo: {q['ojo']}. Con el dato: {q['era']}." if q["ojo"] else "", limpia(q["texto"])) if x) for q in v)
        return f"`{apuestas.escribe(v)}`" if k == "regla" else f"{v} %" if k in ("probabilidad", "habitual") else ("Sí" if v else "No") if k == "cumplio" else limpia(v)
    texto = f"# Lectura del {t.periodo(fecha)}\n" + "".join(f"\n## {titulo}\n\n{pon(k, campos[k])}\n" for titulo, k in CAMPOS.items() if campos.get(k) not in (None, "", []))
    if lee(texto, fecha) is None:
        raise ValueError("falta tu lectura")
    return texto


def con_leccion(texto, fecha, aprendi, cumplio=None):
    """El mismo archivo con lo que se aprendió al final. Lo demás no se toca."""
    x = lee(texto, fecha)
    if not x or not limpia(aprendi):
        raise ValueError("falta lo que aprendiste")
    if "aprendi" in x or "cumplio" in x:
        raise ValueError("esta lectura ya está cerrada")
    extra = "" if cumplio is None or "regla" in x else f"\n## {TITULOS['cumplio']}\n\n{'Sí' if cumplio else 'No'}\n"
    return texto.rstrip("\n") + f"\n{extra}\n## {TITULOS['aprendi']}\n\n{limpia(aprendi)}\n"


def archivo(fecha):
    return f"lecturas/{fecha}.md"


def existe(fecha):
    return (CARPETA / f"{fecha}.md").exists()


def enlace(fecha, texto):
    """La página de GitHub que guarda el archivo ya escrito con un botón. None si no cabe en una dirección: entonces se copia y se pega."""
    x = f"{pronosticos.REPOSITORIO}/new/{RAMA}?" + urlencode(dict(filename=archivo(fecha), value=texto, message=f"Lectura del {t.periodo(fecha)}"))
    return x if len(x) <= LARGO else None


def edita(fecha):
    return f"{pronosticos.REPOSITORIO}/edit/{RAMA}/{archivo(fecha)}"


# ---------------------------------------------------------------- guardar en GitHub sin salir del sitio
class NoSePudo(Exception):
    """GitHub no aceptó el cambio. El mensaje es para quien escribe."""


def _github(metodo, fecha, **cuerpo):
    direccion = pronosticos.REPOSITORIO.replace("https://github.com/", "https://api.github.com/repos/") + "/contents/" + archivo(fecha)
    try:
        r = httpx.request(metodo, direccion, params=dict(ref=RAMA) if metodo == "GET" else None, json=cuerpo or None, timeout=20,
                          headers={"Authorization": f"Bearer {os.environ['CUADERNO_GITHUB'].strip()}", "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"})
    except httpx.HTTPError:
        raise NoSePudo("GitHub no respondió. Tu texto sigue en este dispositivo; inténtalo en un minuto.")
    if r.status_code in (401, 403):
        raise NoSePudo("GitHub no aceptó la clave del sitio: venció o no tiene permiso para escribir en el repositorio.")
    if r.status_code in (409, 422):
        raise NoSePudo("Ya hay una lectura guardada con esta fecha.")
    if r.status_code == 404:
        raise NoSePudo("GitHub no encontró esa lectura." if metodo == "GET" else "La clave del sitio no alcanza a ver el repositorio.")
    if r.is_error:
        raise NoSePudo(f"GitHub contestó con un error ({r.status_code}). Inténtalo en un minuto.")
    return r.json()


def guarda(fecha, texto):
    """Un archivo nuevo. Si ya hay uno de ese día GitHub lo rechaza, porque no se le manda la versión que reemplazaría."""
    r = _github("PUT", fecha, message=f"Lectura del {t.periodo(fecha)}", branch=RAMA, content=base64.b64encode(texto.encode()).decode())
    return r["commit"]["html_url"]


def aprende(fecha, aprendi, cumplio=None):
    """Agrega la lección a una lectura ya guardada, leyendo de GitHub la versión vigente."""
    hoy = _github("GET", fecha)
    texto = con_leccion(base64.b64decode(hoy["content"]).decode(), fecha, aprendi, cumplio)
    r = _github("PUT", fecha, message=f"Qué aprendí de la lectura del {t.periodo(fecha)}", branch=RAMA, sha=hoy["sha"], content=base64.b64encode(texto.encode()).decode())
    return r["commit"]["html_url"]


# ---------------------------------------------------------------- vigilar que ninguna apuesta cambie
def _git(*x):
    return subprocess.run(["git", "-C", str(CARPETA), *x], capture_output=True, text=True, check=True).stdout


def cambios():
    """Lo que se movió en cada apuesta desde que se guardó, según la historia de git. Una lista vacía es buena noticia."""
    fallas = []
    for a in sorted(CARPETA.glob("????-??-??.md")):
        try:
            x = lee(a.read_text(), a.stem)
        except ValueError as e:
            fallas.append(f"{a.name}: {e}")
            continue
        altas = _git("log", "--diff-filter=A", "--format=%H", "--", a.name).split()
        if not x or not altas:  # todavía no se guarda en git
            continue
        primera = lee(_git("show", f"{altas[-1]}:./{a.name}"), a.stem) or {}
        fallas += [f"{a.name}: cambió «{TITULOS[k]}» después de guardarse" for k in SELLADOS if primera.get("apuesta") and primera.get(k) != x.get(k)]
        if "regla" in x and (dia := _git("show", "-s", "--format=%cs", altas[-1]).strip()) > (dt.date.fromisoformat(a.stem) + dt.timedelta(1)).isoformat():
            fallas.append(f"{a.name}: se guardó el {t.periodo(dia)}, después de su fecha")
    borradas = {x for x in _git("log", "--diff-filter=D", "--format=", "--name-only", "--relative", "--", "*.md").split() if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.md", x)}
    return fallas + [f"{x}: se borró" for x in sorted(borradas) if not (CARPETA / x).exists()]


if __name__ == "__main__":
    mal = cambios()
    print(*(mal or [f"{len(todas())} lecturas en orden"]), sep="\n")
    sys.exit(bool(mal))
