"""La lectura propia: lo que el autor concluye de una Carta, y la apuesta con que pone a prueba su intuición.

La Carta la escriben reglas y termina con una pregunta. La respuesta la escribe una persona, en un archivo por día: lecturas/AAAA-MM-DD.md.
`nueva` da el enlace que abre en GitHub el archivo ya armado con la pregunta de ese día; al guardarlo queda la fecha en el historial, así que una
apuesta no se puede cambiar después de conocer el dato sin que se note. Si no hay lectura, la página no enseña nada. El formato está en
lecturas/README.md.
"""
import datetime as dt, re
from pathlib import Path
from urllib.parse import urlencode

from app import pronosticos, transforma as t

CARPETA = Path(__file__).parent.parent / "lecturas"
CAMPOS = {"Pregunta": "pregunta", "Mi lectura": "lectura", "Mi apuesta": "apuesta", "Probabilidad": "probabilidad", "Se comprueba el": "comprueba"}
PALABRAS = 80


def lee(texto, fecha):
    """Un archivo en sus partes. Lo que va entre <!-- y --> son indicaciones y no se publica. None si falta la lectura."""
    partes = re.split(r"^## +(.+?) *$", re.sub(r"<!--.*?-->", "", texto, flags=re.S), flags=re.M)
    d = {CAMPOS[k.strip()]: v.strip() for k, v in zip(partes[1::2], partes[2::2]) if k.strip() in CAMPOS and v.strip()}
    if "lectura" not in d:
        return None
    if "probabilidad" in d:
        n = re.fullmatch(r"(\d{1,3}) ?%?", d["probabilidad"])
        if not n or not 0 <= int(n[1]) <= 100:
            raise ValueError("la probabilidad va de 0 a 100 %")
        d["probabilidad"] = int(n[1])
    if "comprueba" in d:
        dt.date.fromisoformat(d["comprueba"])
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


def nueva(carta, texto):
    """Enlace a GitHub con el archivo de ese día ya empezado, o a editarlo si ya existe."""
    archivo = f"lecturas/{carta['fecha']}.md"
    if (CARPETA / f"{carta['fecha']}.md").exists():
        return f"{pronosticos.REPOSITORIO}/edit/main/{archivo}"
    p = carta["pregunta"] or dict(texto="", fecha=None)
    cuerpo = (f"# Lectura del {t.periodo(carta['fecha'])}\n\n<!-- {texto(carta['titular'])}. Escribe debajo de cada título y guarda con el botón verde. Lo que está entre estas marcas no se publica. -->\n\n"
              f"## Pregunta\n\n{texto(p['texto'])}\n\n## Mi lectura\n\n<!-- Hasta {PALABRAS} palabras: qué concluyes y qué te haría cambiar de opinión. -->\n\n\n"
              f"## Mi apuesta\n\n<!-- Opcional. Algo que se pueda comprobar: «la próxima inflación anual será menor que 4 %». -->\n\n\n## Probabilidad\n\n<!-- De 0 a 100 %. -->\n\n\n"
              f"## Se comprueba el\n\n{p['fecha'] or '<!-- AAAA-MM-DD -->'}\n")
    return f"{pronosticos.REPOSITORIO}/new/main?" + urlencode(dict(filename=archivo, value=cuerpo))
