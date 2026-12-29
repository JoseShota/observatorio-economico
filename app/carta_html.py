"""La portada: la Carta del día. Sale escrita del servidor, sin JavaScript: se lee igual en un celular viejo, en un lector de pantalla o impresa.

Cada parte lleva al lado su cifra principal sobre la regla y una gráfica pequeña. Si el titular viene de un dato, abajo de él va la gráfica grande de
ese tema. Las oraciones y sus umbrales están en app/carta.py; los dibujos, en app/dibujo.py, y el marco de la página, en app/sitio.py.
"""
import calendar, datetime as dt
from html import escape

from app import boletin, canasta, carta, cuaderno_html, dibujo, fichas, lecturas, renglones as r, sitio, transforma as t
from app.dibujo import num

DIAS = "Lunes Martes Miércoles Jueves Viernes Sábado Domingo".split()
N = carta.N


class Dibujos:
    """Las gráficas, las reglas y la cifra de cada parte. Si a una le falta su serie, esa pieza no sale y lo demás sigue."""

    def __init__(self, c, e):
        self.S, self.dia, self.q = e["datos"]["series"], c["fecha"], "_q" if c["quincena"] else ""
        self.dolar_hoy, self.decisiones = e["datos"]["diarios"].get("usdmxn"), e["decisiones"]

    def intenta(self, clase, parte):
        try:
            return getattr(self, f"{clase}_{parte}")()
        except (AttributeError, IndexError, KeyError, TypeError, ValueError, ZeroDivisionError):
            return None

    def d(self, id, anios=99):
        return [o for o in self.S[id]["datos"] if o[0] >= f"{int(self.dia[:4]) - anios}-01"]

    def fuente(self, *ids):
        return " y ".join(dict.fromkeys(self.S[i]["fuente"] for i in ids))

    def tasa(self, anios):
        """La tasa de cada mes y, si la última decisión es de un mes que todavía no está, también esa."""
        r, u = self.d("mx_tasa_objetivo", anios), self.decisiones[-1]
        return r + [[u["fecha"][:7], u["tasa"]]] if u["fecha"][:7] > r[-1][0] else r

    # ---- la cifra de cada parte sobre su regla: nombre, qué es, periodo, cifra, regla
    def cifra_precios(self):
        return self.cifra(f"mx_inflacion{self.q}", "Inflación", "cambio en un año", 2, "%")

    def cifra_banxico(self):
        return self.cifra("mx_tasa_objetivo", "Tasa de Banxico", "al cierre del mes", 2, "%")

    def cifra_dolar(self):
        return self.cifra("usdmxn", "Pesos por dólar", "" if self.dolar_hoy else "promedio del mes", 2, "", self.dolar_hoy)

    def cifra_actividad(self):
        return self.cifra("mx_igae", "Actividad", "cambio en un año, sin inflación", 1, "%")

    def cifra_empleo(self):
        return self.cifra("mx_desempleo", "Desocupación", "de quienes trabajan o buscan trabajo", 1, "%")

    def cifra(self, id, nombre, que, dec, u, diario=None):
        s, f = self.S[id], fichas.FICHAS[id]
        datos, x = s["datos"], diario["valor"] if diario else s["datos"][-1][1]
        cuando = dibujo.mayus(t.periodo(diario["fecha"] if diario else datos[-1][0]))
        previo = datos[-1] if diario else datos[-2]
        antes = f"En promedio de {t.periodo(previo[0])}, {num(previo[1], dec)}." if diario else "Igual que el dato anterior." if num(x, dec) == num(previo[1], dec) else f"Antes, {num(previo[1], dec)}."
        dibujada, lugar = dibujo.regla(datos, diario and x, f["rango"], dec) if len(datos) >= 60 else ("", "")
        detalle = ", ".join(x for x in (cuando, que, f"dato {f['ajuste']}" if f["ajuste"] else "") if x)
        return (f'<div class="dato"><h3>{nombre}</h3><b>{num(x, dec)}{N + u if u else ""}</b>{dibujada}'
                f'<p class="lugar">{f"<strong>{dibujo.mayus(lugar)}.</strong> " if lugar else ""}{antes} {detalle}. {escape(s["fuente"])}.</p></div>')

    # ---- la gráfica pequeña y su pie
    def chica_precios(self):
        i, s = self.d(f"mx_inflacion{self.q}", 1), self.d(f"mx_subyacente{self.q}", 1)
        return (dibujo.linea(i, s, refs=(4,), dice=f"Inflación anual: {num(i[-1][1])} % en {t.periodo(i[-1][0])}. Subyacente: {num(s[-1][1])} %."),
                "La línea punteada es la subyacente; la gris, el límite de 4 %.")

    def chica_banxico(self):
        r, u = self.tasa(4), self.d("us_tasa_fed", 4)
        return (dibujo.linea(r, u, escalon=True, dice=f"Tasa de Banxico: {num(r[-1][1])} %. Tope de la tasa de la Reserva Federal: {num(u[-1][1])} %."),
                f"La línea punteada es el tope de la Reserva Federal. {self.fuente('us_tasa_fed')}.")

    def chica_dolar(self):
        f = self.d("usdmxn", 1) + ([[self.dolar_hoy["fecha"], self.dolar_hoy["valor"]]] if self.dolar_hoy else [])
        return dibujo.linea(f, dice=f"Pesos por dólar: {num(f[-1][1])}."), f"Promedio de cada mes{' y último día' if self.dolar_hoy else ''}."

    def chica_actividad(self):
        z = self.d("mx_igae_indice", 2)
        return (dibujo.linea(z, dec=1, dice=f"Nivel de actividad: {num(z[-1][1], 1)} en {t.periodo(z[-1][0])}, con el promedio de 2018 como 100."),
                "Nivel de la actividad (IGAE); el promedio de 2018 es 100.")

    def chica_empleo(self):
        if self.S.get("mx_informalidad", {}).get("datos"):
            p, v = self.d("mx_informalidad")[-1]
            return dibujo.malla(round(v), f"{round(v)} de cada cien personas ocupadas son informales."), f"En verde, las personas informales de cada cien ocupadas. {dibujo.mayus(t.periodo(p))}. {self.fuente('mx_informalidad')}."
        w = self.d("mx_desempleo", 2)
        return dibujo.linea(w, dec=1, dice=f"Desocupación: {num(w[-1][1], 1)} %."), "Desocupación, dato desestacionalizado."

    def mueven_precios(self):
        """Los productos que más empujaron y más frenaron la inflación del último periodo, como las listas de alzas y bajas de las páginas financieras."""
        from app import productos_html as pr
        p = self.S[f"mx_inflacion{self.q}"]["datos"][-1][0]
        x = canasta.consulta(p, "periodo")
        if x["nota"]:
            return None
        filas, cual = x["productos"], "quincena" if self.q else "mes"
        lista = lambda titulo, l: (f'<table><thead><tr><th>{titulo}</th><th>Precio</th></tr></thead><tbody>' + "".join(
            f'<tr><td><a href="/productos?producto={pr.llave(f["producto"])}&amp;periodo={p}&amp;horizonte=periodo#producto">{escape(pr.corto(f))}</a></td><td>{"+" if f["variacion"] > 0 else ""}{num(f["variacion"], 1)}{N}%</td></tr>' for f in l) + "</tbody></table>")
        return (f'<figure class="mueven"><div>{lista("Empujaron", [f for f in filas if f["incidencia"] > 0][:4])}{lista("Frenaron", [f for f in filas[::-1] if f["incidencia"] < 0][:4])}</div>'
                f'<figcaption>Los que más movieron la inflación de {"la" if self.q else "ese"} {cual}, y cuánto cambió su precio. Cálculo propio con datos de INEGI. <a href="/productos?periodo={p}&amp;horizonte=periodo">Los 292 productos</a></figcaption></figure>')

    # ---- la gráfica grande, cuando el titular es de ese tema
    def grande_precios(self):
        m, q = self.d("mx_inflacion"), self.d("mx_inflacion_q") if self.q else []
        marca = dict(p=q[-1][0], v=q[-1][1]) if q and dibujo.pos(q[-1][0]) > dibujo.pos(m[-1][0]) else None
        x, p = (marca["v"], marca["p"]) if marca else (m[-1][1], m[-1][0])
        ventana = self.ventana(m)
        return (dibujo.lamina([dict(datos=m)], banda=[2, 4], nombre="Rango de Banxico", notas=dibujo.extremos(ventana), marca=marca, alto=330,
                              dice=f"Inflación anual de diez años. Lo más alto fue {num(max(v for _, v in ventana))} %. El último dato es {num(x)} %, en {t.periodo(p)}."),
                f"Inflación anual en %, cada mes{' y la última quincena' if marca else ''}. Dato original. {self.fuente('mx_inflacion')}.")

    def grande_banxico(self):
        r, u = self.tasa(99), self.d("us_tasa_fed")
        return (sitio.leyenda(["Banco de México", "Reserva Federal, tope"]) + dibujo.lamina([dict(datos=r), dict(datos=u)], alto=330, notas=dibujo.extremos(self.ventana(r))[:1],
                dice=f"Diez años de la tasa de Banxico, hoy en {num(r[-1][1])} %, y del tope de la Reserva Federal, hoy en {num(u[-1][1])} %."),
                f"Tasa de cada banco central al cierre del mes, en %. {self.fuente('mx_tasa_objetivo', 'us_tasa_fed')}.")

    def grande_dolar(self):
        m, h = self.d("usdmxn"), self.dolar_hoy
        return (dibujo.lamina([dict(datos=m)], marca=dict(p=h["fecha"], v=h["valor"]) if h else None, alto=330, notas=dibujo.extremos(self.ventana(m)), dice=f"Diez años de pesos por dólar, hoy en {num(h['valor'] if h else m[-1][1])}."),
                f"Pesos por dólar, promedio de cada mes{' y último día' if h else ''}. {self.fuente('usdmxn')}.")

    def grande_actividad(self):
        z = self.d("mx_igae_indice")
        return (dibujo.lamina([dict(datos=z, dec=1)], refs=[dict(v=100, t="Promedio de 2018")], alto=330, notas=dibujo.extremos(self.ventana(z), 1)[1:], dice=f"Diez años del nivel de la actividad económica, hoy en {num(z[-1][1], 1)}, con el promedio de 2018 como 100."),
                f"Nivel de la actividad económica (IGAE), sin inflación; el promedio de 2018 es 100. Dato desestacionalizado. {self.fuente('mx_igae_indice')}.")

    def grande_empleo(self):
        w = self.d("mx_desempleo")
        return (dibujo.lamina([dict(datos=w, dec=1)], alto=330, notas=dibujo.extremos(self.ventana(w), 1), dice=f"Diez años de la desocupación, hoy en {num(w[-1][1], 1)} %."),
                f"Desocupación, % de quienes trabajan o buscan trabajo. Dato desestacionalizado. {self.fuente('mx_desempleo')}.")

    def ventana(self, d):
        return [o for o in d if dibujo.pos(o[0]) >= dibujo.pos(d[-1][0]) - 10]


# Lo que sigue a cada parte: la cuenta que se puede mover y el pronóstico de ese dato.
SIGUE = dict(precios=(("/camino", "Cuándo regresa a la meta"), ("/pronosticos", "Qué esperamos para el mes que sigue")), banxico=(("/junta", "Qué tasa pediría una regla"), ("/pronosticos/banxico", "Qué tan probable es que la mueva")),
             dolar=(("/pronosticos/dolar", "Entre cuánto y cuánto puede quedar"),), actividad=(("/pronosticos/pib", "Qué esperamos para el PIB"),))


# Lo principal de cada tema, para la tabla de arriba. La inflación es la de la quincena solo si es más nueva que la del mes.
CUADRO = [("mx_inflacion", "Inflación"), ("mx_subyacente", "Subyacente"), ("mx_tasa_objetivo", "Tasa de Banxico"), ("mx_cetes28", "Cetes a 28 días"), ("mx_bono10", "Bono a 10 años"), ("usdmxn", "Dólar"), ("petroleo_wti", "Petróleo WTI"),
          ("mx_igae", "Actividad"), ("mx_industria", "Industria"), ("mx_consumo", "Consumo"), ("mx_desempleo", "Desocupación"), ("mx_salario_real", "Salario real")]


def _cuadro(c, e, panel):
    """Las cotizaciones de la economía: último dato, cambio frente al anterior y de cuándo es. En la Carta de otra fecha, solo lo que se conocía ese día."""
    ficha, filas = {s["id"]: s for s in panel["series"]}, ""
    S = (ficha if c["vivo"] else {}) | e["datos"]["series"]
    for id, nombre in CUADRO:
        id = id + "_q" if c["quincena"] and id + "_q" in S else id
        if id not in S or len(S[id]["datos"]) < 2:
            continue
        s = ficha[id] | dict(datos=S[id]["datos"])
        a = r.ahora(s, e["datos"])
        cambio = "" if a["hoy"] is not None else dibujo.flecha(a["v"], a["antes"][1], r.dec(s))
        mes = dibujo.corto(a["p"][:7])[:3]
        fecha = f"{'1-15' if a['p'].endswith('q1') else '16-' + str(calendar.monthrange(int(a['p'][:4]), int(a['p'][5:7]))[1])} {mes}" if "q" in a["p"] else dibujo.corto(a["p"])[:-5]
        filas += f'<tr><td><a href="/serie/{s["id"]}">{nombre}</a></td><td><b>{r.cifra(a["v"], s)}</b></td><td>{cambio}</td><td>{fecha}</td></tr>'
    return (f'<section class="recuadro cuadro"><h2>{"Los datos de hoy" if c["vivo"] else "Los datos de ese día"}</h2><table><thead><tr><th>Indicador</th><th>Último</th><th>Cambio</th><th>Fecha</th></tr></thead><tbody>{filas}</tbody></table>'
            f'<p class="ayuda">Cambio frente al dato anterior. <a href="/temas">Todos, en su regla</a></p></section>') if filas else ""


def _lectura(x, panel):
    return (f'<section class="propia"><h2>Lectura de José Bustamante</h2><p class="ayuda">{t.periodo(x["fecha"])}. Es una opinión, no un dato.</p>{cuaderno_html.tarjeta(x, panel)}'
            '<p class="ayuda"><a href="/cuaderno">Todas sus lecturas y cómo le ha ido en sus apuestas</a></p></section>')


def _elige_lectura(c):
    """La del día de la Carta. En la de hoy también vale una anterior, si desde entonces no ha salido ningún dato nuevo."""
    for x in lecturas.todas():
        if x["fecha"] == c["fecha"] or c["vivo"] and x["fecha"] < c["fecha"] and x["fecha"] >= max((n["fecha"] for n in c["novedades"]), default="9999"):
            return x


def _dia(f):
    return f"{int(f[8:])} de {t.MESES[int(f[5:7]) - 1]}"


def _fechas(panel, dia, n=6):
    """Las próximas publicaciones, con los nombres del calendario oficial."""
    return [(x["fecha"], [y for y in x["nombres"] if not (y == "Inflación quincenal" and "Inflación del mes" in x["nombres"])]) for x in panel.get("calendario") or [] if x["fecha"] > dia][:n]


def _calendario(panel, dia):
    filas = "".join(f'<div><dt>{int(f[8:])} {t.MESES[int(f[5:7]) - 1][:3]}</dt><dd>{escape(", ".join(n))}</dd></div>' for f, n in _fechas(panel, dia))
    return f'<dl class="fechas">{filas}</dl>' if filas else ""


def _novedades(c, panel):
    """Qué salió en la semana. Si no salió nada, se dice, y se da la fecha del siguiente dato."""
    if not c["vivo"]:
        return ""
    dias = {}
    for n in c["novedades"]:
        dias.setdefault(n["fecha"], []).append(n["que"])
    if dias:
        return '<p class="nuevo"><b>Nuevo en la semana:</b> ' + "; ".join(f"{carta._lista(q)}, el {_dia(f)}" for f, q in dias.items()) + ".</p>"
    sigue = _fechas(panel, c["fecha"], 1)
    return '<p class="nuevo"><b>Sin datos nuevos esta semana.</b>' + (f" El siguiente sale el {_dia(sigue[0][0])}: {escape(carta._lista([carta._nombre(n) for n in sigue[0][1]]))}." if sigue else "") + "</p>"


def _atraso(panel, dia):
    """Si las fuentes llevan más de dos días sin contestar, se dice: las cifras de abajo pueden no ser las últimas."""
    cuando = dt.datetime.fromisoformat(panel["estado"]["actualizado"]).astimezone(sitio.MEXICO).date()
    return f'<p class="aviso">La última vez que se pudieron consultar las fuentes fue el {t.periodo(cuando.isoformat())}. Puede haber datos más recientes que los de esta página.</p>' if (dia - cuando).days > 2 else ""


def pagina(panel, corte=None):
    c = carta.arma(panel, corte)
    e, cifras = c["_e"], []
    g = Dibujos(c, e)

    def x(texto):
        partes, fin = [], 0
        for m in boletin.ANCLA.finditer(texto):
            cifras.append((m[1], carta.describe(m[2], e)))
            partes += [escape(texto[fin:m.start()]), f'<a class="cifra" href="#c{len(cifras)}" title="{escape(cifras[-1][1])}">{escape(m[1])}</a>']
            fin = m.end()
        return "".join(partes) + escape(texto[fin:])

    def frase(f):
        return f'<em>{x(f["texto"])}</em>' if f["tipo"] == "lectura" else x(f["texto"])

    dia, titulo, h1 = dt.date.fromisoformat(c["fecha"]), carta.llano(c["titular"]), x(c["titular"])
    grande = g.intenta("grande", c["tema"]) if c["puntos"] else None
    lamina = f'<figure class="grande">{grande[0]}<figcaption>{escape(grande[1])}</figcaption></figure>' if grande else ""

    fechas = _calendario(panel, c["fecha"]) if c["vivo"] else ""

    def parte(p):
        lado, chica = g.intenta("cifra", p["id"]), None if grande and p["id"] == c["tema"] else g.intenta("chica", p["id"])
        junto = f'<div class="lado">{lado or ""}' + (f'<figure>{chica[0]}<figcaption>{escape(chica[1])}</figcaption></figure>' if chica else "") + (g.intenta("mueven", p["id"]) or "") + "</div>" if lado or chica else ""
        if p["id"] == "vigilar":
            junto = f'<div class="lado calendario"><div class="recuadro"><h3>Calendario</h3>{fechas}<p class="ayuda"><a href="/agenda">Qué se espera de cada uno</a></p></div></div>' if fechas else ""
        sigue = f'<p class="ayuda sigue">{" ".join(f"<a href={chr(34)}{ruta}{chr(34)}>{nombre}</a>" for ruta, nombre in SIGUE[p["id"]])}</p>' if c["vivo"] and p["id"] in SIGUE else ""
        return f'<section class="parte" id="{p["id"]}"><h2 class="rotulo">{p["titulo"]}</h2><div class="texto"><p>{" ".join(frase(f) for f in p["frases"])}</p>{sigue}</div>{junto}</section>'
    cuerpo = "".join(map(parte, c["partes"]))
    palabras = len(" ".join(carta.llano(f["texto"]) for p in c["partes"] for f in p["frases"]).split())
    cuanto = "Lectura de un minuto" if palabras < 170 else "Lectura de dos minutos"
    aviso = _atraso(panel, dia) if c["vivo"] else ('<p class="aviso">Carta reconstruida con las mismas reglas de hoy. Usa los plazos habituales de publicación y las cifras vigentes, así que algún dato puede traer correcciones que ese día no se conocían. '
                                  '<a href="/">Ir a la de hoy</a></p>')
    pregunta = f'<section class="pregunta recuadro"><h2>Para pensar</h2><p>{x(c["pregunta"]["texto"])}' + (f' Se sabrá el {t.periodo(c["pregunta"]["fecha"])}.' if c["pregunta"]["fecha"] else "") + "</p>" + ('<p class="contesta"><a class="boton" href="/cuaderno/escribir">Escribe tu respuesta</a></p>' if c["vivo"] else "") + "</section>" if c["pregunta"] else ""
    propia = _elige_lectura(c)
    anteriores, d = [], dia.replace(day=1)
    for _ in range(12):
        d = d - dt.timedelta(1)
        if d < carta.PRIMERA:
            break
        anteriores.append(f'<a href="/carta/{d.isoformat()}">{t.MESES[d.month - 1]} de {d.year}</a>')
        d = d.replace(day=1)
    tabla = "".join(f'<tr id="c{n}"><td>{escape(a)}</td><td>{escape(b)}</td></tr>' for n, (a, b) in enumerate(cifras, 1))
    resumen = carta.llano(" ".join(f["texto"] for f in c["partes"][0]["frases"][:2])) if c["partes"] else titulo
    return sitio.marco(ruta="/" if c["vivo"] else f"/carta/{c['fecha']}", titulo=titulo, descripcion=resumen, panel=panel, hojas=["hoy"], tipo="article", indexa=c["vivo"], cuerpo=f'''<div class="abre"><div class="noticia"><p class="fecha">{DIAS[dia.weekday()]} {t.periodo(c["fecha"])}. {cuanto}. <em>En cursiva, lo que interpretamos nosotros.</em></p>
<h1>{h1}</h1>
{aviso}{_novedades(c, panel)}{lamina}</div>{_cuadro(c, e, panel)}</div>
<div class="partes">{cuerpo}</div>
{pregunta}{_lectura(propia, panel) if propia else ""}
<section class="pie">{f'<details class="en-celular"><summary>Calendario de los próximos datos</summary>{fechas}</details>' if fechas else ""}<details><summary>Cómo se lee la regla</summary><p>La línea junta los últimos diez años. La franja es donde cayeron ocho de cada diez datos; la marca negra, el dato anterior, y el punto, el último. El corchete es el rango de Banxico, de 2 a 4 %. <a href="/temas">Todos los indicadores en su regla</a></p></details>
<details><summary>De dónde sale cada una de las {len(cifras)} cifras</summary><div class="ancha"><table class="texto-tabla"><tbody>{tabla}</tbody></table></div></details>
<details><summary>Cómo se escribe esta Carta</summary><p>La escriben reglas, no un modelo de lenguaje. Cada oración tiene una condición fija y cada cifra se vuelve a leer de su fuente antes de publicarse; si no coincide, la oración no sale. <a href="{sitio.REPO}/blob/main/docs/carta.md">Las reglas y sus umbrales</a> son públicos.</p></details>
{f'<details><summary>Cartas de otros meses</summary><p class="otras">{" ".join(anteriores)}</p></details>' if anteriores else ""}</section>''')
