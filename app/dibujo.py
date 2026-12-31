"""Dibujos que salen escritos del servidor: líneas, la malla de cien puntos y la regla de diez años. Los colores están en web/css/base.css.

El verde es siempre el último dato y nada más. La línea principal va en el color de la tinta azul; una segunda serie, en gris y punteada.
"""
import math
from html import escape

from app import transforma as t

W, H = 250, 108  # las pequeñas se dibujan a su tamaño real, para que la letra no se encoja


def pos(p):
    """El periodo en años decimales."""
    a = int(p[:4])
    if len(p) == 4:
        return a + .5
    if "Q" in p:
        return a + (int(p[-1]) - .5) / 4
    if len(p) == 10 and "q" not in p:
        return a + (int(p[5:7]) - 1 + int(p[8:]) / 31) / 12
    return a + (int(p[5:7]) - 1 + (.25 if p.endswith("q1") else .75 if p.endswith("q2") else .5)) / 12


def num(v, dec=2):
    s = f"{v:,.{dec}f}"
    return s.replace("-", "−") if s.strip("-0.") else s.lstrip("-")  # −0.04 con un decimal es 0.0, no −0.0


def corto(p):
    """Un periodo en poco espacio: dic 2026, 28 dic 2026, T3 2026, 2024."""
    if len(p) == 4 or "Q" in p:
        return p if len(p) == 4 else f"T{p[-1]} {p[:4]}"
    x = t.MESES[int(p[5:7]) - 1][:3] + " " + p[:4]
    return f"{int(p[8:])} {x}" if len(p) == 10 and "q" not in p else x


def tramos(puntos):
    """Los puntos [(x, …)] partidos donde falta un periodo: un hueco se queda como hueco y la línea no lo cruza."""
    if len(puntos) < 3:
        return [puntos]
    paso = sorted(b[0] - a[0] for a, b in zip(puntos, puntos[1:]))[len(puntos) // 2 - 1] * 1.6
    partes = [[puntos[0]]]
    for a, b in zip(puntos, puntos[1:]):
        partes.append([b]) if b[0] - a[0] > paso else partes[-1].append(b)
    return [x * 2 if len(x) == 1 else x for x in partes]  # un dato entre dos huecos se ve como un punto


def linea(datos, otra=None, refs=(), dec=2, escalon=False, dice=""):
    """Una serie, otra punteada en gris si hace falta, y las líneas de referencia. Los valores van al final de cada línea."""
    todos = [v for _, v in datos] + [v for _, v in otra or []] + list(refs)
    lo, hi = min(todos), max(todos)
    m = (hi - lo or 1) * .14
    lo, hi, a, b = lo - m, hi + m, pos(datos[0][0]), pos(datos[-1][0])
    X, Y = lambda p: round(6 + (pos(p) - a) / (b - a) * (W - 70), 1), lambda v: round(8 + (hi - v) / (hi - lo) * (H - 34), 1)

    def ruta(d):
        return "".join(f"M{X(t[0][1])} {Y(t[0][2])}" + "".join(f"H{X(p)}V{Y(v)}" if escalon else f"L{X(p)} {Y(v)}" for _, p, v in t[1:]) for t in tramos([(pos(p), p, v) for p, v in d]))
    s = f'<svg class="linea" viewBox="0 0 {W} {H}" role="img" aria-label="{escape(dice)}">' + "".join(f'<line class="ref" x1="6" x2="{W - 64}" y1="{Y(r)}" y2="{Y(r)}"/>' for r in refs)
    y1 = Y(datos[-1][1]) + 3
    if otra:
        y2 = Y(otra[-1][1]) + 5
        if abs(y2 - y1) < 17:  # que un número no tape al otro
            y2 = y1 + (17 if y2 >= y1 else -17)
        s += f'<path class="otra" d="{ruta(otra)}"/><text class="v2" x="{X(datos[-1][0]) + 9}" y="{y2}">{num(otra[-1][1], dec)}</text>'
    x = X(datos[-1][0])
    return s + (f'<path class="serie" d="{ruta(datos)}"/><circle class="hoy" cx="{x}" cy="{Y(datos[-1][1])}" r="5"/><text class="v1" x="{x + 9}" y="{y1}">{num(datos[-1][1], dec)}</text>'
                f'<text class="eje" x="6" y="{H - 5}">{corto(datos[0][0])}</text><text class="eje" x="{x}" y="{H - 5}" text-anchor="end">{corto(datos[-1][0])}</text></svg>')


def marcas(lo, hi):
    """Marcas redondas de un eje y los decimales que hacen falta para escribirlas sin redondear."""
    bruto = (hi - lo) / 5
    pot = 10 ** math.floor(math.log10(bruto))
    paso = next(k * pot for k in (1, 2, 2.5, 5, 10) if k * pot >= bruto * .999)
    n = [round(i * paso, 9) for i in range(math.ceil(lo / paso), math.floor(hi / paso + 1e-9) + 1)]
    return n, next((d for d in (0, 1, 2) if all(abs(v - round(v, d)) < 1e-6 for v in n)), 3)


def extremos(datos, dec=2, u=""):
    """El punto más alto y el más bajo de una serie, con su letrero."""
    alto, bajo = max(datos, key=lambda o: o[1]), min(datos, key=lambda o: o[1])
    return [dict(p=o[0], v=o[1], t=f"{num(o[1], dec)}{u} en {corto(o[0])}", abajo=o is bajo) for o in (alto, bajo)]


ANCHO, LETRA, PAREJA = 288, 7.4, 40  # lo que mide una gráfica en un celular de 380, lo que ocupa una letra y lo más que sube o baja la línea junto a su nombre: en una pantalla ancha, más, y el nombre quedaría en el aire


def _entre(d, a, b):
    """Lo más alto y lo más bajo por donde pasa una línea [(x, y)] entre `a` y `b`, o None si no pasa."""
    ys = [y for x, y in d if a <= x <= b]
    for (x0, y0), (x1, y1) in zip(d, d[1:]):
        ys += [y0 + (y1 - y0) * (c - x0) / (x1 - x0) for c in (a, b) if x0 < c < x1]
    return (min(ys), max(ys)) if ys else None


def nombra(lineas, nombres, alto, ocupado=()):
    """Dónde va el nombre de cada línea para que se lea sin ir a la leyenda: [(centro, y, abajo)], o None si alguno no cabe. `lineas` y `ocupado`, las cajas (x0, y0, x1, y1) de otros
    letreros, van en pixeles de la gráfica más angosta. Busca donde su línea va más pareja y las demás pasan más lejos. web/js/grafica.js hace la misma cuenta."""
    cajas, lugares = list(ocupado), []
    for i, (d, n) in enumerate(zip(lineas, nombres)):
        w, mejor = len(n) * LETRA + 6, None
        for k in range(int((ANCHO - w - 8) / 6) + 1 if w < ANCHO - 8 else 0):
            x0 = 4 + k * 6
            suya = _entre(d, x0, x0 + w)
            if not suya or suya[1] - suya[0] > PAREJA:
                continue
            for abajo in (False, True):
                y0 = suya[1] + 5 if abajo else suya[0] - 20
                if y0 < 2 or y0 + 15 > alto - 2 or any(x0 < c[2] and x0 + w > c[0] and y0 < c[3] and y0 + 15 > c[1] for c in cajas):
                    continue
                otras = [o for j, z in enumerate(lineas) if j != i and (o := _entre(z, x0, x0 + w))]
                libre = min((max(o[0] - y0 - 15, y0 - o[1]) for o in otras), default=40)
                puntos = min(libre, 40) - .8 * (suya[1] - suya[0]) + 4 * x0 / ANCHO
                if libre >= 8 and (mejor is None or puntos > mejor[0] + 1e-6):
                    mejor = (puntos, x0, y0, suya[1] if abajo else suya[0], abajo)
        if not mejor:
            return None
        _, x0, y0, y, abajo = mejor
        cajas.append((x0, y0, x0 + w, y0 + 15))
        lugares.append((x0 + w / 2, y, abajo))
    return lugares


def lamina(series, anios=10, alto=300, refs=(), banda=None, nombre="", notas=(), marca=None, dice="", nombres=()):
    """La gráfica grande, dibujada en el servidor. La línea se estira con la página y las letras no: son texto, no dibujo.
    `series` son una o varias dict(datos, dec); `banda`, un rango con su `nombre`; `refs`, líneas con dict(v, t); `notas`, letreros sobre un punto (ver `extremos`);
    `marca`, dict(p, v): un último dato más nuevo que la serie principal, como la quincena después del mes; `nombres`, los de cada línea, que se escriben junto a ella si caben."""
    fin = max(pos(s["datos"][-1][0]) for s in series)
    S = [[(pos(p), v) for p, v in s["datos"] if pos(p) >= fin - anios - .001] for s in series]
    todos = [v for d in S for _, v in d] + [r["v"] for r in refs] + list(banda or []) + ([marca["v"]] if marca else [])
    lo, hi = min(todos), max(todos)
    aire = (hi - lo or 1) * (.2 if notas else .08)  # los letreros necesitan su lugar
    lo, hi, a, b = lo - aire, hi + aire, min(d[0][0] for d in S), max(fin, pos(marca["p"]) if marca else 0)
    X, Y = lambda x: round((x - a) / (b - a) * 100, 2), lambda v: round((hi - v) / (hi - lo) * 100, 2)
    ticks, dt = marcas(lo, hi)
    finales = sorted(([Y(v), i, X(x), Y(v), num(v, series[i].get("dec", 2))] for i, d in enumerate(S) for x, v in [(pos(marca["p"]), marca["v"]) if marca and not i else d[-1]]))
    for k, f in enumerate(finales):  # que un número no tape al otro
        if k and f[0] - finales[k - 1][0] < 3100 / alto:
            f[0] = finales[k - 1][0] + 3100 / alto
    margen = 18 + round(max(len(x) for x in [*(num(v, dt) for v in ticks), *(f[4] for f in finales)]) * 8.4)
    s = [f'<div class="lienzo" role="img" aria-label="{escape(dice)}" style="--alto:{alto}px;--der:{margen}px"><div>']
    if banda:  # el nombre va del lado donde la línea pasa más lejos
        izq, der = (min(v for x, v in S[0] if c(X(x))) for c in (lambda x: x < 45, lambda x: x > 55))
        s.append(f'<i class="rango" style="top:{Y(banda[1])}%;height:{Y(banda[0]) - Y(banda[1]):.2f}%"></i><span class="dentro{" der" if der > izq else ""}" style="top:{Y(banda[0])}%">{escape(nombre)}</span>')
    # el eje va a la derecha, junto al último dato; una marca que quedaría debajo de su etiqueta no se escribe
    libre = lambda v: all(abs(Y(v) - f[0]) > 3200 / alto for f in finales)
    s += [f'<i class="raya" style="top:{Y(v)}%"></i>' + (f'<span class="y" style="top:{Y(v)}%">{num(v, dt)}</span>' if libre(v) else "") for v in ticks]
    s += [f'<i class="raya fuerte" style="top:{Y(r["v"])}%"></i><span class="dentro" style="top:{Y(r["v"])}%">{escape(r.get("t", ""))}</span>' for r in refs]
    n = [y for y in range(math.ceil(a), math.floor(b) + 1) if 1 < X(y) < 97]
    pocos, muchos = max(1, math.ceil(len(n) / 5)), max(1, math.ceil(len(n) / 7))
    s += [f'<i class="reja{(sobra := "" if (n[-1] - y) % pocos == 0 else " sobra")}" style="left:{X(y)}%"></i><span class="x{sobra}" style="left:{X(y)}%">{y}</span>' for y in n if (n[-1] - y) % muchos == 0 or (n[-1] - y) % pocos == 0]
    trazos = "".join(f'<path class="t{i}" d="' + "".join("M" + "L".join(f"{X(x)} {Y(v)}" for x, v in t) for t in tramos(d)) + '"/>' for i, d in reversed(list(enumerate(S))))
    if marca:
        trazos += f'<path class="t0 nuevo" d="M{X(S[0][-1][0])} {Y(S[0][-1][1])}L{X(pos(marca["p"]))} {Y(marca["v"])}"/>'
    s.append(f'<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">{trazos}</svg>')
    for f in finales:
        s.append(f'<i class="p{f[1]}" style="left:{f[2]}%;top:{f[3]}%"></i><b class="u{f[1]}" style="left:100%;top:{f[0]:.2f}%">{f[4]}</b>')
    for o in notas:
        x = pos(o["p"])
        if x >= a and X(x) < 84:
            s.append(f'<span class="letrero{" abajo" if o.get("abajo") else ""}" style="left:{max(X(x), 14)}%;top:{Y(o["v"])}%">{escape(o["t"])}</span>')
    if len(series) > 1 and len(nombres) == len(series):
        h = alto * .68 - 33
        px, caja = lambda d: [(X(x) * ANCHO / 100, Y(v) * h / 100) for x, v in d], lambda x, y, n: (x, y, x + n * LETRA, y + 15)
        ocupado = [caja(max(X(pos(o["p"])), 14) * ANCHO / 100 - len(o["t"]) * LETRA / 2, Y(o["v"]) * h / 100 + (8 if o.get("abajo") else -24), len(o["t"])) for o in notas if a <= pos(o["p"]) and X(pos(o["p"])) < 84]
        ocupado += [caja(8, Y(r["v"]) * h / 100 - 20, len(r.get("t", ""))) for r in refs if r.get("t")] + ([caja(ANCHO - 8 - len(nombre) * LETRA if der > izq else 8, Y(banda[0]) * h / 100 - 20, len(nombre))] if banda else [])
        s += [f'<span class="de-linea{" abajo" if abajo else ""}" style="left:{x / ANCHO * 100:.1f}%;top:{y / h * 100:.1f}%">{escape(n)}</span>' for (x, y, abajo), n in zip(nombra([px(d) for d in S], nombres, h, ocupado) or [], nombres)]
    return "".join(s) + "</div></div>"


def malla(n, dice):
    """Cien puntos, uno por persona de cada cien."""
    return (f'<svg class="linea malla" viewBox="0 0 {W} 72" role="img" aria-label="{escape(dice)}">'
            + "".join(f'<circle class="{"hoy" if i < n else "resto"}" cx="{6 + i % 20 * 12.4:.1f}" cy="{6 + i // 20 * 14}" r="4.8"/>' for i in range(100)) + "</svg>")


def cuantil(v, q):
    v = sorted(v)
    i = (len(v) - 1) * q
    b = int(i)
    return v[b] + (v[min(b + 1, len(v) - 1)] - v[b]) * (i - b)


def lugar(v, x, rango=None):
    """Dónde queda `x` entre los datos `v`. Con un rango oficial manda el rango: 4.68 % de inflación es común en diez años y aun así está fuera."""
    if rango:
        return "arriba del rango de Banxico" if x > rango[1] else "abajo del rango de Banxico" if x < rango[0] else "dentro del rango de Banxico"
    return ("inusualmente alto" if x > cuantil(v, .9) else "inusualmente bajo" if x < cuantil(v, .1) else "alto" if x > cuantil(v, .7) else "bajo" if x < cuantil(v, .3) else "normal")


def resalta(palabra, fin=""):
    """La palabra de la regla, en negritas solo si el dato está fuera de lo común: si todas resaltan, ninguna resalta."""
    comun = palabra in ("alto", "bajo", "normal") or "dentro del" in palabra or "en el" in palabra
    return mayus(palabra) + fin if comun else f"<strong>{mayus(palabra)}{fin}</strong>"


def _extremos_de(p10, p90, dec):
    """Los dos números de la franja, con un decimal: ahí importa por dónde anda lo común, no la centésima. Una tasa que se fija de cuarto en cuarto se escribe entera, 4.25 y no 4.3."""
    d = min(dec, 1)
    cuartos = dec > 1 and any(abs(v * 4 - round(v * 4)) < 1e-6 and abs(v * 10 - round(v * 10)) > 1e-6 for v in (p10, p90))
    return [num(v, dec if cuartos else d) for v in (p10, p90)]


def _numeros(x0, x1, de, a):
    """Los límites de una franja que va de `x0` a `x1` por ciento, escritos debajo de sus orillas. Una cifra ocupa cerca de 4 % de la regla más angosta, la del celular:
    si los dos números se encimarían, van juntos, «2.8 a 3.4»."""
    def pon(x, texto):
        w = 3.8 * len(texto)
        lado = " izq" if x < w / 2 else " der" if x > 100 - w / 2 else ""
        return x if lado == " izq" else x - w if lado else x - w / 2, w, f'<span class="limite{lado}" style="left:{x:.1f}%">{texto}</span>'
    (i, w, uno), (d, _, otro) = pon(x0, de), pon(x1, a)
    return uno + otro if i + w + 3 < d else pon((x0 + x1) / 2, f"{de} a {a}")[2]


def regla(datos, hoy=None, rango=None, dec=2, pronostico=None, ambos=False, nombre="rango de Banxico"):
    """El último dato frente a diez años, y la palabra que lo acompaña. Franja: ocho de cada diez datos, con sus dos límites escritos. Marca: el dato anterior.
    Con un rango contra el cual comparar (`rango`, y su `nombre` para quien no ve el dibujo), el recuadro de ese rango sustituye a la franja, porque dos rangos encimados se entienden
    peor que uno (docs/diseno.md); `ambos` los dibuja juntos, sin números, para explicarlos. Círculo abierto: un pronóstico que todavía no se confirma."""
    v = [x for _, x in ventana(datos)]
    x, antes = (hoy, datos[-1][1]) if hoy is not None else (datos[-1][1], datos[-2][1])
    p10, p90 = cuantil(v, .1), cuantil(v, .9)
    orillas = [cuantil(v, .02), cuantil(v, .98), x, antes, *(rango or []), *([] if pronostico is None else [pronostico])]
    lo, hi = min(orillas), max(orillas)
    m = (hi - lo or 1) * .04
    X = lambda y: round((y - lo + m) / (hi - lo + 2 * m) * 100, 1)
    dice = f"Último dato, {num(x, dec)}; el anterior, {num(antes, dec)}. En ocho de cada diez datos de diez años estuvo entre {num(p10, dec)} y {num(p90, dec)}."
    s = f'<div class="regla{" ambos" if ambos else ""}" role="img" aria-label="$dice"><i class="hilo"></i>'
    if rango:
        dice += f" El {nombre} va de {num(rango[0], 1).removesuffix('.0')} a {num(rango[1], 1).removesuffix('.0')}."
    if ambos or not rango:
        s += f'<i class="franja" style="left:{X(p10)}%;width:{X(p90) - X(p10):.1f}%"></i>'
    if rango:
        s += f'<i class="{"corchete" if ambos else "oficial"}" style="left:{X(rango[0])}%;width:{X(rango[1]) - X(rango[0]):.1f}%"></i>'
    if not ambos:
        s += _numeros(X(rango[0]), X(rango[1]), *(num(y, 1).removesuffix(".0") for y in rango)) if rango else _numeros(X(p10), X(p90), *_extremos_de(p10, p90, dec))
    if abs(X(antes) - X(x)) > 1.2:
        s += f'<i class="antes" style="left:{X(antes)}%"></i>'
    if pronostico is not None:
        s += f'<i class="abierto" style="left:{X(pronostico)}%"></i>'
        dice += f" Pronóstico: {num(pronostico, dec)}."
    return s.replace("$dice", dice) + f'<i class="ultimo" style="left:{X(x)}%"></i></div>', lugar(v, x, rango)


def ventana(datos, anios=10):
    """Los datos de los últimos años, con el mismo corte que la regla."""
    u = datos[-1][0]
    return [o for o in datos if o[0] > str(int(u[:4]) - anios) + u[4:]]


def _tramo(datos):
    """Lo que dibuja `tendencia`: diez años completos, con el dato de hace diez años."""
    return [o for o in datos if pos(o[0]) >= pos(datos[-1][0]) - 10.01]


def tendencia(datos, d):
    """La línea de los últimos diez años, para lo que no lleva regla. Gris, con el último dato en verde."""
    w = _tramo(datos)
    lo, hi, a, b = min(v for _, v in w), max(v for _, v in w), pos(w[0][0]), pos(w[-1][0])
    X, Y = lambda p: round((pos(p) - a) / (b - a) * 100, 2), lambda v: round((hi - v) / (hi - lo or 1) * 100, 1)
    ruta = "L".join(f"{X(p)} {Y(v)}" for p, v in w)
    dice = f"De {num(w[0][1], d)} en {t.periodo(w[0][0])} a {num(w[-1][1], d)} en {t.periodo(w[-1][0])}."
    return (f'<div class="tendencia" role="img" aria-label="{escape(dice)}"><svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><path d="M{ruta}"/></svg>'
            f'<i style="left:100%;top:{Y(w[-1][1])}%"></i></div>')


def mayus(x):
    return x[:1].upper() + x[1:]


def flecha(v, x, dec=2):
    """El cambio de `x` a `v`, con su flecha. No lleva color: que la inflación suba no es buena noticia, y que suba el empleo sí."""
    d = round(v, dec) - round(x, dec)
    return f"{'▲' if d > 0 else '▼'}\u00a0{num(abs(d), dec)}" if round(d, dec) else "="


def cambio(v, x, dec=2, u="", cuando=""):
    """El cambio de `x` a `v` y, debajo, desde dónde: «▲ 1.2» solo no dice si 3.3 es mucho o poco, ni si son puntos o por ciento. `cuando` es de qué periodo es `x` si no es el anterior."""
    f = flecha(v, x, dec)
    return f'<span class="cambia">{"" if f == "=" else f}<small>{"sin cambio" if f == "=" else f"desde {num(x, dec)}{u}"}{f" en {escape(cuando)}" if cuando else ""}</small></span>'


def antes(v, x, dec=2, cuando=""):
    """De dónde viene una cifra, junto a ella: «antes 3.80 ▲». Un solo número y no dos: la resta no dice si son puntos ni desde dónde, y con las dos cosas en cada renglón una lista se
    satura (docs/diseno.md). El precio de un día no se compara con otro día sino con el promedio de un mes, y `cuando` dice cuál: «en nov 18.96 ▲»."""
    f = flecha(v, x, dec)
    return f'<span class="antes-de"><small>{"igual que antes" if f == "=" else f"<span>{f'en\u00a0{escape(cuando)}' if cuando else 'antes'}\u00a0</span>{num(x, dec)}\u00a0{f[0]}"}</small></span>'


def renglon(nombre, cuando, cifra, datos, hoy=None, rango=None, dec=2, enlace=None, nivel=False, clave="", contra=""):
    """Un indicador en un renglón, como en una tabla de cotizaciones: nombre y periodo, cifra, de dónde viene, su regla y una palabra. Lo único en negritas es la cifra y la palabra
    de lo que está fuera de lo común. Con menos de cinco años de historia, o en una serie que casi siempre crece (`nivel`), la línea de diez años ocupa el lugar de la regla y, en vez
    de la palabra, va lo que valía al principio de esa línea. `contra` dice de cuándo es el dato contra el que se compara cuando no es el anterior."""
    titulo = f'<a href="{escape(enlace)}">{escape(nombre)}</a>' if enlace else escape(nombre)
    if len(datos) < 2:
        dibujo, palabra = '<div class="regla vacia"></div>', ""
    elif nivel or pos(datos[-1][0]) - pos(datos[0][0]) < 4.9:
        p, y = _tramo(datos)[0]
        dibujo, palabra = tendencia(datos, dec), f"En {corto(p)}, {num(y, dec)}"
    else:
        dibujo, palabra = regla(datos, hoy, rango, dec)
        palabra = resalta(palabra.replace("dentro del", "en el").removesuffix(" de Banxico"))  # de quién es el rango ya lo dice la clave de arriba
    v, x = (hoy, datos[-1][1]) if hoy is not None else (datos[-1][1], datos[-2][1] if len(datos) > 1 else datos[-1][1])
    debajo = f'{f'<span class="clave-de">{clave}</span> ' if clave else ""}{escape(cuando)}'
    return (f'<div class="renglon"><h3>{titulo}{f"<small>{debajo}</small>" if debajo else ""}</h3><b>{escape(cifra)}</b>'
            f'{antes(v, x, dec, contra)}{dibujo}<span class="lugar">{palabra}</span></div>')
