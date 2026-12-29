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


def lamina(series, anios=10, alto=300, refs=(), banda=None, nombre="", notas=(), marca=None, dice=""):
    """La gráfica grande, dibujada en el servidor. La línea se estira con la página y las letras no: son texto, no dibujo.
    `series` son una o varias dict(datos, dec); `banda`, un rango con su `nombre`; `refs`, líneas con dict(v, t); `notas`, letreros sobre un punto (ver `extremos`);
    `marca`, dict(p, v): un último dato más nuevo que la serie principal, como la quincena después del mes."""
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
    pocos, muchos = max(1, math.ceil(len(n) / 5)), max(1, math.ceil(len(n) / 11))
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


def regla(datos, hoy=None, rango=None, dec=2, pronostico=None):
    """El último dato frente a diez años, y la palabra que lo acompaña. Franja: ocho de cada diez datos. Marca: el dato anterior.
    Corchete: el rango contra el que se compara. Círculo abierto: un pronóstico que todavía no se confirma."""
    ultimo = datos[-1][0]
    v = [x for p, x in datos if p > str(int(ultimo[:4]) - 10) + ultimo[4:]]
    x, antes = (hoy, datos[-1][1]) if hoy is not None else (datos[-1][1], datos[-2][1])
    p10, p90 = cuantil(v, .1), cuantil(v, .9)
    orillas = [cuantil(v, .02), cuantil(v, .98), x, antes, *(rango or []), *([] if pronostico is None else [pronostico])]
    lo, hi = min(orillas), max(orillas)
    m = (hi - lo or 1) * .04
    X = lambda y: round((y - lo + m) / (hi - lo + 2 * m) * 100, 1)
    dice = f"Último dato, {num(x, dec)}; el anterior, {num(antes, dec)}. En ocho de cada diez datos de diez años estuvo entre {num(p10, dec)} y {num(p90, dec)}."
    s = f'<div class="regla" role="img" aria-label="$dice"><i class="hilo"></i><i class="franja" style="left:{X(p10)}%;width:{X(p90) - X(p10):.1f}%"></i>'
    if rango:
        s += f'<i class="corchete" style="left:{X(rango[0])}%;width:{X(rango[1]) - X(rango[0]):.1f}%"></i>'
    if abs(X(antes) - X(x)) > 1.2:
        s += f'<i class="antes" style="left:{X(antes)}%"></i>'
    if pronostico is not None:
        s += f'<i class="abierto" style="left:{X(pronostico)}%"></i>'
        dice += f" Pronóstico: {num(pronostico, dec)}."
    return s.replace("$dice", dice) + f'<i class="ultimo" style="left:{X(x)}%"></i></div>', lugar(v, x, rango)


def mayus(x):
    return x[:1].upper() + x[1:]


def flecha(v, x, dec=2):
    """El cambio de `x` a `v`, con su flecha. No lleva color: que la inflación suba no es buena noticia, y que suba el empleo sí."""
    d = round(v, dec) - round(x, dec)
    return f"{'▲' if d > 0 else '▼'}\u00a0{num(abs(d), dec)}" if round(d, dec) else "="


def renglon(nombre, cuando, cifra, datos, hoy=None, rango=None, dec=2, enlace=None, nivel=False, clave="", contra=""):
    """Un indicador en un renglón, como en una tabla de cotizaciones: nombre y periodo, cifra, cambio, su regla y una palabra. Con menos de cinco años de
    historia, o en una serie que casi siempre crece (`nivel`), no hay regla. `contra` dice contra qué se mide el cambio cuando no es el dato anterior."""
    titulo = f'<a href="{escape(enlace)}">{escape(nombre)}</a>' if enlace else escape(nombre)
    if nivel or len(datos) < 2 or pos(datos[-1][0]) - pos(datos[0][0]) < 4.9:
        dibujo, palabra = '<div class="regla vacia"></div>', f"Antes, {num(datos[-2][1], dec)}" if len(datos) > 1 else ""
    else:
        dibujo, palabra = regla(datos, hoy, rango, dec)
    v, x = (hoy, datos[-1][1]) if hoy is not None else (datos[-1][1], datos[-2][1] if len(datos) > 1 else datos[-1][1])
    return (f'<div class="renglon"><h3>{titulo}<small>{f'<span class="clave-de">{clave}</span> ' if clave else ""}{escape(cuando)}</small></h3><b>{escape(cifra)}</b>'
            f'<span class="cambia">{flecha(v, x, dec)}{f"<small>{escape(contra)}</small>" if contra else ""}</span>{dibujo}<span class="lugar">{mayus(palabra)}</span></div>')
