"""La página de Pronósticos: la apuesta que sigue abierta, lo que ya se guardó, cuánto nos equivocamos y cómo se hace.

Los números son los de app/pronosticos.py; aquí no se calcula ningún pronóstico. Los títulos y las comparaciones salen de reglas:

- Dos pronósticos «no se distinguen» si la prueba de Diebold y Mariano lo dice (`distinguible`); solo cuando sí, uno le gana al otro.
- Un pronóstico «se parece» a un mes promedio si la regla simple cae dentro de su banda de 50 %.
- Si ya salió la primera quincena, el pronóstico no la usó y ella sola se sale de la banda del mes, la página lo advierte. Dice cómo terminó otras veces solo si
  pasó al menos tres y en ocho de cada diez el mes quedó del mismo lado (`_quincena`).
- Fallamos «casi siempre del mismo lado» si en tres de cada cuatro de los últimos 24 meses esperábamos más, o menos, de lo que fue (`_cargado`).

Todo sale escrito del servidor, también lo que se elige con un botón; web/js/laboratorio.js cambia lo que se ve y dibuja la gráfica que se recorre.
"""
from html import escape

from app import carta, dibujo, fichas, pronosticos as lab, sitio, transforma as t
from app.dibujo import mayus, num, pos

N = "\u00a0"
MESES_VISTOS = 24  # los del dibujo mes por mes
VISIBLES = 6  # renglones de la lista de sellados; los demás, detrás de un botón
CORTO = dict(promedio="Observatorio", encuesta="Encuesta de Banxico", mismo_mes="Regla simple", sin_cambio="Regla simple", estacional="Estacional", componentes="Por componentes",
             factores="Factores", bosque="Bosque aleatorio", bvar="VAR bayesiano")
REGLA = dict(mismo_mes="el promedio del mismo mes en los cinco años previos", sin_cambio="suponer que la inflación anual no cambia")
PLAZO = {0: "Mes en curso", 1: "Mes siguiente", 12: "A 12 meses"}
MOMENTO = dict(antes="Antes de la primera quincena", encuesta="Con la encuesta publicada")
LETRA = dict(enumerate("una dos tres cuatro cinco seis siete ocho nueve diez".split(), 1))
# Un modelo nuevo necesita aquí su ficha y en CORTO su nombre. Las largas están en lab/inflacion/README.md. Cómo le va se escribe solo, con sus calificaciones.
FICHAS = dict(
    estacional=("Lo normal de cada quincena del año más el arrastre de las quincenas recientes.", "Solo el INPC quincenal.",
                "Es la vara de los demás, pues un modelo más complejo que no le gana sale sobrando.", "Cuando se anuncia algo que no está en el pasado, como un cambio de impuestos o de tarifas."),
    componentes=("La misma ecuación para cada parte de la canasta, sumadas con su peso.", "Los nueve subcomponentes del INPC.",
                 "", "Después de un cambio de canasta, ya que usa pesos nuevos con una historia hecha con los anteriores."),
    factores=("Resume en no más de tres números lo que se mueve en común y lo usa para anticipar el INPC.", "70 clases de productos del INPC.",
              "", "Cuando el alza viene de un solo producto, porque los factores solo ven lo común."),
    bosque=("Promedia 500 árboles que buscan en el pasado situaciones parecidas a la de hoy.", "Precios, factores, tipo de cambio y tasa de Banxico.",
            "", "Si pasa algo nunca visto en diez años, pues no puede pronosticar una inflación mayor que las que conoce."),
    bvar=("Un sistema donde los precios, el dólar y la tasa se influyen entre sí.", "INPC, subyacente, tipo de cambio y tasa de Banxico.",
          "", "Al salir de un episodio inflacionario, porque prolonga de más las alzas. En 2022, por ejemplo, esperaba 10.9 % para septiembre de 2023, y fue 4.45 %."))


# ---------------------------------------------------------------- lo que se dice, con sus reglas
def _pct(v):
    return f"{num(v)}{N}%"


def _y(xs):
    """Una lista en palabras."""
    return xs[0] if len(xs) == 1 else f"{', '.join(xs[:-1])} y {xs[-1]}"


def _de(g, rival):
    return next((f for f in g["pronosticos"] if f["rival"] == rival), None)


def _lado(v, banda):
    return "arriba de" if v > banda[1] else "abajo de" if v < banda[0] else "dentro de"


def _cuando(o, g):
    """Cuándo se sabrá. A más de un mes solo se conoce el mes en que saldrá."""
    return f"en {t.periodo(t.corre(g['periodo'], -1))}" if o["meses_adelante"] else f"el {t.periodo(g['dato_desde'])}"


def _mes(p):
    return t.MESES[int(p[5:7]) - 1]


def _frase(o, g):
    """Lo que esperamos, en una oración. Con el dato publicado, lo que esperábamos y lo que fue."""
    v, x, anual = _de(g, lab.OFICIAL)["valor"], g["observado"], o["meses_adelante"] == 12
    cuando = t.periodo(g["periodo"]) if anual else _mes(g["periodo"])
    if x is not None:
        return f"Esperábamos {_pct(v)} en {cuando} y fue {_pct(x)}"
    if anual:
        return f"Esperamos una inflación de {_pct(v)} en {cuando}"
    if not round(v, 2):
        return f"Esperamos que los precios casi no cambien en {cuando}"
    return f"Esperamos que los precios {'suban' if v > 0 else 'bajen'} {_pct(abs(v))} en {cuando}"


def _contra_encuesta(g):
    """Cuánto nos separa de la encuesta, con las cifras como se ven."""
    e = _de(g, "encuesta")
    if not e:
        return ""
    d = round(round(_de(g, lab.OFICIAL)["valor"], 2) - round(e["valor"], 2), 2)
    return "lo mismo que la encuesta" if not d else f"{num(abs(d))} puntos {'más' if d > 0 else 'menos'} que la encuesta"


def _otras_veces(arriba):
    """De los meses en que la primera quincena sola se salió de la banda, cuántos terminaron del mismo lado. Usa el historial del momento anterior a la quincena."""
    q, total, igual, desde = carta._quincenas("inpc", 1), 0, 0, None
    for f in lab.historia("inflacion_mes", "antes"):
        x = q.get(f["periodo"] + "-q1")
        if f["competidor"] != lab.OFICIAL or None in (x, f["banda80_baja"], f["observado"]):
            continue
        desde = desde or f["periodo"][:4]
        if x > f["banda80_alta"] if arriba else x < f["banda80_baja"]:
            total += 1
            igual += f["observado"] > f["banda80_alta"] if arriba else f["observado"] < f["banda80_baja"]
    return total, igual, desde


def _recientes(o, momento):
    """Los últimos meses del historial con pronóstico propio y dato."""
    return [f for f in lab.historia(o["id"], momento) if f["competidor"] == lab.OFICIAL and f["observado"] is not None][-MESES_VISTOS:]


def _cargado(filas):
    """Si fallamos casi siempre del mismo lado, cuántas veces y de cuál."""
    for lado, n in (("más", sum(f["pronostico"] > f["observado"] for f in filas)), ("menos", sum(f["pronostico"] < f["observado"] for f in filas))):
        if n >= .75 * len(filas):
            return f"en {n} de los últimos {len(filas)} meses esperábamos {lado} inflación de la que hubo"


def _quincena(o, g, panel):
    """La primera quincena que ya salió y el pronóstico no usó, porque es posterior a su corte. Un pronóstico guardado no se cambia, pero quien lo lee debe saber que ya hay algo más nuevo.
    No dice que saliera después del sello: en diciembre de 2026 se selló cinco días después de publicada."""
    p, ultima = t.corre(g["periodo"], o["meses_adelante"]) + "-q1", next((s["datos"][-1][0] for s in panel["series"] if s["id"] == "mx_inflacion_q"), "")
    if g["observado"] is not None or not g["datos_hasta"] or not g["datos_hasta"] < p <= ultima:
        return ""
    nombre, x = t.periodo(p).removesuffix(f" de {p[:4]}"), carta._quincenas("inpc", 1).get(p)
    if o["meses_adelante"] or x is None:
        return f"El pronóstico no usa la {nombre}, que salió después de su fecha de corte."
    banda = _de(g, lab.OFICIAL)["bandas"]["80"]
    paso = f"los precios {'subieron' if x >= 0 else 'bajaron'} {_pct(abs(x))}"
    if banda[0] <= round(x, 2) <= banda[1]:
        return f"El pronóstico no usa la {nombre}, que salió después de su fecha de corte. En ella, {paso}."
    arriba = x > banda[1]
    s = f"<strong>Ya hay un dato más nuevo.</strong> En la {nombre} {paso}, {'más' if arriba else 'menos'} de lo que nuestra banda daba a todo el mes. "
    n, igual, desde = _otras_veces(arriba)
    if n >= 3 and igual >= .8 * n:
        cuantas = f"las {LETRA.get(n, n)} veces" if igual == n else f"{LETRA.get(igual, igual)} de las {LETRA.get(n, n)} veces"
        s += f"<em>Lo más probable es que el dato quede {'arriba' if arriba else 'abajo'} de la banda:</em> así terminó {cuantas} que pasó algo parecido desde {desde}. "
    return s + "Aun así, el pronóstico no cambia y se califica como se guardó."


def _titulo_dibujo(o, g, datos):
    """Qué se ve en la gráfica de una apuesta: frente al último dato y frente a un mes promedio."""
    f, (p, x) = _de(g, lab.OFICIAL), datos[-1]
    if g["observado"] is not None:
        antes = round(datos[-2][1], 2)
        return f"{'La misma' if round(x, 2) == antes else 'Más' if x > antes else 'Menos'} inflación que en {_mes(datos[-2][0])}"
    v, x, r, mes = round(f["valor"], 2), round(x, 2), _de(g, o["regla"]), _mes(g["periodo"])
    s = f"{'La misma' if v == x else 'Más' if v > x else 'Menos'} inflación que en {_mes(p)}"
    if o["meses_adelante"] == 12:
        return f"{s}, {dibujo.lugar(None, v, fichas.BANXICO['rango'])}"
    if r and f["bandas"]:
        a, b = f["bandas"]["50"]
        s += f" y {'parecida a' if a <= r['valor'] <= b else 'mayor que' if r['valor'] < a else 'menor que'} la de un {mes} promedio"
    return s


def _veredicto(h, rival, contra):
    """1 si `rival` se equivoca menos, −1 si se equivoca más, 0 si la diferencia puede ser azar, None si no se compararon."""
    c = next((y for y in h["comparaciones"] if (y["rival"], y["contra"]) == (rival, contra)), None)
    return None if c is None else 0 if not c["distinguible"] else 1 if c["menor_error"] == rival else -1


def _muestra(o, momento="encuesta", muestra="todo"):
    return next(h for h in o["historial"] if (h["momento"], h["muestra"]) == (momento, muestra))


def _balance(objetivos):
    """El título del historial: contra la encuesta y contra la regla simple, en todos los plazos."""
    e, r = [[_veredicto(_muestra(o), lab.OFICIAL, k or o["regla"]) for o in objetivos] for k in ("encuesta", None)]
    s = ("No nos distinguimos de la encuesta de Banxico" if not any(e) else "Nos equivocamos menos que la encuesta de Banxico" if set(e) == {1} else
         "Nos equivocamos más que la encuesta de Banxico" if set(e) == {-1} else "Frente a la encuesta de Banxico, depende del plazo")
    return s + (" y le ganamos a una regla simple" if set(r) == {1} else ", y tampoco le ganamos a una regla simple" if not r.count(1) else f". A una regla simple le ganamos en {LETRA[r.count(1)].replace('una', 'uno')} de {LETRA[len(r)]} plazos")


def _dictamen(h, regla):
    e, r = _veredicto(h, lab.OFICIAL, "encuesta"), _veredicto(h, lab.OFICIAL, regla)
    frase = {1: "Le ganamos a {}", 0: "No nos distinguimos de {}", -1: "Perdemos contra {}"}
    return " ".join(frase[v].format(q) + "." for v, q in ((e, "la encuesta"), (r, "la regla simple")) if v is not None)


def _le_va(id, objetivos):
    """Cómo le va a un modelo: su error en cada plazo, si es el mejor o el peor de los propios y contra quién gana."""
    errores, lugar, gana, pierde = [], {}, [], []
    for o in objetivos:
        h = _muestra(o)
        propios = {k: v["recm"] for k, v in h["rivales"].items() if k in FICHAS}
        if id not in propios:
            continue
        plazo = {0: "en el mes en curso", 1: "en el siguiente", 12: "a 12 meses"}[o["meses_adelante"]]
        errores.append(f"{num(propios[id])} {plazo}")
        for cual, f in (("menos", min), ("más", max)):
            if propios[id] == f(propios.values()):
                lugar.setdefault(cual, []).append(plazo)
        gana += [plazo] * (_veredicto(h, id, o["regla"]) == 1)
        pierde += [plazo] * (_veredicto(h, id, "encuesta") == -1)
    s = f"Su error, en puntos: {_y(errores)}. " + "".join(f"De los propios, es el que {cual} se equivoca {_y(l)}. " for cual, l in lugar.items())
    s += "Le gana a la regla simple " + ("en todos sus plazos. " if len(gana) == len(errores) else f"{_y(gana)}. ") if gana else "No le gana a la regla simple. "
    return s + (f"Pierde contra la encuesta {_y(pierde)}." if pierde else "De la encuesta no se distingue.")


# ---------------------------------------------------------------- los dibujos
def _escala(vals, aire=.08):
    lo, hi = min(vals), max(vals)
    m = (hi - lo or 1) * aire
    return lo - m, hi + m


def _ejes(lo, hi, a, b, X, Y, ocupa=()):
    """El eje va a la derecha. `ocupa` son los lugares que ya tienen etiqueta: ahí no se escribe la marca."""
    ticks, dec = dibujo.marcas(lo, hi)
    s = "".join(f'<i class="raya{" fuerte" if not v and lo < 0 else ""}" style="top:{Y(v)}%"></i>' + (f'<span class="y" style="top:{Y(v)}%">{num(v, dec)}</span>' if all(abs(Y(v) - y) > h for y, h in ocupa) else "") for v in ticks)
    anios = [y for y in range(int(a), int(b) + 2) if 2 < X(y) < 96]
    salto = max(1, -(-len(anios) // 6))
    return s + "".join(f'<i class="reja" style="left:{X(y)}%"></i><span class="x" style="left:{X(y)}%">{y}</span>' for y in anios[::-1][::salto])


def _bandas(f, x, Y, quieta=""):
    if not f["bandas"]:
        return ""
    return "".join(f'<i class="b{k}{quieta}" style="left:{x}%;top:{Y(f["bandas"][k][1])}%;height:{Y(f["bandas"][k][0]) - Y(f["bandas"][k][1]):.2f}%"></i>' for k in ("80", "50"))


def camino(datos, o, g, anios, alto):
    """Los datos de los últimos años y, después del último, el pronóstico: círculo abierto y sus bandas. Si el dato ya salió, también su punto."""
    f, fin = _de(g, lab.OFICIAL), pos(g["periodo"])
    desde = min(fin, pos(datos[-1][0]) + 1.2) - anios  # si la fuente dejó de actualizar, los años se cuentan desde lo último que hay
    d = [(pos(p), v, p) for p, v in datos if pos(p) >= desde]
    anual = o["meses_adelante"] == 12
    lo, hi = _escala([v for _, v, _ in d] + (f["bandas"] or {}).get("80", []) + [f["valor"]] + ([3] if anual else []))
    a, b = d[0][0], max(fin, d[-1][0])
    b += (b - a) * .03  # el pronóstico queda dentro del marco y sus números, fuera
    X, Y = lambda x: round((x - a) / (b - a) * 100, 2), lambda v: round((hi - v) / (hi - lo) * 100, 2)
    x, y, (u, w, p) = X(fin), Y(f["valor"]), d[-1]
    s = [_ejes(lo, hi, a, b, X, Y, [(y, 2700 / alto)] + [(Y(v), 2100 / alto) for v in (f["bandas"] or {}).get("80", [])])]
    if anual:
        s.append(f'<i class="raya fuerte" style="top:{Y(3)}%"></i><span class="dentro" style="top:{Y(3)}%">Meta de Banxico, 3{N}%</span>')
    s.append('<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><path class="t0" d="M' + "L".join(f"{X(i)} {Y(v)}" for i, v, _ in d) + '"/>'
             + (f'<path class="puente" d="M{X(u)} {Y(w)}L{x} {y}"/>' if u < fin else "") + "</svg>" + _bandas(f, x, Y))
    if not anual:  # el mismo mes de otros años, para comparar sin que estorbe la temporada
        for k, (i, v, q) in enumerate(d):
            if q[5:7] == g["periodo"][5:7] and i < fin - .5:
                antes, luego = d[max(k - 1, 0)][1], d[min(k + 1, len(d) - 1)][1]  # el número va del lado por donde no pasa la línea
                lado = " abajo" if antes > v < luego else " izq" if antes < v < luego else " der" if antes > v > luego else ""
                s.append(f'<i class="mismo" style="left:{X(i)}%;top:{Y(v)}%"></i>' + ("" if X(i) < 9 else f'<span class="letrero suave{lado}" style="left:{X(i)}%;top:{Y(v)}%">{num(v)}</span>'))  # pegado a la orilla, su número se saldría
    if f["bandas"]:
        s += [f'<span class="orilla {c}" style="left:100%;top:{Y(v)}%">{num(v)}</span>' for c, v in zip(("baja", "alta"), f["bandas"]["80"])]
    s.append(f'<i class="hueco" style="left:{x}%;top:{y}%"></i><b class="valor" style="left:100%;top:{y}%">{num(f["valor"])}</b>')
    s.append(f'<i class="p0" style="left:{X(u)}%;top:{Y(w)}%"></i>' + (f'<span class="letrero previo{(" lejos" if d[-2][1] < w else " lejos abajo") if anual else ""}" style="left:{X(u)}%;top:{Y(w)}%">{num(w)}{"" if anual else f" en {_mes(p)[:3]}"}</span>'))
    dice = f"Último dato, {_pct(w)} en {t.periodo(p)}. Pronóstico para {t.periodo(g['periodo'])}, {_pct(f['valor'])}" + (f", con una banda de 80 % de {num(f['bandas']['80'][0])} a {num(f['bandas']['80'][1])}." if f["bandas"] else ".")
    return f'<div class="lienzo camino" role="img" aria-label="{escape(dice)}" style="--alto:{alto}px"><div>{"".join(s)}</div></div>'


def _tiras(lista, g, escala):
    """Un renglón por competidor, todos en la misma escala: banda de 80 %, banda de 50 %, pronóstico y, si ya salió, el dato."""
    lo, hi = escala
    X = lambda v: round((v - lo) / (hi - lo) * 100, 1)
    dato = "" if g["observado"] is None else f'<i class="ultimo" style="left:{X(g["observado"])}%"></i>'
    filas = []
    for f in lista:
        b = f["bandas"] or {}
        tramos = "".join(f'<i class="b{k}" style="left:{X(b[k][0])}%;width:{X(b[k][1]) - X(b[k][0]):.1f}%"></i>' for k in ("80", "50") if k in b)
        rango = f"de {num(b['80'][0])} a {num(b['80'][1])}" if b else "sin banda"
        filas.append(f'<div class="tira{" nuestra" if f["rival"] == lab.OFICIAL else ""}"><span>{escape(CORTO.get(f["rival"], f["nombre"]))}</span><b>{_pct(f["valor"])}</b>'
                     f'<div class="riel" aria-hidden="true"><i class="hilo"></i>{tramos}<i class="abierto" style="left:{X(f["valor"])}%"></i>{dato}</div><small>{rango}</small></div>')
    return "".join(filas)


def _quienes(g, regla):
    """Los tres que se comparan, a la vista; los modelos que forman el nuestro, detrás de un botón. Los que se sellaron después van aparte: no entraron en el promedio."""
    todos = [v for f in g["pronosticos"] for v in [f["valor"], *(f["bandas"] or {}).get("80", [])]] + ([] if g["observado"] is None else [g["observado"]])
    escala, principales = _escala(todos, .05), (lab.OFICIAL, "encuesta", regla)
    modelos = [f for f in g["pronosticos"] if f["rival"] not in principales]
    s = f'<div class="tiras">{_tiras([f for f in g["pronosticos"] if f["rival"] in principales], g, escala)}</div>'
    dentro = [f for f in modelos if f["rival"] in g.get("promedia", [f["rival"]])]
    luego = [f for f in modelos if f not in dentro]
    if len(dentro) > 1:
        s += f'<details class="tiras"><summary>Los {LETRA.get(len(dentro), len(dentro))} modelos que promediamos</summary>{_tiras(dentro, g, escala)}</details>'
    if luego and _de(g, lab.OFICIAL):
        uno = len(luego) == 1
        s += (f'<details class="tiras"><summary>{"Un modelo" if uno else f"Los {LETRA.get(len(luego), len(luego))} modelos"} que guardamos después</summary>{_tiras(luego, g, escala)}'
              f'<p class="ayuda">{"Se selló" if uno else "Se sellaron"} el {t.periodo(max(f["sellado"] for f in luego)[:10])} y no {"entra" if uno else "entran"} en nuestro pronóstico, que ya estaba guardado y no se cambia.</p></details>')
    return s


def meses(filas, u=" %"):
    """Mes por mes: la banda que dimos, lo que pronosticamos y lo que pasó. Los que quedaron fuera van en negro. `u` es la unidad."""
    a, b = pos(filas[0]["periodo"]), pos(filas[-1]["periodo"])
    lo, hi = _escala([v for f in filas for v in (f["banda80_baja"], f["banda80_alta"], f["observado"], f["pronostico"]) if v is not None])
    X, Y = lambda x: round(1.5 + (x - a) / (b - a or 1) * 97, 2), lambda v: round((hi - v) / (hi - lo) * 100, 2)
    s = [_ejes(lo, hi, a, b, X, Y, [(Y(filas[-1]["observado"]), 3200 / 280)])]
    for f in filas:
        x = X(pos(f["periodo"]))
        if f["banda80_alta"] is not None:
            s.append(f'<i class="b80" style="left:{x}%;top:{Y(f["banda80_alta"])}%;height:{Y(f["banda80_baja"]) - Y(f["banda80_alta"]):.2f}%"></i>')
        s.append(f'<i class="dijo" style="left:{x}%;top:{Y(f["pronostico"])}%"></i><i class="{"fue" if _dentro(f) else "fue fuera"}" style="left:{x}%;top:{Y(f["observado"])}%"></i>')
    f = filas[-1]
    s.append(f'<i class="p0" style="left:{X(b)}%;top:{Y(f["observado"])}%"></i><b class="u0" style="left:100%;top:{Y(f["observado"])}%">{num(f["observado"])}</b>')
    dice = f"{sum(map(_dentro, filas))} de {len(filas)} datos cayeron dentro de la banda. El último, {num(f['observado'])}{u} en {t.periodo(f['periodo'])}, contra {num(f['pronostico'])}{u} pronosticado."
    return f'<div class="lienzo meses" role="img" aria-label="{escape(dice)}" style="--alto:280px"><div>{"".join(s)}</div></div>'


def _dentro(f):
    return f["banda80_alta"] is None or f["banda80_baja"] <= f["observado"] <= f["banda80_alta"]


# ---------------------------------------------------------------- las partes de la página
def _apuesta(o, g, panel, principal):
    datos = next(s["datos"] for s in panel["series"] if s["id"] == o["serie"])
    f, anual, x = _de(g, lab.OFICIAL), o["meses_adelante"] == 12, g["observado"]
    banda, encuesta, regla = f["bandas"] and f["bandas"]["80"], _de(g, "encuesta"), _de(g, o["regla"])
    if x is not None:
        datos = [y for y in datos if y[0] <= g["periodo"]]
    texto = []
    if x is None:
        if banda:
            texto.append(f"En ocho de cada diez casos el dato debería quedar entre {num(banda[0])} y {_pct(banda[1])}.")
        texto.append(f"<strong>Se sabrá {_cuando(o, g)}</strong>" + ("." if o["meses_adelante"] else ", cuando INEGI publique la inflación del mes."))
    else:
        falla = lambda y: num(abs(round(round(x, 2) - round(y["valor"], 2), 2)))
        if banda:
            texto.append(f"El dato quedó <strong>{_lado(x, banda)} nuestra banda</strong>, que iba de {num(banda[0])} a {_pct(banda[1])}.")
        otros = [f"{n}, por {falla(y)}" for n, y in (("la encuesta de Banxico", encuesta), ("la regla simple", regla)) if y]
        texto.append(f"Fallamos por {falla(f)} puntos" + (f"; {'; '.join(otros)}" if otros else "") + ".")
    if anual and x is None and encuesta and banda:
        texto.append("<em>La banda es ancha y la encuesta cabe en ella, así que con lo que sabemos hoy las dos respuestas son posibles.</em>" if banda[0] <= encuesta["valor"] <= banda[1] else "<em>La encuesta queda fuera de nuestra banda, por lo que no podemos acertar los dos.</em>")
    if x is None and (c := _cargado(_recientes(o, g["momento"]))):
        texto.append(f"Ojo: {c}.")
    aviso = _quincena(o, g, panel)
    sello = (f'Sellado el {t.periodo(g["sellado"][:10])}' + (f', con datos hasta la {t.periodo(g["datos_hasta"])}' if g["datos_hasta"] else "") + f'. <a href="{escape(f["archivo"])}">El archivo</a> y <a href="{escape(f["corrida"])}">la corrida que lo guardó</a>.'
             + (" La encuesta de este mes todavía no sale y se sumará cuando se publique." if g["momento"] == "antes" else ""))
    medida = f"Inflación anual, en %, hasta {t.periodo(datos[-1][0])}." if anual else f"Inflación de cada mes, en %. Los puntos grises son {_mes(g['periodo'])} de otros años."
    pie = ("El punto verde es el último dato; el círculo abierto, el pronóstico; las franjas, sus bandas de 50 y de 80 %. " if principal else "") + "Dato original de INEGI; pronóstico, cálculo propio."
    dibujo_ = sitio.figura(_titulo_dibujo(o, g, datos), medida, camino(datos, o, g, 6 if anual else 3.2, 330 if principal else 290), pie, 2 if principal else 3)
    quienes = f'<div class="quienes recuadro"><h3>Qué dice cada quien</h3>{_quienes(g, o["regla"])}<p class="ayuda">La regla simple es {REGLA[o["regla"]]}.</p></div>'
    cierre = f'<p class="ayuda sello">{sello}</p>'
    if principal:
        return (f'<h1>{escape(_frase(o, g))}</h1><p class="entrada">{" ".join(texto)}</p>' + (f'<p class="aviso">{aviso}</p>' if aviso else "") + f'<div class="apuesta">{dibujo_}{quienes}</div>{cierre}')
    titulo = _frase(o, g) + (f", {c}" if (c := _contra_encuesta(g)) and x is None else "")
    return f'<section class="otra-apuesta"><h2>{escape(titulo)}</h2><p>{" ".join(x for x in (*texto, aviso) if x)}</p><details><summary>Ver la gráfica y qué dice cada quien</summary><div class="apuesta">{dibujo_}{quienes}</div>{cierre}</details></section>'


def _sellados(objetivos, arriba):
    """La lista de lo que se guardó sin saber el resultado, del más nuevo al más viejo. Mientras no haya más que lo de `arriba`, basta con decirlo."""
    filas = sorted(((o, g) for o in objetivos for g in o["sellados"] if _de(g, lab.OFICIAL)), key=lambda x: (x[1]["sellado"][:10], -x[0]["meses_adelante"]), reverse=True)
    if not filas:
        return ""
    con = [(o, g) for o, g in filas if g["observado"] is not None and _de(g, lab.OFICIAL)["bandas"]]
    dentro = sum(_lado(g["observado"], _de(g, lab.OFICIAL)["bandas"]["80"]) == "dentro de" for _, g in con)
    if not con:
        o, g = min(filas, key=lambda x: x[1]["dato_desde"])
        titulo = f"Todavía no hay resultados: el primero se sabrá {_cuando(o, g)}"
    elif len(con) == 1:
        titulo = f"El primer resultado quedó {_lado(con[0][1]['observado'], _de(con[0][1], lab.OFICIAL)['bandas']['80'])} nuestra banda"
    else:
        titulo = f"{dentro or 'Ninguno'} de {'' if dentro else 'los '}{len(con)} resultados {'cayeron' if dentro > 1 else 'cayó'} dentro de nuestra banda"

    def fila(o, g):
        f = _de(g, lab.OFICIAL)
        v = lambda r: num(x["valor"]) if (x := _de(g, r)) else "—"
        banda = f'<small>de {num(f["bandas"]["80"][0])} a {num(f["bandas"]["80"][1])}</small>' if f["bandas"] else ""
        dato = f'<td data-t="Dato" class="falta">Sale {f"en {dibujo.corto(t.corre(g['periodo'], -1))}" if o["meses_adelante"] else f"el {dibujo.corto(g['dato_desde'])}"}</td>' if g["observado"] is None else f'<td data-t="Dato"><b>{num(g["observado"])}</b><small>{_lado(g["observado"], f["bandas"]["80"])} la banda</small></td>' if f["bandas"] else f'<td data-t="Dato"><b>{num(g["observado"])}</b></td>'
        return (f'<tr><td class="que"><a href="{escape(f["archivo"])}">{mayus(t.periodo(g["periodo"]))}, {"anual" if o["meses_adelante"] == 12 else "mensual"}</a><small>{escape(MOMENTO.get(g["momento"], g["momento"]))}. Sellado el {dibujo.corto(g["sellado"][:10])}.</small></td>'
                f'<td data-t="Observatorio"><b>{num(f["valor"])}</b>{banda}</td><td data-t="Encuesta">{v("encuesta")}</td><td data-t="Regla">{v(o["regla"])}</td>{dato}</tr>')

    def tabla(l):
        return ('<div class="ancha" tabindex="0" role="region" aria-label="Pronósticos sellados"><table class="sellos"><thead><tr><th>Inflación, en %</th><th>Observatorio</th><th>Encuesta</th><th>Regla simple</th><th>Dato</th></tr></thead>'
                f'<tbody>{"".join(fila(*x) for x in l)}</tbody></table></div>')
    resto = f"<details><summary>Los {len(filas) - VISIBLES} anteriores</summary>{tabla(filas[VISIBLES:])}</details>" if len(filas) > VISIBLES else ""
    return (f'<section><h2>{escape(titulo)}</h2><p class="explica">Estos son los que cuentan, pues se guardaron en un archivo público cuando nadie sabía el resultado y ya no se cambian. Cada mes se suman otros, y todos se califican.</p>'
            f'{tabla(filas[:VISIBLES]) + resto if con or len(filas) > arriba else ""}</section>')


def _balanza(objetivos):
    """Los tres plazos en una escala: el error de la regla simple es 100."""
    con = [(o, _muestra(o)) for o in objetivos]
    parte = lambda h, o, r: h["rivales"][r]["recm"] / h["rivales"][o["regla"]]["recm"] * 100
    tope = max(max(parte(h, o, r) for r in (lab.OFICIAL, "encuesta", o["regla"])) for o, h in con) * 1.04
    filas, dictamenes = "", [_dictamen(h, o["regla"]) for o, h in con]
    for (o, h), dictamen in zip(con, dictamenes):
        dictamen = f'<p class="lugar">{dictamen}</p>' if len(set(dictamenes)) > 1 else ""  # si los tres salen igual, ya lo dijo el título
        e = {k: num(h["rivales"][r]["recm"]) for k, r in (("n", lab.OFICIAL), ("e", "encuesta"), ("r", o["regla"]))}
        filas += (f'<div class="plazo"><h3>{PLAZO[o["meses_adelante"]]}</h3><div class="riel" aria-hidden="true"><i class="hilo"></i><i class="cien" style="left:{100 / tope * 100:.1f}%"></i>'
                  f'<i class="suya" style="left:{parte(h, o, "encuesta") / tope * 100:.1f}%"></i><i class="propia-m" style="left:{parte(h, o, lab.OFICIAL) / tope * 100:.1f}%"></i></div>'
                  f'<p class="cifras"><b>{e["n"]}</b> nosotros, <b>{e["e"]}</b> la encuesta y <b>{e["r"]}</b> la regla simple</p>{dictamen}</div>')
    return filas


def _contra(h, r, k):
    v = _veredicto(h, r, k)
    if v is None:
        return "<td>—</td>"
    d = round((h["rivales"][r]["recm"] / h["rivales"][k]["recm"] - 1) * 100)
    n = f"{'+' if d > 0 else '−' if d < 0 else ''}{abs(d)}{N}%"
    return f"<td>{f'<b>{n}</b>' if v else n}<small>{'difícil que sea azar' if v else 'puede ser azar'}</small></td>"


def _calificaciones(o, h, abierta):
    q, encuesta = h["rivales"], "encuesta" in h["rivales"]
    signo = lambda v: ("+" if round(v, 3) > 0 else "") + num(round(v, 3) + 0, 3)
    filas = ""
    for r in sorted(q, key=lambda r: r != lab.OFICIAL):
        nota = f"<small>promedio de {LETRA[sum(k in FICHAS for k in q)]} modelos</small>" if r == lab.OFICIAL else ""
        cubre = "sin banda" if q[r].get("cobertura80") is None else f"{q[r]['cobertura80']:.0f} de 100"
        filas += (f'<tr><td>{escape(CORTO.get(r, o["rivales"].get(r, r)))}{nota}</td><td><b>{num(q[r]["recm"], 3)}</b></td><td>{signo(q[r]["sesgo"])}</td><td>{cubre}</td>{_contra(h, r, o["regla"])}{_contra(h, r, "encuesta") if encuesta else ""}</tr>')
    return (f'<table class="califica" data-muestra="{h["muestra"]}"{"" if abierta else " hidden"}><caption>{h["n"]} meses, de {t.periodo(h["desde"])} a {t.periodo(h["hasta"])}</caption><thead><tr><th>Quién pronostica</th><th>Error, puntos</th><th>Sesgo, puntos</th><th>Aciertos de su banda de 80 %</th>'
            f'<th>Error frente a la regla simple</th>{"<th>Error frente a la encuesta</th>" if encuesta else ""}</tr></thead><tbody>{filas}</tbody></table>')


def _caso(o, momento, abierto):
    """Un plazo y un momento: mes por mes, y sus calificaciones."""
    hs = [h for h in o["historial"] if h["momento"] == momento and h["n"]]
    if not hs:
        return ""
    filas = _recientes(o, momento)
    n, fuera = len(filas), [f for f in filas if not _dentro(f)]
    cargado = f" {mayus(c)}." if (c := _cargado(filas)) else ""
    leyenda_fuera = '<span><i class="kfue fuera"></i>el dato, fuera de la banda</span>' if fuera else ""
    cuales = f" Quedó fuera en {_y([dibujo.corto(f['periodo']) for f in fuera])}." if 0 < len(fuera) <= 8 else ""
    antes = {0: "", 1: "hechos un mes antes y ", 12: "hechos un año antes y "}[o["meses_adelante"]]
    ruta = f"/api/pronosticos/historia?objetivo={o['id']}&momento={momento}"
    opciones = "".join(f'<option value="{h["muestra"]}">{escape(h["nombre"])}</option>' for h in hs)
    return f'''<div class="caso" data-objetivo="{o["id"]}" data-momento="{momento}"{"" if abierto else " hidden"}>
<figure class="lamina"><h3>En {n - len(fuera)} de los últimos {n} meses el dato cayó dentro de nuestra banda</h3><p class="medida">{PLAZO[o["meses_adelante"]]}, {MOMENTO[momento][0].lower() + MOMENTO[momento][1:]}. Inflación {"anual" if o["meses_adelante"] == 12 else "de cada mes"}, en %.</p>
<div class="leyenda"><span><i class="k80"></i>banda de 80 %</span><span><i class="kdijo"></i>lo que esperábamos</span><span><i class="kfue"></i>el dato</span>{leyenda_fuera}</div>
{meses(filas)}<figcaption>Una buena banda de 80 % acierta unas {round(n * .8)} de {n} veces.{cuales}{cargado} Pronósticos {antes}reconstruidos con lo que se sabía en cada fecha. Cálculo propio con datos de INEGI y Banxico.</figcaption></figure>
<details class="todo" data-ruta="{escape(ruta)}" data-unidad="{escape(o["unidad"])}" data-meta="{int(o["meses_adelante"] == 12)}"><summary>Diez años y las calificaciones de cada modelo</summary>
<div class="linea-larga"><p class="ayuda">La gráfica necesita JavaScript. Los datos están en el archivo de abajo.</p></div>
<div class="controles"><label class="elige">Periodo <select>{opciones}</select></label><a class="boton" href="{escape(ruta)}&amp;formato=csv" download="pronosticos_{o["id"]}_{momento}.csv">Descargar el historial en CSV</a></div>
<div class="ancha" tabindex="0" role="region" aria-label="Calificaciones">{"".join(_calificaciones(o, h, i == 0) for i, h in enumerate(hs))}</div>
<p class="ayuda">El sesgo es positivo si la inflación salió, en promedio, más alta que lo pronosticado. Va en negritas la diferencia que es difícil atribuir al azar.</p></details></div>'''


def _historial(objetivos):
    h = _muestra(objetivos[0])
    boton = lambda dato, v, texto, si: f'<button data-{dato}="{v}" aria-pressed="{str(si).lower()}">{escape(texto)}</button>'
    momentos = [m for m in MOMENTO if any(x["momento"] == m for x in objetivos[0]["historial"])]
    casos = "".join(_caso(o, m, o is objetivos[0] and m == "encuesta") for o in objetivos for m in momentos)
    return f'''<section id="historial"><h2>{_balance(objetivos)}</h2>
<p class="explica">Mientras se juntan resultados, repetimos el ejercicio hacia atrás en {h["n"]} meses, de {t.periodo(h["desde"])} a {t.periodo(h["hasta"])}, cada uno solo con lo que se sabía entonces. La gráfica muestra el tamaño del error en puntos porcentuales, así que mientras más a la izquierda, menos error.</p>
<div class="leyenda"><span><i class="kpropia"></i>nosotros</span><span><i class="ksuya"></i>la encuesta de Banxico</span><span><i class="kcien"></i>la regla simple</span></div>
<div class="balanza">{_balanza(objetivos)}</div>
<p class="ayuda">El error es la raíz del error cuadrático medio, que castiga más las fallas grandes. «No nos distinguimos» quiere decir que la diferencia puede ser azar, según la prueba de Diebold y Mariano.</p>
<h2 class="mes-a-mes">Mes por mes</h2>
<div class="controles"><div class="seg" role="group" aria-label="Qué se pronostica">{"".join(boton("objetivo", o["id"], PLAZO[o["meses_adelante"]], o is objetivos[0]) for o in objetivos)}</div>
<div class="seg" role="group" aria-label="Con qué información">{"".join(boton("momento", m, MOMENTO[m], m == "encuesta") for m in momentos)}</div></div>
{casos}</section>'''


def _metodo(r):
    fichas = "".join(f'<details><summary>{CORTO[k]}. <span>{escape(que)}</span></summary><dl><div><dt>Datos</dt><dd>{escape(datos)}</dd></div><div><dt>Cómo le va</dt><dd>{escape((papel + " " if papel else "") + _le_va(k, r["objetivos"]))}</dd></div><div><dt>Cuándo no</dt><dd>{escape(no)}</dd></div></dl></details>'
                     for k, (que, datos, papel, no) in FICHAS.items() if any(k in o["rivales"] for o in r["objetivos"]))
    return f'''<section class="metodo"><h2>Cómo se hace</h2><div class="dos-columnas">
<p><b>Qué mide.</b> Nuestro pronóstico es el promedio simple de los modelos, que son tres para un mes y cinco a 12 meses, aunque los primeros, del 28 de diciembre de 2026, se guardaron con dos. Ese día ya se conocía la primera quincena de diciembre, que INEGI publicó el 23, pero no la usan porque su corte es la encuesta. El pronóstico se compara con la encuesta, es decir, la mediana de los especialistas que consulta Banxico, y con una regla simple, que es lo mínimo que hay que superar.</p>
<p><b>Cómo se lee.</b> Conviene mirar primero la banda y luego el punto, pues si dos bandas se enciman casi por completo los pronósticos dicen lo mismo.</p>
<p><b>Con qué tener cuidado.</b> A 12 meses casi todos regresan a lo normal de los últimos diez años. Además, ninguno conoce la meta de 3{N}% de Banxico ni vio venir el alza de 2022.</p>
<p><b>Las reglas.</b> Se escribieron antes de ver resultados y son públicas, tanto <a href="{r["reglas"]}">cómo se califica</a> como <a href="{r["modelos"]}">cómo es cada modelo</a>. Los sellos los guarda un programa en GitHub, sin que nadie intervenga.</p></div>
<h3 class="los-modelos">Los modelos, uno por uno</h3><p class="explica">Todos se vuelven a estimar en cada fecha con los diez años anteriores, y sus ajustes se fijaron antes de ver cuál acertaba más.</p>{fichas}</section>'''


def pagina(panel):
    from app import variables_html  # usa los dibujos de este archivo
    r = lab.consulta(panel)
    objetivos = r["objetivos"]
    vigentes = [(o, g) for o in objetivos for g in o["sellados"][:1] if _de(g, lab.OFICIAL)]
    if vigentes:
        (o, g), *otras = vigentes
        titulo, banda = _frase(o, g), _de(g, lab.OFICIAL)["bandas"]
        descripcion = (f"Entre {num(banda['80'][0])} y {_pct(banda['80'][1])} en ocho de cada diez casos. " if banda else "") + (f"Se sabrá {_cuando(o, g)}. " if g["observado"] is None else "") + "Pronósticos guardados antes del dato y calificados en público."
        arriba = '<p class="fecha">Pronósticos de inflación. Cada uno se guarda antes de que salga el dato y, sin cambiarlo, se califica en público.</p>' + _apuesta(o, g, panel, True)
        faltan = [PLAZO[o["meses_adelante"]].lower() for o in objetivos if o not in [x for x, _ in vigentes]]
        arriba += "".join(_apuesta(*x, panel, False) for x in otras) + (f'<p class="ayuda falta-sello">Del plazo «{_y(faltan)}» todavía no hay un pronóstico guardado antes de su dato. Aparece aquí en cuanto lo selle la revisión diaria.</p>' if faltan else "")
    else:
        titulo, descripcion = "Pronósticos de inflación", "Pronósticos guardados antes del dato y calificados en público, junto a la encuesta de Banxico."
        arriba = f'<h1>{titulo}</h1><p class="entrada">Todavía no hay un pronóstico guardado antes de su dato. El primero aparece aquí en cuanto lo selle la revisión diaria.</p>'
    return sitio.marco("/pronosticos", titulo, descripcion, arriba + _sellados(objetivos, len(vigentes)) + _historial(objetivos) + variables_html.resumen() + _metodo(r), panel, hojas=["pronosticos"], guion="laboratorio",
                       cabeza="<noscript><style>.controles .seg,.elige{display:none}.caso[hidden],.califica[hidden]{display:revert!important}</style></noscript>\n")
