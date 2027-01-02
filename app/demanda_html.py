"""Quién compra lo que el país produce: los puntos que le pusieron al PIB los hogares, las empresas, el gobierno y el comercio con el exterior.

Sale en /produccion. Las cifras son originales y a precios de 2018, que son las que INEGI usa para su cuadro de contribuciones; tests/test_faltan.py compara esta cuenta con él.
"""
from html import escape

from app import renglones as r, sitio, transforma as t
from app.dibujo import mayus, num

N = r.N
# (id, nombre, cómo va dentro de una oración, qué se suma y qué se resta, dónde seguir). «grupo» vacío: no es alguien que compre, así que no va en el título.
PARTES = [("hogares", "Consumo de los hogares", "el consumo de los hogares", ("hogares",), (), "quien", "/serie/mx_consumo"),
          ("privada", "Inversión de empresas y hogares", "la inversión de empresas y hogares", ("privada",), (), "quien", "/serie/mx_inversion"),
          ("publica", "Inversión del gobierno", "la inversión del gobierno", ("publica",), (), "quien", "/serie/mx_construccion"),
          ("gobierno", "Gasto corriente del gobierno", "el gasto corriente del gobierno", ("gobierno",), (), "quien", "/finanzas"),
          ("exterior", "Exportaciones menos importaciones", "el comercio con el exterior", ("exportaciones",), ("importaciones",), "quien", "/exterior"),
          ("resto", "Inventarios y diferencia estadística", "los inventarios y la diferencia estadística", ("existencias", "discrepancia"), (), "", "")]


def cuenta(X, periodo=None):
    """Cuánto cambió en un año el PIB y cuántos puntos puso cada quien, del que más al que menos. KeyError si no hay con qué comparar ese trimestre."""
    q = periodo or X["periodos"][-1]
    de = lambda k, p: X[k][X["periodos"].index(p)] if p in X["periodos"] else None
    antes = t.corre(q, 4) if q in X["periodos"] else None
    hoy, hace = de("pib", q), de("pib", antes)
    if not hoy or not hace:
        raise KeyError(f"No hay datos de quién compra para «{periodo}». Van de {t.corre(X['periodos'][0], -4)} a {X['periodos'][-1]}.")
    puntos = lambda k: (de(k, q) - de(k, antes)) / hace * 100
    filas = [dict(id=i, nombre=n, texto=x, grupo=g, peso=round((sum(de(k, antes) for k in mas) - sum(de(k, antes) for k in menos)) / hace * 100, 4), puntos=round(sum(map(puntos, mas)) - sum(map(puntos, menos)), 4)) for i, n, x, mas, menos, g, _ in PARTES]
    return dict(periodo=q, contra=antes, pib=round((hoy / hace - 1) * 100, 4), exportaciones=round(puntos("exportaciones"), 4), importaciones=round(-puntos("importaciones"), 4), fuente=X["fuente"], url=X["url"],
                nota="Cifras originales, sin ajuste estacional, a precios de 2018. Los puntos se calculan aquí y suman el cambio del PIB.", partes=sorted(filas, key=lambda f: -f["puntos"]))


def titulo(R):
    """De quién viene más crecimiento o, si el PIB cae, de quién viene más caída. Los inventarios y la diferencia estadística no cuentan."""
    v, L = round(R["pib"], 1) + 0.0, [f for f in R["partes"] if f["grupo"]]
    f = L[0] if v >= 0 else L[-1]
    p, n = round(f["puntos"], 1), f["texto"]
    de = f"d{n}" if n.startswith("el ") else f"de {n}"  # «del consumo», «de la inversión»
    if not v:
        return "El PIB es igual al de hace un año, pues unos compraron más y otros menos"
    if p * v <= 0:
        return f"El PIB {'creció' if v > 0 else 'cayó'} {num(abs(v), 1)}{N}% en un año"
    if v > 0:
        return f"De los {num(v, 1)} puntos que creció el PIB, {num(p, 1)} vienen {de}" if p <= v else f"{mayus(n)} le suma {num(p, 1)} puntos al PIB, y lo demás lo frena"
    return f"De los {num(-v, 1)} puntos que cayó el PIB, {num(-p, 1)} vienen {de}" if p >= v else f"{mayus(n)} le resta {num(-p, 1)} puntos al PIB, y lo demás lo sostiene"


def exterior(R):
    """Lo que pusieron por separado las exportaciones y las importaciones, que en la lista van juntas."""
    dice = lambda v, n: f"{n} le {'sumaron' if v >= 0 else 'restaron'} {num(abs(round(v, 1)), 1)} puntos al PIB"
    return f"Por separado, {dice(R['exportaciones'], 'las exportaciones')} y {dice(R['importaciones'], 'las importaciones').removesuffix(' al PIB')}. En la lista va la diferencia, pues muchas piezas que se importan se arman aquí y se exportan."


def resumen(panel):
    """Para /produccion. Vacío si no hay datos."""
    X = panel.get("demanda")
    if not X:
        return ""
    R = cuenta(X)
    tope, va = max(abs(f["puntos"]) for f in R["partes"]) or 1, {i: a for i, *_, a in PARTES}
    signo = lambda v: ("+" if round(v, 2) > 0 else "") + num(round(v, 2) + 0.0, 2)
    celdas = lambda f: f'<span>{escape(f["nombre"])}</span><span class="riel"><i class="{"resta" * (f["puntos"] < 0)}" style="width:{abs(f["puntos"]) / tope * 100:.1f}%"></i></span><b>{signo(f["puntos"])}</b><small>{num(f["peso"], 1)}{N}%</small>'
    lista = '<ol class="lista de-productos">' + sitio.titulos("Quién compra", "Puntos", "Peso") + "".join(f'<li><a href="{va[f["id"]]}">{celdas(f)}</a></li>' if va[f["id"]] else f'<li><div class="sin-liga">{celdas(f)}</div></li>' for f in R["partes"]) + "</ol>"
    return (f'<section class="mueven"><h2>{escape(titulo(R))}</h2><p class="medida">Puntos que sumó o restó cada quien en un año y cuánto pesaba en el PIB, {t.periodo(R["periodo"])}. Dato original de INEGI.</p>{lista}'
            f'<p class="ayuda">{escape(exterior(R))}</p><p class="ayuda">{escape(X["fuente"])}; los puntos se calculan aquí. <a href="/api/demanda?formato=csv" download="quien_compra_{R["periodo"]}.csv">Descargar en CSV</a>.</p></section>')
