"""La curva de tasas: lo que paga el gobierno por pedir prestado a cada plazo, de un mes a treinta años, y qué dice de la tasa de Banxico.

Sale en /tasas. Cada plazo lleva su última subasta, que puede ser de un mes distinto: los Cetes se subastan cada semana y los bonos a 20 y 30 años, cada uno o dos meses.
Las condiciones del título y de dónde salen están en docs/temas.md, y tests/test_faltan.py las vuelve a contar.
"""
from html import escape

from app import dibujo, renglones as r, sitio, transforma as t
from app.dibujo import mayus, num

N = r.N
ESPERA = 2  # meses que puede tener la última subasta de un plazo para contar en la curva de un mes
MUCHO = .5  # de esta distancia para arriba casi nunca siguió una baja
# De enero de 2008 a diciembre de 2025, en cuántos meses estuvo cada distancia y en cuántos de ellos la tasa de Banxico era menor un año después. Una prueba los vuelve a contar.
VECES = dict(menos=(41, 34), normal=(122, 59), mucho=(53, 5))


def al(f, mes):
    """(mes, tasa) de la última subasta de un plazo hasta ese mes, o None si es muy vieja."""
    d = dict(map(tuple, f["datos"]))
    return next(((m, d[m]) for m in (t.corre(mes, i) for i in range(ESPERA + 1)) if m in d), None)


def meses(C):
    return sorted({p for f in C["filas"] for p, _ in f["datos"]})


def cuenta(C, periodo=None):
    """Lo que pagó cada plazo en un mes y un año antes. KeyError si ese mes no hay curva."""
    M = meses(C)
    mes = periodo or M[-1]
    if mes not in M:
        raise KeyError(f"No hay curva de tasas para «{periodo}». Va de {M[0]} a {M[-1]}.")
    filas = []
    for f in C["filas"]:
        hoy, antes = al(f, mes), al(f, t.corre(mes, 12))
        if hoy:
            filas.append(dict(id=f["id"], plazo=f["nombre"], serie=f["serie"], mes=hoy[0], tasa=hoy[1], mes_antes=antes and antes[0], tasa_antes=antes and antes[1], cambio=antes and round(hoy[1] - antes[1], 4)))
    return dict(periodo=mes, contra=t.corre(mes, 12), fuente=C["fuente"], url=C["url"], nota="Tasa anual de la última subasta de cada plazo, en %. No descuenta la inflación.", plazos=filas)


def _puntos(v):
    return f"{num(abs(v))} {'punto' if round(abs(v), 2) == 1 else 'puntos'}"


def distancia(R, objetivo):
    """Cuánto más que la tasa de Banxico paga prestar un año, y en cuál de los tres casos cae."""
    v = round(next(f["tasa"] for f in R["plazos"] if f["id"] == "cetes364") - objetivo, 2)
    return v, "menos" if v < 0 else "normal" if v < MUCHO else "mucho"


def titulo(R, objetivo):
    """Qué espera el mercado de la tasa de Banxico, según lo que pide por prestar un año."""
    v, caso = distancia(R, objetivo)
    if not v:
        return "Prestarle un año al gobierno paga lo mismo que la tasa de Banxico"
    cola = dict(menos=": el mercado espera que baje", normal=", una distancia común", mucho=": el mercado no espera que baje")[caso]
    return f"Prestarle un año al gobierno paga {_puntos(v)} {'más' if v > 0 else 'menos'} que la tasa de Banxico{cola}"


def relato(R):
    """Cuánto más paga prestar a largo plazo y cómo estaba hace un año."""
    T = {f["id"]: f for f in R["plazos"]}
    corto, largo = T["cetes91"], T["bono10"]
    v = round(largo["tasa"] - corto["tasa"], 2)
    dice = f"A diez años paga {num(largo['tasa'])}{N}%, " + ("lo mismo que a tres meses." if not v else f"{_puntos(v)} {'más' if v > 0 else 'menos'} que a tres meses." + ("" if v > 0 else " Es raro, pues prestar por más tiempo suele pagar más."))
    if corto["tasa_antes"] and largo["tasa_antes"]:
        a = round(largo["tasa_antes"] - corto["tasa_antes"], 2)
        dice += f" Un año antes, la distancia era de {num(a)}." if a != v else " Un año antes, la distancia era la misma."
    return dice


def historia(caso):
    """Qué siguió las otras veces que la distancia fue como la de hoy."""
    cuando = dict(menos="prestar un año pagó menos que la tasa de Banxico", normal="prestar un año pagó hasta medio punto más que la tasa de Banxico", mucho="prestar un año pagó al menos medio punto más que la tasa de Banxico")[caso]
    n, bajo = VECES[caso]
    return f"De 2008 a 2025, {cuando} en {n} meses, y en {bajo} de ellos la tasa era menor un año después. Son pocos ciclos, así que es una pista y no un pronóstico."


def grafica(C, R, objetivo, alto=300):
    """La curva de hoy y la de un año antes, con la tasa de Banxico de referencia. Los plazos van a la misma distancia uno de otro. Usa las piezas de `dibujo.lamina`."""
    nombre, L = {f["id"]: f["corto"] for f in C["filas"]}, R["plazos"]
    hoy, antes = [(i, f["tasa"]) for i, f in enumerate(L)], [(i, f["tasa_antes"]) for i, f in enumerate(L) if f["tasa_antes"]]
    todos = [v for _, v in hoy + antes] + [objetivo]
    aire = (max(todos) - min(todos) or 1) * .12
    lo, hi = min(todos) - aire, max(todos) + aire
    X, Y = lambda i: round(4 + i / (len(L) - 1) * 96, 2), lambda v: round((hi - v) / (hi - lo) * 100, 2)
    ticks, d = dibujo.marcas(lo, hi)
    finales = [[Y(hoy[-1][1]), 0, hoy[-1]], *([[Y(antes[-1][1]), 1, antes[-1]]] if antes else [])]
    finales.sort(key=lambda f: f[0])
    if len(finales) > 1 and finales[1][0] - finales[0][0] < 3100 / alto:  # que un número no tape al otro
        finales[1][0] = finales[0][0] + 3100 / alto
    dice = f"Tasa por plazo en {t.periodo(R['periodo'])}: " + ", ".join(f"{f['plazo']}, {num(f['tasa'])} %" for f in L) + f". La tasa de Banxico es de {num(objetivo)} %."
    s = [f'<div class="lienzo curva" role="img" aria-label="{escape(dice)}" style="--alto:{alto}px;--der:60px"><div>']
    s += [f'<i class="raya" style="top:{Y(v)}%"></i>' + (f'<span class="y" style="top:{Y(v)}%">{num(v, d)}</span>' if all(abs(Y(v) - f[0]) > 3200 / alto for f in finales) else "") for v in ticks]
    tapa = any(-2 * 100 / alto < Y(objetivo) - Y(v) < 2600 / alto for i, v in hoy + antes if i >= len(L) / 2)  # el letrero va arriba de la raya, salvo que ahí pase la curva
    s.append(f'<i class="raya fuerte" style="top:{Y(objetivo)}%"></i><span class="dentro der{" abajo" * tapa}" style="top:{Y(objetivo)}%">Tasa de Banxico, {num(objetivo)}{N}%</span>')
    s += [f'<i class="reja" style="left:{X(i)}%"></i><span class="x" style="left:{X(i)}%">{escape(nombre[f["id"]])}</span>' for i, f in enumerate(L)]
    s.append('<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">' + "".join(f'<path class="t{k}" d="M{"L".join(f"{X(i)} {Y(v)}" for i, v in d_)}"/>' for k, d_ in ((1, antes), (0, hoy)) if d_) + "</svg>")
    s += [f'<i class="p{k}" style="left:{X(i)}%;top:{Y(v)}%"></i><b class="u{k}" style="left:100%;top:{y:.2f}%">{num(v)}</b>' for y, k, (i, v) in finales]
    return "".join(s) + "</div></div>"


def _dias(C, R):
    """Entre qué días cayeron las subastas de la curva de hoy."""
    d = sorted(f["dia"] for f in C["filas"] if f["id"] in {x["id"] for x in R["plazos"]})
    de, a = t.periodo(d[0]), t.periodo(d[-1])
    igual = next((i for i in (7, 4) if d[0][:i] == d[-1][:i]), 0)  # del 3 al 31 de diciembre de 2026, sin repetir el mes ni el año
    return f"el {a}" if de == a else f"entre el {de.split(' de ')[0] if igual == 7 else de.rsplit(' de ', 1)[0] if igual else de} y el {a}"


def resumen(S, panel):
    """Para /tasas: la curva de hoy junto a la de un año antes y, al abrir, la tasa de cada plazo. Vacío si no hay datos."""
    C = panel.get("curva")
    if not C:
        return ""
    R, objetivo = cuenta(C), r.ahora(S["mx_tasa_objetivo"], panel)["v"]
    dia = {f["id"]: f["dia"] for f in C["filas"]}
    tasa = lambda v: f"{num(v)}{N}%" if v else ""
    filas = "".join(f'<tr><th scope="row">{f["plazo"]}</th><td>{tasa(f["tasa"])}</td><td>{dibujo.corto(dia[f["id"]])}</td><td>{tasa(f["tasa_antes"])}</td></tr>' for f in R["plazos"])
    return (f'<section class="plazos"><h2>{escape(titulo(R, objetivo))}</h2><p class="medida">Lo que paga el gobierno por pedir prestado a cada plazo, de un mes (1 m) a treinta años (30 a), en % anual. Última subasta de cada uno, {_dias(C, R)}.</p>'
            f'{sitio.leyenda([mayus(t.periodo(R["periodo"])), "Un año antes"])}{grafica(C, R, objetivo)}<p class="ayuda">{escape(relato(R))} {escape(historia(distancia(R, objetivo)[1]))}</p>'
            f'<details><summary>La tasa de cada plazo</summary><table><thead><tr><th>Plazo</th><th>Tasa</th><th>Subasta</th><th>Un año antes</th></tr></thead><tbody>{filas}</tbody></table></details>'
            f'<p class="ayuda">{escape(C["fuente"])}, resultados de las subastas; se fechan el día en que se paga. <a href="/api/curva?formato=csv" download="curva_{R["periodo"]}.csv">Descargar en CSV</a>.</p></section>')
