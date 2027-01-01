"""El logotipo: un ojo dibujado con cuadros, como los íconos de las primeras computadoras, con un párpado que lo cierra.

    svg()                   el ojo dentro de una página; sus colores y el parpadeo están en web/css/base.css
    cuadros(OJO)            cada cuadro con su columna, su renglón y su letra, para dibujarlo en una imagen
    python -m app.marca     vuelve a escribir web/img/marca.svg, el ícono de la pestaña

Una letra por cuadro. K son las pestañas, W lo blanco, I el aro del iris, M el iris castaño, J su parte clara y el
lagrimal, P la pupila y H el brillo. B es el párpado y la sombra que deja, V su luz, C su orilla y L el borde de abajo.
"""
from pathlib import Path

OJO = """
.........CCCCCCCC.......
......CCCBBBBBBBBCCC....
....CCBBBBBBBBBBBBBBCC..
...CBBBBKKKKKKKKKKBBBC..
..CBBBKKKKKKKKKKKKKKBBC.
..BBKKKKBIIIIIIIBBKKKBK.
.BBKKKBBIMMMMMMMIBBBKKK.
.BKKBWWIMHHPPPMMMIWWBKKK
.KKWWWWIMHHPPPPMMIWWWWK.
.KWWWWWIMMPPPPPMMIWWWWK.
KJJWWWWIMJPPPPPJMIWWWBK.
.KJWWWWIMJJPPPJJMIWWWK..
..LLLWWWIJJJJJJJIWWWL...
.....LLLWIJJJJJIWBLL....
........LLLLLLLLLL......
""".strip().split("\n")
# el párpado, de arriba abajo en tres pasos; cada uno se pone encima del ojo abierto. Los dos renglones de más son pestañas
PARPADO = [x.strip().split("\n") for x in ("""
........................
........................
........................
........BBBBBBBBBB......
......BBBBBBBBBBBBBB....
....BBBBBBBBBBBBBBBBB.B.
...BBBBKKKKKKKKKKKBBBBB.
..BBBKKKKKKKKKKKKKKKBBB.
.BBBKKK...........KKKKK.
.KKK....................
........................
........................
........................
........................
........................
........................
........................
""", """
........................
........................
........................
........BBBBBBBBBB......
......BBBBBBBBBBBBBB....
....BBBBBVVVVVVBBBBBB.B.
...BBBBBBBBBBBBBBBBBBBB.
..BBBBBBBBBBBBBBBBBBBBB.
.BBBBBBBBBBBBBBBBBBBBBB.
.BBBBBBBBBBBBBBBBBBBBBK.
.KKBBBKKKKKKKKKKKKKBBK..
...KKKKKKKKKKKKKKKKKK...
........................
........................
........................
........................
........................
""", """
........................
........................
........................
........BBBBBBBBBB......
......BBBBBBBBBBBBBB....
....BBBBBBBBBBBBBBBBB.B.
...BBBBBBVVVVVVBBBBBBBB.
..BBBBBVVVVVVVVVVBBBBBB.
.BBBBBBBBBBBBBBBBBBBBBB.
.BBBBBBBBBBBBBBBBBBBBBB.
KBBBBBBBBBBBBBBBBBBBBBK.
.KBBBBBBBBBBBBBBBBBBBKK.
..KKKBBBBBBBBBBBBBBBK..K
....KKKKBBBBBBBBBBKKK...
...K....KKKKKKKKKK...K..
........K...K...K.......
.......K....K....K......
""")]
# en la pestaña hay 16 cuadros de ancho: el mismo ojo, más chico
CHICO = """
....CCCCCCCC....
..CCBBBBBBBBCC..
.BBKKKKKKKKKKBB.
BKKKBIIIIIIBKKKK
KKWWIHHPPMIWWKK.
KWWWIHPPPMIWWWK.
.JWWIJPPPJIWWK..
..LLWIJJJIWLL...
....LLLLLLL.....
""".strip().split("\n")
COLOR = dict(K="#1e1912", W="#faf5ea", H="#faf5ea", I="#522f14", M="#7a4a22", J="#c0935a", P="#0d0b08", B="#d6c49d", V="#e6d9bf", C="#a98f5c", L="#8b7a56")


def cuadros(ojo):
    return [(x, y, c) for y, fila in enumerate(ojo) for x, c in enumerate(fila) if c != "."]


def _trazos(ojo):
    """Un trazo por color, con los cuadros seguidos en una sola pieza."""
    de = {}
    for y, fila in enumerate(ojo):
        x = 0
        while x < len(fila):
            n = next((i for i in range(x, len(fila)) if fila[i] != fila[x]), len(fila)) - x
            if fila[x] != ".":
                de.setdefault(fila[x], []).append(f"M{x} {y}h{n}v1h-{n}z")
            x += n
    return de


def _pinta(dibujo):
    return "".join(f'<path class="o{c}" d="{"".join(t)}"/>' for c, t in _trazos(dibujo).items())


def svg():
    """El ojo abierto y, encima, una tira con el párpado: un cuadro vacío y sus tres pasos. Solo se ve uno, y `parpadea` mueve la tira."""
    ancho, alto = len(OJO[0]), len(PARPADO[0])
    tira = ["." * ancho + "".join(renglon) for renglon in zip(*PARPADO)]
    return (f'<svg class="marca" viewBox="0 0 {ancho} {len(OJO)}" shape-rendering="crispEdges" aria-hidden="true">{_pinta(OJO)}'
            f'<svg width="{ancho}" height="{alto}"><g class="parpado">{_pinta(tira)}</g></svg></svg>')


def icono():
    """El de la pestaña. Se dibuja sobre beige para que el contorno se vea también en un navegador oscuro."""
    alto = (16 - len(CHICO)) // 2
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" shape-rendering="crispEdges"><path fill="#f0e6d2" d="M0 0h16v16H0z"/><g transform="translate(0 {alto})">'
            + "".join(f'<path fill="{COLOR[c]}" d="{"".join(t)}"/>' for c, t in _trazos(CHICO).items()) + "</g></svg>\n")


if __name__ == "__main__":
    ruta = Path(__file__).parent.parent / "web" / "img" / "marca.svg"
    ruta.write_text(icono(), encoding="utf-8")
    print("Escribí", ruta)
