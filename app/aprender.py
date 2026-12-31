"""La sección Aprender: el dato de hoy con las cinco preguntas, el mapa de cómo se conecta la economía, las palabras del sitio y cuatro ejemplos.

    /aprender                 el dato que encabeza la Carta, el mapa y el glosario (app/glosario.py)
    /aprender/{pieza}         las mismas cinco preguntas para cada una de las doce piezas del mapa
    /aprender/ejemplos        cuatro casos para practicarlas, con datos de toda la serie

Aquí tampoco escribe un modelo de lenguaje: cada oración es una regla con su condición, y las comparaciones se hacen con la cifra redondeada, la misma que
se ve. Lo que interpretamos nosotros va entre <em>. Los umbrales son los de la Carta (docs/carta.md) y los de la regla (docs/diseno.md):

    alto o bajo      el lugar del dato entre los de diez años, con las palabras de `dibujo.lugar`
    hacia dónde va   el promedio de tres meses contra el de los tres anteriores. Si ese cambio es de los 40 más chicos de cada cien, no hay rumbo
    efecto base      en la producción, un año que sube después de uno que cayó, o al revés, si aquel cambio pasó de 0.5 % y fue al menos la cuarta parte del de ahora.
                     En la inflación, cuando el dato que salió se aleja más de lo común en esas fechas (la mediana de diez años) que el que entró
"""
import math
from html import escape

from app import carta, decisiones, dibujo, fichas, glosario, sitio, transforma as t
from app.dibujo import mayus, num
from app.glosario import liga, pesos

N = "\u00a0"  # espacio que no se corta


# ---------------------------------------------------------------- 1. las piezas del mapa
def Z(serie, nombre, texto, lugar, chico, tema, es, quien, dec=1, anual=True, parte=None, sale=None, fuera=False):
    """`texto` es el nombre dentro de una oración; `lugar` y `chico`, su columna y renglón en el mapa grande y en el de celular; `es` y `quien`, qué es y quién lo
    mide; `anual`, si es un cambio en un año y no un nivel; `parte`, la de la Carta que habla de ella; `sale`, cómo la llama el calendario; `fuera`, si no se decide en México."""
    return dict(serie=serie, nombre=nombre, texto=texto, lugar=lugar, chico=chico, tema=tema, es=es, quien=quien, dec=dec, anual=anual, parte=parte, sale=sale or [], fuera=fuera)


PIEZAS = {
    "inflacion": Z("mx_inflacion", "Inflación", "la inflación", (1, 3), (2, 1), "/precios", "Es cuánto se encarece la vida.",
                   "INEGI anota cada quincena lo que cuesta la misma canasta de 292 productos y la compara con la de un año antes.", dec=2, parte="precios", sale=["Inflación quincenal", "Inflación del mes"]),
    "tasa-de-banxico": Z("mx_tasa_objetivo", "Tasa de Banxico", "la tasa de Banxico", (1, 2), (0, 1), "/tasas", "Es el precio del dinero.",
                         "La decide la Junta de Gobierno del Banco de México, casi siempre ocho veces al año, y de ella parten los demás intereses.", dec=2, anual=False, parte="banxico", sale=["Decisión de Banxico"]),
    "dolar": Z("usdmxn", "Dólar", "el dólar", (0, 2), (1, 0), "/tasas", "Es el precio de lo que viene de fuera.",
               "El Banco de México lo calcula cada día con lo que cotizan los bancos.", dec=2, anual=False, parte="dolar"),
    "actividad": Z("mx_igae", "Actividad", "la actividad", (2, 1), (0, 3), "/produccion", "Es cuánto produce el país.",
                   "INEGI junta cada mes el campo, la industria y los servicios en un indicador, el IGAE, que adelanta al PIB.", parte="actividad", sale=["Actividad económica (IGAE)"]),
    "desocupacion": Z("mx_desempleo", "Desocupación", "la desocupación", (2, 0), (1, 3), "/empleo", "Es la gente que busca trabajo y no lo encuentra.",
                      "INEGI lo pregunta cada mes en la ENOE, una encuesta a hogares, y lo cuenta como parte de quienes trabajan o buscan trabajo.", anual=False, parte="empleo", sale=["Empleo (ENOE)"]),
    "consumo": Z("mx_consumo", "Consumo", "el consumo", (2, 2), (1, 2), "/produccion", "Es lo que gastan los hogares.",
                 "INEGI estima cada mes los bienes y servicios que compran, tanto los hechos aquí como los importados.", sale=["Consumo privado"]),
    "inversion": Z("mx_inversion", "Inversión", "la inversión", (1, 1), (0, 2), "/produccion", "Es lo que se gasta hoy para poder producir mañana.",
                   "INEGI suma cada mes las compras de máquinas y equipo y lo que se construye.", sale=["Inversión fija"]),
    "fabricas": Z("mx_manufactura", "Fábricas", "las fábricas", (1, 0), (1, 4), "/produccion", "Es lo que sale de las fábricas del país.",
                  "INEGI mide cada mes cuánto producen, sin importar a qué precio lo venden.", sale=["Actividad industrial"]),
    "salario": Z("mx_salario_real", "Salario real", "el salario real", (3, 2), (2, 2), "/empleo", "Es lo que alcanza a comprar una hora de trabajo.",
                 "Se calcula aquí, al descontar el alza de precios del pago por hora en las fábricas que publica la OCDE con datos de INEGI."),
    "petroleo": Z("petroleo_wti", "Petróleo", "el petróleo", (0, 3), (2, 0), "/exterior", "Es el precio de la energía.",
                  "El WTI es el barril que sirve de referencia en Estados Unidos, aunque la mezcla mexicana suele venderse más barata.", dec=2, anual=False, fuera=True),
    "tasa-de-la-fed": Z("us_tasa_fed", "Tasa de la Fed", "la tasa de la Fed", (0, 1), (0, 0), "/tasas", "Es el precio del dinero en Estados Unidos.",
                        "La decide un comité de la Reserva Federal, que anuncia un rango del que aquí va el tope.", dec=2, anual=False, sale=["Decisión de la Reserva Federal"], fuera=True),
    "industria-de-eua": Z("us_industria", "Industria de EUA", "la industria de Estados Unidos", (0, 0), (0, 4), "/produccion", "Es el principal cliente de las fábricas mexicanas.",
                          "La Reserva Federal mide cada mes lo que producen sus fábricas, sus minas y sus plantas de luz y gas.", fuera=True)}
DEL_DIA = dict(precios="inflacion", banxico="tasa-de-banxico", dolar="dolar", actividad="actividad", empleo="desocupacion")  # la parte que encabeza la Carta

FLECHAS = [
    ("industria-de-eua", "fabricas", "Cuando Estados Unidos produce más, pide más partes y autos a las fábricas mexicanas."),
    ("fabricas", "desocupacion", "Con más pedidos hay más contrataciones y, con ello, baja la desocupación."),
    ("fabricas", "actividad", "Lo que sale de las fábricas es parte de lo que produce el país."),
    ("desocupacion", "salario", "Cuando hay menos gente buscando trabajo, las empresas pagan más para atraerla."),
    ("salario", "consumo", "Si el salario alcanza para más, los hogares gastan más."),
    ("consumo", "inflacion", "Si se gasta más rápido de lo que se produce, los precios suben."),
    ("consumo", "actividad", "Lo que compran los hogares es la parte más grande de la economía, así que si gastan más, se produce más."),
    ("petroleo", "inflacion", "El petróleo caro sube el transporte y la energía, y de ahí pasa a otros precios."),
    ("dolar", "inflacion", "Un dólar más caro encarece lo importado, aunque el efecto es parcial y tarda meses."),
    ("inflacion", "salario", "La inflación se come una parte del aumento de los salarios."),
    ("inflacion", "tasa-de-banxico", "Si la inflación se aleja de 3 %, Banxico sube la tasa o tarda más en bajarla."),
    ("tasa-de-la-fed", "dolar", "Si la Fed sube su tasa, el dólar rinde más y el peso tiende a perder valor."),
    ("tasa-de-la-fed", "tasa-de-banxico", "Banxico cuida la distancia con la Fed para que no salga capital del país."),
    ("tasa-de-banxico", "dolar", "Una tasa alta en México atrae capital, y el dólar tiende a bajar."),
    ("tasa-de-banxico", "inversion", "Un crédito más caro significa menos proyectos nuevos."),
    ("tasa-de-banxico", "consumo", "Con tasas altas, las familias compran menos a crédito."),
    ("inversion", "actividad", "Construir y comprar máquinas cuenta como producción de hoy y permite producir más mañana."),
    ("inversion", "desocupacion", "Construir y equipar una planta crea empleo."),
    ("actividad", "desocupacion", "Para producir más hace falta más gente.")]
ORDEN = ["industria-de-eua", "fabricas", "actividad", "desocupacion", "salario", "consumo", "inflacion", "tasa-de-banxico", "inversion", "dolar", "tasa-de-la-fed", "petroleo"]


def _al(texto):
    """«a» más el nombre: al dólar, a la inflación."""
    return "al " + texto[3:] if texto.startswith("el ") else "a " + texto


# ---------------------------------------------------------------- 2. los datos de cada pieza
class Dato:
    """Una pieza con su último dato. `v` es la cifra redondeada como se publica; todas las comparaciones se hacen con cifras redondeadas."""

    def __init__(self, id, s, diario=None):
        z = PIEZAS[id]
        self.id, self.z, self.s, self.dec, self.serie, self.datos = id, z, s, z["dec"], s["id"], s["datos"]
        self.d, self.diario, self.p = dict(map(tuple, s["datos"])), diario, s["datos"][-1][0]
        self.q = "q" in self.p  # quincenas
        self.ciclo, self.k = (24, 6) if self.q else (12, 3)
        self.crudo = diario["valor"] if diario else self.d[self.p]
        self.v, self.cuando = round(self.crudo, self.dec), t.periodo(diario["fecha"] if diario else self.p)
        self.antes = round(s["datos"][-1 if diario else -2][1], self.dec)
        self.mes = diario["fecha"][:7] if diario else self.p  # contra qué mes se busca el de un año antes
        self.u = f"{N}%" if s["unidad"].startswith("%") else ""

    def hace(self, n):
        """El dato de n periodos antes, redondeado."""
        x = self.d.get(t.corre(self.mes, n))
        return None if x is None else round(x, self.dec)

    def n(self, v=None, u=True):
        return num(self.v if v is None else v, self.dec) + (self.u if u else "")

    @property
    def diez(self):
        """Los datos de los últimos diez años, los mismos que usa la regla."""
        return [v for p, v in self.datos if p > str(int(self.p[:4]) - 10) + self.p[4:]]


class Todo:
    """Las doce piezas y lo que hace falta para escribir sobre ellas, tal como se sabía ese día."""

    def __init__(self, panel, corte=None):
        c = carta.arma(panel, corte)
        self.panel, self.e, self.dia, self.vivo = panel, c["_e"], c["fecha"], c["vivo"]
        propias, S = self.e["datos"]["series"], {}
        for s in panel["series"]:
            datos = propias[s["id"]]["datos"] if s["id"] in propias else self._sabidos(s, corte)
            if len(datos) > 1:
                S[s["id"]] = s | dict(datos=datos)
        self.S, diarios = S, panel["diarios"] if self.vivo else {}
        self.piezas = {}
        for id, z in PIEZAS.items():
            serie = "mx_inflacion_q" if id == "inflacion" and c["quincena"] and "mx_inflacion_q" in S else z["serie"]
            if serie in S and len(S[serie]["datos"]) > 25:
                self.piezas[id] = Dato(id, S[serie], diarios.get(serie) if serie in ("usdmxn", "petroleo_wti") else None)
        self.hoy = next((x for x in (DEL_DIA[c["tema"]], *ORDEN) if x in self.piezas), None)
        self.ultimo = {k: s["datos"][-1][1] for k, s in S.items()} | dict(deciles=panel.get("deciles"))
        for k, id in (("inflacion", "inflacion"), ("dolar", "dolar")):
            if id in self.piezas:
                self.ultimo[k] = self.piezas[id].crudo

    def _sabidos(self, s, corte):
        """Sin el mes que todavía no termina, si la serie es un promedio, y sin lo que aún no salía si se pide otra fecha."""
        f = fichas.FICHAS.get(s["id"], {})
        if corte:
            dia, tarda = corte, f.get("tarda")
            return [o for o in s["datos"] if (dia - carta.fin(o[0])).days >= max(60 if tarda is None else tarda, 0)]
        return [o for o in s["datos"] if f.get("resume") != fichas.PROMEDIO or carta.fin(o[0]).isoformat() <= self.dia]

    def causas(self, id):
        return [(a, x) for a, b, x in FLECHAS if b == id and a in self.piezas]

    def efectos(self, id):
        return [(b, x) for a, b, x in FLECHAS if a == id and b in self.piezas]

    def siguiente(self, nombres):
        """Cuándo sale el siguiente dato, si el calendario ya lo dice."""
        dias = [x["fecha"] for x in self.e["calendario"] if set(nombres) & set(x["nombres"])] + [x["fecha"] for x in self.e["proximas"] if x["nombre"] in nombres]
        return min(dias, default=None)


# ---------------------------------------------------------------- 3. el título y el ejemplo en pesos
def titulo(D):
    """Lo que hay que entender, con su cifra."""
    v, c = D.v, D.n(abs(D.v))
    crece = lambda quien: f"que {quien} {'no crezca' if not v else f'crezca {c}' if v > 0 else f'caiga {c}'}"
    return "Cinco preguntas para entender " + {
        "inflacion": f"una inflación de {D.n()}", "tasa-de-banxico": f"una tasa de Banxico de {D.n()}", "tasa-de-la-fed": f"una tasa de la Fed de {D.n()}", "dolar": f"un dólar de {D.n()} pesos",
        "petroleo": f"un petróleo de {D.n()} dólares", "desocupacion": f"una desocupación de {D.n()}", "actividad": crece("la economía"), "consumo": crece("el consumo"), "inversion": crece("la inversión"),
        "industria-de-eua": crece("la industria de Estados Unidos"), "fabricas": f"que las fábricas produzcan {'lo mismo que hace un año' if not v else f'{c} más' if v > 0 else f'{c} menos'}",
        "salario": f"que el salario compre {'lo mismo que hace un año' if not v else f'{c} más' if v > 0 else f'{c} menos'}"}[D.id]


def en_pesos(D, T):
    """El dato en pesos, o en personas y en piezas si no trata de dinero."""
    v, mil = D.v, num(1000 + 10 * D.v, 0)
    if D.id == "inflacion":
        return f"El carrito que hace un año se llenaba con 1,000 pesos hoy se llena con {mil}, si lleva lo mismo que compra en promedio un hogar del país."
    if D.id == "tasa-de-banxico":
        return f"Pedir prestados 1,000 pesos por un año a esa tasa cuesta {pesos(10 * v)} de interés. A una familia el banco le cobra más, aunque parte de ahí."
    if D.id == "tasa-de-la-fed":
        b = T.piezas.get("tasa-de-banxico")
        return f"Prestar 1,000 dólares por un año a esa tasa deja {pesos(10 * v)} de interés." + (f" Prestar 1,000 pesos a la de Banxico deja {pesos(10 * b.v)}." if b else "")
    if D.id == "dolar":
        a = D.hace(12)
        return f"Cien dólares cuestan {num(100 * v, 0)} pesos." + (f" En {t.periodo(t.corre(D.mes, 12))} costaban, en promedio, {num(100 * a, 0)}." if a else "")
    if D.id == "petroleo":
        x = T.piezas.get("dolar")
        return "Un barril son 159 litros." + (f" Con el dólar a {x.n()} pesos, cuesta cerca de {num(round(v * x.v, -1), 0)} pesos." if x else "")
    if D.id == "desocupacion":
        return f"De cada mil personas que trabajan o buscan trabajo, {num(10 * v, 0)} lo buscan y no lo encuentran."
    if D.id == "salario":
        return f"Si el pago de una semana alcanzaba hace un año para 1,000 pesos de compras, hoy alcanza para {mil}."
    if D.id in ("fabricas", "industria-de-eua"):
        return f"Es como si una planta{' de Estados Unidos' if D.id != 'fabricas' else ''} que hacía 1,000 piezas hace un año hoy hiciera {mil}."
    que = {"actividad": "se producían 1,000 pesos de bienes y servicios, hoy se producen", "consumo": "los hogares gastaban 1,000 pesos, hoy gastan", "inversion": "se invertían 1,000 pesos, hoy se invierten"}[D.id]
    return f"Donde hace un año {que} {mil}, ya descontada el alza de precios."


# ---------------------------------------------------------------- 4. las cinco preguntas: cada una devuelve (respuesta corta, texto, figura)
def _cambio(v, sube="subió", baja="bajó", u=f"{N}%", dec=1):
    return f"{sube if v > 0 else baja} {num(abs(v), dec)}{u}"


def _figura(medida, dibujo_, clase=""):
    return f'<figure{f" class={chr(34)}{clase}{chr(34)}" if clase else ""}><p class="medida">{medida}</p>{dibujo_}</figure>'


def _pron(z):
    return "lo" if z["texto"].startswith("el ") else "las" if z["texto"].startswith("las ") else "la"


def encaja(D, T):
    """1. ¿Dónde encaja?"""
    z, ca, ef = D.z, T.causas(D.id), T.efectos(D.id)
    varias = z["texto"].startswith("las ")
    texto = [z["quien"]]
    if not ca and z["fuera"]:
        texto.append(f"Llega de fuera, así que México {_pron(z)} recibe pero no {_pron(z)} decide.")
    if z["parte"] and T.vivo:
        texto.append(f'Qué pasó esta vez está en <a href="/#{z["parte"]}">la Carta de hoy</a>.')
    li = lambda xs: "".join(f'<li><a href="/aprender/{k}">{PIEZAS[k]["nombre"]}</a></li>' for k, _ in xs)
    flecha = lambda c: f'<svg class="flecha {c}" viewBox="0 0 34 12" aria-hidden="true"><path class="tallo" d="M1 6H25"/><path class="punta" d="M24 1L33 6L24 11Z"/></svg>'
    flujo = ('<div class="flujo">' + (f'<div class="antes-de"><p>Qué {_pron(z)} mueve</p><ul>{li(ca)}</ul></div>{flecha("entra")}' if ca else "") + f'<b>{z["nombre"]}</b>'
             + (f'{flecha("sale")}<div class="despues-de"><p>A quién mueve{"n" if varias else ""}</p><ul>{li(ef)}</ul></div>' if ef else "") + "</div>")
    return z["es"], texto, flujo


def _lugar_en_cien(D):
    v = D.diez
    menos = sum(x < D.crudo for x in v)
    return v, 0 if not menos else 100 if D.crudo > max(x for x in v if x != D.crudo) and v.count(D.crudo) <= 1 else min(99, max(1, round(100 * menos / len(v))))


def escala(D, rango=None):
    """La misma escala que usa `dibujo.regla`, para poner los puntos encima. Una prueba comprueba que coinciden."""
    v = D.diez
    orillas = [dibujo.cuantil(v, .02), dibujo.cuantil(v, .98), D.crudo, D.datos[-1 if D.diario else -2][1], *(rango or [])]
    lo, hi = min(orillas), max(orillas)
    m = (hi - lo or 1) * .04
    return lambda y: (y - lo + m) / (hi - lo + 2 * m) * 100


CAJAS = 40


def alto(D, T):
    """2. ¿Es alto o es bajo?"""
    rango = fichas.FICHAS[D.serie]["rango"]
    v, pc = _lugar_en_cien(D)
    _, palabra = dibujo.regla(D.datos, D.crudo if D.diario else None, rango, D.dec)
    historia = dibujo.lugar(v, D.crudo)
    dato = "las quincenas" if D.q else "los meses"
    p10, p90 = dibujo.cuantil(v, .1), dibujo.cuantil(v, .9)
    texto = []
    if rango:
        texto.append(f"{liga('meta', 'Banxico busca')} que quede entre {rango[0]} y {rango[1]}{N}%." + (f" Frente a su propia historia es {historia}:" if historia != "normal" else " Frente a su propia historia, en cambio, es normal:" if palabra[:2] == "ar" or palabra[:2] == "ab" else " Frente a su propia historia también es normal:"))
    compara = ("es lo más bajo de los últimos diez años" if not pc else "es lo más alto de los últimos diez años" if pc == 100 else f"está por encima de {pc} de cada cien datos de los últimos diez años")
    texto.append((compara if rango else mayus(compara)) + ".")
    texto.append(f"En ocho de cada diez {dato[4:]} estuvo entre {D.n(p10, False)} y {D.n(p90)}." if D.u else f"En ocho de cada diez {dato[4:]} estuvo entre {D.n(p10)} y {D.n(p90)}.")
    if D.id == "desocupacion" and pc <= 30:
        texto.append("En México casi siempre es baja, pues sin un seguro de desempleo pocos pueden dedicarse solo a buscar.")
    X, cajas = escala(D, rango), [0] * CAJAS
    fuera = 0
    for x in v:
        fuera += not 0 <= X(x) <= 100
        cajas[min(CAJAS - 1, max(0, int(X(x) / 100 * CAJAS)))] += 1
    paso = round(min(7, 126 / max(cajas)), 2)
    puntos = "".join(f'<i style="left:{(i + .5) * 100 / CAJAS:.2f}%;height:{n * paso:.1f}px"></i>' for i, n in enumerate(cajas) if n)
    claves = [("franja", f"ocho de cada diez, de {D.n(p10, False)} a {D.n(p90, False)}"), ("antes", f"el dato anterior, {D.n(D.antes, False)}") if not D.diario else ("antes", f"promedio de {t.periodo(D.p)}, {D.n(D.antes, False)}"),
              ("ultimo", f"el último, {D.n(u=False)}")] + ([("corchete", f"rango de Banxico, de {rango[0]} a {rango[1]}")] if rango else [])
    if abs(X(D.datos[-1 if D.diario else -2][1]) - X(D.crudo)) <= 1.2:  # la regla no dibuja la marca si queda debajo del punto
        claves.pop(1)
    dibujada = (f'<div class="puntos" aria-hidden="true" style="--paso:{paso}px;height:{max(cajas) * paso:.0f}px">{puntos}</div>{dibujo.regla(D.datos, D.crudo if D.diario else None, rango, D.dec, ambos=True)[0]}'
                f'<p class="claves">{"".join(f"<span><i class={chr(34)}{c}{chr(34)}></i>{escape(x)}</span>" for c, x in claves)}</p>')
    medida = f"Cada punto es {'una quincena' if D.q else 'un mes'} de los últimos diez años{'. Los más extremos se juntan en la orilla' if fuera else ''}."
    return mayus(palabra) + ".", [" ".join(texto[:2]), *texto[2:]] if rango else texto, _figura(medida, dibujada)


def _dos_anios(D):
    """El camino de dos años si el punto de partida es 100. Con todos los decimales: con las cifras redondeadas se equivoca por una décima."""
    a = D.d.get(t.corre(D.mes, D.ciclo))
    return None if a is None else (100, 100 + a, (100 + a) * (1 + D.crudo / 100))


def _camino(D, medida, dec):
    c = _dos_anios(D)
    if not c:
        return ""
    P = [t.corre(D.mes, 2 * D.ciclo), t.corre(D.mes, D.ciclo), D.mes]
    return _figura(medida, dibujo.lamina([dict(datos=list(zip(P, c)), dec=dec)], anios=99, alto=190, notas=[dict(p=P[1], v=c[1], t=num(c[1], dec))],
                                         dice=f"De 100 en {t.periodo(P[0])} a {num(c[1], dec)} en {t.periodo(P[1])} y {num(c[2], dec)} en {t.periodo(P[2])}."), "camino valle" if c[1] < min(c[0], c[2]) else "camino")


def nivel(D, T):
    """3. ¿Es el nivel o es el cambio?"""
    a = D.hace(D.ciclo)
    if not D.z["anual"]:
        texto = {"tasa-de-banxico": "Dice en cuánto está la tasa, pero no cuánto se movió.", "tasa-de-la-fed": "Dice en cuánto está la tasa, pero no cuánto se movió.", "dolar": "Dice cuánto cuesta un dólar, pero no si subió.",
                 "petroleo": "Dice cuánto cuesta un barril, pero no si subió.", "desocupacion": "Dice cuánta gente busca trabajo, pero no si es más o menos que antes."}[D.id]
        texto = [texto]
        if a is not None:
            if D.v == a:
                texto.append(f"Para ver el cambio hay que compararla con la de hace un año, que era igual, de {D.n()}.")
            elif D.u:
                dif = round(D.v - a, D.dec)
                texto.append(f"Para ver el cambio hay que compararla con otra fecha. Hace un año estaba en {D.n(a)}, así que {'subió' if dif > 0 else 'bajó'} {num(abs(dif), D.dec)} {liga('puntos', 'puntos')}. Se dice puntos y no por ciento porque la cifra ya es un porcentaje.")
            else:
                texto.append(f"Para ver el cambio hay que compararlo y, frente al promedio de {t.periodo(t.corre(D.mes, 12))}, {'no cambió' if not round((D.v / a - 1) * 100, 1) else _cambio((D.v / a - 1) * 100)}.")
        if D.id == "desocupacion":
            texto.append("Puede bajar porque más gente encontró trabajo o porque dejó de buscar.")
        datos = [o for o in D.datos if o[0] >= t.corre(D.mes, 2 * D.ciclo)]
        marca = dict(p=D.diario["fecha"], v=D.crudo) if D.diario else None
        fig = _figura(f"{ {'dolar': 'Pesos por dólar', 'petroleo': 'Dólares por barril'}.get(D.id, 'En %') }, los últimos dos años.{f' La raya marca lo que valía hace un año, {D.n(a, False)}.' if a is not None else ''}", dibujo.lamina([dict(datos=datos, dec=D.dec)], anios=99, alto=190, marca=marca,
                      refs=[dict(v=a)] if a is not None else [], dice=f"De {D.n(a)} hace un año a {D.n()} en {D.cuando}." if a is not None else f"Hoy, {D.n()}."))
        return "Es un nivel.", texto, fig

    if D.id == "inflacion":
        texto = ["Dice qué tan rápido suben los precios, pero no si están altos." + (" Si el número baja sin llegar a cero, siguen subiendo, aunque más despacio." if D.v > 0 else "")]
        m = {p: v for p, v in (T.e["quincenas"] if D.q else dict(T.S["mx_inflacion_mes"]["datos"])).items()}
        h, b = (round(m[p], 2) if p in m else None for p in (D.p, t.corre(D.p, D.ciclo)))
        if None not in (h, b) and ((h - b) * (D.v - D.antes) > 0 or D.v == D.antes):  # la identidad se cumple con las cifras redondeadas
            una, la, el = ("una quincena", "la", "la que entró") if D.q else ("un mes", "el", "el que entró")
            if D.v == D.antes:
                texto.append(f"La cifra anual no cambió, pues {el}, con {num(h)}{N}%, se parece {'a la' if D.q else 'al'} que salió, con {num(b)}{N}%.")
            else:
                texto.append(f"La cifra anual {'subió' if D.v > D.antes else 'bajó'} de {D.n(D.antes, False)} a {D.n()} porque entró {una} con {num(h)}{N}% y salió {la} de hace un año, con {num(b)}{N}%.")
                comun = [m[p] for p in (t.corre(D.p, D.ciclo * k) for k in range(1, 11)) if p in m]
                if abs(D.v - D.antes) >= .1 and len(comun) >= 8:
                    c = round(dibujo.cuantil(comun, .5), 2)
                    raro = f"Lo raro fue {la} de hace un año, así que es {liga('efecto-base')}." if abs(b - c) > abs(h - c) else f"Lo raro es {la} de ahora, así que no es solo {liga('efecto-base')}."
                    texto.append(f"En esas fechas lo común es {num(c)}{N}%. <em>{raro}</em>")
        return "Es un cambio.", texto, _camino(D, "Lo que costaba 100 pesos hace dos años, hace uno y hoy.", 2)

    texto = [{"actividad": "Dice cuánto más se produjo que un año antes, pero no cuánto se produjo en total.", "consumo": "Dice cuánto más se gastó que un año antes, pero no cuánto se gastó en total.", "inversion": "Dice cuánto más se invirtió que un año antes, pero no cuánto se invirtió en total.",
              "fabricas": "Dice cuánto más se fabricó que un año antes, pero no cuánto se fabricó en total.", "industria-de-eua": "Dice cuánto más se produjo que un año antes, pero no cuánto se produjo en total.",
              "salario": "Dice cuánto más compra el pago que un año antes, pero no si es alto o bajo."}[D.id]]
    if D.v < 0:
        texto[0] = texto[0].replace("cuánto más", "cuánto menos")
    c = _dos_anios(D)
    if c:
        suma = round(c[2] - 100, 1)
        total = f"{'arriba' if suma > 0 else 'abajo'} de hace dos años"
        antes = f"Se compara con un año en que {'no hubo cambio' if not a else _cambio(a, 'había subido', 'había caído')}"
        texto.append(f"{antes} y, juntos, los dos años dejan {'el nivel donde estaba' if not suma else f'un nivel {num(abs(suma), 1)}{N}% {total}'}.")
        cuenta_ = abs(a) > .5 and abs(a) >= abs(D.v) / 4
        if a < 0 < D.v and cuenta_:
            texto.append(f"<em>{'Todo el avance es recuperación' if suma <= 0 else 'Una parte del avance es recuperación'}.</em> A eso se le llama {liga('efecto-base')}.")
        elif D.v < 0 < a and cuenta_:
            texto.append(f"<em>{'Una parte de la caída es regreso' if suma < 0 else 'La caída no borra lo ganado'}.</em> A eso se le llama {liga('efecto-base')}.")
    x = T.S.get("mx_igae_indice")
    if D.id == "actividad" and x:
        z = [o for o in x["datos"] if o[0] >= t.corre(D.p, 36)]
        y = dict(map(tuple, z))[t.corre(D.p, 12)]
        fig = _figura(f"El nivel: cuánto se produce, con el promedio de 2018 como {liga('indice', '100')}. La raya marca el de hace un año, {num(y, 1)}.", dibujo.lamina([dict(datos=z, dec=1)], anios=99, alto=190, refs=[dict(v=y)],
                      dice=f"Nivel de la actividad: {num(z[-1][1], 1)} en {t.periodo(z[-1][0])}."))
    else:
        fig = _camino(D, {"consumo": "Lo que se consume, si hace dos años era 100.", "inversion": "Lo que se invierte, si hace dos años era 100.", "salario": "Lo que compra una hora, si hace dos años compraba 100."}.get(D.id, "Lo que se produce, si hace dos años era 100."), 1)
    return "Es un cambio.", texto, fig


def _tendencia(D):
    """El promedio de los últimos k datos, el de los k anteriores y si ese cambio es de los chicos. k son tres meses."""
    V = [v for _, v in D.datos]
    k = D.k
    if len(V) < 40 * k // 3:
        return None
    medias = [sum(V[j - k:j]) / k for j in range(k, len(V) + 1)][-(10 * D.ciclo + k):]
    saltos = [abs(x - y) for x, y in zip(medias[k:], medias)]
    m1, m0 = round(medias[-1], D.dec), round(medias[-1 - k], D.dec)
    chico = m1 == m0 or 100 * sum(x < saltos[-1] for x in saltos) / len(saltos) < 40
    return m1, m0, 0 if chico else 1 if m1 > m0 else -1


def rumbo(D, T):
    """4. ¿Hacia dónde va?"""
    texto, X = [], T.panel.get("expectativas") if T.vivo else None
    if D.id in ("tasa-de-banxico", "tasa-de-la-fed"):
        P = list(D.d)
        q = next((p for a, p in zip(reversed(P[:-1]), reversed(P)) if round(D.d[p], 2) != round(D.d[a], 2)), None)
        corta = "No se ha movido."
        if q:
            a = round(D.d[P[P.index(q) - 1]], 2)
            sube = D.d[q] > a
            nueva = q == P[-1]
            corta = f"{'Acaba de subir' if sube else 'Acaba de bajar'}." if nueva else f"Sin cambios desde {t.periodo(q)}."
            texto.append(f"{'Ese mes' if not nueva else f'En {t.periodo(q)}'} pasó de {num(a)} a {num(D.d[q])}{N}%.")
        i = D.ciclo
        if (a := D.hace(i)) is not None and a != D.v:
            texto.append(f"Hace un año estaba en {D.n(a)}.")
        if D.id == "tasa-de-banxico" and X and X.get("tasa"):
            fin_ = f"{int(T.dia[:4]) + 1}-Q4"
            esperada = dict(map(tuple, X["tasa"])).get(fin_)
            if esperada is not None:
                texto.append(f"Los especialistas que {liga('encuesta', 'encuesta Banxico')} la ven en {num(esperada)}{N}% al cierre de {fin_[:4]}.")
    elif D.diario:
        r = t.corre(D.p, 2)
        if r not in D.d:
            return None
        a, saltos = round(D.d[r], D.dec), []
        V = [v for _, v in D.datos][-123:]
        saltos = [abs(y / x - 1) for x, y in zip(V, V[3:])]
        ch = (D.v / a - 1) * 100
        chico = not round(ch, 1) or 100 * sum(s < abs(ch) / 100 for s in saltos) / len(saltos) < 40
        corta = "Casi no se mueve." if chico else "Hacia arriba." if ch > 0 else "Hacia abajo."
        texto.append(f"Promedió {D.n(a)} {'pesos' if D.id == 'dolar' else 'dólares'} en {t.periodo(r)} y {D.n(D.antes)} en {t.periodo(D.p)}. El {t.periodo(D.diario['fecha'])} estaba en {D.n()}.")
        cierre = f"{int(T.dia[:4]) + 1}"
        f = next((x for x in (X or {}).get("filas", []) if x["nombre"] == f"Dólar al cierre de {cierre}"), None)
        if D.id == "dolar" and f:
            texto.append(f"Los especialistas que {liga('encuesta', 'encuesta Banxico')} lo ven en {num(f['valor'])} pesos al cierre de {cierre}.")
        texto.append("<em>Como cambia todos los días, puede dar la vuelta sin aviso.</em>")
    else:
        x = _tendencia(D)
        if not x:
            return None
        m1, m0, va = x
        if not va:
            corta = "Sin un rumbo claro."
        elif D.id == "inflacion":
            corta = ("Los precios suben más rápido." if va > 0 else "Los precios suben más despacio.") if m1 > 0 else "Los precios bajan." if m1 < 0 else "Los precios ya no cambian."
        elif not D.z["anual"]:
            corta = "Hacia arriba." if va > 0 else "Hacia abajo."
        elif not m1:
            corta = "Dejó de caer." if va > 0 else "Dejó de crecer."
        else:
            corta = "Crece más rápido." if va > 0 and m1 > 0 else "Crece más despacio." if va < 0 and m1 > 0 else "Cae menos que antes." if va > 0 else "Cae."
        k = {3: "los últimos tres meses", 6: "las últimas seis quincenas"}[D.k]
        texto.append(f"En promedio, {k} dan {D.n(m1)}; {'las seis' if D.q else 'los tres'} anteriores, {D.n(m0)}. Se comparan promedios porque un solo dato no hace tendencia.")
        s = T.S.get("mx_subyacente_q" if D.q else "mx_subyacente")
        if D.id == "inflacion" and s and s["datos"][-1][0] == D.p:
            texto.append(f"La {liga('subyacente', 'subyacente')}, que quita lo que más brinca, está en {num(s['datos'][-1][1])}{N}%.")
        y = T.S.get("mx_esperada_12m")
        if D.id == "inflacion" and y and T.vivo:
            texto.append(f"Los especialistas que {liga('encuesta', 'encuesta Banxico')} esperan {num(y['datos'][-1][1])}{N}% dentro de un año.")
        f = next((x for x in (X or {}).get("filas", []) if x["nombre"] == f"PIB de {int(T.dia[:4]) + 1}"), None)
        if D.id == "actividad" and f:
            texto.append(f"Los especialistas que {liga('encuesta', 'encuesta Banxico')} esperan que el {liga('pib')} {'crezca' if f['valor'] >= 0 else 'caiga'} {num(abs(f['valor']), 1)}{N}% en {int(T.dia[:4]) + 1}.")
    sale = T.siguiente(D.z["sale"])
    if sale:
        que = "La siguiente decisión es" if D.id.startswith("tasa") else "El siguiente dato sale"
        texto.append(f"{que} el {t.periodo(sale)}.")
    rango = fichas.FICHAS[D.serie]["rango"]
    opciones = dict(banda=rango, nombre=f"Rango de Banxico, de {rango[0]} a {rango[1]} %") if rango else dict(refs=[dict(v=0, t="")]) if min(v for _, v in D.datos) < 0 else {}
    if D.diario:
        opciones["marca"] = dict(p=D.diario["fecha"], v=D.crudo)
    s = D.s | dict(nombre=D.z["nombre"], dec=D.dec)
    medida = f"{ {'dolar': 'Pesos por dólar', 'petroleo': 'Dólares por barril', 'inflacion': 'Inflación anual en %', 'desocupacion': 'En %', 'tasa-de-banxico': 'En %, al cierre de cada mes', 'tasa-de-la-fed': 'En %, al cierre de cada mes'}.get(D.id, 'Cambio en un año, en %') }{', promedio de cada mes y último día' if D.diario else ''}."
    fig = _figura(medida, sitio.grafica([s], f"{D.z['nombre']}: {D.n()} en {D.cuando}.", alto=220, anios=5, rangos=True, **opciones))
    return corta, texto, fig


def cuenta(renglones, dec, dice):
    """Tres cifras en barras sobre la misma escala: la nominal, la de los precios y lo que queda. La que es el dato de la página va en verde."""
    lo, hi = min(0, *(v for _, v, _ in renglones)), max(0, *(v for _, v, _ in renglones))
    X = lambda v: (v - lo) / (hi - lo or 1) * 100
    return (f'<div class="cuenta" role="img" aria-label="{escape(dice)}">' + "".join(
        f'<div class="{"es" if hoy else ""}"><span>{escape(n)}</span><i><u style="left:{X(min(0, v)):.1f}%;width:{X(max(0, v)) - X(min(0, v)):.1f}%"></u></i><b>{num(v, dec)}{N}%</b></div>' for n, v, hoy in renglones) + "</div>")


def _salario(T):
    """El último salario en las fábricas: (mes, nominal, precios, real), o None si falta algo."""
    S = T.S
    if not {"mx_salario_nominal", "mx_salario_real", "mx_inflacion"} <= set(S):
        return None
    r, w, i = (dict(map(tuple, S[k]["datos"])) for k in ("mx_salario_real", "mx_salario_nominal", "mx_inflacion"))
    p = max((p for p in r if p in w and p in i), default=None)
    return p and (p, round(w[p], 1), round(i[p], 1), round(r[p], 1))


def _cuenta_salario(T, hoy=False):
    x = _salario(T)
    if not x:
        return "", ""
    p, w, i, r = x
    verbo = lambda v: "no cambió" if not v else _cambio(v)
    frase = f"En {t.periodo(p)} el pago por hora en las fábricas {verbo(w)} en un año y los precios {'no cambiaron' if not i else _cambio(i, 'subieron', 'bajaron')}, así que compró {'lo mismo' if not r else f'{num(abs(r), 1)}{N}% ' + ('más' if r > 0 else 'menos')}."
    return frase, _figura("Cambio en un año. No es una resta exacta, pues el aumento también se gasta a precios nuevos.", cuenta([("Lo que dice el recibo", w, False), ("El alza de precios", i, False), ("Lo que compra", r, hoy)], 1, frase))


PANADERIA = ('<div class="ejemplo-corto"><p class="medida">Por ejemplo</p><p>Una panadería vende 100 panes a 10 pesos y cobra 1,000. Al año siguiente vende los mismos 100 panes a 11 pesos y cobra 1,100.</p>'
             '<p>En términos nominales creció 10 %, aunque en términos reales no creció, pues son los mismos panes.</p></div>')


def real(D, T):
    """5. ¿Es nominal o es real?"""
    frase, fig = _cuenta_salario(T, D.id == "salario")
    if D.id == "inflacion":
        return "Es la vara que separa lo nominal de lo real.", [f"{liga('nominal', 'Nominal')} es lo que dice el recibo y real, lo que alcanza a comprar. Así, un sueldo que en el año sube menos de {D.n()} compra menos que antes." if D.v > 0 else f"{liga('nominal', 'Nominal')} es lo que dice el recibo y real, lo que alcanza a comprar.", frase], fig
    if D.id == "salario":
        return "Es real.", [f"Ya se le quitó el alza de precios, así que dice lo que el pago alcanza a comprar. {frase}"], fig
    if D.id == "desocupacion":
        return "Ninguna de las dos cosas.", [f"Cuenta personas y no pesos. La diferencia entre lo {liga('nominal', 'nominal y lo real')} importa, en cambio, en lo que ganan quienes sí trabajan. {frase}"], fig
    if D.id == "tasa-de-banxico":
        y = T.S.get("mx_esperada_12m")
        texto = ["Para saber cuánto pesa hay que quitarle la inflación."]
        fig = ""
        if y:
            i = round(y["datos"][-1][1], 2)
            r = round(D.v - i, 2)
            texto.append(f"Los especialistas esperan {num(i)}{N}% en un año, por lo que la {liga('tasa-real')} es de {num(r)}{N}%.")
            x = decisiones.neutral(T.dia)
            if x:
                texto.append(f"<em>{'Queda arriba' if r > x['a'] else 'Queda abajo' if r < x['de'] else 'Queda dentro'} del rango {liga('neutral', 'neutral')}, de {x['de']} a {x['a']}{N}%, así que {'frena a la economía' if r > x['a'] else 'empuja a la economía' if r < x['de'] else 'ni frena ni empuja a la economía con claridad'}.</em>")
            fig = _figura("La tasa, la inflación que se espera a un año y la resta.", cuenta([("Tasa de Banxico", D.v, True), ("Inflación esperada", i, False), ("Tasa real", r, False)], 2, f"Tasa de {D.n()} menos inflación esperada de {num(i)} %: tasa real de {num(r)} %."))
        return "Es nominal.", texto, fig
    us = T.S.get("us_inflacion")
    if D.id == "tasa-de-la-fed":
        texto, fig = ["Para saber cuánto pesa hay que quitarle la inflación de Estados Unidos."], ""
        if us:
            p, i = us["datos"][-1][0], round(us["datos"][-1][1], 2)
            r = round(D.v - i, 2)
            texto.append(f"En {t.periodo(p)} los precios de allá {_cambio(i, 'subían', 'bajaban', dec=2)} al año. Al descontarlos, la tasa queda en {num(r)}{N}%.")
            fig = _figura("La tasa, la inflación de Estados Unidos y la resta.", cuenta([("Tasa de la Fed", D.v, True), ("Inflación de allá", i, False), ("Lo que queda", r, False)], 2, f"Tasa de {D.n()} menos inflación de {num(i)} %: quedan {num(r)} %."))
        return "Es nominal.", texto, fig
    if D.id == "dolar":
        mx, texto, fig = T.S.get("mx_inflacion"), ["Para saber si México se encareció frente a Estados Unidos hay que descontar lo que subieron los precios en los dos países."], ""
        if us and mx:
            a, b = (dict(map(tuple, s["datos"])) for s in (mx, us))
            p = max((p for p in a if p in b and p in D.d and t.corre(p, 12) in D.d), default=None)
            if p:
                x, y, z = round((D.d[p] / D.d[t.corre(p, 12)] - 1) * 100, 1), round(a[p], 1), round(b[p], 1)
                texto.append(f"En {t.periodo(p)} subieron casi lo mismo, así que <em>casi todo el cambio del dólar en ese año es real</em>." if abs(y - z) < .25 * abs(x) else f"En {t.periodo(p)}, los de aquí {_cambio(y, 'subían', 'bajaban')} al año y los de allá, {num(z, 1)}{N}%.")
                fig = _figura(f"Cambio en un año, {t.periodo(p)}. El dólar, en promedio del mes.", cuenta([("El dólar", x, False), ("Precios en México", y, False), ("Precios en Estados Unidos", z, False)], 1, f"El dólar cambió {num(x, 1)} %, los precios en México {num(y, 1)} % y en Estados Unidos {num(z, 1)} %."))
        return "Es nominal.", texto, fig
    if D.id == "petroleo":
        return "Es nominal, y en dólares.", ["No descuenta la inflación, así que un barril de 80 dólares hoy compra menos que uno de 80 hace diez años. Además, en pesos cambia con el dólar, por lo que puede encarecerse aquí aunque afuera no se mueva."], PANADERIA
    return "Es real.", [f"Ya se le quitó el alza de precios, así que lo que cambia es la cantidad de cosas y no lo que cuestan. Un dato {liga('nominal', 'nominal')}, en cambio, mezcla las dos."], PANADERIA


PREGUNTAS = [("¿Dónde encaja?", encaja), ("¿Es alto o es bajo?", alto), ("¿Es el nivel o es el cambio?", nivel), ("¿Hacia dónde va?", rumbo), ("¿Es nominal o es real?", real)]


def responde(D, T):
    """Las cinco respuestas. Si a una le falta un dato, esa no sale y las demás siguen."""
    r = []
    for q, f in PREGUNTAS:
        try:
            x = f(D, T)
        except (AttributeError, IndexError, KeyError, TypeError, ValueError, ZeroDivisionError):
            x = None
        r.append((q, x))
    return r


# ---------------------------------------------------------------- 5. el mapa
# Ancho y alto del mapa, caja de cada pieza y distancia entre ellas. Los dos mapas son el mismo con otro acomodo.
GRANDE = dict(clave="lugar", w=1044, h=458, bw=176, bh=80, dx=289, dy=126)
CHICO = dict(clave="chico", w=344, h=492, bw=98, bh=76, dx=123, dy=104)


def _centro(id, m):
    c, r = PIEZAS[id][m["clave"]]
    return m["bw"] / 2 + c * m["dx"], m["bh"] / 2 + r * m["dy"]


def flecha(a, b, m):
    """De la orilla de una pieza a la orilla de otra, con su punta."""
    (x0, y0), (x1, y1) = _centro(a, m), _centro(b, m)
    dx, dy = x1 - x0, y1 - y0
    k = min((m["bw"] / 2 + 5) / abs(dx or 1e-6), (m["bh"] / 2 + 5) / abs(dy or 1e-6))
    x0, y0, x1, y1 = x0 + dx * k, y0 + dy * k, x1 - dx * k, y1 - dy * k
    largo = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / largo, (y1 - y0) / largo
    bx, by = x1 - ux * 9, y1 - uy * 9
    return x0, y0, bx, by, f"M{x1:.1f} {y1:.1f}L{bx - uy * 5:.1f} {by + ux * 5:.1f}L{bx + uy * 5:.1f} {by - ux * 5:.1f}Z"


def _lado(a, b, id):
    return " sale" if a == id else " entra" if b == id else ""


def _trazos(T, id, m, clase):
    s = f'<svg class="{clase}" viewBox="0 0 {m["w"]} {m["h"]}" aria-hidden="true">'
    for a, b, _ in sorted(FLECHAS, key=lambda f: id in f[:2]):  # las de la pieza elegida, encima
        if a in T.piezas and b in T.piezas:
            x0, y0, x1, y1, punta = flecha(a, b, m)
            s += f'<g class="f{_lado(a, b, id)}" data-a="{a}" data-b="{b}"><path class="tallo" d="M{x0:.1f} {y0:.1f}L{x1:.1f} {y1:.1f}"/><path class="punta" d="{punta}"/></g>'
    return s + "</svg>"


def _nodo(T, k, id):
    D, z = T.piezas[k], PIEZAS[k]
    a = D.hace(D.ciclo)
    lugar = ";".join(f"--{eje}{p}:{v:.3f}%" for p, m in (("", GRANDE), ("c", CHICO)) for eje, v in zip("xy", ((_centro(k, m)[0] - m["bw"] / 2) / m["w"] * 100, (_centro(k, m)[1] - m["bh"] / 2) / m["h"] * 100)))
    lado = "elegida" if k == id else next((x for x in (_lado(a_, b_, id).strip() for a_, b_, _ in FLECHAS if k in (a_, b_) and id in (a_, b_)) if x), "")
    lado = {"sale": "efecto", "entra": "causa"}.get(lado, lado)
    return (f'<a href="/aprender/{k}#mapa" data-n="{k}" class="{lado}" style="{lugar}"{" aria-current=" + chr(34) + "true" + chr(34) if k == id else ""}><span>{z["nombre"]}</span><b>{D.n()}</b>'
            + (f'<small><i>hace un año</i><i>antes</i> {D.n(a, False)}</small>' if a is not None else "") + "</a>")


def _ficha(T, k, id):
    z, D, ca, ef = PIEZAS[k], T.piezas[k], T.causas(k), T.efectos(k)
    li = lambda xs: "".join(f'<li><a href="/aprender/{b}#mapa" data-ir="{b}">{PIEZAS[b]["nombre"]}</a>. {escape(x)}</li>' for b, x in xs)
    unidad = {"dolar": " pesos", "petroleo": " dólares por barril"}.get(k, " en un año" if z["anual"] else "")
    entra = f"<ul>{li(ca)}</ul>" if ca else f"<p>En este mapa llega de fuera, pues México {_pron(z)} recibe pero no {_pron(z)} decide.</p>"
    return (f'<div class="ficha" data-f="{k}"{"" if k == id else " hidden"}><div><h3>Qué mueve {_al(z["texto"])}</h3>{entra}</div>'
            f'<div class="medio"><h3>{z["nombre"]}</h3><p>{z["es"]}</p><p>{D.n()}{unidad}, {D.cuando}.</p><p><a href="/aprender/{k}">Sus cinco preguntas</a></p></div>'
            f'<div><h3>A quién mueve{"n" if _pron(z) == "las" else ""} {z["texto"]}</h3><ul>{li(ef)}</ul></div></div>')


def mapa(T, id):
    clave = lambda c, x: f'<span><svg class="flecha {c}" viewBox="0 0 34 12" aria-hidden="true"><path class="tallo" d="M1 6H25"/><path class="punta" d="M24 1L33 6L24 11Z"/></svg>{x}</span>'
    return (f'<section id="mapa"><h2>Cómo se conecta la economía</h2><p class="ayuda">Ningún dato se mueve solo. Elige una pieza para ver qué la mueve y a quién mueve; en cada una va el último dato y, en chico, el de un año antes.</p>'
            f'<div class="leyenda">{clave("entra", "llega a la pieza elegida: qué la mueve")}{clave("sale", "sale de ella: a quién mueve")}</div>'
            f'<div class="circuito" data-orden="{" ".join(k for k in ORDEN if k in T.piezas)}">{_trazos(T, id, GRANDE, "mapa-grande")}{_trazos(T, id, CHICO, "mapa-chico")}{"".join(_nodo(T, k, id) for k in ORDEN if k in T.piezas)}</div>'
            f'<div class="fichas" aria-live="polite">{"".join(_ficha(T, k, id) for k in ORDEN if k in T.piezas)}</div>'
            '<p class="ayuda">Son relaciones típicas y cada una tarda distinto, aunque no siempre se cumplen. En 2020 y 2021, por ejemplo, varias se rompieron a la vez.</p></section>')


# ---------------------------------------------------------------- 6. las páginas
def pagina(panel, id=None, corte=None):
    """Sin `id`, el dato que encabeza la Carta de hoy y el glosario."""
    T = Todo(panel, corte)
    propia, id = bool(id), id or T.hoy
    ruta = f"/aprender/{id}" if propia else "/aprender"
    if id not in T.piezas:
        return sitio.marco(ruta, "Cómo leer un dato", "Cinco preguntas para entender cualquier dato económico.", '<h1>Cómo leer un dato</h1><p class="entrada">Este dato no está disponible en este momento. '
                           'Puedes ver <a href="/aprender">el de hoy</a> o <a href="/aprender/ejemplos">los ejemplos</a>.</p>' + ("" if propia else glosario.seccion(T.ultimo)), panel, hojas=["aprender"])
    D, z = T.piezas[id], PIEZAS[id]
    filas = "".join(f'<section class="pregunta" id="pregunta-{n}"><div class="dice"><h2>{q}</h2><p><b>{r[0]}</b> {" ".join(x for x in r[1] if x)}</p></div>{f"<div class={chr(34)}muestra{chr(34)}>{r[2]}</div>" if r[2] else ""}</section>'
                    for n, (q, r) in enumerate(responde(D, T), 1) if r)
    h1, entrada = titulo(D), en_pesos(D, T)
    f = fichas.clase(D.serie)
    if D.diario:  # el dato es de un día; el promedio es el de los meses de la gráfica
        f = f.replace(", promedio del mes", "")
    que = f'{"" if propia else "El dato de hoy. "}{mayus(D.cuando)}. {escape(f)}{" " if f else ""}{escape(D.s["fuente"])}.'
    cierre = (f'<p class="sigue">Sigue con <a href="{z["tema"]}">su tema</a>, <a href="/serie/{D.serie}">su historia completa</a> o <a href="/aprender/ejemplos">cuatro ejemplos para practicar</a>.</p>')
    return sitio.marco(ruta, h1, entrada, f'''<p class="fecha">{que}</p>
<h1>{h1}</h1>
<p class="entrada">{entrada}</p>
<p class="ayuda salto">Más abajo, <a href="#mapa">cómo se conecta la economía</a>{"" if propia else ' y <a href="#palabras">las palabras del sitio</a>'}.</p>
<div class="preguntas">{filas}</div>
{cierre}
{mapa(T, id)}
{'<p class="sigue"><a href="/aprender">El dato de hoy y las palabras del sitio</a></p>' if propia else glosario.seccion(T.ultimo)}''', panel, hojas=["aprender"], guion="aprender")


# ---------------------------------------------------------------- 7. los ejemplos
TERMO = [("mx_inflacion", "Inflación", 2), ("mx_subyacente", "Inflación subyacente", 2), ("mx_tasa_objetivo", "Tasa de Banxico", 2), ("mx_tasa_real_ex", "Tasa real", 2), ("mx_igae", "Actividad económica", 1),
         ("mx_consumo", "Consumo", 1), ("mx_inversion", "Inversión", 1), ("mx_desempleo", "Desocupación", 1), ("mx_confianza", "Confianza del consumidor", 1)]
NUMERO = "Ninguno Uno Dos Tres Cuatro Cinco Seis Siete Ocho Nueve".split()


def _termometro(T):
    filas, raros, n = "", 0, 0
    for id, nombre, dec in TERMO:
        s = T.S.get(id) or T.S.get("mx_tasa_real" if id == "mx_tasa_real_ex" else id)
        if not s or len(s["datos"]) < 60:
            continue
        d, u = s["datos"], f"{N}%" if s["unidad"].startswith("%") else ""
        v = [x for p, x in d if p > str(int(d[-1][0][:4]) - 10) + d[-1][0][4:]]
        rango, x = fichas.FICHAS[s["id"]]["rango"], d[-1][1]
        dibujada, _ = dibujo.regla(d, None, rango, dec, ambos=True)
        palabra, q = dibujo.lugar(v, x), lambda y: num(dibujo.cuantil(v, y), 1)
        n, raros = n + 1, raros + palabra.startswith("inusual")
        filas += (f'<div class="renglon"><h3><a href="/serie/{s["id"]}">{nombre}</a><small>{mayus(t.periodo(d[-1][0]))}</small></h3><b>{num(x, dec)}{u}</b>{dibujada}'
                  f'<span class="lugar"><b>{mayus(palabra)}.</b> Supera a {round(100 * sum(y < x for y in v) / len(v))} de cada cien meses. Lo común: de {q(.1)} a {q(.9)}; a la mitad, {q(.5)}.</span></div>')
    if not n:
        return ""
    tit = f"{NUMERO[raros]} de estos {NUMERO[n].lower()} indicadores {'está' if raros < 2 else 'están'} en un nivel poco común"
    return (f'<section id="alto"><h2>{tit}</h2><p class="ayuda">¿Es alto o es bajo? Un número solo no lo dice, por lo que hay que ponerlo junto a sus últimos diez años. La franja señala dónde cayeron ocho de cada diez meses; '
            f'la raya gruesa es el dato anterior y el punto, el último. Un indicador es poco común cuando queda fuera de la franja. En los dos de precios, el corchete es el {liga("meta")}.</p><div class="renglones termo">{filas}</div></section>')


def salto(T):
    """(título, salto anual de mayo de 2021, fuente): la economía «creció» mucho y seguía peor que antes. Si una revisión lo cambia, el título deja de decirlo."""
    s = T.S["mx_igae_indice"]
    d = dict(map(tuple, s["datos"]))
    falta, sube = (d["2021-05"] / d["2020-02"] - 1) * 100, (d["2021-05"] / d["2020-05"] - 1) * 100
    return (f"En mayo de 2021 la economía creció {num(sube, 1)}{N}% y seguía peor que antes de la pandemia" if round(falta, 1) < 0 < sube else "Cuatro ejemplos para no leer mal un dato"), sube, s["fuente"]


def _lentes(T):
    """La misma serie en nivel, mes a mes y contra un año antes: en la pandemia y en los últimos seis años."""
    s, (h1, sube, _) = T.S["mx_igae_indice"], salto(T)
    d = dict(map(tuple, s["datos"]))
    men, an = t.variacion(d, 1), t.variacion(d, 12)
    falta = (d["2021-05"] / d["2020-02"] - 1) * 100
    abajo = round(falta, 1) < 0
    u, peor = s["datos"][-1], min((v, p) for p, v in men.items() if "2019" <= p < "2023")
    arriba = round(u[1] - 100, 1)

    def tres(de, a, partes, letreros=(None, None, None), clase=""):
        r = ""
        for datos, uni, (tit, medida, texto), letrero in zip((d, men, an), ("índice", "%", "%"), partes, letreros):
            x, dec = [[p, round(v, 4)] for p, v in datos.items() if de <= p <= a], 1
            opciones = {} if uni == "índice" else dict(refs=[dict(v=0, t="")])
            if letrero:
                opciones["notas"] = [dict(p=letrero, v=datos[letrero], t=t.periodo(letrero))]
            r += (f'<figure class="lamina"><h3>{tit}</h3><p class="medida">{medida}</p>{sitio.grafica([dict(id=s["id"], nombre=medida, unidad=uni, dec=dec, frec="M", datos=x)], f"{medida} Termina en {num(x[-1][1], dec)}.", alto=210, **opciones)}<p class="pie-de">{texto}</p></figure>')
        return f'<div class="tres{clase}">{r}</div>'
    pandemia = tres("2019-01", "2022-12", [
        (f"El nivel: en mayo de 2021 todavía faltaba {num(abs(falta), 1)}{N}%" if abajo else "El nivel: en mayo de 2021 ya se había recuperado", "Actividad económica, 2018 = 100.",
         "Dice cuánto se produce, así que aquí se ve el tamaño del golpe y cuándo se recuperó lo perdido."),
        (f"Mes a mes: la peor caída fue de {num(abs(peor[0]), 1)}{N}%", "Cambio en un mes, en %.", f"Fue en {t.periodo(peor[1])}. Es la lectura más rápida, aunque también la que más brinca, por lo que hacen falta tres o cuatro meses para creerle a un giro."),
        (f"Contra un año antes: {_cambio(sube)} en mayo de 2021", "Cambio en un año, en %.",
         f"Es la que usan las noticias, si bien puede engañar, pues el salto venía de compararse con un año hundido. A eso se le llama {liga('efecto-base')}.")],
        ("2021-05", None, "2021-05"), " pasada")
    hoy = tres(t.corre(u[0], 72), u[0], [
        (f"El nivel: hoy está en {num(u[1], 1)}", "Actividad económica, 2018 = 100.", f"La economía produce {'lo mismo' if not arriba else f'{num(abs(arriba), 1)}{N}% ' + ('más' if arriba > 0 else 'menos')} que en 2018."),
        (f"Mes a mes: {'no cambió' if not round(men[u[0]], 1) else _cambio(men[u[0]])} en {t.periodo(u[0])}", "Cambio en un mes, en %.", "Un solo mes no basta para hablar de una tendencia."),
        (f"Contra un año antes: {'no cambió' if not round(an[u[0]], 1) else _cambio(an[u[0]])}", "Cambio en un año, en %.", f"En {t.periodo(u[0])}, sin contar el alza de precios.")])
    return h1, (f'<section id="nivel"><h2>La misma serie cuenta tres historias</h2><p class="ayuda">¿Es el nivel o es el cambio? Las tres gráficas salen de los mismos números, el {liga("igae")} de 2019 a 2022.</p>{pandemia}'
                f'<details><summary>Las mismas tres lecturas en los últimos seis años</summary>{hoy}</details><p class="fuente">Dato {liga("desestacionalizado", "desestacionalizado")}, descontada la inflación. {escape(s["fuente"])}.</p></section>')


# el reloj: ancho y alto del dibujo, y el margen de cada lado
RW, RH, RX, RY = 520, 400, 18, 48
FASES = {(True, True): ("Expansión", "está por encima de su tendencia y se sigue alejando"), (True, False): ("Desaceleración", "está por encima de su tendencia, pero pierde fuerza"),
         (False, False): ("Caída", "está por debajo de su tendencia y sigue bajando"), (False, True): ("Recuperación", "está por debajo de su tendencia, pero ya mejora")}


def _reloj(T):
    """Dónde está la economía frente a su tendencia y si mejora. Los puntos salen ya calculados; web/js/aprender.js solo mueve el cursor."""
    s = T.S["mx_adelantado"]
    d = dict(map(tuple, s["datos"]))
    P = [(p, v - 100, v - d[t.corre(p, 3)]) for p, v in d.items() if p >= "2006" and t.corre(p, 3) in d]
    mx, my = (max(abs(o[i]) for o in P) for i in (1, 2))
    r = lambda v: math.copysign(math.sqrt(abs(v)), v)  # la raíz deja ver los ciclos comunes junto a la pandemia
    X, Y = lambda v: round(RW / 2 + r(v) / math.sqrt(mx) * (RW / 2 - RX), 1), lambda v: round(RH / 2 - r(v) / math.sqrt(my) * (RH / 2 - RY), 1)
    puntos = [[X(a), Y(b), mayus(t.periodo(p)), *FASES[a >= 0, b >= 0], p] for p, a, b in P]
    u, cola = puntos[-1], puntos[-13:]
    letras = "".join(f'<text x="{RW - 12 if x else 12}" y="{RH - 12 if y else 24}" text-anchor="{"end" if x else "start"}"{" class=" + chr(34) + "v" + chr(34) if n == u[3] else ""}>{n}</text>' for x, y, n in ((1, 0, "Expansión"), (1, 1, "Desaceleración"), (0, 1, "Caída"), (0, 0, "Recuperación")))
    saltos = [("2009-01", "Crisis de 2009"), ("2020-05", "Pandemia"), (u[5], "Hoy")]
    return f'''<section id="rumbo"><h2>La economía {u[4]}</h2>
<p class="ayuda">¿Hacia dónde va? La economía da vueltas alrededor de su {liga("tendencia", "tendencia")}. En el dibujo, a la derecha está por encima de ella y arriba está mejorando.</p>
<div class="reloj"><svg viewBox="0 0 {RW} {RH}" role="img" aria-label="{u[2]}: {u[3].lower()}.">
<rect class="zona" x="{RW / 2 if P[-1][1] >= 0 else 0}" y="{0 if P[-1][2] >= 0 else RH / 2}" width="{RW / 2}" height="{RH / 2}"/><path class="cruz" d="M{RW / 2} 0V{RH}M0 {RH / 2}H{RW}"/>{letras}
<path class="cola" d="M{"L".join(f"{x[0]} {x[1]}" for x in cola)}"/><circle class="hoy" cx="{u[0]}" cy="{u[1]}" r="8"/></svg>
<div><p class="fase"><b>{u[2]}: {u[3].lower()}.</b> La economía {u[4]}.</p>
<div class="mando" hidden><label for="mes">Mueve la barra para viajar en el tiempo</label><input type="range" id="mes" min="0" max="{len(puntos) - 1}" value="{len(puntos) - 1}" step="1">
<div class="controles"><button class="boton" data-anda>Reproducir desde 2006</button>{"".join(f'<button class="boton" data-mes="{p}">{n}</button>' for p, n in saltos)}</div></div>
<p class="fuente">La línea gris son los doce meses anteriores. Usa el {liga("adelantado")} de la OCDE y su cambio en tres meses. La escala está comprimida para que quepan las crisis, y los últimos meses se revisan. «Caída» se refiere a la tendencia, por lo que no siempre es una {liga("recesion", "recesión")}.</p></div>
<script type="application/json">{sitio.json_seguro(puntos)}</script></div></section>'''


def _nominal(T):
    S, x = T.S, _salario(T)
    if not x:
        return ""
    p, w, i, r = x
    tit = f"El salario {'le ganó a' if r > 0 else 'perdió contra' if r < 0 else 'empató con'} los precios en {t.periodo(p)}"
    texto = _cuenta_salario(T)[0]
    nombres = ["Pago por hora en las fábricas", "Precios"]
    series = [S["mx_salario_nominal"] | dict(dec=1), S["mx_inflacion"] | dict(dec=1)]
    return (f'<section id="real"><h2>{tit}</h2><p class="ayuda">¿Es {liga("nominal", "nominal o real")}? Un aumento solo cuenta si le gana a los precios, así que cuando la línea punteada va por encima el salario pierde aunque suba.</p>'
            f'<p class="medida">Cambio en un año, en %.</p>{sitio.grafica(series, texto, corto=nombres, alto=300, anios=10, rangos=True)}<p class="pie-de">{texto}</p>'
            f'<p class="fuente">El salto de 2021 y 2022 coincide con la reforma de subcontratación, que pasó trabajadores a la nómina de las empresas, por lo que parte de esa alza puede ser de registro y no de pago. {escape(series[0]["fuente"])}, e {escape(series[1]["fuente"])}.</p></section>')


def ejemplos(panel, corte=None):
    T, h1, partes = Todo(panel, corte), "Cuatro ejemplos para no leer mal un dato", []
    for f in (_lentes, _termometro, _reloj, _nominal):
        try:
            x = f(T)
        except (KeyError, IndexError, ValueError, ZeroDivisionError):  # sin su serie, ese ejemplo no sale
            continue
        if f is _lentes:
            h1, x = x
        partes.append(x)
    entrada = "Cuatro casos reales para practicar las preguntas, pues en cada uno de ellos es fácil leer mal la cifra."
    return sitio.marco("/aprender/ejemplos", h1, entrada, f'<p class="fecha">Aprender, ejemplos</p>\n<h1>{h1}</h1>\n<p class="entrada">{entrada}</p>\n{"".join(partes)}\n'
                       '<p class="sigue"><a href="/aprender">Las cinco preguntas con el dato de hoy</a></p>', panel, hojas=["aprender"], guion="aprender")


def _pieza(id):
    return lambda panel: pagina(panel, id)


RUTAS = {"/aprender": pagina, "/aprender/ejemplos": ejemplos} | {f"/aprender/{k}": _pieza(k) for k in PIEZAS}
