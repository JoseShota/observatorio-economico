"""Las páginas de los pronósticos que no son de inflación: /pronosticos/dolar, /pronosticos/banxico y /pronosticos/pib. La del IGAE está en app/igae_html.py y usa estas piezas.

Los números son los de app/variables.py; aquí no se calcula ningún pronóstico. Los títulos salen de reglas:

- Dólar: con diez días o más del mes que se pronostica, la página abre con lo que va del mes y la calculadora ya no lo incluye.
- Banxico: lo más probable se afirma si llega a 50 %. Si ninguna salida llega, la decisión «está abierta».
- PIB: con menos de 0.05 % para cualquier lado, «casi no cambia».
- Un pronóstico le gana a otro solo si la prueba de Diebold y Mariano lo dice (`distinguible`), igual que en la página de inflación.
- La ventaja sobre la encuesta del dólar se atribuye a la fecha en que contesta si la regla simple, con el dólar del día 20, falla casi lo mismo que ella (5 %).
- La probabilidad de pasar de un valor es la misma cuenta que la banda: cuántos de los errores pasados habrían alcanzado.

Mientras una ronda no tenga sello, se enseña el pronóstico reconstruido y la página lo dice arriba.
"""
from html import escape

from app import dibujo, pronosticos_html as h, sitio, transforma as t, variables as v
from app.dibujo import mayus, num, pos

N = h.N
CORTO = dict(promedio="Observatorio", encuesta="Encuesta de Banxico", sin_cambio="Sin cambio", tasas="Paridad de tasas", ppa="Poder de compra", otras_veces="Otras veces", economia="Economía",
             mercado="Mercado", bosque="Bosque aleatorio", normal="Lo normal", inercia="Inercia", puente="Puente", eua="Estados Unidos",
             oportuno="INEGI", factor="Factor común", todos="Todos los datos")
REGLA = dict(sin_cambio="suponer que el dólar se queda en su último valor", otras_veces="lo que Banxico hizo antes después de una decisión como la última", normal="el crecimiento promedio de los últimos diez años")
VERBO = dict(baja=("baje su tasa", "bajó su tasa"), igual=("deje su tasa en {}", "dejó su tasa en {}"), alza=("suba su tasa", "subió su tasa"))
SALIDA = dict(baja="Baja", igual="Igual", alza="Sube")
# De cada modelo: qué hace, con qué datos y cuándo no usarlo. Las fichas largas están en lab/variables/README.md. Cómo le va se escribe solo.
FICHAS = dict(
    tasas=("El último dólar más la diferencia de tasas entre México y Estados Unidos durante el plazo.", "FIX, tasa de Banxico y tasa de la Reserva Federal.", "Cuando el peso está fuerte por las tasas altas, pues el modelo espera que se deprecie y eso puede tardar años en pasar."),
    ppa=("El dólar regresa poco a poco a lo que valdría si los precios de los dos países compraran lo mismo que en promedio.", "FIX, INPC e índice de precios de Estados Unidos.", "Para un mes, ya que recorre la mitad del camino en tres años y en tan poco tiempo casi no dice nada."),
    economia=("Una ecuación con lo que Banxico dice que vigila.", "Última decisión, inflación esperada, subyacente, tasa real y lo que hizo la Reserva Federal.", "Si la junta cambia de criterio o de integrantes, porque aprende de cómo reaccionaron los anteriores."),
    mercado=("Una ecuación con lo que ya descuentan los Cetes.", "Última decisión y subastas de Cetes a 28 y 91 días.", "Con mucha tensión en los mercados, cuando el rendimiento de los Cetes se mueve por miedo y no por lo que se espera de Banxico."),
    bosque=("Promedia 500 árboles que buscan en el pasado reuniones parecidas.", "Todas las variables de los dos anteriores.", "En una situación sin precedente desde 2008."),
    inercia=("El PIB sigue su propio paso reciente.", "Solo el PIB.", "En un cambio de rumbo, pues siempre llega un trimestre tarde."),
    puente=("Traduce a PIB los meses que ya se conocen.", "Actividad industrial y ventas al menudeo.", "Al empezar el trimestre, cuando todavía no hay ningún mes, o si el cambio viene del campo o de los servicios que no son comercio."),
    eua=("La industria de Estados Unidos jala a la mexicana.", "Producción industrial de Estados Unidos.", "Cuando lo que se mueve es la demanda interna, como el gasto público o la construcción."))


# ---------------------------------------------------------------- lo que comparten
def _otro(o):
    """Contra quién se compara además de la regla simple, y cómo se llama en una oración."""
    return ("oportuno", "INEGI") if o.get("contra") == "oportuno" else ("encuesta", "la encuesta")


def _pesos(x):
    return num(x)


def _pct(x, dec=1):
    return f"{num(x, dec)}{N}%"


def _dia(p):
    """Una fecha sin el año, si ya se sabe cuál es."""
    return t.periodo(p).removesuffix(f" de {p[:4]}")


def _aviso(g, que):
    """Un pronóstico reconstruido se dice que lo es."""
    if "sellado" in g:
        return ""
    return (f'<p class="aviso"><strong>Este {que} no está sellado.</strong> Lo calculamos con lo que se sabía al {t.periodo(g["corte"])}, mientras que los que cuentan se guardan en un archivo público antes del dato y aparecen aquí '
            'en cuanto la revisión diaria los selle.</p>')


def _sello(g):
    if "sellado" not in g:
        return ""
    f = v.de(g)
    return f'<p class="ayuda sello">Sellado el {t.periodo(g["sellado"][:10])}. <a href="{escape(f["archivo"])}">El archivo</a> y <a href="{escape(f["corrida"])}">la corrida que lo guardó</a>.</p>'


def _muestra(o, momento, muestra="todo"):
    return next(x for x in o["historial"] if (x["momento"], x["muestra"]) == (momento, muestra))


def tiras(o, g, escribe):
    """Un renglón por competidor en la misma escala: sus bandas, su pronóstico y, si ya salió, el dato. Los modelos del promedio, detrás de un botón."""
    todos = [x for f in g["pronosticos"] for x in [f["valor"], *(f["bandas"] or {}).get("80", [])]] + ([] if g["observado"] is None else [g["observado"]])
    lo, hi = h._escala(todos, .05)
    X = lambda x: round((x - lo) / (hi - lo) * 100, 1)
    dato = "" if g["observado"] is None else f'<i class="ultimo" style="left:{X(g["observado"])}%"></i>'

    def fila(f):
        b = f["bandas"] or {}
        tramos = "".join(f'<i class="b{k}" style="left:{X(b[k][0])}%;width:{X(b[k][1]) - X(b[k][0]):.1f}%"></i>' for k in ("80", "50") if k in b)
        rango = f"de {escribe(b['80'][0])} a {escribe(b['80'][1])}" if b else "sin banda"
        return (f'<div class="tira{" nuestra" if f["rival"] == v.OFICIAL else ""}"><span>{escape(CORTO.get(f["rival"], f["nombre"]))}</span><b>{escribe(f["valor"])}</b>'
                f'<div class="riel" aria-hidden="true"><i class="hilo"></i>{tramos}<i class="abierto" style="left:{X(f["valor"])}%"></i>{dato}</div><small>{rango}</small></div>')
    arriba, modelos = [], []
    for f in g["pronosticos"]:
        (modelos if f["rival"] not in (v.OFICIAL, _otro(o)[0], o["regla"]) else arriba).append(fila(f))
    return f'<div class="tiras">{"".join(arriba)}</div><details class="tiras"><summary>Los {h.LETRA[len(modelos)]} modelos que promediamos</summary>{"".join(modelos)}</details>' if modelos else f'<div class="tiras">{"".join(arriba)}</div>'


def futuro(datos, apuestas, anios, alto, escribe, dice):
    """Lo que ha pasado y, después, cada apuesta con sus bandas. `datos` son [(periodo, valor)] y `apuestas`, [(periodo, valor, bandas)] en orden: los números de
    la última van en el eje y los de las demás, junto a su círculo."""
    fin, primero = pos(apuestas[-1][0]), pos(datos[-1][0]) - anios
    d = [(pos(p), x) for p, x in datos if pos(p) >= primero]
    lo, hi = h._escala([x for _, x in d] + [y for _, x, b in apuestas for y in [x, *(b or {}).get("80", [])]])
    a, b_ = d[0][0], fin + (fin - d[0][0]) * .03
    X, Y = lambda x: round((x - a) / (b_ - a) * 100, 2), lambda y: round((hi - y) / (hi - lo) * 100, 2)
    (u, w), (_, ultima, orillas) = d[-1], apuestas[-1]
    s = [h._ejes(lo, hi, a, b_, X, Y, [(Y(ultima), 2700 / alto)] + [(Y(y), 2100 / alto) for y in (orillas or {}).get("80", [])])]
    camino, puente = "L".join(f"{X(x)} {Y(y)}" for x, y in d), "L".join([f"{X(u)} {Y(w)}", *(f"{X(pos(p))} {Y(x)}" for p, x, _ in apuestas)])
    s.append(f'<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><path class="t0" d="M{camino}"/><path class="puente" d="M{puente}"/></svg>')
    for p, x, b in apuestas:
        i = X(pos(p))
        s.append(h._bandas(dict(bandas=b), i, Y) + f'<i class="hueco" style="left:{i}%;top:{Y(x)}%"></i>')
        if x is not ultima:
            s.append(f'<span class="letrero proximo" style="left:{i}%;top:{Y(b["80"][1])}%">{escribe(x)} en {dibujo.corto(p)[:3]}</span>')
    s += [f'<span class="orilla {c}" style="left:100%;top:{Y(y)}%">{escribe(y)}</span>' for c, y in zip(("baja", "alta"), (orillas or {}).get("80", []))]
    s.append(f'<b class="valor" style="left:100%;top:{Y(ultima)}%">{escribe(ultima)}</b>')
    s.append(f'<i class="p0" style="left:{X(u)}%;top:{Y(w)}%"></i><span class="letrero previo2{" abajo" if d[-2][1] > w else ""}" style="left:{X(u)}%;top:{Y(w)}%">{escribe(w)}</span>')
    return f'<div class="lienzo camino" role="img" aria-label="{escape(dice)}" style="--alto:{alto}px"><div>{"".join(s)}</div></div>'


CLAVES = '<div class="leyenda"><span><i class="k80"></i>banda de 80 %</span><span><i class="kdijo"></i>lo que esperábamos</span><span><i class="kfue"></i>el dato</span><span><i class="kfue fuera"></i>el dato, fuera de la banda</span></div>'


def _p(x, contra, m, clave):
    """La celda que compara a un competidor con otro."""
    w = h._veredicto(m, x, contra)
    if w is None:
        return "<td>—</td>"
    d = round((m["rivales"][x][clave] / m["rivales"][contra][clave] - 1) * 100)
    n = f"{'+' if d > 0 else '−' if d < 0 else ''}{abs(d)}{N}%"
    c = next(y for y in m["comparaciones"] if (y["rival"], y["contra"]) == (x, contra))
    return f"<td>{f'<b>{n}</b>' if w else n}<small>{'difícil que sea azar' if w else 'puede ser azar' if c['diebold_mariano'] else 'pocos casos'}</small></td>"


def tabla(o, m, caso):
    """Las calificaciones de todos en una muestra."""
    prob, q = o["error"] == "probabilidad", m["rivales"]
    clave, dec = ("rps", 3) if prob else ("recm", 2)
    otro, quien = _otro(o)
    con = otro in q
    filas = ""
    for r, x in q.items():
        medio = f"<td>{x['aciertos']} de {x['n']}</td>" if prob else "<td>sin banda</td>" if x["cobertura80"] is None else f"<td>{x['cobertura80']:.0f} de 100</td>"
        nota = "<small>promedio de los modelos</small>" if r == v.OFICIAL else "<small>la regla simple</small>" if r == o["regla"] else ""
        filas += f'<tr><td>{escape(CORTO[r])}{nota}</td><td><b>{num(x[clave], dec)}</b></td>{medio}{_p(r, o["regla"], m, clave)}{_p(r, otro, m, clave) if con else ""}</tr>'
    unidad = "de 0 a 1" if prob else "%" if o["error"] == "porcentaje" else "puntos"
    return (f'<p class="medida">{escape(m["nombre"])}: {m["n"]} {caso}, de {dibujo.corto(m["desde"])} a {dibujo.corto(m["hasta"])}.</p><div class="ancha" tabindex="0" role="region" aria-label="Calificaciones, {escape(m["nombre"].lower())}"><table class="califica">'
            f'<thead><tr><th>Quién pronostica</th><th>Error, {unidad}</th><th>{"Pasó lo más probable" if prob else "Aciertos de su banda de 80 %"}</th><th>Error frente a la regla simple</th>{f"<th>Error frente a {quien}</th>" if con else ""}</tr></thead><tbody>{filas}</tbody></table></div>')


def calificaciones(o, caso, abierta):
    """Las tablas de un pronóstico detrás de un botón, pues el título del historial ya dice quién gana: primero una por momento y luego las demás muestras, con la descarga. `abierta` es {momento: muestra}."""
    s = ""
    for mo, nombre in o["momentos"].items():
        ms = [m for m in o["historial"] if m["momento"] == mo and m["n"]]
        primera, ruta = next(m for m in ms if m["muestra"] == abierta[mo]), f"/api/pronosticos/historia?objetivo={o['id']}&momento={mo}&formato=csv"
        s += (f'<h3 class="de-quien">{escape(nombre if len(o["momentos"]) > 1 else o["nombre"])}</h3>{tabla(o, primera, caso)}<details><summary>Otras muestras y todos los pronósticos</summary>'
              + "".join(tabla(o, m, caso) for m in ms if m is not primera) + f'<div class="controles"><a class="boton" href="{escape(ruta)}" download="pronosticos_{o["id"]}_{mo}.csv">Descargar en CSV</a></div></details>')
    return f'<details class="califican"><summary>Las calificaciones de cada modelo: {escape(o["nombre"][:1].lower() + o["nombre"][1:])}</summary>{s}</details>'


def _le_va(id, objetivos, donde):
    """Cómo le va a un modelo: contra quién gana y contra quién pierde, en cada caso. `donde` es {(objetivo, momento): (muestra, nombre)}."""
    gana, pierde, total = [], [], 0
    for o in objetivos:
        for mo in o["momentos"]:
            muestra, nombre = donde[o["id"], mo]
            m = _muestra(o, mo, muestra)
            total += 1
            gana += [nombre] * (h._veredicto(m, id, o["regla"]) == 1)
            e = next((x for x in o["historial"] if x["momento"] == mo and _otro(o)[0] in x.get("rivales", {})), None)
            pierde += [nombre] * bool(e and h._veredicto(e, id, _otro(o)[0]) == -1)
    s = f"Le gana a la regla simple {h._y(gana)}. " if gana else "No le gana con claridad a la regla simple. "
    return s + (f"Pierde contra {_otro(objetivos[0])[1]} {h._y(pierde)}." if pierde else "")


def metodo(objetivos, textos, donde, escritas="29 de diciembre de 2026", que=FICHAS):
    ids = [r for r in objetivos[0]["rivales"] if r in que]
    fichas = "".join(f'<details><summary>{CORTO[k]}. <span>{escape(que[k][0])}</span></summary><dl><div><dt>Datos</dt><dd>{escape(que[k][1])}</dd></div><div><dt>Cómo le va</dt><dd>{escape(_le_va(k, objetivos, donde))}</dd></div>'
                     f'<div><dt>Cuándo no</dt><dd>{escape(que[k][2])}</dd></div></dl></details>' for k in ids)
    return (f'<section class="metodo"><h2>Cómo se hace</h2><div class="dos-columnas">{"".join(f"<p><b>{a}</b> {b}</p>" for a, b in textos)}'
            f'<p><b>Las reglas.</b> Se escribieron el {escritas}, antes de calcular el error de ningún modelo propio, y en ellas se puede leer <a href="{v.REGLAS}">qué modelos se usan, por qué y cómo se califican</a>.</p></div>'
            f'<h3 class="los-modelos">Los modelos, uno por uno</h3>{fichas}</section>')


def sellados(objetivos, escribe):
    """Lo que se guardó antes del dato, del más nuevo al más viejo. Sin sellos no hay sección: el aviso de arriba ya lo dice."""
    filas = sorted(((o, g) for o in objetivos for g in o["sellados"] if v.de(g)), key=lambda x: x[1]["sellado"], reverse=True)
    if not filas:
        return ""

    def fila(o, g):
        f, e = v.de(g), v.de(g, _otro(o)[0])
        banda = f'<small>de {escribe(f["bandas"]["80"][0])} a {escribe(f["bandas"]["80"][1])}</small>' if f["bandas"] else ""
        dato = f'<td data-t="Dato" class="falta">Desde el {dibujo.corto(g["dato_desde"])}</td>' if g["observado"] is None else f'<td data-t="Dato"><b>{escribe(g["observado"])}</b></td>'
        momento = f'{escape(o["momentos"][g["momento"]])}. ' if len(o["momentos"]) > 1 else ""
        return (f'<tr><td class="que"><a href="{escape(f["archivo"])}">{mayus(t.periodo(g["periodo"]))}</a><small>{momento}Sellado el {dibujo.corto(g["sellado"][:10])}.</small></td><td data-t="Observatorio"><b>{escribe(f["valor"])}</b>{banda}</td>'
                f'<td data-t="{otro}">{escribe(e["valor"]) if e else "—"}</td><td data-t="Regla">{escribe(v.de(g, o["regla"])["valor"]) if v.de(g, o["regla"]) else "—"}</td>{dato}</tr>')
    otro = _otro(objetivos[0])[1].removeprefix("la ").capitalize() if objetivos[0].get("contra") != "oportuno" else "INEGI"
    cuerpo = "".join(fila(*x) for x in filas[:h.VISIBLES])
    resto = "".join(fila(*x) for x in filas[h.VISIBLES:])
    arma = lambda c: f'<table class="sellos"><thead><tr><th>Qué</th><th>Observatorio</th><th>{otro}</th><th>Regla simple</th><th>Dato</th></tr></thead><tbody>{c}</tbody></table>'
    con = sum(g["observado"] is not None for _, g in filas)
    titulo = f"{len(filas)} {'pronósticos guardados' if len(filas) > 1 else 'pronóstico guardado'} antes del dato, {con or 'ninguno'} con resultado"
    return f'<section><h2>{titulo}</h2><p class="explica">Estos son los que cuentan, pues se guardaron cuando nadie sabía el resultado y ya no se cambian.</p>{arma(cuerpo)}' + (f"<details><summary>Los {len(filas) - h.VISIBLES} anteriores</summary>{arma(resto)}</details>" if resto else "") + "</section>"


INSUMOS = {"FIX": ("Dólar FIX del último día", lambda x: f"{num(x, 4)} pesos"), "Tasa objetivo de Banxico": ("Tasa de Banxico", lambda x: _pct(x, 2)), "Tasa de la Reserva Federal": ("Tasa de la Reserva Federal", lambda x: _pct(x, 2)),
           "INPC": ("Inflación del mes en México", lambda x: _pct(x, 2)), "IPC de Estados Unidos": ("Índice de precios de Estados Unidos", lambda x: num(x, 1)), "Última decisión": ("Última decisión de Banxico", lambda x: f"{'subió' if x > 0 else 'bajó'} {num(abs(x) / 100)} puntos" if x else "sin cambio"),
           "Inflación esperada a 12 meses": ("Inflación que esperan los especialistas a 12 meses", lambda x: _pct(x, 2)), "Inflación subyacente": ("Inflación subyacente, anual", lambda x: _pct(x, 2)), "Cetes a 28 días": ("Cetes a 28 días", lambda x: _pct(x, 2)),
           "Cetes a 91 días": ("Cetes a 91 días", lambda x: _pct(x, 2)), "PIB": ("PIB, cambio en el trimestre", lambda x: _pct(x)), "Actividad industrial": ("Actividad industrial, cambio en el mes", lambda x: _pct(x)),
           "Ventas al menudeo": ("Ventas al menudeo, cambio en el mes", lambda x: _pct(x)), "Producción industrial de Estados Unidos": ("Producción industrial de Estados Unidos, cambio en el mes", lambda x: _pct(x))}


def insumos(g, titulo, fuente):
    """Lo último que conocían los modelos."""
    filas = "".join(f'<tr><td>{escape(INSUMOS[k][0])}</td><td><b>{INSUMOS[k][1](x["valor"])}</b></td><td>{dibujo.corto(x["ultimo"])}</td></tr>' for k, x in v.de(g)["insumos"].items())
    return f'<section><h2>{escape(titulo)}</h2><div class="ancha"><table class="insumos"><thead><tr><th>Lo último que conocían</th><th>Valor</th><th>De cuándo es</th></tr></thead><tbody>{filas}</tbody></table></div><p class="ayuda">{escape(fuente)}</p></section>'


def _pagina(ruta, titulo, descripcion, que, cuerpo, panel, guion=None, consulta=""):
    return sitio.marco(ruta, titulo, descripcion, f'<p class="fecha"><a href="/pronosticos">Pronósticos</a>. {que}</p>{cuerpo}', panel, hojas=["pronosticos", "variables"], guion=guion, consulta=consulta)


# ---------------------------------------------------------------- el dólar
def _avance(o, g):
    """Lo que va del mes que se pronostica, si ya cuenta: con diez días o más dice más que el pronóstico."""
    a = next((x["avance"] for x in o["reconstruidos"] if x["periodo"] == g["periodo"] and x["avance"]), None)
    return a if a and a["dias"] >= 10 and g["observado"] is None else None


def frase_dolar(g, avance=None):
    x, p = v.de(g)["valor"], t.periodo(g["periodo"])
    if avance:
        return f"El dólar promedia {_pesos(avance['promedio'])} pesos en lo que va de {t.periodo(g['periodo']).split()[0]}, cuando esperábamos {_pesos(x)}"
    return f"Esperamos un dólar de {_pesos(x)} pesos en promedio en {p}" if g["observado"] is None else f"Esperábamos el dólar en {_pesos(x)} pesos en {p} y promedió {_pesos(g['observado'])}"


def _ancho(g):
    a, b = v.de(g)["bandas"]["80"]
    return b - a


def _veces(x):
    return f"menos de 1{N}%" if x < .5 else f"más de 99{N}%" if x > 99.5 else f"{round(x)}{N}%"


def _precio(elige, sugerido):
    """El precio que se escribió en la dirección, si es razonable."""
    texto = (elige.get("precio") or "").strip().replace(",", ".").lstrip("$")
    try:
        x = round(float(texto), 2) if texto else sugerido
    except ValueError:
        return sugerido, True
    return (x, False) if 1 <= x <= 500 else (sugerido, True)


def _calculadora(casos, elige):
    """Qué tan probable es que el dólar pase de un precio. `casos` son [(pronóstico, fallas)]: en un sello, los errores son los de su misma ronda."""
    punto = v.de(casos[0][0])["valor"]
    x, mal = _precio(elige, float(int(punto) + 1))
    filas, partes = "", []
    for g, fallas in casos:
        p = v.arriba_de(x, v.de(g)["valor"], fallas, True)
        cuando = t.periodo(g["periodo"])
        filas += f'<tr><td>{mayus(cuando)}</td><td><b>{_veces(p)}</b></td><td>{_veces(100 - p)}</td></tr>'
        partes.append(f"{_veces(p)} en {cuando}")
    return f'''<section id="precio"><h2>Probabilidad de un dólar arriba de {_pesos(x)}: {h._y(partes)}</h2>
{'<p class="aviso">Escribe un precio entre 1 y 500 pesos. Mientras, este es un ejemplo.</p>' if mal else ""}
<form class="controles" action="/pronosticos/dolar" data-elige="#precio"><label class="elige">Precio en pesos <input type="number" name="precio" id="cuanto" min="1" max="500" step="0.01" value="{x:.2f}" inputmode="decimal"></label><button class="boton">Calcular</button></form>
<div class="ancha"><table class="insumos"><thead><tr><th>Promedio del mes</th><th>Arriba de {_pesos(x)}</th><th>Abajo de {_pesos(x)}</th></tr></thead><tbody>{filas}</tbody></table></div>
<p class="ayuda">Sirve para decidir si conviene cubrir una compra en dólares o esperar. La cuenta supone que nos equivocamos tanto como en los últimos diez años y que es igual de fácil fallar para arriba que para abajo. Como es el promedio de un mes, un solo día puede quedar más lejos.</p></section>''', x, mal


def dolar(panel, elige={}):
    r = v.consulta(tema="dolar")
    mes, anio = r["objetivos"]
    gm, ga = v.actual(mes), v.actual(anio)
    f, banda = v.de(gm), v.de(gm)["bandas"]["80"]
    serie = [(p, x) for p, x in next(s for s in panel["series"] if s["id"] == "usdmxn")["datos"] if p < min(gm["periodo"], ga["periodo"])]
    fallas = {o["id"]: o["reconstruidos"][0]["fallas"] for o in (mes, anio)}
    avance = _avance(mes, gm)
    h1, texto = frase_dolar(gm, avance), []
    if avance:
        texto.append(f"Son {avance['dias']} días, hasta el {_dia(avance['hasta'])}. Nuestra banda de 80 % iba de {_pesos(banda[0])} a {_pesos(banda[1])}.")
    elif gm["observado"] is None:
        texto.append(f"En ocho de cada diez casos quedaría entre {_pesos(banda[0])} y {_pesos(banda[1])}.")
    else:
        texto.append(f"Quedó {h._lado(gm['observado'], banda)} nuestra banda, que iba de {_pesos(banda[0])} a {_pesos(banda[1])}.")
    texto.append(f"Para {t.periodo(ga['periodo'])} esperamos {_pesos(v.de(ga)['valor'])}, y ahí la banda va de {_pesos(v.de(ga)['bandas']['80'][0])} a {_pesos(v.de(ga)['bandas']['80'][1])}.")
    veces = round(_ancho(ga) / _ancho(gm))
    apuestas = [(g["periodo"], v.de(g)["valor"], v.de(g)["bandas"]) for g in (gm, ga)]
    fijo = v.de(gm)["insumos"].get("FIX")
    grafica = sitio.figura(f"La banda de un año es {h.LETRA.get(veces, veces)} veces más ancha que la de un mes", f"Pesos por dólar, promedio de cada mes, hasta {t.periodo(serie[-1][0])}, y nuestros dos pronósticos.",
                           futuro(serie, apuestas, 2.5, 330, _pesos, f"El dólar promedió {_pesos(serie[-1][1])} en {t.periodo(serie[-1][0])}. {frase_dolar(gm)}, y {_pesos(v.de(ga)['valor'])} en {t.periodo(ga['periodo'])}."),
                           "El punto verde es el último mes completo; los círculos abiertos, los pronósticos, con sus bandas de 50 y de 80 %. " + (f"Parten del dólar del {t.periodo(fijo['ultimo'])}, {num(fijo['valor'])}, y no del promedio de ese mes. " if fijo else "") + "Datos de Banco de México; pronóstico, cálculo propio.")
    quienes = '<div class="quienes">' + "".join(f'<div class="recuadro"><h3>Qué dice cada quien, {t.periodo(g["periodo"])}</h3>{tiras(o, g, _pesos)}</div>' for o, g in ((mes, gm), (anio, ga))) + "</div>"
    casos = [(g, fallas[o["id"]]) for o, g in ((mes, gm), (anio, ga)) if g["observado"] is None and fallas[o["id"]] and not _avance(o, g)]
    calcula, x, mal = _calculadora(casos, elige) if casos else ("", None, True)
    filas = [y for y in v.historia("dolar_mes") if y["competidor"] == v.OFICIAL and y["observado"] is not None][-h.MESES_VISTOS:]
    lejos = [y for y in v.historia("dolar_12m") if y["competidor"] == v.OFICIAL and y["observado"] is not None][-h.MESES_VISTOS:]
    m1, m12 = _muestra(mes, "encuesta"), _muestra(anio, "encuesta")
    dentro = lambda l: sum(map(h._dentro, l))
    historial = f'''<section id="historial"><h2>{titulo_dolar(r["objetivos"])}</h2><p class="explica">{explica_dolar(m1, m12, v.dia_20())}</p>
<div class="par"><figure class="lamina"><h3>A un mes, {dentro(filas)} de los últimos {len(filas)} datos cayeron en la banda</h3><p class="medida">Pesos por dólar, promedio del mes.</p>{h.meses(filas, " pesos")}</figure>
<figure class="lamina"><h3>A 12 meses, {dentro(lejos)} de {len(lejos)}</h3><p class="medida">Lo que esperábamos un año antes, en pesos por dólar.</p>{h.meses(lejos, " pesos")}</figure></div>{CLAVES}
<p class="ayuda">Los pronósticos son reconstruidos, y cada uno usa solo lo que se sabía en su fecha. Cálculo propio con datos de Banco de México, INEGI, la Reserva Federal y la OCDE.</p>
{calificaciones(mes, "meses", dict(encuesta="todo"))}{calificaciones(anio, "meses", dict(encuesta="todo"))}
<p class="ayuda">El error es la raíz del error cuadrático medio, en por ciento del precio. Va en negritas la diferencia que es difícil atribuir al azar, según la prueba de Diebold y Mariano.</p></section>'''
    textos = [("Qué mide.", "El promedio del tipo de cambio FIX en un mes completo, que sirve para un presupuesto, y no el precio de un día. Nuestro pronóstico es el promedio simple de dos modelos."),
              ("Cómo se lee.", "Conviene mirar primero la banda, que es lo que ayuda a decidir. El punto casi siempre queda junto al último dólar, porque a un mes casi nada le gana a ese valor."),
              ("Con qué tener cuidado.", cuidado_dolar(m12) + _de_que_lado(v.historia("dolar_12m")))]
    donde = {("dolar_mes", "encuesta"): ("todo", "a un mes"), ("dolar_12m", "encuesta"): ("todo", "a 12 meses")}
    cuerpo = (f'<h1>{escape(h1)}</h1><p class="entrada">{" ".join(texto)}</p>{_aviso(gm, "pronóstico")}<div class="apuesta">{grafica}{quienes}</div>{_sello(gm)}'
              f'{calcula}{historial}{sellados(r["objetivos"], _pesos)}{metodo(r["objetivos"], textos, donde)}')
    elegido = f"?precio={x:.2f}" if elige.get("precio") and not mal else ""
    return _pagina("/pronosticos/dolar", h1, f"Entre {_pesos(banda[0])} y {_pesos(banda[1])} pesos en ocho de cada diez casos. Pronóstico del dólar a un mes y a un año, con su historial de errores.", "El dólar, promedio del mes.", cuerpo, panel, "elige", elegido)


def titulo_dolar(objetivos):
    """Si a algún plazo nuestro promedio le gana a no mover el pronóstico."""
    gana = [n for o, n in zip(objetivos, ("a un mes", "a 12 meses")) if h._veredicto(_muestra(o, "encuesta"), v.OFICIAL, o["regla"]) == 1]
    otros = any(h._veredicto(_muestra(o, "encuesta"), r, o["regla"]) == 1 for o in objetivos for r in o["rivales"] if r != o["regla"])
    return (f"Le ganamos a suponer que el dólar no cambia {h._y(gana)}" if gana else "Algún modelo le gana a suponer que el dólar no cambia, pero no nuestro promedio" if otros else
            "Nadie le ha ganado con claridad a suponer que el dólar no cambia, tampoco nosotros")


def explica_dolar(m1, m12, dia20):
    a, e, s = (m1["rivales"][k]["recm"] for k in (v.OFICIAL, "encuesta", "sin_cambio"))
    igual = round(a, 1) == round(s, 1)
    x = f"A un mes nuestro error es de {_pct(a)}, {'el mismo' if igual else f'contra {_pct(s)}'} {'que' if igual else ''} {'el ' if igual else ''}de no mover el pronóstico, y el de la encuesta, de {_pct(e)}.".replace("  ", " ")
    if h._veredicto(m1, v.OFICIAL, "encuesta") == 1 and dia20:
        d = dia20["dolar_mes"]["recm"]
        x += (f" Esa ventaja sobre la encuesta es sobre todo de fecha, pues los especialistas contestan alrededor del día 20 y con el dólar de ese día la regla simple habría fallado {_pct(d)}." if abs(d / e - 1) <= .05 else
              f" Parte de esa ventaja es de fecha, pues los especialistas contestan alrededor del día 20 y con el dólar de ese día la regla simple habría fallado {_pct(d)}.")
    return x + f" A 12 meses fallamos {_pct(m12['rivales'][v.OFICIAL]['recm'])}; la encuesta, {_pct(m12['rivales']['encuesta']['recm'])}."


def cuidado_dolar(m12):
    c = m12["rivales"][v.OFICIAL]["cobertura80"]
    return f"La banda a 12 meses acertó {c:.0f} de cada 100 veces y no 80: " + ("se ha quedado corta." if c < 77 else "ha sido más ancha de lo necesario." if c > 83 else "cerca de lo que promete.")


def _de_que_lado(filas):
    """Hacia dónde se ha salido el dólar de la banda, si casi siempre fue hacia el mismo."""
    con = [y for y in filas if y["competidor"] == v.OFICIAL and y["observado"] is not None and y["banda80_alta"] is not None]
    arriba, abajo = sum(y["observado"] > y["banda80_alta"] for y in con), sum(y["observado"] < y["banda80_baja"] for y in con)
    if max(arriba, abajo) < 2 * min(arriba, abajo):
        return ""
    return f" De las {arriba + abajo} veces que el dólar se salió, {max(arriba, abajo)} fue hacia {'arriba, pues sube a saltos y la banda supone lo mismo para los dos lados' if arriba > abajo else 'abajo'}."


# ---------------------------------------------------------------- Banxico
def frase_banxico(g):
    p, tasa = v.de(g)["valor"], v.de(g)["insumos"]["Tasa objetivo de Banxico"]["valor"]
    k, cuando = max(p, key=p.get), f"el {_dia(g['periodo'])}"
    if g["observado"] is not None:
        paso = VERBO[g["observado"]][1].format(_pct(tasa, 2))
        return f"Banxico {paso} {cuando}, lo que dábamos por más probable" if k == g["observado"] else f"Banxico {paso} {cuando}, y lo más probable para nosotros era que {'no la moviera' if k == 'igual' else 'la bajara' if k == 'baja' else 'la subiera'}"
    return f"Lo más probable es que Banxico {VERBO[k][0].format(_pct(tasa, 2))} {cuando}" if p[k] >= .5 else f"La decisión de Banxico del {_dia(g['periodo'])} está abierta"


def salidas(p, observado=None):
    """Las tres salidas con su probabilidad."""
    c = v.cien(p)
    return "".join(f'<div class="tira salida{" nuestra" if p[k] == max(p.values()) else ""}"><span>{SALIDA[k]}{" (lo que pasó)" if k == observado else ""}</span><b>{c[k]}{N}%</b><div class="riel" aria-hidden="true"><i class="s-{k}" style="left:0;width:{100 * p[k]:.1f}%"></i></div></div>' for k in v.RESULTADOS)


def columnas(filas):
    """Decisión por decisión: las tres probabilidades apiladas y un punto en lo que pasó. En negro, si no era lo más probable."""
    n, s = len(filas), []
    s += [f'<i class="raya" style="top:{100 - y}%"></i><span class="y" style="top:{100 - y}%">{y}</span>' for y in (0, 50, 100)]
    ancho = 100 / n
    for i, f in enumerate(filas):
        p, x, abajo = {k: f[f"prob_{k}"] * 100 for k in v.RESULTADOS}, ancho * i, 0
        for k in v.RESULTADOS:
            s.append(f'<i class="c s-{k}" style="left:{x + ancho * .14:.2f}%;width:{ancho * .72:.2f}%;top:{100 - abajo - p[k]:.2f}%;height:{p[k]:.2f}%"></i>')
            if k == f["observado"]:
                y = 100 - abajo - p[k] / 2
            abajo += p[k]
        s.append(f'<i class="fue{"" if _acerto(f) else " fuera"}" style="left:{x + ancho / 2:.2f}%;top:{min(max(y, 2.5), 97.5):.2f}%"></i>')
        if not i or filas[i - 1]["periodo"][:4] != f["periodo"][:4]:
            s.append(f'<span class="x{" primera" if not i else ""}" style="left:{x + (0 if not i else ancho / 2):.2f}%">{f["periodo"][:4]}</span>')
    dice = f"{sum(map(_acerto, filas))} de {n} decisiones terminaron en lo que dábamos por más probable."
    return f'<div class="lienzo columnas" role="img" aria-label="{escape(dice)}" style="--alto:290px"><div>{"".join(s)}</div></div>'


def _acerto(f):
    return f[f"prob_{f['observado']}"] == max(f[f"prob_{k}"] for k in v.RESULTADOS)


def titulo_banxico(antes, vispera):
    """Los aciertos de los dos momentos, sobre las mismas decisiones."""
    a, b = antes["rivales"][v.OFICIAL], vispera["rivales"][v.OFICIAL]
    if a["n"] != b["n"] or a["aciertos"] == b["aciertos"]:
        return f"En la víspera acertamos {b['aciertos']} de {b['n']} decisiones"
    return f"En la víspera acertamos {b['aciertos']} de {b['n']} decisiones; al salir de la reunión anterior, {a['aciertos']}"


def explica_banxico(antes, vispera, con):
    q, s = vispera["rivales"], ""
    s += f"Repetir lo que Banxico hizo otras veces acierta {q['otras_veces']['aciertos']}. "
    if con and con["n"]:
        a, e = con["rivales"][v.OFICIAL], con["rivales"]["encuesta"]
        w = h._veredicto(con, v.OFICIAL, "encuesta")
        s += (f"En las {con['n']} decisiones en que también se le puede preguntar a la encuesta de Banxico, acertamos {a['aciertos']} y ella {e['aciertos']}; "
              + ("nuestras probabilidades fueron mejores. " if w == 1 else "sus probabilidades fueron mejores. " if w == -1 else f"la calificación de la encuesta es {'mejor' if e['rps'] < a['rps'] else 'peor'}, aunque la diferencia puede ser azar. "))
    b = q[v.OFICIAL]
    return s + (f"Cuando le dimos 80 % o más a una salida, pasó {b['aciertos_seguras']} de {b['seguras']} veces." if b["seguras"] else "")


def banxico(panel):
    r = v.consulta(tema="banxico")
    o, = r["objetivos"]
    g = v.actual(o)
    f, p, h1 = v.de(g), v.cien(v.de(g)["valor"]), frase_banxico(g)
    k = max(f["valor"], key=f["valor"].get)
    partes = [f"{p[x]}{N}% a que {y}" for x, y in sorted(dict(igual="no cambie", alza="suba", baja="baje").items(), key=lambda y: -f["valor"][y[0]])]
    texto = [f"Le damos {partes[0]}, {partes[1]} y {partes[2]}."] if g["observado"] is None else [f"Le dábamos {p[g['observado']]}{N}% a lo que pasó."]
    if g["observado"] is None:
        texto.append("Es lo que se sabía al salir de la reunión anterior, y cinco días antes de la decisión lo volvemos a calcular con datos nuevos." if g["momento"] == "antes" else "Ya incluye los datos de los días previos.")
    rivales = "".join(f'<tr><td>{escape(CORTO[x["rival"]])}{"<small>la regla simple</small>" if x["rival"] == o["regla"] else ""}</td>' + "".join(f"<td>{f'<b>{y}</b>' if x['valor'][z] == max(x['valor'].values()) else y}</td>" for z, y in v.cien(x["valor"]).items()) + "</tr>" for x in g["pronosticos"])
    leyenda = '<div class="leyenda">' + "".join(f'<span><i class="ks s-{x}"></i>{SALIDA[x].lower()}</span>' for x in v.RESULTADOS) + '<span><i class="kfue"></i>lo que pasó</span><span><i class="kfue fuera"></i>lo que pasó, y no era lo más probable</span></div>'
    orden = sorted(f["valor"].values(), reverse=True)
    veces = int(orden[0] / max(orden[1], .01) + .5)
    claro = f"Que {dict(igual='no cambie', alza='suba', baja='baje')[k]} es {h.LETRA.get(veces, veces)} veces más probable que lo que sigue" if veces >= 2 else "Dos salidas son casi igual de probables" if orden[0] < 1.25 * orden[1] else "Una salida es más probable, aunque no por mucho"
    grafica = sitio.figura(claro, f"Probabilidad de cada salida en la decisión del {t.periodo(g['periodo'])}, en %.", f'<div class="tiras salidas">{salidas(f["valor"], g["observado"])}</div>', "Promedio de tres modelos. Cálculo propio con datos de Banco de México, INEGI y la Reserva Federal.")
    quienes = f'<div class="quienes recuadro"><h3>Qué dice cada quien</h3><div class="ancha"><table class="insumos quien"><thead><tr><th>En %</th><th>Baja</th><th>Igual</th><th>Sube</th></tr></thead><tbody>{rivales}</tbody></table></div>' + ('<p class="ayuda">La encuesta de Banxico todavía no pregunta por esta decisión.</p>' if not v.de(g, "encuesta") else "") + "</div>"
    filas = [y for y in v.historia("decision", g["momento"]) if y["competidor"] == v.OFICIAL and y["observado"]][-24:]
    antes, vispera = _muestra(o, "antes"), _muestra(o, "encuesta")
    con = next((m for m in o["historial"] if m["muestra"] == "con_encuesta"), None)
    historial = f'''<section id="historial"><h2>{titulo_banxico(antes, vispera)}</h2><p class="explica">{explica_banxico(antes, vispera, con)}</p>
<figure class="lamina"><h3>{sum(map(_acerto, filas))} de las últimas {len(filas)} terminaron en lo que dábamos por más probable</h3><p class="medida">Probabilidad que le dimos a cada salida, en %, {o["momentos"][g["momento"]].lower()}.</p>{leyenda}{columnas(filas)}<figcaption>Una columna por decisión, de {dibujo.corto(filas[0]["periodo"])} a {dibujo.corto(filas[-1]["periodo"])}. Pronósticos reconstruidos con lo que se sabía en cada fecha.</figcaption></figure>
{calificaciones(o, "decisiones", dict(antes="todo", encuesta="con_encuesta"))}
<p class="ayuda">El error es la calificación de probabilidades ordenadas (RPS), que va de 0, perfecto, a 1. Con ella, decir «sube» cuando baja cuesta más que decir «igual». Va en negritas la diferencia que es difícil atribuir al azar.</p></section>'''
    textos = [("Qué mide.", "La probabilidad de que la Junta de Gobierno baje, deje igual o suba la tasa objetivo en su próxima reunión, aunque no de cuánto sería el cambio."),
              ("Cómo se lee.", f"Una probabilidad de 70{N}% quiere decir que en tres de cada diez casos así pasa otra cosa. Fallar uno de esos no es un error del modelo, aunque fallar la mitad sí lo sería."),
              ("Con qué tener cuidado.", "Hay pocas decisiones para aprender, y casi todas las sorpresas vienen de cambios de rumbo. Además, los modelos no leen comunicados, minutas ni discursos. La encuesta, por su parte, pregunta por el cierre del trimestre, donde a veces caben dos reuniones.")]
    donde = {("decision", "antes"): ("todo", "al salir de la reunión anterior"), ("decision", "encuesta"): ("todo", "en la víspera")}
    cuerpo = (f'<h1>{escape(h1)}</h1><p class="entrada">{" ".join(texto)}</p>{_aviso(g, "pronóstico")}<div class="apuesta">{grafica}{quienes}</div>{_sello(g)}'
              f'{insumos(g, "Con qué datos", "Banco de México, INEGI y la Reserva Federal. Los modelos usan las diferencias entre ellos, por ejemplo, cuánto pagan de más los Cetes a 91 días que los de 28.")}{historial}'
              f'{sellados(r["objetivos"], lambda x: x if isinstance(x, str) else f"{SALIDA[max(x, key=x.get)]}, {max(v.cien(x).values())}{N}%")}{metodo(r["objetivos"], textos, donde)}')
    return _pagina("/pronosticos/banxico", h1, f"Probabilidad de que baje, {p['baja']} %; de que no cambie, {p['igual']} %; de que suba, {p['alza']} %. Con su historial de aciertos y la encuesta de Banxico al lado.", "La próxima decisión de Banxico.", cuerpo, panel)


# ---------------------------------------------------------------- el PIB
def _trimestre(p):
    return t.periodo(p).removesuffix(f" de {p[:4]}")


def frase_pib(g):
    x, q = v.de(g)["valor"], t.periodo(g["periodo"])
    verbo = lambda y, sube, baja: f"{sube if y > 0 else baja} {_pct(abs(y))}"
    if g["observado"] is not None:
        return f"Esperábamos que el PIB {'casi no cambiara' if abs(x) < .05 else verbo(x, 'creciera', 'cayera')} en el {q} y {'no cambió' if abs(g['observado']) < .05 else verbo(g['observado'], 'creció', 'cayó')}"
    return f"Esperamos que el PIB {'casi no cambie' if abs(x) < .05 else verbo(x, 'crezca', 'caiga')} en el {q}"


def titulo_pib(antes, cierre):
    """Si el pronóstico le gana a la regla simple en cada momento."""
    a, b = h._veredicto(antes, v.OFICIAL, "normal"), h._veredicto(cierre, v.OFICIAL, "normal")
    return ("Al cerrar el trimestre nos equivocamos menos que la regla simple; al empezarlo, no" if (a or 0) < 1 and b == 1 else "Nos equivocamos menos que la regla simple, desde que empieza el trimestre" if a == b == 1 else
            "Todavía no le ganamos con claridad a una regla simple")


def _sale(panel, periodo):
    """El día en que INEGI publica la primera cifra, si su calendario ya lo trae."""
    mes = f"{int(periodo[:4]) + (periodo[-1] == '4')}-{int(periodo[-1]) * 3 % 12 + 1:02d}"
    return next((x["fecha"] for x in panel["calendario"] or [] if x["fecha"][:7] == mes and "PIB, estimación oportuna" in x["nombres"]), None)


def pib(panel):
    r = v.consulta(tema="pib")
    o, = r["objetivos"]
    g = v.actual(o)
    f, h1, encuesta = v.de(g), frase_pib(g), v.de(g, "encuesta")
    banda, previo = f["bandas"]["80"], t.corre(g["periodo"], 1)
    texto = [f"Es el cambio frente al {_trimestre(previo)}, sin el efecto de la temporada."]
    fallas = next(x["fallas"] for x in o["reconstruidos"] if x["momento"] == g["momento"])
    if g["observado"] is None:
        texto.append(f"En ocho de cada diez casos quedaría entre {num(banda[0], 1)} y {_pct(banda[1])}.")
        cae = 100 - v.arriba_de(0, f["valor"], fallas, False)
        texto.append(f"La probabilidad de que caiga es de {_veces(cae)}.")
        if encuesta:
            texto.append(f"La encuesta de Banxico espera {_pct(encuesta['valor'])}.")
        sale = _sale(panel, g["periodo"])
        texto.append(f"<strong>Se sabrá el {t.periodo(sale)}</strong>, con la estimación oportuna de INEGI." if sale else "Se sabrá con la estimación oportuna de INEGI, un mes después de que termine el trimestre.")
    else:
        texto.append(f"El dato quedó {h._lado(g['observado'], banda)} nuestra banda, que iba de {num(banda[0], 1)} a {_pct(banda[1])}.")
    uno = lambda x: num(x, 1)
    dato = {y["periodo"]: y["observado"] for y in v.historia("pib_trimestre", "antes") + v.historia("pib_trimestre") if y["observado"] is not None}
    serie = sorted((p, x) for p, x in dato.items() if "2022" <= p < g["periodo"])
    normal = v.de(g, "normal")
    a, b = f["bandas"]["50"]
    como = "parecido a" if a <= normal["valor"] <= b else "más que" if f["valor"] > normal["valor"] else "menos que"
    contra = "Menos" if round(f["valor"], 1) < round(serie[-1][1], 1) else "Más" if round(f["valor"], 1) > round(serie[-1][1], 1) else "Lo mismo"
    grafica = sitio.figura(f"{contra} que en el {_trimestre(serie[-1][0])}, y {como} lo normal", f"PIB, cambio frente al trimestre anterior, en %, hasta el {t.periodo(serie[-1][0])}. Primera cifra publicada, con ajuste estacional.",
                           futuro(serie, [(g["periodo"], f["valor"], f["bandas"])], 4.6, 330, uno, f"El PIB cambió {uno(serie[-1][1])} % en el {t.periodo(serie[-1][0])}. {h1}."),
                           "El punto verde es el último dato; el círculo abierto, el pronóstico, con sus bandas de 50 y de 80 %. INEGI y ediciones de la OCDE; pronóstico, cálculo propio.")
    quienes = f'<div class="quienes recuadro"><h3>Qué dice cada quien</h3>{tiras(o, g, _pct)}<p class="ayuda">Lo normal es {REGLA["normal"]}.</p></div>'
    filas = [y for y in v.historia("pib_trimestre", "encuesta") if y["competidor"] == v.OFICIAL and y["observado"] is not None and y["periodo"] >= "2022"]
    antes, cierre = _muestra(o, "antes", "sin_pandemia"), _muestra(o, "encuesta", "sin_pandemia")
    todo = _muestra(o, "encuesta")
    e = lambda m, k: num(m["rivales"][k]["recm"])
    w = h._veredicto(cierre, v.OFICIAL, "encuesta")
    explica = (f"Al empezar el trimestre fallamos {e(antes, v.OFICIAL)} puntos y la regla simple, {e(antes, 'normal')}, pues casi no hay con qué saber más. Al cerrarlo ya hay un mes de industria y de comercio, y nuestro error es de {e(cierre, v.OFICIAL)} contra {e(cierre, 'normal')}. "
               f"La encuesta falla {e(cierre, 'encuesta')}{', y la diferencia con nosotros puede ser azar' if w == 0 else ', más que nosotros' if w == 1 else ', menos que nosotros'}. Son {cierre['n']} trimestres, sin 2020 ni 2021. "
               f"Con la pandemia adentro nuestro error es de {e(todo, v.OFICIAL)} y el de la encuesta, de {e(todo, 'encuesta')}, ya que los especialistas sabían del cierre de abril de 2020 y los modelos no.")
    fuera = [dibujo.corto(y["periodo"]) for y in filas if not h._dentro(y)]
    historial = f'''<section id="historial"><h2>{titulo_pib(antes, cierre)}</h2><p class="explica">{explica}</p>
<figure class="lamina"><h3>{sum(map(h._dentro, filas))} de {len(filas)} datos cayeron dentro de la banda desde 2022</h3><p class="medida">PIB, cambio frente al trimestre anterior, en %. Pronósticos hechos al cerrar el trimestre.</p>{CLAVES}{h.meses(filas)}<figcaption>{f"Quedaron fuera {h._y(fuera)}. " if 0 < len(fuera) <= 6 else ""}Pronósticos reconstruidos con las cifras como se veían en cada fecha.</figcaption></figure>
{calificaciones(o, "trimestres", dict(antes="sin_pandemia", encuesta="sin_pandemia"))}
<p class="ayuda">El error es la raíz del error cuadrático medio, en puntos porcentuales. Va en negritas la diferencia que es difícil atribuir al azar, según la prueba de Diebold y Mariano.</p></section>'''
    textos = [("Qué mide.", "Cuánto cambia lo que produce el país de un trimestre al siguiente, en la primera cifra que se publica. INEGI la corrige después, a veces durante años, pero nosotros nos calificamos con la primera, que es la que mueve decisiones."),
              ("Cómo se lee.", f"Es un cambio trimestral, por lo que 0.5{N}% en un trimestre equivale a cerca de 2{N}% en un año y no se compara con el cambio anual que suele salir en las noticias."),
              ("Con qué tener cuidado.", "Un solo trimestre de caída no es una recesión. El <a href='/pronosticos/igae'>IGAE</a> casi determina el PIB, si bien estos modelos no lo usan: sus reglas se fijaron antes de encontrar cómo se veía en cada fecha.")]
    donde = {("pib_trimestre", "antes"): ("sin_pandemia", "al empezar el trimestre"), ("pib_trimestre", "encuesta"): ("sin_pandemia", "al cerrarlo")}
    cuerpo = (f'<h1>{escape(h1)}</h1><p class="entrada">{" ".join(texto)}</p>{_aviso(g, "pronóstico")}<div class="apuesta">{grafica}{quienes}</div>{_sello(g)}'
              f'{insumos(g, "Con qué datos", "INEGI y la Reserva Federal, con ajuste estacional, tal como se veían en esa fecha. Los meses que faltan se completan con la inercia de cada serie.")}{historial}{sellados(r["objetivos"], lambda x: _pct(x))}{metodo(r["objetivos"], textos, donde)}')
    return _pagina("/pronosticos/pib", h1, f"Entre {num(banda[0], 1)} y {num(banda[1], 1)} % en ocho de cada diez casos. Pronóstico del PIB trimestral de México con los datos como se veían en cada fecha.", "El PIB del trimestre en curso.", cuerpo, panel)


# ---------------------------------------------------------------- para la página de inflación y las imágenes
def _lineas():
    """Lo principal de cada tema: [(dirección, nombre, cifra, detalle, título)]."""
    from app import igae_html  # usa las piezas de este archivo
    o = {x["id"]: x for x in v.consulta()["objetivos"]}
    d, b, p, a = (v.actual(o[k]) for k in ("dolar_mes", "decision", "pib_trimestre", "igae_mes"))
    pr, k = v.de(b)["valor"], max(v.de(b)["valor"], key=v.de(b)["valor"].get)
    banda = lambda g, f, u: f"entre {f(v.de(g)['bandas']['80'][0])} y {f(v.de(g)['bandas']['80'][1])}{u}, ocho de cada diez veces"
    return [("/pronosticos/dolar", f"El dólar en {t.periodo(d['periodo'])}", f"{_pesos(v.de(d)['valor'])} pesos", banda(d, _pesos, " pesos"), frase_dolar(d, _avance(o["dolar_mes"], d)), d),
            ("/pronosticos/banxico", f"La decisión de Banxico del {t.periodo(b['periodo'])}", f"{v.cien(pr)[k]}{N}%", f"de probabilidad de que la tasa {dict(baja='baje', igual='no cambie', alza='suba')[k]}", frase_banxico(b), b),
            ("/pronosticos/pib", f"El PIB del {t.periodo(p['periodo'])}", _pct(v.de(p)["valor"]), banda(p, lambda x: num(x, 1), f"{N}%"), frase_pib(p), p),
            ("/pronosticos/igae", f"La actividad económica de {t.periodo(a['periodo'])}", _pct(v.de(a)["valor"]), banda(a, lambda x: num(x, 1), f"{N}%"), igae_html.frase(a), a)]


def resumen():
    """Los otros cuatro, para enlazarlos desde la página de inflación."""
    filas = "".join(f'<div class="tira"><span><a href="{r}">{escape(n)}</a></span><b>{x}</b><small>{escape(mayus(y))}{"" if "sellado" in g else ". Sin sellar"}</small></div>' for r, n, x, y, _, g in _lineas())
    return f'<section><h2>También pronosticamos el dólar, a Banxico, el PIB y la actividad del mes</h2><p class="explica">Siguen las mismas reglas, es decir, se guardan antes del dato, compiten contra un rival y contra una regla simple, y se califican en público.</p><div class="tiras otros">{filas}</div></section>'


def tarjeta(ruta):
    """Lo que dice la imagen al compartir."""
    _, n, x, y, titulo, g = next(z for z in _lineas() if z[0] == ruta)
    return dict(titulo=titulo, cifra=x.replace(" pesos", "").replace(N, " "), nombre=mayus(y).replace(N, " "), cuando=f"Nuestro pronóstico: {n[:1].lower() + n[1:]}", fuente="", abierta=g["observado"] is None, regla=None, lugar=None)
