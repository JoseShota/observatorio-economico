"""La agenda: qué dato sale, cuánto era, qué se espera y qué sería una sorpresa. También como calendario que se suscribe, /agenda.ics.

Las fechas son las oficiales de INEGI, Banxico y la Reserva Federal. Lo que se espera sale de la encuesta de Banxico, cuando pregunta por ese dato. Para lo demás no
hay encuesta y no se inventa: se dice cuánto suele moverse de un dato al siguiente, según sus últimos diez años.
"""
import calendar, datetime as dt
from html import escape

from app import canasta, carta, decisiones, dibujo, fichas, indice, renglones as r, revisiones, sitio, transforma as t
from app.dibujo import mayus, num

RUTA, NOMBRE, PREGUNTA = "/agenda", "Agenda", "¿Qué dato sigue y qué sería una sorpresa?"
N = r.N
SORPRESA = .13  # la misma vara de la Carta: una de cada cinco sorpresas de inflación llegó a esto
DATO = {"Inflación del mes": "mx_inflacion", "Inflación quincenal": "mx_inflacion_q", "Actividad económica (IGAE)": "mx_igae", "PIB, estimación oportuna": "mx_pib", "PIB trimestral": "mx_pib", "Oferta y demanda": "mx_demanda", "Actividad industrial": "mx_industria",
        "Empleo (ENOE)": "mx_desempleo", "Confianza del consumidor": "mx_confianza", "Inversión fija": "mx_inversion", "Consumo privado": "mx_consumo", "Ventas al menudeo": "mx_menudeo", "Empleo IMMEX": "mx_immex",
        "Decisión de Banxico": "mx_tasa_objetivo", "Decisión de la Reserva Federal": "us_tasa_fed"}
DIAS = "lunes martes miércoles jueves viernes sábado domingo".split()


# ---------------------------------------------------------------- las fechas
def fechas(panel, desde=None):
    """[(fecha, [nombres])] de lo que viene, juntando el calendario de INEGI con las juntas de Banxico y la Fed."""
    desde, dias = desde or carta.hoy().isoformat(), {}
    for x in panel.get("calendario") or []:
        dias.setdefault(x["fecha"], []).extend(x["nombres"])
    for x in decisiones.guardado()["proximas"]:
        if x["nombre"] not in dias.setdefault(x["fecha"], []):
            dias[x["fecha"]].append(x["nombre"])
    return [(f, sorted(n, key=lambda x: list(DATO).index(x) if x in DATO else 99)) for f, n in sorted(dias.items()) if f >= desde and n]


def usual(datos, dec):
    """Cuánto cambia de un dato al siguiente en ocho de cada diez veces, en diez años."""
    w = r.ventana(datos)
    return round(dibujo.cuantil([abs(b[1] - a[1]) for a, b in zip(w, w[1:])], .8), dec) if len(w) > 24 else None


def ficha(nombre, fecha, S, panel, vez=0):
    """Todo lo que se sabe de un dato antes de que salga. `vez` es cuántas veces sale antes en la misma lista: lo que hoy se sabe no alcanza para el segundo."""
    id = DATO.get(nombre)
    if nombre == "Minuta de Banxico":
        antes = [x for x in decisiones.historia() if x["fecha"] < fecha]
        v = antes[-1].get("votos") if antes else None
        como = "" if not v else " La decisión fue unánime." if v["unanimidad"] else f" La votación fue de {v['favor']} a {sum(len(c['nombres']) for c in v['contra'])}."
        reciente = antes and (dt.date.fromisoformat(fecha) - dt.date.fromisoformat(antes[-1]["fecha"])).days < 40  # la de una junta que no ha pasado no tiene votación
        return dict(nombre=nombre, id=None, enlace="/junta", espera="", ultimo=f"Cuenta lo que se discutió en la reunión del {t.periodo(antes[-1]['fecha'])}.{como}" if reciente else "Cuenta lo que se discutió en la reunión anterior.")
    if id not in S:
        return dict(nombre=nombre, id=None, enlace=None, ultimo="", espera="")
    s, a = S[id], r.ahora(S[id], panel)
    p, v, d = a["datos"][-1][0], a["datos"][-1][1], r.dec(s)
    x = dict(nombre=nombre, id=id, enlace=f"/serie/{id}", ultimo=f"Va en {r.cifra(v, s)}, {_dato_de(p)}.", valor=round(v, d), periodo=p, espera="")
    if id in ("mx_tasa_objetivo", "us_tasa_fed"):
        x["ultimo"] = f"Está en {r.cifra(v, s)}."
        q = dict(map(tuple, (panel.get("expectativas") or {}).get("tasa") or [])).get(indice.trimestre(fecha)) if id == "mx_tasa_objetivo" else None
        if q is not None:
            x |= dict(espera=f"Los especialistas esperan {num(q)}{N}% al cierre de ese trimestre.", esperado=q)
        return x
    toca = x["toca"] = t.corre(p, -1 - vez)
    if vez:
        return x | dict(ultimo=f"Antes sale {'la de ' if s['frec'] != 'T' else ''}{_el(t.corre(p, -vez))}.")
    if id == "mx_inflacion" and "mx_esperada_mes" in S:
        e, m = dict(map(tuple, S["mx_esperada_mes"]["datos"])).get(toca), indice.meses()
        base = t.corre(toca, 12)
        if e is not None and base in m and p in m:
            anual = (m[p] * (1 + e / 100) / m[base] - 1) * 100
            x |= dict(esperado=e, espera=f"Los especialistas esperan {num(e)}{N}% en el mes, lo que dejaría la anual en {num(anual)}{N}%. Menos de {num(e - SORPRESA)} o más de {num(e + SORPRESA)} sería una sorpresa grande.")
            return x
    c = usual(a["datos"], d)
    if c:
        x |= dict(usual=c, espera=f"Lo común sería entre {num(v - c, d)} y {num(v + c, d)}{N + '%' if s['unidad'].startswith('%') else ''}.")
    return x


def _el(p):
    return ("la " if "q" in p else "el " if "Q" in p else "") + t.periodo(p)


def _dato_de(p):
    return "en " + _el(p)


def cuando(f, hoy=None):
    """El día en palabras: hoy, mañana, el jueves 7 de enero."""
    d, hoy = dt.date.fromisoformat(f), hoy or carta.hoy()
    n = (d - hoy).days
    return "hoy" if not n else "mañana" if n == 1 else f"el {DIAS[d.weekday()]} {d.day} de {t.MESES[d.month - 1]}"


def titulo(F, hoy=None):
    """El siguiente dato que mueve decisiones: la inflación, una decisión de tasa, la actividad, el PIB o el empleo."""
    if not F:
        return "Sin fechas en el calendario"
    f, n = next(((f, n) for f, ns in F for n in ns if n in ("Inflación del mes", "Inflación quincenal", "Decisión de Banxico", "Decisión de la Reserva Federal", "Actividad económica (IGAE)", "PIB, estimación oportuna", "PIB trimestral", "Empleo (ENOE)")), (F[0][0], F[0][1][0]))
    return f"Lo que sigue es {carta._nombre(n)}, {cuando(f, hoy)}"


# ---------------------------------------------------------------- el calendario que se suscribe
def _linea(x):
    """Una línea de un .ics no pasa de 75 octetos: lo que sobra sigue en otra que empieza con un espacio."""
    partes, actual = [], ""
    for letra in x:
        if len((actual + letra).encode()) > (75 if not partes else 74):
            partes.append(actual)
            actual = ""
        actual += letra
    return "\r\n ".join(partes + [actual])


def _texto(x):
    return x.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n").replace(N, " ")


def ics(panel):
    sello = dt.datetime.fromisoformat(panel["estado"]["actualizado"]).astimezone(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    L = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Oferta y Mirada//Agenda//ES", "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "X-WR-CALNAME:Datos de la economía de México", "X-WR-TIMEZONE:America/Mexico_City", "X-PUBLISHED-TTL:PT12H", "REFRESH-INTERVAL;VALUE=DURATION:PT12H"]
    for f, datos in fichas_(panel):
        for x in datos:
            n = x["nombre"]
            enlace = revisiones.SITIO + (x["enlace"] or RUTA)
            fin = (dt.date.fromisoformat(f) + dt.timedelta(days=1)).strftime("%Y%m%d")
            clave = "-".join("".join(c if c.isalnum() else " " for c in canasta._llano(n)).split())
            L += ["BEGIN:VEVENT", f"UID:{f}-{clave}@observatorio-economico", f"DTSTAMP:{sello}", f"DTSTART;VALUE=DATE:{f.replace('-', '')}", f"DTEND;VALUE=DATE:{fin}", f"SUMMARY:{_texto(n)}",
                  "DESCRIPTION:" + _texto(" ".join(q for q in (x["ultimo"], x["espera"]) if q) + ("\n" if x["ultimo"] else "") + enlace), f"URL:{enlace}", "TRANSP:TRANSPARENT", "END:VEVENT"]
    return "\r\n".join(map(_linea, L + ["END:VCALENDAR"])) + "\r\n"


def fichas_(panel, F=None):
    """[(fecha, [ficha])], sabiendo cuáles se repiten. Si a un dato le falta su serie, sale su fecha sin lo demás."""
    S, vistos, L = r.series(panel), {}, []
    for f, nombres in F or fechas(panel):
        L.append((f, [_intenta(n, f, S, panel, vistos.get(n, 0)) for n in nombres]))
        for n in nombres:
            vistos[n] = vistos.get(n, 0) + 1
    return L


def _intenta(n, f, S, panel, vez):
    try:
        return ficha(n, f, S, panel, vez)
    except (IndexError, KeyError, TypeError, ValueError):
        return dict(nombre=n, id=None, enlace=None, ultimo="", espera="")


# ---------------------------------------------------------------- la página
def hoja(anio, mes, F, hoy):
    """Un mes como en un calendario de pared, con los días que traen dato."""
    con = {int(f[8:]): n for f, n in F if f.startswith(f"{anio}-{mes:02d}")}
    celda = lambda d: ("<td></td>" if not d else f'<td class="con"><a href="#d{anio}-{mes:02d}-{d:02d}" title="{escape(", ".join(con[d]))}">{d}</a></td>' if d in con else f'<td{" class=" + chr(34) + "es-hoy" + chr(34) if dt.date(anio, mes, d) == hoy else ""}>{d}</td>')
    filas = "".join("<tr>" + "".join(map(celda, s)) + "</tr>" for s in calendar.Calendar(0).monthdayscalendar(anio, mes))
    return f'<div class="recuadro hoja"><h3>{mayus(t.MESES[mes - 1])} de {anio}</h3><table><thead><tr>{"".join(f"<th>{d[0].upper()}</th>" for d in DIAS)}</tr></thead><tbody>{filas}</tbody></table></div>'


def resumen(panel):
    F = fechas(panel)
    f, (x, *_) = fichas_(panel, F[:1])[0]
    return dict(titulo=titulo(F), cifra=dibujo.corto(f)[:-5], nombre=x["nombre"], cuando=x["ultimo"], fuente="calendarios de INEGI, Banxico y la Reserva Federal")


def consulta(panel):
    return dict(titulo=titulo(fechas(panel)), fechas=[dict(fecha=f, datos=[{k: (v.replace(N, " ") if isinstance(v, str) else v) for k, v in x.items() if v not in (None, "")} for x in L]) for f, L in fichas_(panel)],
                calendario=f"{revisiones.SITIO}/agenda.ics", fuente="Calendarios oficiales de INEGI, Banxico y la Reserva Federal; Encuesta de Banxico")


def pagina(panel):
    hoy, F = carta.hoy(), fechas(panel)
    host = revisiones.SITIO.split("://")[1]
    dato = lambda x: (f'<li><h3>{f"<a href={chr(34)}{x["enlace"]}{chr(34)}>{escape(x["nombre"])}</a>" if x["enlace"] else escape(x["nombre"])}{f" <small>{escape(("de " + _el(x["toca"])).replace("de el ", "del "))}</small>" if x.get("toca") else ""}</h3>'
                      f'{f"<p>{escape(x["ultimo"])} {escape(x["espera"])}</p>" if x["ultimo"] else ""}</li>')
    dia = lambda f, L: f'<section class="dia" id="d{f}"><h2 class="rotulo">{mayus(cuando(f, hoy)).removeprefix("El ").capitalize()}{f" de {f[:4]}" if f[:4] != str(hoy.year) else ""}</h2><ul>{"".join(map(dato, L))}</ul></section>'
    cerca = [(f, n) for f, n in F if (dt.date.fromisoformat(f) - hoy).days <= 45] or F[:6]
    lejos = [(f, n) for f, n in F if (f, n) not in cerca]
    meses = sorted({f[:7] for f, _ in cerca})[:3]
    despues = "".join(f"<tr id='d{f}'><td>{dibujo.corto(f)}</td><td>{escape(', '.join(n))}</td></tr>" for f, n in lejos)
    return sitio.marco(RUTA, titulo(F, hoy), "Las próximas publicaciones de INEGI, Banxico y la Reserva Federal, con el último dato, lo que se espera y lo que sería una sorpresa.", panel=panel, hojas=["temas", "herramientas"], cuerpo=f'''<p class="fecha"><a href="/herramientas">Herramientas</a>. {NOMBRE}. Hoy es {DIAS[hoy.weekday()]} {hoy.day} de {t.MESES[hoy.month - 1]}.</p>
<h1 id="agenda">{escape(titulo(F, hoy))}</h1>
<div class="agenda"><div>{"".join(dia(f, L) for f, L in fichas_(panel, cerca))}
{f'<details><summary>Más adelante: {len(lejos)} fechas hasta {t.periodo(lejos[-1][0][:7])}</summary><table class="texto-tabla"><thead><tr><th>Día</th><th>Qué sale</th></tr></thead><tbody>{despues}</tbody></table></details>' if despues else ""}</div>
<aside>{"".join(hoja(int(m[:4]), int(m[5:]), F, hoy) for m in meses)}
<div class="recuadro"><h3>Llévala a tu calendario</h3><p>Se actualiza sola y trae el último dato y lo que se espera de cada publicación.</p>
<p class="suscribe"><a class="boton" href="webcal://{host}/agenda.ics">Apple u Outlook</a> <a class="boton" href="https://calendar.google.com/calendar/r?cid=webcal://{host}/agenda.ics">Google</a> <a class="boton" href="/agenda.ics" download="agenda-economica.ics">Descargar</a></p></div></aside></div>
<p class="cierre">Las fechas son las oficiales de INEGI, Banxico y la Reserva Federal, aunque INEGI publica las suyas con un mes de anticipación, más o menos. Lo que se espera es la mediana de la encuesta de Banxico a especialistas y, donde no hay encuesta, «lo común» es lo que cada dato ha cambiado de una vez a otra en ocho de cada diez veces de los últimos diez años. Para programas: <a href="/api/agenda">/api/agenda</a>. <a href="{sitio.REPO}/blob/main/docs/herramientas.md">Cómo se hace la cuenta</a>.</p>''')
