"""Las piezas de la portada que no son texto de la Carta: las cinco cifras, qué esperamos, qué vigilar y las puertas al resto del sitio.

Las oraciones y sus umbrales están en app/carta.py; app/carta_html.py junta todo en la página. El orden de los temas, y por qué, está en docs/carta.md.
"""
from html import escape

from app import agenda, carta, dibujo, fichas, pronosticos as lab, pronosticos_html as ph, renglones as r, transforma as t, variables as v, variables_html as vh
from app.dibujo import mayus, num

N = carta.N
# De la economía real a lo financiero: crecer, trabajar, comprar, el precio del dinero y el del dólar. (serie, nombre, parte de la Carta que lo explica)
CINCO = [("mx_pib", "Crecimiento (PIB)", "actividad"), ("mx_desempleo", "Desocupación", "empleo"), ("mx_inflacion", "Inflación", "precios"), ("mx_tasa_objetivo", "Tasa de Banxico", "banxico"), ("usdmxn", "Dólar", "dolar")]
# Lo que mueve decisiones. Lo demás está en /agenda.
VIGILA = ("Inflación del mes", "Inflación quincenal", "Actividad económica (IGAE)", "PIB, estimación oportuna", "PIB trimestral", "Empleo (ENOE)", "Decisión de Banxico", "Decisión de la Reserva Federal")
PUERTAS = [("/productos", "¿Cuánto subió lo que compras?", "El precio de 292 productos, desde el huevo hasta la renta, y cuánto pesa cada uno en el gasto."), ("/estados", "¿Cómo está tu estado?", "La desocupación y la informalidad de cada entidad, comparadas con las del país."),
           ("/herramientas", "¿Y si cambian los supuestos?", "Mueve la inflación, la tasa o el dólar y la cuenta se rehace con tus números."), ("/aprender", "¿Cómo se lee un dato?", "Cinco preguntas que ayudan a saber si es alto, si es real y hacia dónde va.")]


# ---------------------------------------------------------------- la economía en cinco cifras
def _sin_anio(p, dia):
    """Un periodo corto, sin el año si es el de la Carta."""
    return r.periodo(p).removesuffix(f" de {dia[:4]}").removesuffix(f" {dia[:4]}")


def _espera(id, parte, p, c, panel, S):
    """Contra qué se compara: lo que se esperaba de ese dato o lo que se espera al cierre del año. En una Carta de otra fecha solo lo primero, porque la encuesta guardada es la de hoy."""
    if parte == "empleo":
        x = S.get("mx_informalidad")
        return f"{round(x['datos'][-1][1])} de cada cien ocupados son informales." if x and x["datos"] else ""
    previo = next((x["esperado"] for x in c["_e"]["consenso"] if (x["serie"], x["periodo"]) == (id, p)), None)
    if previo is not None:
        return f"Se esperaba {num(previo)}{N}%."
    if not c["vivo"]:
        return ""
    x, anio = panel.get("expectativas") or {}, int(c["fecha"][:4]) + (c["fecha"][5:7] >= "11")  # al final del año ya importa el que sigue
    filas = {f["nombre"]: f["valor"] for f in x.get("filas") or []}
    nombre, dec, u = {"actividad": ("PIB de {}", 1, "%"), "precios": ("Inflación al cierre de {}", 2, "%"), "dolar": ("Dólar al cierre de {}", 2, "")}.get(parte, ("", 2, "%"))
    y = dict(map(tuple, x.get("tasa") or [])).get(f"{anio}-Q4") if parte == "banxico" else filas.get(nombre.format(anio))
    return "" if y is None else f"Se espera {num(y, dec)}{N + u if u else ''} {'en' if parte == 'actividad' else 'al cierre de'} {anio}."


def _abrevia(periodo):
    """En las cinco cifras el periodo cabe junto al nombre: si baja a otro renglón, en el celular ya no se ven las cinco sin bajar."""
    return periodo.replace("trimestre", "trim.").replace("quincena de", "quinc.")


def _antes(s, a):
    """De dónde viene la cifra, junto a ella: la marca negra de la regla. No se escribe la resta, porque «▲ 1.2» no dice si son puntos ni desde dónde, y el precio de un día no se resta del promedio de un mes. En ese caso dice de qué mes es: «en nov 18.96»."""
    f = dibujo.flecha(a["v"], a["antes"][1], r.dec(s))
    return f'<span class="antes-de"><small>{"igual que antes" if f == "=" else f"{f'en{N}' + dibujo.corto(a['antes'][0]).split()[0] if a['hoy'] is not None else 'antes'}{N}{num(a['antes'][1], r.dec(s))}{N}{f[0]}"}</small></span>'


def cinco(c, panel):
    """Cada cifra con su periodo, su regla de diez años, de dónde viene y contra qué se compara. La clave va arriba, porque hay que conocerla antes de leer. En la Carta de otra fecha, solo lo que se conocía ese día."""
    ficha, e, filas, fuentes, ajustadas = {s["id"]: s for s in panel["series"]}, c["_e"], "", [], []
    S, partes = e["datos"]["series"], {p["id"] for p in c["partes"]}
    for id, nombre, parte in CINCO:
        id = id + "_q" if c["quincena"] and id + "_q" in S else id
        if id not in S or len(S[id]["datos"]) < 2:
            continue
        s = ficha[id] | dict(datos=S[id]["datos"])
        a, d = r.ahora(s, e["datos"]), r.dec(s)
        regla, lugar = ("", "") if r.sin_regla(s, a["datos"]) else dibujo.regla(a["datos"], a["hoy"], fichas.FICHAS[id]["rango"], d)
        filas += (f'<li><h3><a href="{f"#{parte}" if parte in partes else f"/serie/{id}"}">{nombre}</a> <small>{_abrevia(_sin_anio(a["p"], c["fecha"]))}</small></h3>{_antes(s, a)}<b>{r.cifra(a["v"], s)}</b>{regla}'
                  f'<p>{f"<strong>{mayus(lugar)}.</strong> " if lugar else ""}{_espera(id, parte, a["p"], c, panel, S)}</p></li>')
        fuentes.append(s["fuente"])
        if fichas.FICHAS[id]["ajuste"] == fichas.AJUSTADO:
            ajustadas.append(nombre.split(" (")[0].lower())
    quien = f'{carta._lista(list(dict.fromkeys(fuentes)))}.{f" {mayus(carta._lista(ajustadas))}: cifras desestacionalizadas." if ajustadas else ""}{" Lo que se espera: encuesta de Banxico y consenso." if c["vivo"] else ""} ' if fuentes else ""
    return (f'<section class="recuadro cinco"><h2>La economía en cinco cifras</h2><p class="ayuda clave"><span><i class="c-ultimo"></i>{"hoy" if c["vivo"] else "ese día"}</span> <span><i class="c-antes"></i>antes</span> '
            f'<span><i class="c-franja"></i>lo común en diez años</span></p><ol>{filas}</ol><p class="ayuda quien">{quien}<a href="/temas">Todos los indicadores</a></p></section>') if filas else ""


# ---------------------------------------------------------------- qué esperamos
def _fila(ruta, nombre, cuando, g, nosotros, banda, encuesta, ido):
    ya = "" if g["observado"] is None else ". Ya salió"
    return (f'<tr><td><a href="{ruta}">{nombre}</a> <small>{cuando}{ya}</small></td><td data-t="Nosotros"><b>{nosotros}</b></td><td data-t="Ocho de cada diez veces">{banda}</td><td data-t="Encuesta de Banxico">{encuesta or "No pregunta"}</td><td data-t="Cómo nos ha ido">{ido}</td></tr>')


def _numerica(o, g, ruta, nombre, cuando, dec, u, falla):
    """Una fila cuyo pronóstico es un número: el nuestro, entre cuánto y cuánto, la encuesta y el error de los dos en los mismos periodos."""
    x, y, h = v.de(g), v.de(g, "encuesta"), vh._muestra(o, "encuesta")["rivales"]
    ido = f"Fallamos {falla(h[v.OFICIAL]['eam'])}" + (f"; la encuesta, {falla(h['encuesta']['eam']).removesuffix(' puntos')}" if "encuesta" in h else "")
    return _fila(ruta, nombre, cuando, g, num(x["valor"], dec) + u, f"{num(x['bandas']['80'][0], dec)} a {num(x['bandas']['80'][1], dec)}", y and num(y["valor"], dec) + u, ido)


def _dia(f):
    return dibujo.corto(f)[:-5]


def _pib(panel, O):
    o, sale = O["pib_trimestre"], None
    g = v.actual(o)
    sale = vh._sale(panel, g["periodo"])
    return _numerica(o, g, "/pronosticos/pib", f"PIB del {t.periodo(g['periodo']).removesuffix(' de ' + g['periodo'][:4])}", "frente al anterior" + (f", {_dia(sale)}" if sale else ""), 1, f"{N}%", lambda e: f"{num(e, 1)} puntos")


def _inflacion(panel, O):
    o = next(x for x in lab.consulta(panel)["objetivos"] if x["id"] == "inflacion_mes")
    g = o["sellados"][0]
    return _numerica(o, g, "/pronosticos", f"Inflación de {t.MESES[int(g['periodo'][5:7]) - 1]}", f"en el mes, {_dia(g['dato_desde'])}", 2, f"{N}%", lambda e: f"{num(e)} puntos")


def _banxico(panel, O):
    o = O["decision"]
    g, h = v.actual(o), vh._muestra(o, "encuesta", "con_encuesta")
    c = v.cien(v.de(g)["valor"])
    k = max(c, key=c.get)
    q = dict(map(tuple, (panel.get("expectativas") or {}).get("tasa") or [])).get(f"{g['periodo'][:4]}-Q{(int(g['periodo'][5:7]) + 2) // 3}") if g["observado"] is None else None
    a = h["rivales"]
    return _fila("/pronosticos/banxico", "Decisión de Banxico", _dia(g["periodo"]), g, f"{dict(baja='Baja', igual='Sin cambio', alza='Alza')[k]}, {c[k]}{N}%", ", ".join(f"{dict(baja='baja', igual='sin cambio', alza='alza')[x]} {c[x]}{N}%" for x in v.RESULTADOS if x != k).capitalize(),
                 q is not None and f"{num(q)}{N}% al cerrar el trimestre", f"En la víspera acertamos {a[v.OFICIAL]['aciertos']} de {h['n']}; la encuesta, {a['encuesta']['aciertos']}")


def _dolar(panel, O):
    o = O["dolar_mes"]
    g = v.actual(o)
    return _numerica(o, g, "/pronosticos/dolar", f"Dólar de {t.MESES[int(g['periodo'][5:7]) - 1]}", f"promedio, {_dia(carta.fin(g['periodo']).isoformat())}", 2, "", lambda e: f"{num(e, 1)}{N}%")


def _dice(O):
    """Lo que encabeza la tabla: la próxima decisión de Banxico o, si la última ya pasó y no hay otra, lo que esperamos del PIB."""
    g = v.actual(O["decision"])
    return vh.frase_banxico(g) if g["observado"] is None else vh.frase_pib(v.actual(O["pib_trimestre"]))


def _nota(panel):
    """Lo que hay que saber antes de usar el pronóstico de inflación: si ya salió una quincena que no conocía."""
    o = next(x for x in lab.consulta(panel)["objetivos"] if x["id"] == "inflacion_mes")
    return ph._quincena(o, o["sellados"][0], panel).split(" No cambiamos")[0]


def _intenta(f, *x):
    """Si a un pronóstico le falta su archivo o su serie, esa fila no sale y las demás sí."""
    try:
        return f(*x) or ""
    except (AttributeError, IndexError, KeyError, StopIteration, TypeError, ValueError):
        return ""


def esperamos(panel):
    """Nuestro pronóstico junto a la encuesta y cuánto ha fallado cada uno, también cuando la encuesta nos gana."""
    O = {o["id"]: o for o in v.consulta()["objetivos"]}
    filas = "".join(_intenta(f, panel, O) for f in (_pib, _inflacion, _banxico, _dolar))
    nota = _intenta(_nota, panel)
    return (f'<section class="esperamos" id="esperamos"><h2 class="rotulo">Qué esperamos</h2><h3 class="dice">{escape(_intenta(_dice, O))}</h3>'
            f'<table><thead><tr><th>Pronóstico y cuándo se sabrá</th><th>Nosotros</th><th>Ocho de cada diez veces</th><th>Encuesta de Banxico</th><th>Cómo nos ha ido</th></tr></thead><tbody>{filas}</tbody></table>'
            + (f'<p class="ayuda"><b>Inflación.</b> {nota}</p>' if nota else "")
            + '<details class="mas"><summary>Ver cómo nos ha ido</summary></details><p class="ayuda detalle">Ese error es el promedio que resulta de rehacer cada pronóstico con lo que se sabía en su fecha. <a href="/pronosticos">Cómo se hacen y se califican</a></p></section>') if filas else ""


# ---------------------------------------------------------------- qué vigilar
def vigilar(panel, encabezado, cuantas=6):
    """Las próximas fechas con lo que se espera de cada dato, una por dato: de lo que depende de otro que todavía no sale no se sabe qué esperar."""
    filas, vistos = "", set()
    for f in agenda.consulta(panel)["fechas"]:
        nombres = {d["nombre"] for d in f["datos"]}
        for d in f["datos"]:
            repite = d["nombre"] == "Inflación quincenal" and "Inflación del mes" in nombres or d.get("ultimo", "").startswith("Antes sale")
            if d["nombre"] not in VIGILA or d["nombre"] in vistos or len(vistos) == cuantas or repite:
                continue
            vistos.add(d["nombre"])
            que = (d.get("espera") or d.get("ultimo") or "").split(". ")[0].split(", que dejaría")[0].rstrip(".")
            filas += f'<tr><td>{_dia(f["fecha"])}</td><td><a href="{d.get("enlace") or "/agenda"}">{escape(d["nombre"])}</a></td><td>{escape(que) + "." if que else ""}</td></tr>'
    return (f'<section class="vigila" id="vigilar"><h2 class="rotulo">Qué vigilar</h2>{encabezado}<table><thead><tr><th>Sale</th><th>Dato</th><th>Qué se espera</th></tr></thead><tbody>{filas}</tbody></table>'
            '<p class="ayuda"><a href="/agenda">La agenda completa, para tu calendario</a></p></section>') if filas else ""


def puertas():
    return '<section class="puertas"><h2 class="rotulo">Qué más puedes hacer aquí</h2><ul>' + "".join(f'<li><a href="{a}">{b}</a><p>{x}</p></li>' for a, b, x in PUERTAS) + "</ul></section>"
