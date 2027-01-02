"""Cruzar dos series: si se mueven juntas, cuál va antes y si la relación aguanta con los años.

Usa las series mensuales con ocho años o más. La correlación no dice qué causa qué, y dos cosas que solo crecen se parecen siempre, así que la página:

1. compara cambios en un año cuando la serie es un nivel (el dólar, el petróleo, las exportaciones);
2. exige más a una relación cuando los meses se parecen entre sí (`estadistica.datos_utiles`);
3. enseña la correlación en cada mitad de los años que hay, y avisa si una serie es parte de la otra.
"""
from html import escape

from app import controles, dibujo, estadistica as e, fichas, renglones as r, sitio, transforma as t
from app.dibujo import mayus, num

RUTA, NOMBRE, PREGUNTA = "/cruza", "Cruzar dos series", "¿Se mueven juntas y cuál va antes?"
N = r.N
MINIMO, TOPE = 96, 12
COMO = dict(usual="Lo usual", nivel="Tal como se publica", cambio="Cambio en doce meses")
PANDEMIA = ("2020-03", "2021-06")  # del cierre al mes en que los cambios en un año dejan de compararse con él
GRUPOS = [("precios", "Precios"), ("monetaria", "Tasas y peso"), ("produccion", "Producción"), ("empleo", "Empleo"), ("externo", "Sector externo"), ("finanzas", "Finanzas públicas")]
# Preguntas que vale la pena hacerse. La respuesta la da la cuenta, no esta lista.
PARES = [("us_industria", "mx_manufactura", "¿Las fábricas de México siguen a la industria de Estados Unidos?"), ("usdmxn", "mx_subyacente", "¿El dólar llega a los precios?"),
         ("mx_inflacion", "mx_esperada_12m", "¿Los especialistas se adelantan a la inflación?"), ("us_tasa_fed", "mx_tasa_objetivo", "¿Banxico sigue a la Reserva Federal?"),
         ("mx_confianza", "mx_consumo", "¿La confianza anticipa el consumo?"), ("mx_adelantado", "mx_igae", "¿El indicador adelantado se adelanta?"),
         ("mx_tasa_real_ex", "mx_inversion", "¿La inversión baja cuando la tasa real sube?"), ("mx_remesas_mes", "usdmxn", "¿Llegan más remesas cuando el dólar sube?"),
         ("mx_igae", "mx_imss", "¿El empleo formal sigue a la actividad?"), ("mx_tasa_real_ex", "mx_credito", "¿El crédito se frena cuando la tasa real sube?")]
# Series que son parte de otra o se calculan con ella: se parecen por construcción.
PARTES = [("mx_tasa_real", "mx_tasa_objetivo"), ("mx_tasa_real", "mx_inflacion"), ("mx_tasa_real_ex", "mx_tasa_objetivo"), ("mx_tasa_real_ex", "mx_esperada_12m"), ("mx_tasa_real", "mx_tasa_real_ex"), ("dif_tasas", "mx_tasa_objetivo"),
          ("dif_tasas", "us_tasa_fed"), ("mx_sorpresa", "mx_inflacion_mes"), ("mx_sorpresa", "mx_esperada_mes"), ("mx_salario_real", "mx_salario_nominal"), ("mx_salario_real", "mx_inflacion"), ("mx_igae", "mx_igae_indice"),
          ("mx_igae", "mx_industria"), ("mx_igae_indice", "mx_industria"), ("mx_industria", "mx_manufactura"), ("mx_igae", "mx_manufactura"), ("mx_igae_indice", "mx_manufactura"), ("mx_inflacion", "mx_subyacente"),
          ("mx_inflacion", "mx_inflacion_alimentos"), ("mx_inflacion", "mx_inflacion_mes"), ("mx_balanza", "mx_exportaciones"), ("mx_balanza", "mx_importaciones"),
          ("mx_construccion", "mx_industria"), ("mx_construccion", "mx_igae"), ("mx_construccion", "mx_igae_indice"), ("mx_construccion", "mx_inversion"), ("mx_imss", "mx_imss_puestos"), ("mx_credito", "mx_credito_empresas"),
          ("mx_credito", "mx_credito_consumo"), ("mx_credito", "mx_credito_vivienda"), ("mx_balance", "mx_ingresos"), ("mx_balance", "mx_gasto"), ("mx_balance", "mx_balance_primario"), ("mx_balance_primario", "mx_intereses"),
          ("mx_balance_primario", "mx_ingresos"), ("mx_balance_primario", "mx_gasto"), ("mx_ingresos", "mx_tributarios"), ("mx_gasto", "mx_intereses"), ("mx_implicita", "mx_bono10"), ("mx_implicita", "mx_udi10"), ("mx_minimo", "mx_minimo_real")]


def mensuales(S):
    return {i: s for i, s in S.items() if s["frec"] == "M" and len(s["datos"]) >= MINIMO}


def es_nivel(s):
    """Un nivel, como el dólar o las exportaciones, se compara por su cambio en un año. Un por ciento o un índice que ronda un valor fijo, tal cual."""
    return not s["unidad"].startswith(("%", "puntos")) and s["id"] not in ("mx_adelantado", "us_nomina", "mx_balanza")


def prepara(s, como):
    """La serie como se va a comparar: {mes: valor} y qué se mide."""
    d = dict(map(tuple, s["datos"]))
    if como == "nivel" or (como == "usual" and not es_nivel(s)):
        return d, s["unidad"]
    if es_nivel(s):
        return t.variacion(d, 12), "% anual"
    return t.diferencia(d, 12), "puntos más o menos que un año antes"


def une(x, y, k=0, sin=False):
    """Los meses en que hay las dos, con `x` tomada `k` meses antes."""
    return [(p, x[q], v) for p, v in y.items() for q in [t.corre(p, k)] if q in x and not (sin and (PANDEMIA[0] <= p <= PANDEMIA[1] or PANDEMIA[0] <= q <= PANDEMIA[1]))]


def corr(pares):
    return e.correlacion([a for _, a, _ in pares], [b for _, _, b in pares]) if len(pares) >= 24 else None


def cruza(S, a, b, como="usual", k=0, sin=False):
    (x, ux), (y, uy) = prepara(S[a], como), prepara(S[b], como)
    P = une(x, y, k, sin)
    if len(P) < 24:
        raise KeyError("Esas dos series comparten menos de dos años de datos.")
    todas = {j: corr(une(x, y, j, sin)) for j in range(-TOPE, TOPE + 1)}
    utiles = e.datos_utiles([v for _, v, _ in P], [v for _, _, v in P])
    v = corr(P)
    mejor = max((j for j in todas if todas[j] is not None), key=lambda j: (abs(todas[j]), -abs(j)))
    m = len(P) // 2
    return dict(a=a, b=b, como=como, k=k, sin=sin, x=x, y=y, ux=ux, uy=uy, pares=P, r=v or 0.0, todas=todas, utiles=utiles, cota=e.cota(utiles), mejor=mejor,
                mitades=[P[:m], P[m:]], cinco=[q for q in P if q[0] > t.corre(P[-1][0], 60)], crecen=all(abs(e.correlacion(list(range(len(P))), [q[i] for q in P]) or 0) > .8 for i in (1, 2)),
                parte=(a, b) in PARTES or (b, a) in PARTES)


# ---------------------------------------------------------------- lo que dice
def fuerza(v, cota):
    """Nada, algo o mucho. Una relación que pudo salir por azar es nada, por alta que se vea."""
    return "nada" if abs(v) < max(cota, .3) else "mucho" if abs(v) >= .7 else "algo"


def titulo(c, S):
    a, b, f = fichas.FICHAS[c["a"]]["texto"], fichas.FICHAS[c["b"]]["texto"], fuerza(c["r"], c["cota"])
    if f == "nada":
        return f"Entre {a} y {b} no hay una relación clara"
    van = "de la mano" if c["r"] > 0 else "en sentido contrario"
    return f"{mayus(a)} y {b} {'van' if f == 'mucho' else 'suelen ir'} {van}{'' if f == 'mucho' else ', pero no siempre'}"


def cuando(k, S, c, corto=False):
    a, b = fichas.FICHAS[c["a"]]["texto"], fichas.FICHAS[c["b"]]["texto"]
    quien, n = (a, k) if k >= 0 else (b, -k)
    return "en el mismo mes" if not k else f"si {quien} va {n} {'mes' if n == 1 else 'meses'} antes"


def titulo_mitades(c):
    a, b = (corr(x) or 0 for x in c["mitades"])
    if fuerza(c["r"], c["cota"]) != "nada" and (corr(c["cinco"]) or 0) * (1 if c["r"] > 0 else -1) < abs(c["r"]) - .3:
        return "En los últimos cinco años la relación es más débil"
    if fuerza(a, .3) == fuerza(b, .3) == "nada":
        return "Tampoco hay relación en cada mitad"
    if a * b < 0 and min(abs(a), abs(b)) > .15:
        return "La relación cambió de sentido con los años"
    return "La relación se debilitó con los años" if abs(a) - abs(b) > .25 else "La relación es más fuerte ahora que antes" if abs(b) - abs(a) > .25 else "La relación se parece en las dos mitades"


# ---------------------------------------------------------------- los dibujos
def nube(c, dx, dy):
    """Cada punto es un mes; el verde, el último."""
    P = c["pares"]
    xs, ys = [p[1] for p in P], [p[2] for p in P]
    orilla = lambda v: (min(v) - (max(v) - min(v) or 1) * .06, max(v) + (max(v) - min(v) or 1) * .06)
    (x0, x1), (y0, y1) = orilla(xs), orilla(ys)
    X, Y = lambda v: round((v - x0) / (x1 - x0) * 100, 2), lambda v: round((y1 - v) / (y1 - y0) * 100, 2)
    (tx, ex), (ty, ey) = dibujo.marcas(x0, x1), dibujo.marcas(y0, y1)
    m, n = e.recta(xs, ys)
    raya = ""
    if fuerza(c["r"], c["cota"]) != "nada":  # sin relación, una recta sugiere lo que no hay
        fin = [(v, m * v + n) for v in (x0, x1)]
        fin = [(min(max(v, (min(max(w, y0), y1) - n) / m), x1) if v == x0 else (min(max(w, y0), y1) - n) / m, min(max(w, y0), y1)) for v, w in fin] if abs(m) > 1e-9 else fin
        raya = f'<path class="t1" d="M{X(fin[0][0])} {Y(m * fin[0][0] + n)}L{X(fin[1][0])} {Y(m * fin[1][0] + n)}"/>'
    p, a, b = P[-1]
    puntos = "".join(f"M{X(v)} {Y(w)}h0" for _, v, w in P[:-1])
    dice = f"Una nube de {len(P)} puntos, uno por mes. El último es {num(a, dx)} y {num(b, dy)}."
    return (f'<div class="lienzo dispersa" role="img" aria-label="{escape(dice)}" style="--alto:330px"><div>' + "".join(f'<i class="raya" style="top:{Y(v)}%"></i><span class="y" style="top:{Y(v)}%">{num(v, ey)}</span>' for v in ty)
            + "".join(f'<i class="reja" style="left:{X(v)}%"></i><span class="x{" sobra" if i % 2 and len(tx) > 5 else ""}" style="left:{X(v)}%">{num(v, ex)}</span>' for i, v in enumerate(tx) if 1 < X(v) < 99)
            + f'<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><path class="puntos" d="{puntos}"/>{raya}</svg><i class="p0" style="left:{X(a)}%;top:{Y(b)}%"></i>'
            + f'<span class="letrero{" abajo" if Y(b) < 20 else ""}" style="left:{min(max(X(a), 12), 88)}%;top:{Y(b)}%">{dibujo.corto(p)}</span></div></div>')


def barras(c):
    """La correlación con cada adelanto, de −12 a 12 meses."""
    X, Y = lambda j: round((j + TOPE + .5) / (2 * TOPE + 1) * 100, 2), lambda v: round((1.05 - v) / 2.1 * 100, 2)
    una = lambda j: f"M{X(j)} {Y(0)}V{Y(c['todas'][j])}"
    hay = [j for j in c["todas"] if c["todas"][j] is not None]
    dice = f"La más fuerte es de {num(c['todas'][c['mejor']])}, con {c['mejor']} meses."
    return (f'<div class="lienzo" role="img" aria-label="{escape(dice)}" style="--alto:210px"><div>' + "".join(f'<i class="raya{" fuerte" if not v else ""}" style="top:{Y(v)}%"></i><span class="y" style="top:{Y(v)}%">{num(v, 1)}</span>' for v in (-1, -.5, 0, .5, 1))
            + f'<i class="azar" style="top:{Y(c["cota"])}%;height:{Y(-c["cota"]) - Y(c["cota"]):.2f}%"></i>' + "".join(f'<span class="x" style="left:{X(j)}%">{num(j, 0)}</span>' for j in (-12, -6, 0, 6, 12))
            + f'<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><path class="barras" d="{"".join(una(j) for j in hay if j != c["k"])}"/>'
            + (f'<path class="barras esta" d="{una(c["k"])}"/>' if c["k"] in hay else "") + "</svg></div></div>")


# ---------------------------------------------------------------- la página
def _dec(u, s):
    return 1 if u.startswith("% anual") and es_nivel(s) else r.dec(s)


def resumen(panel):
    S = mensuales(r.series(panel))
    a, b, q = PARES[0]
    c = cruza(S, a, b)
    return dict(titulo=titulo(c, S), cifra=num(c["r"]), nombre="Correlación, de −1 a 1", cuando=f"{t.periodo(c['pares'][0][0])} a {t.periodo(c['pares'][-1][0])}", fuente="calculado aquí con datos de INEGI y la Reserva Federal")


def consulta(panel, a, b, como="usual", adelanto=0, sin_pandemia=False):
    S = mensuales(r.series(panel))
    for i in (a, b):
        if i not in S:
            raise KeyError(f"`{i}` no es una serie mensual con ocho años de datos. Están: {', '.join(S)}.")
    if a == b or como not in COMO:
        raise KeyError("Hacen falta dos series distintas y `como` igual a usual, nivel o cambio.")
    c = cruza(S, a, b, como, max(-TOPE, min(TOPE, adelanto)), sin_pandemia)
    return dict(titulo=titulo(c, S), a=dict(id=a, nombre=S[a]["nombre"], medida=c["ux"], fuente=S[a]["fuente"]), b=dict(id=b, nombre=S[b]["nombre"], medida=c["uy"], fuente=S[b]["fuente"]), adelanto=c["k"], correlacion=round(c["r"], 3),
                meses=len(c["pares"]), desde=c["pares"][0][0], hasta=c["pares"][-1][0], datos_utiles=round(c["utiles"], 1), hace_falta=round(c["cota"], 3), distinguible_del_azar=abs(c["r"]) >= c["cota"],
                por_adelanto={j: None if v is None else round(v, 3) for j, v in c["todas"].items()}, primera_mitad=corr(c["mitades"][0]) and round(corr(c["mitades"][0]), 3), segunda_mitad=corr(c["mitades"][1]) and round(corr(c["mitades"][1]), 3),
                una_es_parte_de_la_otra=c["parte"], nota="`adelanto` positivo: la primera serie se toma esos meses antes que la segunda. Que haya correlación no quiere decir que una cause a la otra.")


def _serie(s, d, u, k=0):
    """La serie preparada, para dibujarla. Con adelanto, la primera se recorre para que se vea contra lo que se compara."""
    return dict(id=s["id"], nombre=r.corto(s) + (f", {abs(k)} {'mes' if abs(k) == 1 else 'meses'} {'antes' if k > 0 else 'después'}" if k else ""), unidad=u, dec=_dec(u, s), frec="M", datos=[[t.corre(p, -k), round(v, 3)] for p, v in d.items()])


def pagina(panel, elige={}):
    S = mensuales(r.series(panel))
    k = controles.Controles(RUTA, elige)
    a = k.opcion("a", PARES[0][0], S)
    b = k.opcion("b", PARES[0][1] if a != PARES[0][1] else PARES[0][0], S)
    if a == b:
        b = k.v["b"] = next(i for i in S if i != a)
    como, ade, sin = k.opcion("como", "usual", COMO), k.numero("meses", 0, -TOPE, TOPE, 0), k.opcion("sin", "", ("", "1")) == "1"
    c = cruza(S, a, b, como, ade, sin)
    A, B = S[a], S[b]
    ta, tb = fichas.FICHAS[a]["texto"], fichas.FICHAS[b]["texto"]
    h1, P, m = titulo(c, S), c["pares"], c["mejor"]
    grupos = {n: {i: r.corto(s) for i, s in S.items() if s["tema"] == g} for g, n in GRUPOS}
    mejora = abs(c["todas"][m]) - abs(c["r"]) > .03 and fuerza(c["todas"][m], c["cota"]) != "nada"
    adelanto = (f' Es más fuerte, de {num(c["todas"][m])}, <a href="{escape(k.liga(meses=m))}" data-elige>{escape(cuando(m, S, c))}</a>.' if mejora else
                " Adelantar o atrasar una de las dos hasta un año no la mejora." if fuerza(c["r"], c["cota"]) != "nada" and not ade else "")
    avisos = [x for x in (
        "Una es parte de la otra o se calcula con ella, así que se parecen por construcción." if c["parte"] else "",
        f'En estos años las dos solo suben o solo bajan, y dos series así se parecen aunque no tengan nada que ver, por lo que conviene comparar su <a href="{escape(k.liga(como="cambio"))}" data-elige>cambio en doce meses</a>.' if c["crecen"] and como != "cambio" else "",
        f"Los meses seguidos se parecen, así que estos {len(P)} valen como {num(c['utiles'], 0)} datos sueltos. Por ello hace falta una correlación de {num(c['cota'])} para descartar el azar." if c["utiles"] < len(P) * .8 else "") if x]
    xa, xb = _serie(A, c["x"], c["ux"], ade), _serie(B, c["y"], c["uy"])
    de, hasta = max(xa["datos"][0][0], xb["datos"][0][0]), max(P[-1][0], min(xa["datos"][-1][0], xb["datos"][-1][0]))
    for s in (xa, xb):
        s["datos"] = [o for o in s["datos"] if de <= o[0] <= hasta]
    una = lambda s, u: (f'<h3>{escape(s["nombre"])}</h3><p class="medida">{escape("Cambio en un año, en %" if u == "% anual" else mayus(u))}</p>' + sitio.grafica([s], f"{s['nombre']}: {num(s['datos'][-1][1], s['dec'])} en {t.periodo(s['datos'][-1][0])}.", alto=170))
    mitad = lambda n, x: f'<tr><th scope="row">{n}<small>{t.periodo(x[0][0])} a {t.periodo(x[-1][0])}</small></th><td>{len(x)}</td><td><b>{num(v) if (v := corr(x)) is not None else "·"}</b></td></tr>' if x else ""
    otra = une(c["x"], c["y"], ade, not sin)
    pregunta = next((q for x, y, q in PARES if (x, y) == (a, b)), "")
    ideas = "".join(f'<li><a href="{RUTA}?a={x}&amp;b={y}" data-elige{" aria-current=" + chr(34) + "true" + chr(34) if (x, y) == (a, b) else ""}>{escape(q)}</a></li>' for x, y, q in PARES if x in S and y in S)
    palomita = f'<label class="palomita"><input type="checkbox" id="sin" name="sin" value="1"{" checked" if sin else ""}> Sin la pandemia</label>'
    k.v.pop("sin")  # la casilla ya va en el formulario
    return sitio.marco(RUTA, h1, "Elige dos series de la economía mexicana y mira si se mueven juntas, cuál va antes y si la relación aguanta con los años.", panel=panel, hojas=["temas", "herramientas"], guion="elige", consulta=k.consulta(), cuerpo=f'''<p class="fecha"><a href="/herramientas">Herramientas</a>. {NOMBRE}.{f" {escape(pregunta)}" if pregunta else ""}</p>
<h1 id="cruza">{escape(h1)}</h1>
<div class="relato"><p>Su correlación es de {num(c["r"])} en {len(P)} meses, de {t.periodo(P[0][0])} a {t.periodo(P[-1][0])}{f", {escape(cuando(ade, S, c))}" if ade else ""}. La correlación va de −1 a 1. Cerca de 1, las dos suben y bajan juntas; cerca de −1, una sube cuando la otra baja, y cerca de 0 no tienen nada que ver.{adelanto} <em>Que se muevan juntas no dice cuál mueve a cuál.</em></p></div>
{k.forma(k.lista("a", "La primera", grupos), k.lista("b", "La segunda", grupos), k.lista("como", "Qué se compara", COMO), k.desliza("meses", "La primera va antes", -TOPE, TOPE, 1, " meses", 0), palomita, nombre="Elige dos series")}
{"".join(f'<p class="aviso">{x}</p>' for x in avisos)}
<div class="par"><section class="dos-pisos"><h2>Las dos, en el tiempo</h2>{una(xa, c["ux"])}{una(xb, c["uy"])}<p class="ayuda">Cada una lleva su propia escala.</p></section>
<section><h2>Cada punto es un mes</h2><p class="medida">Hacia la derecha, {escape(ta)}; hacia arriba, {escape(tb)}. En verde, el último mes con las dos.</p>{nube(c, _dec(c["ux"], A), _dec(c["uy"], B))}</section></div>
<div class="par"><section><h2>{escape("Ningún adelanto mejora la relación" if m == ade or not mejora else mayus(cuando(m, S, c)).replace("Si ", "Se parecen más si ", 1))}</h2><p class="medida">Correlación según cuántos meses antes se toma {escape(ta)}. Lo que queda dentro de la franja pudo salir por azar.</p>{barras(c)}</section>
<section><h2>{escape(titulo_mitades(c))}</h2><table class="cuenta"><thead><tr><th>Años</th><th>Meses</th><th>Correlación</th></tr></thead><tbody>{mitad("Primera mitad", c["mitades"][0])}{mitad("Segunda mitad", c["mitades"][1])}{mitad("Últimos cinco años", c["cinco"])}{mitad("Con la pandemia" if sin else "Sin la pandemia", otra)}</tbody></table></section></div>
<section><h2>Otras preguntas</h2><ul class="ideas">{ideas}</ul></section>
<p class="cierre">{escape(A["nombre"])}: {escape(A["fuente"])}. {escape(B["nombre"])}: {escape(B["fuente"])}. La correlación se calcula aquí. Para programas: <a href="/api/cruza?a={a}&amp;b={b}">/api/cruza</a>. <a href="{sitio.REPO}/blob/main/docs/herramientas.md">Cómo se hace la cuenta</a>.</p>''')
