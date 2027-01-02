"""/pronosticos/igae: la actividad del mes antes de que salga, y qué dato movió el pronóstico.

Los números son los de app/variables.py, que lee lo que guarda lab/variables/igae.py; aquí no se calcula ningún pronóstico. Los títulos salen de reglas:

- Con menos de 0.05 % para cualquier lado, la actividad «casi no cambia», igual que el PIB.
- «Lo que más lo movió» es el dato con el cambio más grande, para cualquier lado. Con menos de 0.05 puntos, «casi nada» lo ha movido.
- «Todavía es pronto» sale con el pronóstico de un mes antes, mientras su error no baje ni 10 % del de la regla simple.
- «El dato que más enseña» es el que más baja el error del pronóstico en el historial, sin 2020 ni 2021.
- Le gana a otro solo si la prueba de Diebold y Mariano lo dice, igual que en las demás páginas.
"""
from html import escape

from app import dibujo, glosario, pronosticos_html as h, sitio, transforma as t, variables as v, variables_html as vh
from app.dibujo import mayus, num

N, OTRO, VISTOS = h.N, "oportuno", 36
ANCHO = 1  # puntos que abarca la escalera, cuando menos
# Cada paso: su renglón, cómo va en una oración, si es plural y los datos que trae, con su nombre corto.
PASOS = dict(normal=("Lo normal en diez años", "", False, {}), previo=("El mes anterior", "lo que pasó el mes anterior", False, dict(igae_previo="IGAE", industria_previa="industria")),
             eua=("Industria de Estados Unidos", "la industria de Estados Unidos", False, dict(eua="")), exportaciones=("Exportaciones", "las exportaciones", True, dict(exportaciones="")),
             industria=("Industria de México", "la industria de México", False, dict(industria="")), comercio=("Comercio y servicios", "el comercio y los servicios", True, dict(mayoreo="por mayor", menudeo="por menor", servicios="servicios")))
FICHAS = dict(puente=("Traduce al IGAE los pedazos del IGAE que ya se publicaron.", "Actividad industrial, comercio y servicios. Mientras no sale la industria, la calcula con las exportaciones y la industria de Estados Unidos.", "Un mes antes, cuando casi todo lo que usa es a su vez un cálculo."),
              factor=("Resume en un solo número lo que tienen en común los datos del mes.", "Exportaciones, industria de México y de Estados Unidos, comercio y servicios.", "Cuando un solo sector se mueve por su cuenta, como la construcción."),
              todos=("Usa todos los datos a la vez y desconfía un poco de cada uno.", "Los del factor común, más el IGAE y la industria del mes anterior.", "Si cambia la relación entre los datos, pues reparte su confianza según los últimos diez años."))


def _pct(x):
    return vh._pct(x + 0.0)


def _verbo(x, sube, baja):
    return f"{sube if x > 0 else baja} {_pct(abs(x))}"


def frase(g):
    x, p, y = v.de(g)["valor"], t.periodo(g["periodo"]), g["observado"]
    if y is None:
        return f"Esperamos que la actividad económica {'casi no cambie' if abs(x) < .05 else _verbo(x, 'crezca', 'caiga')} en {p}"
    return f"Esperábamos que la actividad económica {'casi no cambiara' if abs(x) < .05 else _verbo(x, 'creciera', 'cayera')} en {p} y {'no cambió' if abs(y) < .05 else _verbo(y, 'creció', 'cayó')}"


def en_un_anio(panel, g):
    """A cuánto equivale en un año: lo que ya se sabe de los otros once meses, más el pronóstico. Nada si el sitio todavía no tiene el mes anterior o ya tiene este."""
    i = dict(map(tuple, next((s["datos"] for s in panel["series"] if s["id"] == "mx_igae_indice"), [])))
    p = g["periodo"]
    return None if p in i or not {t.corre(p, 1), t.corre(p, 12)} <= i.keys() else (i[t.corre(p, 1)] * (1 + v.de(g)["valor"] / 100) / i[t.corre(p, 12)] - 1) * 100


def sale(panel, p, nombre):
    """El día en que INEGI publica un dato del mes `p`, si su calendario ya lo trae. Todos estos salen dos meses después."""
    return next((x["fecha"] for x in panel["calendario"] or [] if x["fecha"][:7] == t.corre(p, -2) and nombre in x["nombres"]), None)


# ---------------------------------------------------------------- qué dato lo movió
def titulo_movio(pasos, abierta):
    """El dato con el cambio más grande."""
    if len(pasos) < 2:
        return "Todavía no sale ningún dato de ese mes"
    x = max(pasos[1:], key=lambda y: abs(y["cambio"]))
    _, nombre, plural, _ = PASOS[x["paso"]]
    if abs(x["cambio"]) < .05:
        return "Hasta ahora casi nada lo ha movido" if abierta else "Casi nada lo movió"
    verbo = ("han movido" if plural else "ha movido") if abierta else "movieron" if plural else "movió"
    return f"Lo que más lo {'ha movido' if abierta else 'movió'} {'son' if plural and abierta else 'es' if abierta else 'fueron' if plural else 'fue'} {nombre}: {num(abs(x['cambio']), 1)} puntos hacia {'arriba' if x['cambio'] > 0 else 'abajo'}"


def _dato(x):
    """Lo que trajo un paso. Si es un solo dato, junto a lo que es común en él."""
    _, _, plural, nombres = PASOS[x["paso"]]
    if len(x["datos"]) > 1:
        return ", ".join(f"{nombres[k]} {_pct(d['valor'])}" for k, d in x["datos"].items())
    (d,) = x["datos"].values()
    sube, baja, igual = ("crecieron", "cayeron", "no cambiaron") if plural else ("creció", "cayó", "no cambió")
    return f"{igual if abs(d['valor']) < .05 else _verbo(d['valor'], sube, baja)}; lo común es {_pct(d['comun'])}"


def escalera(g, pasos):
    """De la regla simple al pronóstico, un renglón por dato: dónde estaba, a dónde lo llevó y cuánto fue."""
    x = v.de(g)["valor"]
    todos = [y["valor"] for y in pasos] + [0, x] + ([] if g["observado"] is None else [g["observado"]])
    lo, hi = h._escala(todos, .06)
    falta_ancho = max(0, ANCHO - (hi - lo)) / 2  # sin esto, un movimiento de centésimas llenaría el renglón
    lo, hi = lo - falta_ancho, hi + falta_ancho
    X = lambda y: round((y - lo) / (hi - lo) * 100, 1)
    cero = f'<i class="cero" style="left:{X(0)}%"></i>'
    signo = lambda y: f"{'+' if round(y, 2) > 0 else ''}{num(round(y, 2) + 0.0)}"
    filas = f'<li class="tira"><span>{PASOS["normal"][0]}</span><b>{num(pasos[0]["valor"])}{N}%</b><div class="riel" aria-hidden="true">{cero}<i class="parte" style="left:{X(pasos[0]["valor"])}%"></i></div><small>De aquí parte la cuenta</small></li>'
    for antes, y in zip(pasos, pasos[1:]):
        a, b = sorted((X(antes["valor"]), X(y["valor"])))
        dia = f"{mayus(dibujo.corto(y['sale'])[:-5])}: " if y["sale"] and y["paso"] != "previo" else ""
        filas += (f'<li class="tira"><span>{PASOS[y["paso"]][0]}</span><b>{signo(y["cambio"])}</b><div class="riel" aria-hidden="true">{cero}<i class="va{" resta" * (y["cambio"] < 0)}" style="left:{a}%;width:{b - a:.1f}%"></i></div>'
                  f'<small>{dia}{_dato(y)}</small></li>')
    dato = "" if g["observado"] is None else f'<i class="ultimo" style="left:{X(g["observado"])}%"></i>'
    filas += (f'<li class="tira nuestra"><span>Nuestro pronóstico</span><b>{num(x + 0.0)}{N}%</b><div class="riel" aria-hidden="true">{cero}<i class="abierto" style="left:{X(x)}%"></i>{dato}</div>'
              f'<small>{f"El dato fue {_pct(g["observado"])}" if g["observado"] is not None else "Se calcula de nuevo con cada dato"}</small></li>')
    return f'<ol class="escalera">{filas}</ol>'


def falta(panel, p, pasos):
    """Lo que todavía no sale del mes que se pronostica, con su día."""
    ya, f = {x["paso"] for x in pasos}, []
    for paso, nombre, verbo in (("industria", "Actividad industrial", "sale"), ("comercio", "Ventas al menudeo", "salen")):
        dia = sale(panel, p, nombre)
        if paso not in ya and dia:
            f.append(f"{PASOS[paso][1]}, que {verbo} el {t.periodo(dia).removesuffix(f' de {dia[:4]}')}")
    return f"Falta{'n' if len(f) > 1 or (f and 'comercio' in f[0]) else ''} {', y '.join(f)}." if f else ""


def titulo_ensena(pasos):
    """El dato con que más baja el error."""
    a, b = max(zip(pasos, pasos[1:]), key=lambda x: x[0]["recm"] - x[1]["recm"])
    _, nombre, plural, _ = PASOS[b["paso"]]
    return f"{mayus(nombre)} {'son los datos' if plural else 'es el dato'} que más enseña{'n' * plural}: con {'ellos' if plural else 'ella'}, el error baja de {num(a['recm'])} a {num(b['recm'])} puntos"


def ensena(m):
    """El error del pronóstico después de cada dato, en el historial."""
    tope = max(x["recm"] for x in m["pasos"])
    filas = "".join(f'<li class="tira"><span>{"Sin ningún dato del mes" if x["paso"] == "normal" else PASOS[x["paso"]][0]}</span><b>{num(x["recm"])}</b><div class="riel" aria-hidden="true"><i class="va" style="left:0;width:{x["recm"] / tope * 100:.1f}%"></i></div>'
                    f'<small>{"Lo normal en diez años" if x["paso"] == "normal" else f"Lo mueve {num(x["medio"])} puntos"}</small></li>' for x in m["pasos"])
    return f'<ol class="escalera">{filas}</ol>'


# ---------------------------------------------------------------- la página
def titulo_historial(antes, vispera, con):
    """Si en la víspera le gana a la regla simple y si se distingue de INEGI."""
    a = lambda m, r: m["rivales"][r]["recm"]
    b, i = h._veredicto(vispera, v.OFICIAL, "normal"), h._veredicto(con, v.OFICIAL, OTRO)
    if b != 1:
        return "Todavía no le ganamos con claridad a una regla simple"
    menos = round(100 - 100 * a(vispera, v.OFICIAL) / a(vispera, "normal"))
    return f"Un día antes fallamos {menos}{N}% menos que la regla simple y {'menos que INEGI' if i == 1 else 'más que INEGI' if i == -1 else 'casi lo mismo que INEGI'}"


def pagina(panel):
    r = v.consulta(tema="igae")
    o, = r["objetivos"]
    g = v.actual(o)
    f, h1, inegi, p = v.de(g), frase(g), v.de(g, OTRO), g["periodo"]
    banda, abierta = f["bandas"]["80"], g["observado"] is None
    dia, anual = sale(panel, p, "Actividad económica (IGAE)"), en_un_anio(panel, g)
    texto = [f"Es el cambio del {glosario.liga('igae')} frente a {t.periodo(t.corre(p, 1)).split()[0]}, sin el efecto de la temporada."]
    if abierta:
        texto.append(f"En ocho de cada diez casos quedaría entre {num(banda[0], 1)} y {_pct(banda[1])}.")
        if anual is not None:
            texto.append(f"Con eso, la actividad sería {_pct(abs(anual))} {'mayor' if anual > 0 else 'menor'} que hace un año.")
        m = vh._muestra(o, "antes", "sin_pandemia")["rivales"]
        industria = sale(panel, p, "Actividad industrial")
        if g["momento"] == "antes" and m[v.OFICIAL]["recm"] > .9 * m["normal"]["recm"] and industria:
            texto.append(f"Todavía es pronto: tan lejos del dato casi no le ganamos a una regla simple. Mejora cuando sale la industria, el {t.periodo(industria).removesuffix(' de ' + industria[:4])}.")
        texto.append(f"<strong>Se sabrá el {t.periodo(dia)}</strong>, cuando INEGI publique la cifra." if dia else "Se sabrá cuando INEGI publique la cifra, casi dos meses después del mes que mide.")
    else:
        texto.append(f"El dato quedó {h._lado(g['observado'], banda)} nuestra banda, que iba de {num(banda[0], 1)} a {_pct(banda[1])}.")
    pasos = g.get("movio") or []
    grafica = sitio.figura(titulo_movio(pasos, abierta), f"Cuánto movió cada dato el pronóstico de {t.periodo(p)}, en puntos. La raya vertical es cero.", escalera(g, pasos),
                           f"{falta(panel, p, pasos) + ' ' if abierta else ''}Cambio de cada dato frente al mes anterior, con ajuste estacional. Boletines de INEGI y OCDE; la cuenta es propia.") if pasos else ""
    quienes = f'<div class="quienes recuadro"><h3>Qué dice cada quien</h3>{vh.tiras(o, g, _pct)}<p class="ayuda">Lo normal es el cambio mediano de los últimos diez años. INEGI publica su estimación, el {"<a href='https://www.inegi.org.mx/investigacion/ioae/'>indicador oportuno</a>"}, antes que el IGAE.</p></div>'
    antes, vispera, con = vh._muestra(o, "antes", "sin_pandemia"), vh._muestra(o, "encuesta", "sin_pandemia"), vh._muestra(o, "encuesta", "con_inegi")
    todo, e = vh._muestra(o, "encuesta"), lambda m, k: num(m["rivales"][k]["recm"])
    w = h._veredicto(con, v.OFICIAL, OTRO)
    filas = [y for y in v.historia(o["id"], "encuesta") if y["competidor"] == v.OFICIAL and y["observado"] is not None]
    peor, filas = max(filas, key=lambda y: abs(y["pronostico"] - y["observado"])), filas[-VISTOS:]
    explica = (f"Un día antes de que salga, nuestro error es de {e(vispera, v.OFICIAL)} puntos y el de la regla simple, de {e(vispera, 'normal')}. Un mes antes casi no hay ventaja, con {e(antes, v.OFICIAL)} contra {e(antes, 'normal')}. Son {vispera['n']} meses, sin 2020 ni 2021. "
               f"En los {con['n']} meses en que INEGI también publicó su estimación, el suyo es de {e(con, OTRO)} y el nuestro, de {e(con, v.OFICIAL)}{', una diferencia que puede ser azar' if w == 0 else ''}. Eso sí, el suyo sale unos días antes, casi siempre sin conocer todavía el comercio ni los servicios. "
               f"Con la pandemia adentro, nuestro error sube a {e(todo, v.OFICIAL)} puntos. El peor mes fue {t.periodo(peor['periodo'])}: esperábamos {_pct(peor['pronostico'])} y fue {_pct(peor['observado'])}.")
    fuera = [dibujo.corto(y["periodo"]) for y in filas if not h._dentro(y)]
    m = next(x for x in o["movio"]["muestras"] if x["muestra"] == "sin_pandemia")
    mas = max(m["pasos"][1:], key=lambda x: x["mayor"])
    c = o["movio"]["correccion"]
    historial = f'''<section id="historial"><h2>{titulo_historial(antes, vispera, con)}</h2><p class="explica">{explica}</p>
<div class="par"><figure class="lamina"><h3>{titulo_ensena(m["pasos"])}</h3><p class="medida">Error del pronóstico después de conocer cada dato, en puntos. {m["n"]} meses desde 2019, sin 2020 ni 2021.</p>{ensena(m)}<figcaption>{mayus(PASOS[mas["paso"]][1])} {'fueron' if PASOS[mas["paso"]][2] else 'fue'} lo que más movió el pronóstico en {mas["mayor"]} de {m["n"]} meses.</figcaption></figure>
<figure class="lamina"><h3>{sum(map(h._dentro, filas))} de los últimos {len(filas)} datos cayeron dentro de la banda</h3><p class="medida">IGAE, cambio frente al mes anterior, en %. Pronósticos de un día antes.</p>{vh.CLAVES}{h.meses(filas)}<figcaption>{f"Quedaron fuera {h._y(fuera)}. " if 0 < len(fuera) <= 6 else ""}Pronósticos reconstruidos con la primera cifra de cada dato.</figcaption></figure></div>
{vh.calificaciones(o, "meses", dict(antes="sin_pandemia", encuesta="sin_pandemia"))}
<p class="ayuda">El error es la raíz del error cuadrático medio, en puntos porcentuales. Va en negritas la diferencia que es difícil atribuir al azar, según la prueba de Diebold y Mariano.</p></section>'''
    textos = [("Qué mide.", "Cuánto cambia en un mes lo que produce el país, en la primera cifra que publica INEGI. Sale casi dos meses después, y mientras tanto van saliendo sus pedazos."),
              ("Cómo se lee.", f"El pronóstico parte de lo normal y se vuelve a calcular con cada dato. Lo que cambia es lo que ese dato enseñó, así que un dato bueno puede bajarlo si esperábamos uno mejor."),
              ("Con qué tener cuidado.", f"La primera cifra también se corrige. De {c['n']} meses, la mitad ha cambiado más de {num(c['mediana'], 1)} puntos, y en {c['signo']} lo que se publicó como alza hoy es caída, o al revés. Por eso conviene mirar varios meses seguidos.")]
    donde = {(o["id"], "antes"): ("sin_pandemia", "un mes antes"), (o["id"], "encuesta"): ("sin_pandemia", "un día antes")}
    cuerpo = (f'<h1>{escape(h1)}</h1><p class="entrada">{" ".join(texto)}</p>{_aviso(g)}<div class="apuesta">{grafica}{quienes}</div>{vh._sello(g)}'
              f'{historial}{vh.sellados(r["objetivos"], _pct)}{vh.metodo(r["objetivos"], textos, donde, "2 de enero de 2027", FICHAS)}')
    return vh._pagina("/pronosticos/igae", h1, f"Entre {num(banda[0], 1)} y {num(banda[1], 1)} % en ocho de cada diez casos. Pronóstico mensual de la actividad económica de México, con el dato que más lo movió.", "La actividad antes de que salga.", cuerpo, panel)


def _aviso(g):
    """Un pronóstico reconstruido dice que lo es y cuándo se sella."""
    if "sellado" in g:
        return ""
    cuando = "Se guarda en un archivo público al empezar el segundo mes que sigue y otra vez un día antes de que salga el dato, y solo esos cuentan." if g["observado"] is None else "Los que cuentan se guardan en un archivo público antes del dato."
    return f'<p class="aviso"><strong>Este pronóstico no está sellado.</strong> Lo calculamos con lo que se sabía al {t.periodo(g["corte"])}. {cuando}</p>'
