"""La portada: la Carta del día. Sale escrita del servidor, sin JavaScript: se lee igual en un celular viejo, en un lector de pantalla o impresa.

Primero, qué es esto; después la noticia, la economía en cinco cifras, el porqué de cada una, qué esperamos, qué vigilar y qué más hay. Cada parte abre con su
encabezado, dice lo esencial y después el detalle, con la figura que la explica al lado; en el celular el detalle se abre con un toque. Las oraciones y sus umbrales están en app/carta.py; las cinco cifras, los pronósticos y la agenda, en
app/portada.py; los dibujos, en app/dibujo.py, y el marco de la página, en app/sitio.py.
"""
import datetime as dt
from html import escape

from app import boletin, buscadores, canasta, carta, cuaderno_html, decisiones, dibujo, lecturas, portada, raras, sectores_html, sitio, temas, transforma as t
from app.dibujo import num

DIAS = "Lunes Martes Miércoles Jueves Viernes Sábado Domingo".split()
N = carta.N


class Dibujos:
    """Las figuras de cada parte. Si a una le falta su serie, esa pieza no sale y lo demás sigue."""

    def __init__(self, c, e):
        self.S, self.dia, self.q, self.X = e["datos"]["series"], c["fecha"], "_q" if c["quincena"] else "", e["sectores"]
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

    # ---- lo que explica cada parte
    def explica_actividad(self):
        """Los sectores que más sumaron y los que más restaron al PIB del último trimestre."""
        R = sectores_html.cuenta(self.X, self.S["mx_pib"]["datos"][-1][0])
        L = [f for f in R["sectores"] if f["grupo"]]
        suben, bajan = [f for f in L if f["puntos"] > 0][:4], [f for f in L[::-1] if f["puntos"] < 0][:4]
        lista = lambda titulo, l: (f'<table><thead><tr><th>{titulo}</th><th>Puntos</th></tr></thead><tbody>' + "".join(
            f'<tr><td><a href="/sectores?sector={f["id"]}&amp;periodo={R["periodo"]}">{escape(f["nombre"])}</a></td><td>{"+" if f["puntos"] > 0 else "−"}{sectores_html.puntos(f["puntos"])}</td></tr>' for f in l) + "</tbody></table>") if l else ""
        return (f'<figure class="mueven"><div>{lista("Empujaron", suben)}{lista("Frenaron", bajan)}</div><figcaption>Puntos que sumó o restó cada sector al PIB en un año. {dibujo.mayus(t.periodo(R["periodo"]))}. '
                f'Cálculo propio con cifras originales de INEGI. <a href="/sectores">Los {len(L)} sectores</a></figcaption></figure>')

    def explica_precios(self):
        return (self.intenta("origen", "precios") or "") + (self.intenta("mueven", "precios") or "")

    def origen_precios(self):
        """Cuántos puntos de la inflación anual pone cada parte de la canasta. Solo hay cuentas desde agosto de 2025, un año después de la canasta actual."""
        r = canasta.consulta(self.S[f"mx_inflacion{self.q}"]["datos"][-1][0])
        if r["nota"] or r["inflacion"] < .5:
            return None
        g = {si: canasta.resume([x for x in r["componentes"] if x["subyacente"] == si]) for si in (True, False)}
        if min(x["incidencia"] for x in g.values()) < 0:  # una parte que resta no cabe en una barra que suma
            return None
        I, total, n = {x["id"]: x["incidencia"] for x in r["componentes"]}, r["inflacion"], g[False]
        fila = lambda nombre, x, clase: f'<div{clase}><span><b>{nombre}</b> {num(x["variacion"])}{N}% en un año</span><i style="width:{x["incidencia"] / total * 100:.1f}%"></i><strong>{num(x["incidencia"])}</strong></div>'
        return (f'<figure class="origen"><h4>De dónde salen los {num(total)} puntos de la inflación</h4>{fila("Subyacente", g[True], "")}{fila("No subyacente", n, " class=" + chr(34) + "no" + chr(34))}'
                f'<figcaption>La no subyacente pesa {round(n["peso"])}{N}% del gasto{", pero" if round(n["incidencia"] / total * 100) > round(n["peso"]) else " y"} pone {round(n["incidencia"] / total * 100)}{N}% de la inflación. <span class="resto">Dentro de ella: frutas y verduras, {num(I["frutas_verduras"])}; energía y tarifas, {num(I["energeticos"] + I["tarifas"])}; '
                f'carnes, pescado y huevo, {num(I["pecuarios"])}.</span> {dibujo.mayus(t.periodo(r["periodo"]))}. Cálculo propio con datos de INEGI.</figcaption></figure>')

    def explica_banxico(self):
        """La tasa sin la inflación que se espera, contra el rango neutral. La última usa la decisión más reciente, como la oración de la Carta."""
        neutral, tasa, x, u = decisiones.neutral(self.dia), dict(map(tuple, self.d("mx_tasa_objetivo"))), self.d("mx_esperada_12m"), self.decisiones[-1]
        if not neutral or (dt.date.fromisoformat(self.dia) - carta.fin(x[-1][0])).days > 45:
            return None
        real = [[p, tasa[p] - v] for p, v in x[:-1] if p in tasa] + [[x[-1][0], u["tasa"] - x[-1][1]]]
        v, (a, b) = round(real[-1][1], 2), (neutral["de"], neutral["a"])
        donde = "Arriba" if v > b else "Abajo" if v < a else "Dentro"
        return (f'<div class="dato"><h4>Tasa real esperada</h4><b>{num(v)}{N}%</b>{dibujo.regla(real, None, (a, b), 2, nombre="rango neutral")[0]}<p class="lugar"><strong>{donde} del rango neutral</strong>, el recuadro, de {num(a, 1)} a {num(b, 1)}{N}%. '
                f'Se obtiene al restarle a la tasa la inflación que se espera a un año, según la encuesta de {t.periodo(x[-1][0])}. Cálculo propio con datos de Banxico.</p></div>')

    def explica_finanzas(self):
        """Ingresos, gasto, déficit y deuda, contra un año antes."""
        S, p = {k: dict(map(tuple, self.S[k]["datos"])) for k in ("mx_ingresos", "mx_gasto", "mx_balance", "mx_deuda")}, self.S["mx_balance"]["datos"][-1][0]
        antes, saldo = t.corre(p, 12), S["mx_balance"]
        nombre = "Déficit" if saldo[p] < 0 and saldo[antes] < 0 else "Superávit" if saldo[p] > 0 and saldo[antes] > 0 else "Balance"
        escribe = lambda k, q: num(abs(S[k][q]) if k == "mx_balance" and nombre != "Balance" else S[k][q], 1)
        filas = "".join(f'<tr><td><a href="/serie/{k}">{n}</a></td><td>{escribe(k, p)}</td><td>{escribe(k, antes)}</td></tr>' for k, n in (("mx_ingresos", "Ingresos"), ("mx_gasto", "Gasto"), ("mx_balance", nombre), ("mx_deuda", "Deuda neta")))
        return (f'<figure class="cuentas"><table><thead><tr><th>% del PIB</th><th>{dibujo.corto(p)}</th><th>Un año antes</th></tr></thead><tbody>{filas}</tbody></table>'
                f'<figcaption>Suma de doce meses; la deuda, al cierre. Cálculo propio con datos de {self.S["mx_balance"]["fuente"].replace(" con datos de ", " y ")}.</figcaption></figure>')

    # ---- la gráfica pequeña y su pie
    def chica_finanzas(self):
        d = self.d("mx_balance", 10)
        return dibujo.linea(d, dec=1, dice=f"Balance del sector público: {num(d[-1][1], 1)} % del PIB en doce meses."), "Balance del sector público, % del PIB, diez años."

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
        nombres = ["Banxico", "Reserva Federal"]
        lamina = dibujo.lamina([dict(datos=r), dict(datos=u)], alto=330, notas=dibujo.extremos(self.ventana(r))[:1], nombres=nombres,
                               dice=f"Diez años de la tasa de Banxico, hoy en {num(r[-1][1])} %, y del tope de la Reserva Federal, hoy en {num(u[-1][1])} %.")
        return (sitio.leyenda(nombres, "de-linea" in lamina) + lamina,
                f"Tasa de cada banco central al cierre del mes, en %. La de la Reserva Federal es el tope de su rango. {self.fuente('mx_tasa_objetivo', 'us_tasa_fed')}.")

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


# Lo que sigue a cada parte: dónde ver más y la cuenta que se puede mover. Los pronósticos tienen su tabla más abajo.
SIGUE = dict(actividad=(("/produccion", "Industria, consumo e inversión"),), empleo=(("/estados", "Cómo está cada estado"),), precios=(("/camino", "Cuándo regresa a la meta"),), banxico=(("/junta", "Qué tasa pediría una regla"),),
             dolar=(("/serie/usdmxn", "El dólar en su historia"),), finanzas=(("/finanzas", "Ingresos, gasto y deuda desde 2000"),))

# Qué hay en el detalle de cada parte: cómo se nombra en el botón que lo abre y con qué se reconoce. Lo que ese día no salió no se ofrece.
DETALLE = dict(actividad=(("los sectores", 'class="mueven"'), ("el último mes", " en el mes."), ("la inversión", "La inversión c"), ("las exportaciones", "las exportaciones "), ("los aranceles", " de arancel"), ("la construcción", "La construcción ")), empleo=(("los informales", "personas informales de cada cien"), ("los puestos del IMSS", "en el IMSS"), ("quién necesita más horas", "trabajar más horas")),
               precios=(("los productos", 'class="mueven"'), ("lo que se esperaba", "esperaba")), banxico=(("la votación", "La decisión fue unánime"), ("la votación", "votó por"), ("la votación", "votaron por"), ("la tasa real", "Tasa real"), ("la Reserva Federal", "Reserva Federal"), ("el crédito", "el crédito de los bancos")),
               dolar=(("su gráfica", "<svg"), ("cuánto llega a los precios", "la inflación suma en promedio"), ("las reservas", "Las reservas "), ("las remesas", "Las remesas ")), finanzas=(("los ingresos", 'class="cuentas"'), ("el gasto", 'class="cuentas"'), ("los intereses", "Los intereses ")))

A_LA_VISTA = ("los informales", "su gráfica")  # el dibujo pequeño de cada parte: en una pantalla grande sale sin abrir nada, así que ahí el botón no lo ofrece


def _abre(parte, dentro):
    """El botón que abre el detalle. No necesita JavaScript: la hoja de estilo lo esconde mientras está cerrado, y al imprimir sale siempre."""
    hay = list(dict.fromkeys(nombre for nombre, marca in DETALLE.get(parte, ()) if marca in dentro)) or ["el detalle"] * bool(dentro)
    grande = [x for x in hay if x not in A_LA_VISTA]
    if not hay:
        return ""
    if grande == hay:
        return f'<details class="mas"><summary>Ver {carta._lista(hay)}</summary></details>'
    return (f'<details class="mas"><summary><span class="en-chico">Ver {carta._lista(hay)}</span><span class="en-grande">Ver {carta._lista(grande)}</span></summary></details>' if grande else
            f'<details class="mas en-chico"><summary>Ver {carta._lista(hay)}</summary></details>')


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

    def cabeza(p):
        x_ = p["encabezado"]
        return f'<h3 class="dice">{frase(x_)}</h3>' if x_ else ""

    dia, titulo, h1 = dt.date.fromisoformat(c["fecha"]), carta.llano(c["titular"]), x(c["titular"])
    cifras_5 = portada.cinco(c, panel)
    # Las cinco cifras ya dicen lo que resume la Carta: el párrafo sale solo si ellas faltan. En el RSS, en la API y al compartir sale siempre.
    resumen = "" if cifras_5 else f'<p class="entrada">{" ".join(frase(f) for f in c["resumen"])}</p>'
    grande = g.intenta("grande", c["tema"]) if c["puntos"] else None
    lamina = f'<figure class="grande">{grande[0]}<figcaption>{escape(grande[1])}</figcaption></figure>' if grande else ""

    def parte(p):
        """Su encabezado, el texto y la figura que lo explica. No se repite la oración que ya es título ni la gráfica que ya salió arriba en grande."""
        explica, chica = g.intenta("explica", p["id"]), None if grande and p["id"] == c["tema"] else g.intenta("chica", p["id"])
        chica = None if explica and p["id"] == "precios" else chica  # la inflación ya tiene su figura: de dónde salen sus puntos
        junto = (explica or "") + (f'<figure class="chica">{chica[0]}<figcaption>{escape(chica[1])}</figcaption></figure>' if chica else "")
        encabeza, frases = cabeza(p), [f for f in p["frases"] if not f.get("ya") or not p["encabezado"]]
        texto, detalle, aparte = (" ".join(frase(f) for f in frases if ("detalle" in f) + ("aparte" in f) == cual) for cual in range(3))
        detalle = "".join(f'<p class="detalle">{y}</p>' for y in (detalle, aparte) if y)
        ligas = " ".join(f'<a href="{ruta}">{nombre}</a>' for ruta, nombre in SIGUE.get(p["id"], ())) if c["vivo"] else ""
        return (f'<section class="parte{" noticia-del-dia" if grande and p["id"] == c["tema"] else ""}" id="{p["id"]}"><h2 class="rotulo">{p["titulo"]}</h2><div class="texto">{encabeza}{f"<p>{texto}</p>" if texto else ""}{_abre(p["id"], detalle + junto)}{detalle}{f"<p class={chr(34)}ayuda sigue{chr(34)}>{ligas}</p>" if ligas else ""}</div>'
                + (f'<div class="lado{"" if explica and chica else " una"}">{junto}</div>' if junto else "") + "</section>")

    def rara(f):
        """Una serie en su extremo: su oración, con el nombre como enlace, y su línea de diez años."""
        s, resto = g.S[f["serie"]], f["texto"].removeprefix(f["quien"])
        linea = dibujo.tendencia(list(raras.mide(s["id"], dict(s["datos"])).items()), raras.decimales(s))
        return f'<li{"" if f["a_la_vista"] else " class=detalle"}><p><a href="/serie/{s["id"]}">{escape(f["quien"])}</a>{x(resto)}</p>{linea}</li>'

    def casi_no_se_ve(R):
        """Las series en su punto más alto o más bajo de diez años. Si no hay ninguna, no sale."""
        L = sorted(R["series"], key=lambda f: not f["a_la_vista"])
        if not L:
            return ""
        guarda, (a, b) = sum(not f["a_la_vista"] for f in L), (temas.cuantos(n) for n in R["comun"])
        return (f'<section class="raras"><h2 class="rotulo">Lo que casi no se ve</h2><h3 class="dice">{raras.titulo(len(L))}</h3><ul>{"".join(map(rara, L))}</ul>'
                + (f'<details class="mas"><summary>Ver {raras.otras(guarda)}</summary></details>' if guarda else "")
                + f'<p class="ayuda">Cada día se revisan {R["comparadas"]} series. No es una alarma: desde 2012, la mitad de los meses tuvo entre {a} y {b} así.</p></section>')
    cuerpo = "".join(parte(p) for p in c["partes"] if not (c["vivo"] and p["id"] == "vigilar"))
    casi = casi_no_se_ve(c["raras"])
    sigue = next((p for p in c["partes"] if p["id"] == "vigilar"), dict(encabezado=None)) if c["vivo"] else None
    adelante = portada.esperamos(panel) if c["vivo"] else ""
    vigila = portada.vigilar(panel, cabeza(sigue)) if c["vivo"] else ""
    palabras = len(" ".join(carta.llano(f["texto"]) for p in c["partes"] for f in p["frases"]).split())
    cuanto = "Lectura de un minuto" if palabras < 170 else "Lectura de dos minutos"
    aviso = _atraso(panel, dia) if c["vivo"] else ('<p class="aviso">Esta Carta se reconstruyó con las mismas reglas de hoy. Como usa los plazos habituales de publicación y las cifras vigentes, algún dato puede traer correcciones que ese día no se conocían. '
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
    que_es = ('<p class="que-es"><b>Los indicadores clave para leer la economía mexicana, en vivo.</b> <span>Boletines en tiempo real, modelos y pronósticos para decidir lo que sigue. Lo hace José Bustamante, economista.</span> '
              '<a href="/acerca">Cómo se comprueba</a></p>\n') if c["vivo"] else ""
    pregunta_y_fechas = f'<div class="dos">{vigila}{pregunta}</div>' if vigila and pregunta else vigila + pregunta
    return sitio.marco(ruta="/" if c["vivo"] else f"/carta/{c['fecha']}", titulo=titulo, descripcion=carta.llano(" ".join(f["texto"] for f in c["resumen"])) or titulo, panel=panel, hojas=["hoy"], tipo="article", indexa=c["vivo"], cabeza=buscadores.de_inicio() if c["vivo"] else "",
                       tablero=[i for i, _, _ in portada.CINCO] if c["vivo"] else None, cuerpo=f'''{que_es}<div class="abre"><div class="noticia"><p class="fecha">{DIAS[dia.weekday()]} {t.periodo(c["fecha"])}. {cuanto}. <em>En cursiva, lo que interpretamos.</em></p>
<h1>{h1}</h1>
{aviso}{resumen}{lamina}{_novedades(c, panel)}</div>{cifras_5}</div>
<div class="partes">{cuerpo}</div>
{casi}{adelante}{pregunta_y_fechas}{_lectura(propia, panel) if propia else ""}{portada.puertas() if c["vivo"] else ""}
<section class="pie"><details><summary>Cómo se lee la regla</summary><p>La línea junta los últimos diez años y la franja señala dónde cayeron ocho de cada diez datos, con sus dos límites escritos debajo. La marca negra es el dato anterior y el punto, el último. En la inflación, un recuadro con el rango de Banxico, de 2 a 4 %, ocupa el lugar de la franja, ya que con ese rango se compara. <a href="/temas">Todos los indicadores en su regla</a></p></details>
<details><summary>De dónde sale cada una de las {len(cifras)} cifras</summary><div class="ancha"><table class="texto-tabla"><tbody>{tabla}</tbody></table></div></details>
<details><summary>Cómo se escribe esta Carta</summary><p>La escriben reglas y no un modelo de lenguaje. Cada oración tiene una condición fija, y cada cifra se vuelve a leer de su fuente antes de publicarse, por lo que una oración que no coincide no sale. <a href="{sitio.REPO}/blob/main/docs/carta.md">Las reglas y sus umbrales</a> son públicos.</p></details>
{f'<details><summary>Cartas de otros meses</summary><p class="otras">{" ".join(anteriores)}</p></details>' if anteriores else ""}</section>''')
