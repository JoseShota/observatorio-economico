"""El logotipo: un ojo dibujado con cuadros, como los íconos de las primeras computadoras. En la pupila hay tres barras y la última es verde, porque en
todo el sitio el verde es el último dato.

    svg()                   el ojo dentro de una página; toma sus colores de web/css/base.css
    cuadros(OJO)            cada cuadro con su columna, su renglón y su letra, para dibujarlo en una imagen
    python -m app.marca     vuelve a escribir web/img/marca.svg, el ícono de la pestaña

Una letra por cuadro: K es el contorno, W lo blanco, I el iris, P la pupila, H el brillo y G el último dato.
"""
from pathlib import Path

OJO = """
...K......K......K...
....K.....K.....K....
.K..K..KKKKKKK..K..K.
..K..KKWWWWWWWKK..K..
...KKWWIIIIIIIWWKK...
..KWWWIIPPPPPIIWWWK..
.KWWWIIPPPPPGPIIWWWK.
KWWWWIIPPPHPGPIIWWWWK
KWWWWIIPHPHPGPIIWWWWK
.KWWWIIPHPHPGPIIWWWK.
..KWWWIIPPPPPIIWWWK..
...KKWWIIIIIIIWWKK...
.....KKWWWWWWWKK.....
.......KKKKKKK.......
""".strip().split("\n")
# en la pestaña hay 16 cuadros de ancho: el mismo ojo, más chico
CHICO = """
..K....K.....K..
...K...K....K...
.....KKKKKK.....
...KKWIIIIWKK...
..KWWIPPPPIWWK..
.KWWIPPPPGPIWWK.
KWWWIPPHPGPIWWWK
KWWWIPPHPGPIWWWK
.KWWIPPPPPPIWWK.
..KWWIPPPPIWWK..
...KKWIIIIWKK...
.....KKKKKK.....
""".strip().split("\n")
COLOR = dict(K="#1e1912", W="#faf5ea", I="#2f5a9c", P="#0d0b08", H="#faf5ea", G="#3ddc84")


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


def svg(ojo=OJO, clase="marca"):
    return (f'<svg class="{clase}" viewBox="0 0 {len(ojo[0])} {len(ojo)}" shape-rendering="crispEdges" aria-hidden="true">'
            + "".join(f'<path class="o{c}" d="{"".join(t)}"/>' for c, t in _trazos(ojo).items()) + "</svg>")


def icono():
    """El de la pestaña. Se dibuja sobre beige para que el contorno se vea también en un navegador oscuro."""
    alto = (16 - len(CHICO)) // 2
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" shape-rendering="crispEdges"><path fill="#f0e6d2" d="M0 0h16v16H0z"/><g transform="translate(0 {alto})">'
            + "".join(f'<path fill="{COLOR[c]}" d="{"".join(t)}"/>' for c, t in _trazos(CHICO).items()) + "</g></svg>\n")


if __name__ == "__main__":
    ruta = Path(__file__).parent.parent / "web" / "img" / "marca.svg"
    ruta.write_text(icono(), encoding="utf-8")
    print("Escribí", ruta)
