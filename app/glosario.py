"""Las palabras técnicas del sitio, cada una con su definición, un ejemplo y un enlace que no cambia: /aprender#subyacente.

Cualquier página las enlaza así, y si la palabra no existe falla la prueba y no la página en línea:

    glosario.liga("subyacente")                        <a href="/aprender#subyacente">inflación subyacente</a>
    glosario.liga("subyacente", "La subyacente")       con otro texto

El ejemplo va en pesos, o en personas si la palabra no trata de dinero. Los que usan una cifra del día la leen del panel con `D`, un diccionario
{serie: último valor}; si ese dato falta, sale el ejemplo fijo. Los demás son cuentas inventadas para explicar y se comprueban en tests/test_aprender.py.
"""
from html import escape

from app.dibujo import num

N = "\u00a0"  # espacio que no se corta


def P(termino, define, ejemplo, vivo=None, alias=(), dentro=None):
    """`dentro` es la palabra como se escribe en medio de una oración; `alias`, otros enlaces que llegan aquí."""
    return dict(termino=termino, define=define, ejemplo=ejemplo, vivo=vivo, alias=alias, dentro=dentro or termino[0].lower() + termino[1:])


def pesos(v):
    """Pesos con centavos solo si hacen falta: 1,047 o 62.50."""
    return num(v, 0 if abs(v - round(v)) < .005 else 2)


GRUPOS = [
    ("Cómo se mide", {
        "nominal": P("Nominal y real", "Lo nominal es lo que dice el recibo, mientras que lo real es lo que ese dinero alcanza a comprar una vez que se descuenta el alza de precios.",
                     "Un sueldo pasa de 10,000 a 10,500 pesos y los precios suben 5 %. En términos nominales subió 5 %, aunque en términos reales quedó igual.", alias=("real",)),
        "indice": P("Índice", "Un número que compara todo con una fecha que vale 100.", "Si una canasta costaba 200 pesos en la fecha base y hoy cuesta 280, su índice es 140, es decir, subió 40 %."),
        "variacion-anual": P("Variación anual", "Cuánto cambió algo frente al mismo periodo de un año antes.", "El kilo que costaba 20 pesos hace un año y hoy cuesta 21 subió 5 % anual.", alias=("anual",)),
        "efecto-base": P("Efecto base", "Un cambio que parece grande o chico por el punto con el que se compara.",
                         "Un puesto vende 100 pesos, cae a 50 y luego sube a 75. El alza es de 50 %, aunque todavía vende menos que al principio."),
        "puntos": P("Puntos porcentuales", "Lo que resulta de restar dos porcentajes. La centésima parte de un punto se llama punto base.",
                    "Si un crédito pasa de 10 a 12 %, sube 2 puntos y, por 1,000 pesos, se pagan 120 de interés al año en vez de 100.", alias=("puntos-base",)),
        "desestacionalizado": P("Desestacionalizado", "Un dato sin lo que se repite cada año, como las ventas de diciembre, para comparar un mes con el anterior. El dato original no lleva ese ajuste.",
                                "Una tienda vende 100 pesos en noviembre y 150 en diciembre. Si todos los diciembres vende 50 % más, sin ese efecto vendió lo mismo.", alias=("original",)),
        "mediana": P("Mediana", "El valor de en medio, con la mitad de los datos arriba y la otra mitad abajo. A diferencia del promedio, un dato extremo casi no la mueve.",
                     "Cinco analistas ven el dólar en 18, 19, 19.50, 20 y 26 pesos. La mediana es 19.50, mientras que el promedio es 20.50."),
        "revision": P("Revisión", "El cambio que hace la fuente a una cifra ya publicada cuando recibe más información.", "Se publica que un sector produjo 1,000 pesos y un mes después, con más respuestas, que fueron 1,004."),
        "microdatos": P("Microdatos", "Las respuestas de cada persona u hogar en una encuesta, sin nombres. Con ellas se puede repetir la cuenta oficial y hacer otras.",
                        "Con lo que declaró cada hogar se puede calcular cuántos reciben menos de 10,000 pesos al mes, aunque nadie lo haya publicado.")}),
    ("Precios", {
        "inflacion": P("Inflación", "Qué tan rápido suben los precios en conjunto. Si baja sin llegar a cero, los precios siguen subiendo, aunque más despacio.", "Con 4 % anual, lo que costaba 1,000 pesos hace un año hoy cuesta 1,040.",
                       lambda D: f"Con {num(D['inflacion'])}{N}% anual, lo que costaba 1,000 pesos hace un año hoy cuesta {pesos(round(1000 + 10 * D['inflacion']))}."),
        "inpc": P("INPC", "Índice Nacional de Precios al Consumidor. INEGI sigue 292 productos y servicios, cada uno con el peso que tiene en el gasto de los hogares.",
                  "Si de cada 100 pesos un hogar gasta 1 en jitomate y el jitomate sube al doble, su gasto sube 1 peso, es decir, 1 %.", alias=("canasta", "peso"), dentro="INPC"),
        "subyacente": P("Inflación subyacente", "La inflación sin los productos del campo, la energía ni las tarifas que fija el gobierno, que son los que más brincan. Por ello muestra mejor la tendencia.",
                        "Si solo el jitomate pasa de 20 a 40 pesos, sube la inflación general y la subyacente no."),
        "incidencia": P("Incidencia", "Los puntos de la inflación que puso un producto, según cuánto subió y cuánto pesa en el gasto. También se le llama aportación.",
                        "De cada 100 pesos de gasto, 2 son de tortilla. Si sube 10 %, el gasto sube 20 centavos, así que aportó 0.2 puntos.", alias=("aportacion",)),
        "meta": P("Meta y rango de Banxico", "Banxico busca una inflación de 3 % y acepta un punto más o un punto menos, lo que da un rango de 2 a 4 %.", "Si la cumple, 1,000 pesos de compras cuestan 1,030 un año después.", alias=("rango",), dentro="rango de Banxico"),
        "encuesta": P("Encuesta de Banxico", "Banxico pregunta cada mes a especialistas de bancos y consultorías qué esperan de los precios, el dólar y la economía. Aquí se usa la mediana.",
                      "Si la mediana dice 0.40 % para el mes, los especialistas esperan que 1,000 pesos de compras suban 4.", alias=("especialistas", "consenso"), dentro="encuesta de Banxico"),
        "sorpresa": P("Sorpresa", "El dato publicado menos lo que se esperaba.", "Se esperaba que 1,000 pesos de compras subieran 4 en el mes y subieron 6, por lo que la sorpresa es de 0.2 puntos.")}),
    ("El dinero", {
        "tasa-objetivo": P("Tasa de Banxico", "El interés al que Banxico quiere que los bancos se presten de un día para otro, y del que parten las demás tasas. También se le llama tasa objetivo.",
                           "Con 7 %, prestar 1,000 pesos un año deja 70 de interés.", lambda D: f"Con {num(D['mx_tasa_objetivo'])}{N}%, prestar 1,000 pesos un año deja {pesos(10 * D['mx_tasa_objetivo'])} de interés.", dentro="tasa de Banxico"),
        "tasa-real": P("Tasa real", "La tasa de interés menos la inflación, es decir, lo que de verdad gana quien presta y lo que de verdad le cuesta a quien debe.",
                       "Prestas 1,000 pesos a 10 % y te regresan 1,100. Si lo que costaba 1,000 ya cuesta 1,040, ganaste 60 pesos y no 100, cerca de 6 %."),
        "neutral": P("Tasa neutral", "La tasa real que ni frena ni empuja a la economía. Como no se observa y hay que estimarla, se da un rango. Cuando la tasa está arriba de él se dice que la postura es restrictiva.",
                     "Con un rango de 1.8 a 3.6 %, prestar 1,000 pesos un año dejaría entre 18 y 36 pesos de ganancia real.", alias=("restrictiva",)),
        "diferencial": P("Diferencial de tasas", "Cuánto más paga la tasa de Banxico que la de Estados Unidos.", "Con 2 puntos, prestar 1,000 pesos un año rinde 20 pesos más aquí que allá, si el dólar no se mueve.",
                         lambda D: f"Con {num(D['dif_tasas'])} puntos, prestar 1,000 pesos un año rinde {pesos(10 * D['dif_tasas'])} pesos más aquí que allá, si el dólar no se mueve." if D["dif_tasas"] > 0 else None),
        "fed": P("Reserva Federal o Fed", "El banco central de Estados Unidos. Fija un rango para su tasa, del que aquí se muestra el tope.", "Con 4 %, prestar 1,000 dólares un año deja 40 de interés.",
                 lambda D: f"Con {num(D['us_tasa_fed'])}{N}%, prestar 1,000 dólares un año deja {pesos(10 * D['us_tasa_fed'])} de interés.", dentro="Reserva Federal"),
        "cetes": P("Cetes", "Los papeles con los que el gobierno pide prestado a plazos cortos, desde 28 días.", "Con 7.20 % anual, 1,000 pesos a 28 días dejan 5.60, antes de impuestos.",
                   lambda D: f"Con {num(D['mx_cetes28'])}{N}% anual, 1,000 pesos a 28 días dejan {pesos(D['mx_cetes28'] * 280 / 360)}, antes de impuestos.", dentro="Cetes"),
        "bono": P("Bono a 10 años", "Un préstamo al gobierno por diez años. Su rendimiento es lo que pide a cambio quien presta, así que si desconfía, pide más.", "Con 9 %, prestar 1,000 pesos deja 90 al año.",
                  lambda D: f"Con {num(D['mx_bono10'])}{N}%, prestar 1,000 pesos deja cerca de {num(10 * D['mx_bono10'], 0)} al año.", alias=("rendimiento",)),
        "curva": P("Curva de tasas", "Lo que paga el gobierno por pedir prestado según el plazo, del más corto al más largo. Suele subir, porque quien presta por más tiempo pide más. Si a un año paga menos que la tasa de Banxico, es que se esperan recortes.",
                   "Con 7 % a un año y 9 % a diez, prestar 1,000 pesos deja 20 más al año si se espera diez años.", lambda D: f"Con {num(D['mx_cetes364'])}{N}% a un año y {num(D['mx_bono10'])}{N}% a diez, prestar 1,000 pesos deja {num(10 * (round(D['mx_bono10'], 2) - round(D['mx_cetes364'], 2)), 0)} más al año si se espera diez años." if D["mx_bono10"] > D["mx_cetes364"] else None),
        "udibono": P("Udibono e inflación implícita", "Un préstamo al gobierno que paga un interés y además la inflación que haya. La diferencia con la tasa de un bono común es la inflación implícita, es decir, la inflación con la que los dos dejan lo mismo.",
                     "Si el bono común paga 9 % y el Udibono 4.50 % más la inflación, da lo mismo tener uno u otro cuando la inflación es de 4.50 %.",
                     lambda D: f"Si el bono común paga {num(D['mx_bono10'])}{N}% y el Udibono {num(D['mx_udi10'])}{N}% más la inflación, da lo mismo tener uno u otro cuando la inflación es de {num(round(D['mx_bono10'], 2) - round(D['mx_udi10'], 2))}{N}%.", alias=("inflacion-implicita",), dentro="Udibono"),
        "tipo-de-cambio": P("Tipo de cambio", "Los pesos que cuesta un dólar. Cuando sube, el peso vale menos y se dice que se deprecia; cuando baja, que se aprecia.", "A 20 pesos por dólar, un aparato de 100 dólares cuesta 2,000 pesos.",
                            lambda D: f"A {num(D['dolar'])} pesos por dólar, un aparato de 100 dólares cuesta {num(100 * D['dolar'], 0)} pesos.", alias=("depreciacion",)),
        "tipo-de-cambio-real": P("Tipo de cambio real", "Cuánto cuesta lo de fuera frente a lo de aquí, una vez que se descuenta lo que subieron los precios en cada país. Si baja, lo de México se encareció para los demás.",
                                 "El dólar sigue en 20 pesos, pero aquí los precios subieron 5 % y en Estados Unidos 2 %. Venir de visita les cuesta 3 % más, aunque el dólar no se movió."),
        "reservas": P("Reservas internacionales", "Los dólares y otros valores extranjeros que guarda Banxico por si un día faltan en el país.",
                      "Cien dólares guardados valen 2,000 pesos si el dólar está en 20, y 2,100 si sube a 21, sin que haya entrado uno más.")}),
    ("Lo que se produce", {
        "pib": P("PIB", "El producto interno bruto es el valor de todo lo que se produce en el país, sin contar dos veces lo que se usa para hacer otra cosa.", "Una panadería compra 40 pesos de harina y vende 100 de pan, por lo que al PIB le suma 60.", dentro="PIB"),
        "igae": P("IGAE", "El Indicador Global de la Actividad Económica es el adelanto mensual del PIB que calcula INEGI. El promedio de 2018 vale 100.", "Con 105, donde en 2018 se producían 100 pesos hoy se producen 105, a los mismos precios.",
                  lambda D: f"Con {num(D['mx_igae_indice'], 1)}, donde en 2018 se producían 1,000 pesos hoy se producen {num(10 * round(D['mx_igae_indice'], 1), 0)}, a los mismos precios.", dentro="IGAE"),
        "consumo": P("Consumo privado", "Lo que gastan los hogares en bienes y servicios, hechos aquí o importados.", "Unos tacos de 80 pesos y un corte de pelo de 150 suman 230 de consumo. Una casa nueva, en cambio, cuenta como inversión."),
        "inversion": P("Inversión fija bruta", "Lo que se gasta en máquinas, equipo y construcción para producir después. Se llama bruta porque no resta lo que se desgasta.",
                       "Un taller compra un torno de 50,000 pesos para cambiar el que ya no sirve. La inversión bruta es de 50,000, aunque solo haya repuesto lo que tenía."),
        "ciclo": P("Ciclo y tendencia", "La tendencia es el camino de largo plazo y el ciclo, las subidas y bajadas alrededor de él. Un mes malo no es una recesión, pues esta es una caída general que dura meses.",
                   "Un puesto vende 100 pesos al día casi siempre. Si pasa medio año vendiendo 90, está en la parte baja de su ciclo.", alias=("tendencia", "recesion")),
        "adelantado": P("Indicador adelantado", "Junta series que suelen cambiar de rumbo antes que la economía. El 100 es la tendencia.", "Una fábrica que recibía pedidos por 100 pesos y hoy los recibe por 120 producirá más en unos meses.")}),
    ("El trabajo", {
        "pea": P("PEA y participación", "La población económicamente activa (PEA) son las personas de 15 años o más que trabajan o buscan trabajo. La participación dice qué parte representan de todas las de esa edad.",
                 "Si de 100 personas de 15 años o más trabajan 57 y buscan 2, la PEA es de 59 y la participación, de 59 %.",
                 lambda D: f"Son {num(D['mx_participacion'], 0)} de cada cien personas de 15 años o más.", alias=("participacion",), dentro="PEA"),
        "desocupacion": P("Desocupación", "La parte de la PEA que no trabajó ni una hora en la semana de la encuesta y buscaba trabajo.", "Con 3 %, de cada mil personas que trabajan o buscan trabajo, 30 no lo encuentran.",
                          lambda D: f"Con {num(D['mx_desempleo'], 1)}{N}%, de cada mil personas que trabajan o buscan trabajo, {num(10 * round(D['mx_desempleo'], 1), 0)} no lo encuentran.", alias=("desempleo",)),
        "informalidad": P("Informalidad", "Trabajar sin la protección de la ley laboral o sin seguridad social, ya sea por cuenta propia, en el campo para comer o con un patrón que no registra.",
                          "Quien vende en un puesto y quien trabaja en una empresa sin que lo den de alta en el IMSS son informales.",
                          lambda D: f"Son {num(D['mx_informalidad'], 0)} de cada cien personas ocupadas."),
        "subocupacion": P("Subocupación", "Trabajar menos horas de las que se necesitan y se pueden trabajar.", "Alguien gana 50 pesos por hora y consigue 20 horas a la semana, aunque quiere 40. Con ello deja de ganar 1,000 pesos."),
        "immex": P("IMMEX", "El programa de las maquiladoras y otras empresas que importan materiales sin pagar ciertos impuestos, pues lo que hacen con ellos se exporta.",
                   "Una planta importa tela por 100 pesos, hace pantalones y los vende fuera en 160.", dentro="IMMEX")}),
    ("El gobierno", {
        "deficit-publico": P("Déficit público", "Lo que el sector público gasta de más frente a lo que recibe, y que se cubre con deuda. Se mide como parte del PIB para saber qué tan grande es.",
                             "Un gobierno recibe 100 pesos y gasta 115, así que le faltan 15. Si el país produce 500 pesos al año, su déficit es de 3 % del PIB.")}),
    ("El exterior", {
        "arancel": P("Arancel efectivo", "El arancel es un impuesto a lo que se importa, y lo paga quien lo compra de fuera. El efectivo es lo que se cobró de verdad, en promedio, entre todo lo que entró, pagara o no.",
                     "Entran 100 dólares de autos que pagan 25 % y 900 de otras cosas que no pagan. El arancel efectivo es de 2.5 %: 25 dólares entre 1,000.", alias=("aranceles", "arancel-efectivo"), dentro="arancel efectivo"),
        "condiciones-financieras": P("Condiciones financieras", "Qué tan fácil es conseguir dinero. Se juntan las tasas de interés, la bolsa, el precio de las casas y el del dólar en una sola medida.",
                                     "Si la tasa de un crédito sube de 6 a 8 %, pedir 1,000 pesos cuesta 20 más al año, y habrá quien prefiera no pedirlos."),
        "balanza": P("Balanza comercial", "Lo que el país vende al exterior menos lo que compra. Si sobra hay superávit; si falta, déficit.", "Vender 100 pesos y comprar 120 deja un déficit de 20. No es una pérdida, pues se paga con dinero que entra por otro lado.", alias=("deficit", "superavit")),
        "remesas": P("Remesas", "El dinero que mandan a su familia quienes trabajan en otro país.", "Cien dólares enviados son 2,000 pesos con el dólar en 20, y 1,700 con el dólar en 17.",
                     lambda D: f"Cien dólares enviados hoy son {num(100 * D['dolar'], 0)} pesos; con el dólar un peso más barato serían {num(100 * D['dolar'] - 100, 0)}."),
        "wti": P("WTI", "El West Texas Intermediate es el petróleo que sirve de referencia en Estados Unidos. Un barril son 159 litros.", "A 80 dólares por barril y 20 pesos por dólar, cada litro cuesta cerca de 10 pesos antes de refinarlo.", dentro="WTI")}),
    ("El bienestar", {
        "decil": P("Decil", "Cada uno de los diez grupos iguales que salen al formar a los hogares del que recibe menos al que recibe más.", "Si se forman 100 hogares, el primer decil son los diez que menos reciben.",
                   lambda D: f"En {D['deciles']['anio']} un hogar del primer decil recibió en promedio {num(D['deciles']['valores'][0], 0)} pesos por trimestre; uno del último, {num(D['deciles']['valores'][9], 0)}."),
        "gini": P("Gini", "Resume de 0 a 100 qué tan repartido está el ingreso. Es 0 si todos reciben lo mismo y se acerca a 100 si uno lo recibe todo.",
                  "Diez hogares se reparten 1,000 pesos. Si a cada uno le tocan 100, el Gini es 0; si uno se queda con todo, es 90.", dentro="coeficiente de Gini"),
        "pobreza": P("Pobreza", "En la medición nacional, un ingreso que no alcanza para lo básico y al menos una carencia, como no tener acceso a servicios de salud.",
                     "Si lo básico cuesta 100 pesos y un hogar recibe 90, le falta ingreso, aunque solo se cuenta como pobre si además tiene una carencia.", alias=("carencia",)),
        "paridad": P("Dólares internacionales", "Dólares ajustados por lo que cuesta vivir en cada país, para comparar lo que alcanza. También se les llama de paridad de poder de compra.",
                     "Si la misma comida cuesta 100 pesos aquí y 10 dólares allá, para esta cuenta un dólar vale 10 pesos, aunque en el banco cueste 20.")}),
    ("Los pronósticos", {
        "sellado": P("Pronóstico sellado", "El que se guarda con su fecha antes de que salga el dato y ya no se puede cambiar.", "Dejar escrito hoy que el kilo costará 25 pesos y compararlo el mes que entra, haya salido bien o mal."),
        "banda": P("Banda", "El rango donde debería caer el dato. Si es de 80 %, el dato cae dentro ocho de cada diez veces.", "Si se pronostican 10 pesos con una banda de 9 a 12, un precio de 11 cae dentro.", alias=("intervalo",)),
        "error": P("Error de pronóstico", "La distancia entre lo que se dijo y lo que pasó. Aquí se usa la raíz del error cuadrático medio, que castiga más las fallas grandes.",
                   "Dos fallas, de 1 y de 7 pesos, promedian 4. Con esta medida el error es de 5.", alias=("recm",)),
        "regla-simple": P("Regla simple", "Lo mínimo que un modelo debe superar. Consiste en suponer que todo sigue igual, o que este mes será como los mismos meses de años pasados.", "Si el kilo cuesta 20 pesos hoy, la regla simple dice que mañana también.")})]

PALABRAS = {k: v for _, g in GRUPOS for k, v in g.items()}
ALIAS = {a: k for k, v in PALABRAS.items() for a in v["alias"]}


def liga(id, texto=None):
    """El enlace a una palabra."""
    p = PALABRAS[ALIAS.get(id, id)]
    return f'<a class="palabra" href="/aprender#{id}">{escape(texto or p["dentro"])}</a>'


def ejemplo(p, D):
    """El ejemplo con la cifra del día o, si falta, el fijo."""
    try:
        return p["vivo"] and p["vivo"](D) or p["ejemplo"]
    except (KeyError, IndexError, TypeError):
        return p["ejemplo"]


def seccion(D):
    """Las palabras por tema, cerradas. El enlace apunta adentro de cada una: así el navegador la abre solo al llegar, aun sin JavaScript."""
    def palabra(k, p):
        otros = "".join(f'<i id="{a}"></i>' for a in p["alias"])
        return (f'<details><summary>{escape(p["termino"])}</summary><div id="{k}">{otros}<p>{escape(p["define"])}</p><p class="ejemplo">{escape(ejemplo(p, D))}</p></div></details>')
    grupos = "".join(f'<div class="grupo"><h3>{escape(n)}</h3><div class="lista">{"".join(palabra(k, p) for k, p in g.items())}</div></div>' for n, g in GRUPOS)
    return (f'<section id="palabras" class="glosario"><h2>Las palabras del sitio</h2><p class="ayuda">Son {len(PALABRAS)}, y cada una abre con su definición y un ejemplo.</p>{grupos}</section>')
