"""Catálogo: qué series existen, de dónde salen y cómo se leen.

Cada serie declara una lista de `origenes` en orden de preferencia y se usa el primero que responda.
Primero va siempre el organismo que produce el dato (`directa=True`); los demás son respaldo. `directa=None` marca lo que se calcula aquí.
"""
from concurrent.futures import ThreadPoolExecutor

from app import carta, fuentes as f, transforma as t

KEI = "OECD.SDD.STES,DSD_KEI@DF_KEI,4.0"
P18 = "OECD.SDD.TPS,DSD_PRICES_COICOP2018@DF_PRICES_C2018_ALL,1.0"
P99 = "OECD.SDD.TPS,DSD_PRICES@DF_PRICES_ALL,1.0"
OCDE_URL, BIS_URL = "https://data-explorer.oecd.org/", "https://data.bis.org/topics/CBPOL"
SIE_URL, INEGI_URL = "https://www.banxico.org.mx/SieInternet/", "https://www.inegi.org.mx/servicios/feeds.html"


def S(id, tema, nombre, unidad, frec, origenes, mide, lee, ojo, pais="MX", dec=2, nem=None):
    return dict(id=id, tema=tema, nombre=nombre, unidad=unidad, frec=frec, pais=pais, dec=dec, nem=nem,
                origenes=origenes, mide=mide, lee=lee, ojo=ojo)


def O(fuente, etiqueta, clave, url, leer, directa=True):
    return dict(fuente=fuente, etiqueta=etiqueta, clave=clave, url=url, leer=leer, directa=directa)


def inegi(nem, calcula=lambda d: d):
    return [O("inegi", "INEGI", nem, INEGI_URL, lambda: calcula(f.inegi(nem)))]


def kei(area="MEX", frec="M", **filtro):
    return lambda: f.ocde(KEI, f"{area}.{frec}.....", **filtro)


def ocde(etiqueta, clave, leer, directa=False):
    return O("ocde", etiqueta, clave, OCDE_URL, leer, directa)


def banxico(serie, como="promedio", calcula=lambda d: d):
    return O("banxico", "Banco de México", serie, SIE_URL, lambda: calcula(t.mensual(f.banxico(serie), como)))


def tasa_diaria():
    """La tasa objetivo, día por día. Por la tarde Banxico ya publica la del día siguiente, así que el último día de un mes trae uno que no ha empezado
    en México, y ese se quita. Dentro del mismo mes se queda: así la tasa nueva se ve desde el día en que se decide."""
    mes = carta.hoy().isoformat()[:7]
    return {p: v for p, v in f.banxico("SF61745").items() if p[:7] <= mes}


def tasa_objetivo():
    """Banxico publica su tasa objetivo desde 2008, cuando adoptó ese instrumento; antes, la serie del BIS."""
    propia = t.mensual(tasa_diaria(), "cierre")
    try:
        antes = t.mensual(f.bis_tasa("MX"), "cierre")
    except RuntimeError:
        antes = {}
    return {**{p: v for p, v in antes.items() if p < min(propia)}, **propia}


def esperada_12m():
    """En diciembre la encuesta no repite la pregunta a doce meses, porque equivale al cierre del año siguiente: se toma esa."""
    cierre = t.mensual(f.banxico("SR14146"))
    return dict(sorted({**{p: v for p, v in cierre.items() if p.endswith("-12")}, **t.mensual(f.banxico("SR14195"))}.items()))


def bls(serie, calcula, respaldo):
    """BLS manda; los años que no entrega sin clave se completan con el mismo dato reproducido por la OCDE."""
    def leer():
        propio = calcula(f.bls(serie))
        try:
            return dict(sorted({**respaldo[0]["leer"](), **propio}.items())) if respaldo else propio
        except RuntimeError:
            return propio
    return [O("bls", "BLS", serie, f"https://data.bls.gov/timeseries/{serie}", leer)] + respaldo


def microdatos(encuesta, campo, detalle):
    url = "https://www.inegi.org.mx/programas/" + ("enoe/15ymas/" if encuesta == "enoe" else "enigh/nc/2024/")
    return [O("inegi_microdatos", f"INEGI, microdatos de la {encuesta.upper()}", detalle, url, lambda: f.microdatos(encuesta, campo))]


def alimentos():
    """Empalma la clasificación vieja de la OCDE (hasta julio de 2024) con la vigente."""
    viejo, nuevo = (f.ocde(x, "MEX.M.N.CPI.PA.CP01.N.GY") for x in (P99, P18))
    return {**viejo, **nuevo}


def peso_en_eua(pais):
    return [O("census", "Census Bureau", f"country.xlsx, {pais} / 0015, sumas de 12 meses", "https://www.census.gov/foreign-trade/balance/",
              lambda: t.razon(t.suma_movil(f.census_importaciones(pais)), t.suma_movil(f.census_importaciones("0015"))))]


def arancel_en_eua(pais):
    """El arancel efectivo: lo que se calculó de impuestos de importación, entre el valor de lo que entró para consumo."""
    return [O("census_arancel", "Census Bureau", f"IMDB, IMP_CTY, CAL_DUT_MO / CON_VAL_MO, {pais}", "https://www.census.gov/foreign-trade/data/IMDB.html",
              lambda: {p: x[pais][1] / x[pais][0] * 100 for p, x in f.externos("arancel").items()})]


def indice_de_prensa(campo, etiqueta, clave, url):
    return [O("baker_bloom_davis" if campo == "incertidumbre" else "caldara_iacoviello", etiqueta, clave, url, lambda: f.externos(campo))]


anual = lambda d: t.variacion(d, 12)

# Lo que Banxico reproduce de INEGI y de Hacienda en su Sistema de Información Económica, con la clave de cada serie. INEGI no da el PIB por sector en sus archivos abiertos.
PIB_GRUPOS = dict(primarias="SR17623", secundarias="SR17624", terciarias="SR17629")  # cuadro CR374, sin inflación y desestacionalizado
FISCALES = dict(balance="SG41", primario="SG40", ingresos="SG8", tributarios="SG10", gasto="SG1", intereses="SG5", deuda="SG193")  # cuadros CG1 y CG7
CREDITO = dict(total="SF235704", consumo="SF235706", vivienda="SF235707", empresas="SF235708")  # cuadro CF835
IED = dict(total="SE30330", nueva="SE30331")  # cuadro CE131
SUBASTAS = dict(cetes91="SF43939", cetes182="SF43942", cetes364="SF43945", bono3="SF43883", bono5="SF43886", bono10="SF44071", bono20="SF45384", bono30="SF60696", cetes28="SF43936", udi10="SF43924")  # por su fecha de liquidación


def pib_de(grupo):
    return [O("banxico", "Banco de México con datos de INEGI", PIB_GRUPOS[grupo], SIE_URL, lambda: t.variacion(t.trimestral(f.banxico_varias([*PIB_GRUPOS.values()])[PIB_GRUPOS[grupo]]), 4), False)]


def fiscal(cual):
    """Una cuenta del sector público como parte del PIB. Hacienda da lo acumulado desde enero, en millones: aquí se suman doce meses. La deuda es un saldo, en miles de millones."""
    def leer():
        d = t.mensual(f.banxico_varias([*FISCALES.values()])[FISCALES[cual]], "cierre")
        return t.en_pib({p: v * 1000 for p, v in d.items()} if cual == "deuda" else t.suma_movil(t.desacumula(d)), f.inegi("PIBMC_T_O"))
    quien = "Banco de México" if cual == "deuda" else "Banco de México con datos de Hacienda"
    return [O("banxico", f"{quien}; el PIB, de INEGI", f"{FISCALES[cual]} entre PIBMC_T_O", SIE_URL, leer, cual == "deuda")]


def credito(cual):
    """Cuánto creció en un año lo prestado, descontada la inflación, como lo publica Banxico cada mes."""
    return [O("banxico", "Banco de México", f"{CREDITO[cual]}, sin la inflación de INPCA_M_O", SIE_URL,
              lambda: t.deflacta(anual(t.mensual(f.banxico_varias([*CREDITO.values()])[CREDITO[cual]], "cierre")), f.inegi("INPCA_M_O")))]


def ied(cual):
    return [O("banxico", "Banco de México, balanza de pagos", f"{IED[cual]}, suma de 4 trimestres", SIE_URL,
              lambda: {p: v / 1000 for p, v in t.suma_movil(t.trimestral(f.banxico_varias([*IED.values()])[IED[cual]]), 4).items()})]


def sin_inflacion(serie):
    """Cuánto cambió en un año un saldo en pesos al cierre del mes, descontada la inflación."""
    return [O("banxico", "Banco de México", f"{serie}, sin la inflación de INPCA_M_O", SIE_URL, lambda: t.deflacta(anual(t.mensual(f.banxico(serie), "cierre")), f.inegi("INPCA_M_O")))]


def subasta(plazo):
    """Lo que pagó el gobierno en las subastas de cada mes, en promedio."""
    return O("banxico", "Banco de México", SUBASTAS[plazo], SIE_URL, lambda: t.mensual(sin_ceros(f.banxico_varias([*SUBASTAS.values()])[SUBASTAS[plazo]])))


def sin_ceros(d):
    """Banxico pone cero cuando en la subasta no se colocó nada: no es una tasa."""
    return {p: v for p, v in d.items() if v}


def imss(calcula):
    return [O("imss", "IMSS, informe mensual sobre la afiliación", "Cuadro de puestos de trabajo por tipo de empleo, total", "https://www.imss.gob.mx/conoce-al-imss/informes-estadisticas/informes-afiliacion-imss",
              lambda: calcula(f.imss()))]


SERIES = [
    # ---------------------------------------------------------------- precios
    S("mx_inflacion", "precios", "Inflación general, México", "% anual", "M", inegi("INPCA_M_O"),
      "Cuánto cambió en doce meses el costo de lo que compran los hogares del país, según el INPC, que es el índice de precios al consumidor de INEGI.",
      "Se compara con la meta de Banxico, que es de 3 % con un punto de margen hacia arriba o hacia abajo.",
      "Un salto puede venir de pocos productos, por lo que antes de concluir conviene revisar la subyacente, que quita los que más brincan.", nem="INPCA_M_O"),
    S("mx_subyacente", "precios", "Inflación subyacente, México", "% anual", "M", inegi("INPCAS_M_O"),
      "La inflación sin los productos agropecuarios, los energéticos ni las tarifas que fija el gobierno.",
      "Cambia despacio y muestra la tendencia de fondo, por lo que es la que más vigila Banxico.",
      "Sí incluye alimentos procesados, así que no equivale a la medida de Estados Unidos, que quita todos los alimentos.", nem="INPCAS_M_O"),
    S("mx_inflacion_q", "precios", "Inflación general quincenal, México", "% anual", "Q", inegi("INPCVI_Q_O"),
      "Es la misma inflación anual, aunque medida cada quincena.",
      "Da el primer aviso, pues la primera quincena se conoce antes de que acabe el mes.",
      "Dos semanas son poco tiempo y basta una promoción o una helada para moverla.", nem="INPCVI_Q_O"),
    S("mx_subyacente_q", "precios", "Inflación subyacente quincenal, México", "% anual", "Q", inegi("INPCVSI_Q_O"),
      "La inflación sin productos del campo, energéticos ni tarifas que fija el gobierno, medida cada quincena.",
      "Si la general salta y esta no, el movimiento viene de productos que suben y bajan mucho.",
      "INEGI la publica en abierto solo desde agosto de 2024, así que lo anterior se calcula aquí con sus índices.", nem="INPCVSI_Q_O"),
    S("mx_inflacion_mes", "precios", "Inflación del mes, México", "% mensual", "M", inegi("INPCM_M_O"),
      "Cuánto subieron los precios de un mes al siguiente.",
      "Es la cifra que pronostican los especialistas, así que sirve para medir sorpresas.",
      "Tiene un patrón que se repite cada año, pues abril y mayo suelen ser bajos por las tarifas eléctricas de verano, y noviembre suele ser alto.", nem="INPCM_M_O"),
    S("mx_esperada_mes", "precios", "Inflación del mes esperada por especialistas", "% mensual", "M", [banxico("SR14223")],
      "Lo que esperan para el mes en curso los especialistas que encuesta Banxico. Es la mediana, es decir, la mitad dijo más y la otra mitad, menos.",
      "Con ella se puede juzgar si el dato publicado fue mejor o peor de lo previsto.",
      "La encuesta se levanta a mitad del mes, cuando ya se conoce parte de la información."),
    S("mx_esperada_mes_siguiente", "precios", "Inflación del mes siguiente esperada por especialistas", "% mensual", "M", [banxico("SR14230")],
      "Lo que esperan los especialistas que consulta Banxico para el mes que sigue al de la encuesta. Es la mediana, es decir, la mitad dijo más y la otra mitad, menos.",
      "Cada dato lleva la fecha de la encuesta y no la del mes pronosticado, de modo que el de diciembre habla de enero.",
      "Se responde sin conocer ningún dato de ese mes, así que se equivoca más que la del mes en curso."),
    S("mx_sorpresa", "precios", "Sorpresa de inflación mensual", "puntos porcentuales", "M",
      [O("inegi", "Cálculo propio: INEGI menos la encuesta de Banxico", "mx_inflacion_mes - mx_esperada_mes", INEGI_URL, None, None)],
      "Lo observado menos lo esperado, de modo que un número positivo indica que los precios subieron más de lo previsto.",
      "Varias sorpresas seguidas del mismo signo sugieren que los pronósticos van atrasados respecto a la realidad.",
      "Una sorpresa aislada suele venir de los alimentos o de la energía."),
    S("mx_esperada_12m", "precios", "Inflación esperada a 12 meses", "% anual", "M", [O("banxico", "Banco de México", "SR14195; en diciembre, SR14146", SIE_URL, esperada_12m)],
      "La inflación que esperan los especialistas para los próximos doce meses, medida con la mediana (la mitad dijo más y la mitad, menos).",
      "Si se aleja de 3 %, menos gente confía en que Banxico cumpla su meta y, por ello, hacen falta tasas más altas.",
      "Quienes responden son analistas, aunque los precios y los salarios los fijan las empresas y los hogares."),
    S("mx_esperada_4a", "precios", "Inflación esperada de uno a cuatro años", "% anual", "M", [banxico("SR14209")],
      "La inflación promedio que esperan para los próximos uno a cuatro años los especialistas que encuesta Banxico. Es la mediana, es decir, la mitad dijo más y la otra mitad, menos.",
      "Si no se mueve aunque la inflación de hoy suba, se dice que las expectativas están ancladas, y a Banxico le cuesta menos regresar a la meta.",
      "Cambia muy despacio, de modo que una décima ya es noticia."),
    S("mx_implicita", "precios", "Inflación implícita a 10 años, México", "%", "M",
      [O("banxico", "Cálculo propio: bono a 10 años menos Udibono a 10 años", "mx_bono10 - mx_udi10", SIE_URL, None, None)],
      "La inflación promedio de diez años con la que da lo mismo comprar un bono común que un Udibono, el que paga aparte la inflación. Sale de restar sus dos tasas, como lo hace Banxico.",
      "Es lo que dicen los inversionistas con su dinero y no en una encuesta. Si sube, esperan más inflación o cobran más por el riesgo de que la haya.",
      "No es un pronóstico limpio, pues incluye ese cobro por el riesgo y suele quedar arriba de lo que esperan los especialistas. Un mes sin las dos subastas se queda sin dato."),
    S("mx_inflacion_alimentos", "precios", "Inflación de alimentos, México", "% anual", "M",
      [ocde("OCDE con datos de INEGI", "DF_PRICES_C2018_ALL/MEX.M.N.CPI.PA.CP01.N.GY", alimentos)],
      "Cuánto cambió en un año el precio de los alimentos y las bebidas no alcohólicas.",
      "Pesa más en los hogares pobres, pues gastan en comida una parte mayor de su ingreso.",
      "El clima y las plagas la mueven mucho, aunque el efecto suele revertirse en unos meses."),
    S("us_inflacion", "precios", "Inflación general, Estados Unidos", "% anual", "M",
      bls("CUUR0000SA0", anual, [ocde("OCDE con datos del BLS", "DF_PRICES_ALL/USA.M.N.CPI.PA._T.N.GY", lambda: f.ocde(P99, "USA.M.N.CPI.PA._T.N.GY"))]),
      "Cuánto cambió en un año el costo de lo que compran los hogares de las ciudades de Estados Unidos. Es el dato original, sin ajuste estacional.",
      "Orienta a la Reserva Federal (la Fed), y la tasa que ella fija condiciona a su vez el margen de Banxico.",
      "La meta de 2 % de la Fed se define sobre otro índice, el del gasto de los hogares (PCE), que suele correr más bajo.", pais="US"),

    # -------------------------------------------------------------- monetaria
    S("mx_tasa_objetivo", "monetaria", "Tasa objetivo de Banxico", "%", "M",
      [O("banxico", "Banco de México", "SF61745; antes de 2008, BIS", SIE_URL, tasa_objetivo), O("bis", "BIS con datos de Banxico", "WS_CBPOL/D.MX", BIS_URL, lambda: t.mensual(f.bis_tasa("MX"), "cierre"), False)],
      "La tasa a la que Banxico quiere que los bancos se presten dinero a un día, que es su instrumento principal.",
      "Lo que frena o impulsa a la economía es la tasa real, es decir, la objetivo menos la inflación esperada.",
      "Sus efectos sobre los precios tardan varios trimestres en notarse."),
    S("us_tasa_fed", "monetaria", "Tasa de la Reserva Federal, tope del rango", "%", "M",
      [O("ny_fed", "Reserva Federal de Nueva York", "EFFR, targetRateTo", "https://www.newyorkfed.org/markets/reference-rates/effr", lambda: t.mensual(f.ny_fed(), "cierre"))],
      "El tope del rango en que la Reserva Federal quiere que los bancos de Estados Unidos se presten a un día.",
      "Cuando sube y Banxico no la sigue, se reduce el premio por invertir en pesos.",
      "Antes de diciembre de 2008 no había un rango, por lo que se muestra la tasa única que buscaba.", pais="US"),
    S("mx_tasa_real", "monetaria", "Tasa real observada, México", "%", "M",
      [O("inegi", "Cálculo propio: tasa objetivo menos inflación anual", "mx_tasa_objetivo - mx_inflacion", INEGI_URL, None, None)],
      "La tasa objetivo de Banxico menos la inflación anual del mismo mes.",
      "Se compara con la tasa neutral que estima Banxico, que ni frena ni empuja a la economía. Por encima de ella, frena; por debajo, estimula.",
      "Usa la inflación pasada, aunque la teoría pide la esperada, que puede contar otra historia cuando hay un salto temporal."),
    S("mx_tasa_real_ex", "monetaria", "Tasa real esperada, México", "%", "M",
      [O("banxico", "Cálculo propio: tasa objetivo menos inflación esperada a 12 meses", "mx_tasa_objetivo - mx_esperada_12m", SIE_URL, None, None)],
      "La tasa objetivo de Banxico menos la inflación que esperan los especialistas a doce meses.",
      "Es la medida que usa Banxico para decir si su postura es restrictiva, es decir, si frena a la economía.",
      "Depende de que la encuesta refleje lo que piensan quienes toman decisiones."),
    S("dif_tasas", "monetaria", "Diferencial de tasas, México menos Estados Unidos", "puntos porcentuales", "M",
      [O("ny_fed", "Cálculo propio: Banxico menos Fed", "mx_tasa_objetivo - us_tasa_fed", BIS_URL, None, None)],
      "Cuánto más paga la tasa de Banxico que la de la Reserva Federal de Estados Unidos.",
      "Una distancia amplia atrae dinero de corto plazo y, con ello, sostiene al peso.",
      "Una parte de esa distancia paga el riesgo, por lo que conviene leerla junto con cuánto brinca el dólar."),
    S("mx_cetes28", "monetaria", "Cetes a 28 días", "%", "M", [banxico("SF60633")],
      "Lo que paga el gobierno por pedir prestado a 28 días, según la subasta de cada semana.",
      "Sigue de cerca a la tasa de Banxico, así que cuando se separa es porque quienes invierten esperan que esa tasa se mueva.",
      "Es el promedio del mes, lo que suaviza los cambios entre una subasta y otra."),
    S("mx_cetes364", "monetaria", "Cetes a un año, México", "%", "M", [subasta("cetes364")],
      "Lo que paga el gobierno por pedir prestado a 364 días, según las subastas del mes.",
      "Comparada con la tasa de Banxico, dice qué espera el mercado. Si es menor, espera recortes; si es mucho mayor, no los espera.",
      "Prestar por más tiempo suele pagar un poco más aunque nadie espere cambios, así que unas décimas arriba de la tasa de Banxico son lo normal."),
    S("mx_bono10", "monetaria", "Bono a 10 años, México", "%", "M", [subasta("bono10"), ocde("OCDE", "DF_KEI/MEX.M.IRLT", kei(MEASURE="IRLT"))],
      "El rendimiento del bono, es decir, el interés que piden los inversionistas por prestarle al gobierno mexicano a diez años, según la subasta de cada mes.",
      "Si sube mientras Banxico no se mueve, los inversionistas piden más porque esperan inflación o porque dudan de las finanzas públicas.",
      "Un mes sin subasta se queda sin dato. Depende también de las tasas de largo plazo de Estados Unidos, por lo que no todo lo que lo mueve ocurre en México."),
    S("mx_udi10", "monetaria", "Bono a 10 años sin inflación (Udibono), México", "%", "M", [subasta("udi10")],
      "El interés que paga el gobierno por pedir prestado a diez años, además de la inflación que haya. Es la tasa de los Udibonos, que suben de valor junto con los precios.",
      "Es lo que de verdad gana quien presta a largo plazo. Cuando sube, construir una fábrica o una casa tiene que rendir más para que valga la pena.",
      "Sale de las subastas del mes, que casi siempre son una sola, y un mes sin subasta se queda sin dato."),
    S("us_bono10", "monetaria", "Bono del Tesoro a 10 años, Estados Unidos", "%", "M",
      [ocde("OCDE; el dato diario viene del Tesoro", "DF_KEI/USA.M.IRLT", kei("USA", MEASURE="IRLT"))],
      "El interés que paga el gobierno de Estados Unidos por pedir prestado a diez años, que es la referencia mundial del dinero a largo plazo.",
      "Cuando sube, encarece las hipotecas, los créditos a empresas y la deuda de países como México.",
      "Es el promedio del mes, así que no muestra lo que cambió de un día a otro.", pais="US"),
    S("usdmxn", "monetaria", "Tipo de cambio, pesos por dólar", "pesos por dólar", "M",
      [banxico("SF43718"), O("bce", "Banco Central Europeo, cruce por el euro", "EXR/D.MXN+USD.EUR.SP00.A", "https://data.ecb.europa.eu/", lambda: t.mensual(f.bce_usdmxn()), False)],
      "Cuántos pesos cuesta un dólar en el promedio del mes.",
      "Si sube, el peso vale menos, es decir, se deprecia. Con ello se abarata lo que México exporta y se encarece lo que importa.",
      "Para saber si México se encareció frente a otros países sirve el tipo de cambio real, que descuenta lo que subieron los precios en cada uno."),
    S("mx_tcr", "monetaria", "Tipo de cambio real, México", "índice, 1990 = 100", "M", [banxico("SR28")],
      "Cuánto cuesta lo de fuera frente a lo de México, una vez que se descuenta lo que subieron los precios aquí y en otros 111 países.",
      "Cuando baja, el peso está más caro: viajar e importar cuesta menos, y exportar se vuelve más difícil. Cuando sube, pasa lo contrario.",
      "El 100 es el promedio de 1990 y no un nivel correcto, así que se compara con su propia historia. Las cifras recientes son preliminares.", dec=1),
    S("mx_reservas", "monetaria", "Reservas internacionales", "miles de millones de dólares", "M",
      [banxico("SF43707", "cierre", lambda d: {p: v / 1000 for p, v in d.items()})],
      "Los dólares y otros valores extranjeros que guarda Banxico.",
      "Funcionan como un seguro, pues dan margen si de golpe sale dinero del país.",
      "También suben por revaluación, es decir, cuando lo guardado vale más aunque no entre un solo dólar.", dec=1),

    S("mx_credito", "monetaria", "Crédito de los bancos, México", "% anual", "M", credito("total"),
      "Cuánto cambió en un año, descontada la inflación, lo que los bancos comerciales tienen prestado a personas y empresas.",
      "Si crece más que la economía, empuja al consumo y a la inversión; si cae, los frena.",
      "Solo cuenta los préstamos que se pagan a tiempo (la cartera vigente) y solo los de bancos comerciales, por lo que deja fuera al Infonavit y a otras financieras.", dec=1),
    S("mx_credito_empresas", "monetaria", "Crédito a empresas, México", "% anual", "M", credito("empresas"),
      "Cuánto cambió en un año, sin inflación, lo que los bancos comerciales tienen prestado a empresas que no son financieras.",
      "Conviene leerlo junto con la inversión, pues una empresa pide prestado lo mismo para ampliar una planta que para aguantar un mal año.",
      "Una parte está en dólares, así que cuando el dólar sube el saldo en pesos crece sin un solo préstamo nuevo.", dec=1),
    S("mx_credito_consumo", "monetaria", "Crédito al consumo, México", "% anual", "M", credito("consumo"),
      "Cuánto cambió en un año, sin inflación, lo que las personas deben a los bancos en tarjetas, préstamos de nómina, personales y para comprar coche o aparatos.",
      "Si crece mucho más rápido que lo que ganan los hogares, el consumo se está sosteniendo con deuda.",
      "No incluye lo que prestan las cajas de ahorro, las casas de empeño ni las tiendas que no tienen banco.", dec=1),
    S("mx_credito_vivienda", "monetaria", "Crédito a la vivienda, México", "% anual", "M", credito("vivienda"),
      "Cuánto cambió en un año, sin inflación, lo que las personas deben a los bancos por su casa.",
      "Son préstamos a muchos años, por lo que cambia despacio y una caída tarda tanto en verse como en irse.",
      "No incluye al Infonavit ni al Fovissste, que dan buena parte de los créditos de vivienda del país.", dec=1),
    S("mx_efectivo", "monetaria", "Dinero en efectivo, México", "% anual", "M", sin_inflacion("SF311409"),
      "Cuánto cambiaron en un año los billetes y monedas en manos del público, descontada la inflación.",
      "Crece cuando la gente gasta más, aunque también cuando prefiere guardar billetes en lugar de tenerlos en el banco.",
      "En diciembre siempre hay más por los aguinaldos, así que se compara con el mismo mes de otro año. No dice en qué se usa.", dec=1),

    # ------------------------------------------------------------- producción
    S("mx_pib", "produccion", "PIB real, México", "% anual", "T", inegi("PIBPC_T_D", lambda d: t.variacion(d, 4)),
      "Cuánto cambió en un año el valor de todo lo que se produce en el país, sin inflación y con ajuste estacional, es decir, sin lo que se repite cada año.",
      "Para saber si el país mejora por persona hay que restarle el crecimiento de la población.",
      "Se revisa, pues INEGI publica antes una primera cifra, la estimación oportuna, que se hace con menos información.", nem="PIBPC_T_D"),
    S("mx_pib_primarias", "produccion", "PIB del campo, México", "% anual", "T", pib_de("primarias"),
      "Cuánto cambió en un año lo que producen la agricultura, la ganadería, la pesca y los bosques, sin inflación ni lo que se repite cada año. INEGI las llama actividades primarias.",
      "Pesa cerca de 3 % del total, aunque de ahí salen los alimentos y una mala cosecha se nota en los precios.",
      "Depende de la lluvia y de cuándo se cosecha, así que brinca mucho de un trimestre a otro.", dec=1),
    S("mx_pib_secundarias", "produccion", "PIB de la industria, México", "% anual", "T", pib_de("secundarias"),
      "Cuánto cambió en un año lo que producen las minas, la energía, la construcción y las fábricas, sin inflación ni lo que se repite cada año. INEGI las llama actividades secundarias.",
      "Es casi una tercera parte del PIB y la que está más ligada a Estados Unidos.",
      "Junta actividades que se mueven por razones distintas, como los pozos petroleros, la obra pública y las fábricas.", dec=1),
    S("mx_pib_terciarias", "produccion", "PIB de los servicios, México", "% anual", "T", pib_de("terciarias"),
      "Cuánto cambió en un año lo que producen el comercio, los transportes, los bancos, el gobierno y los demás servicios, sin inflación ni lo que se repite cada año. INEGI las llama actividades terciarias.",
      "Son más de la mitad del PIB y donde trabaja la mayoría, de modo que si se frenan, la economía se frena con ellos.",
      "Cambian menos que la industria, aunque un punto aquí mueve al PIB el doble que un punto allá.", dec=1),
    S("mx_igae", "produccion", "Actividad económica mensual (IGAE)", "% anual", "M", inegi("IGAE_M_D", anual),
      "Una aproximación mensual al PIB, con ajuste estacional, es decir, sin lo que se repite cada año.",
      "Adelanta el PIB, pues los tres meses de un trimestre casi lo determinan.",
      "Un solo mes no basta para hablar de una tendencia, por lo que conviene mirar al menos tres seguidos.", nem="IGAE_M_D"),
    S("mx_igae_indice", "produccion", "Nivel de actividad económica (IGAE)", "índice, 2018 = 100", "M", inegi("IGAE_M_D"),
      "Cuánto se produce en total, comparado con el promedio de 2018.",
      "El nivel permite saber si ya se recuperó lo perdido, algo que el cambio en un año no dice.",
      "INEGI corrige los meses anteriores cada vez que publica uno nuevo.", dec=1, nem="IGAE_M_D"),
    S("mx_industria", "produccion", "Actividad industrial, México", "% anual", "M", inegi("ACTIND_M_D", anual),
      "Cuánto cambió en un año lo que producen la minería, la energía, la construcción y las fábricas.",
      "Pesa menos que los servicios, pero suele marcar cuándo la economía cambia de rumbo.",
      "La minería petrolera y la obra pública pueden ocultar lo que hacen las fábricas.", nem="ACTIND_M_D"),
    S("mx_manufactura", "produccion", "Manufacturas, México", "% anual", "M", inegi("INDMANT_M_O"),
      "Cuánto cambió en un año lo que producen las fábricas del país. Es el dato original, sin ajuste estacional.",
      "Sigue de cerca a la industria de Estados Unidos, pues comparten las cadenas de autos y electrónica.",
      "La Semana Santa y los días hábiles mueven la cifra, así que conviene comparar varios meses.", nem="INDMANT_M_O"),
    S("mx_construccion", "produccion", "Construcción, México", "% anual", "M",
      [O("banxico", "Banco de México con datos de INEGI", "SR17539", SIE_URL, lambda: anual(t.mensual(f.banxico("SR17539"))), False)],
      "Cuánto cambió en un año lo que produce la construcción, desde casas y fábricas hasta carreteras, sin inflación y con ajuste estacional, es decir, sin lo que se repite cada año.",
      "Es una parte grande de la inversión y, cuando cae, conviene ver si se frenó la obra pública o la privada.",
      "Una obra pública grande la sube mientras se construye y la baja al terminar, por lo que un solo mes puede engañar.", dec=1),
    S("mx_inversion", "produccion", "Inversión fija bruta, México", "% anual", "M", inegi("FORBRU_M_D", anual),
      "El gasto en maquinaria, equipo y construcción. Se llama bruta porque no resta lo que se desgasta.",
      "De ella depende cuánto se podrá producir mañana, y es lo primero que cae cuando hay incertidumbre.",
      "Llega tarde, pues se publica más de dos meses después.", nem="FORBRU_M_D"),
    S("mx_demanda", "produccion", "Demanda total, México", "% anual", "T", inegi("ODGBS_T_D", lambda d: t.variacion(d, 4)),
      "Cuánto cambió en un año todo lo que se compra en México y lo que México exporta, esté hecho aquí o afuera, sin inflación ni lo que se repite cada año. INEGI la llama oferta y demanda global.",
      "Es el PIB más las importaciones. Si crece más que el PIB, parte de lo que se compra viene de fuera.",
      "Cuenta también las piezas que se importan para armar algo que se exporta, de modo que puede subir mucho aunque aquí se produzca casi lo mismo.", dec=1, nem="ODGBS_T_D"),
    S("mx_consumo", "produccion", "Consumo privado, México", "% anual", "M", inegi("IMCPMI_M_O"),
      "Lo que gastan los hogares en bienes y servicios dentro del país.",
      "Es el componente más grande del PIB, así que cuando se frena arrastra a la economía.",
      "Se financia con salarios, remesas y crédito, y conviene ver cuál de ellos lo sostiene.", nem="IMCPMI_M_O"),
    S("mx_menudeo", "produccion", "Ventas al menudeo, México", "% anual", "M", inegi("VENMEN_M_D", anual),
      "Cuánto cambió en un año lo que vende el comercio al por menor, descontada la inflación.",
      "Es una lectura rápida de lo que compran los hogares, aunque sin los servicios.",
      "No capta buena parte del comercio informal.", nem="VENMEN_M_D"),
    S("mx_confianza", "produccion", "Confianza del consumidor, México", "puntos", "M", inegi("CONCON_M_D"),
      "Cómo ven los hogares su situación y la del país, hoy y a un año.",
      "Por debajo de 50 predominan las respuestas pesimistas, y en México casi siempre está por debajo.",
      "Interesa más el cambio que el nivel, pues los hogares mexicanos suelen responder con pesimismo.", dec=1, nem="CONCON_M_D"),
    S("mx_adelantado", "produccion", "Indicador adelantado compuesto, México", "índice, 100 = tendencia", "M",
      [ocde("OCDE", "DF_KEI/MEX.M.LI", kei(MEASURE="LI"), True)],
      "Combina series que suelen cambiar de rumbo antes que la economía.",
      "Lo que importa es la dirección. Arriba de 100 y subiendo, la economía está por encima de su tendencia, es decir, de su paso de largo plazo, y se sigue alejando.",
      "Se recalcula completo cada mes, así que los cambios de rumbo recientes pueden desaparecer."),
    S("us_pib", "produccion", "PIB real, Estados Unidos", "% anual", "T",
      [O("bea", "BEA", "NIPA T1.1.6, línea 1", "https://apps.bea.gov/iTable/", lambda: t.variacion(f.bea_pib(), 4)),
       ocde("OCDE con datos del BEA", "DF_KEI/USA.Q.B1GQ_Q.GY", kei("USA", "Q", MEASURE="B1GQ_Q", TRANSFORMATION="GY"))],
      "Cuánto cambió en un año el valor de todo lo que produce Estados Unidos, sin inflación.",
      "Resume cuánto puede comprarle a México su principal cliente.",
      "Las noticias suelen citar otra cifra, la tasa anualizada, que es lo que crecería en un año si todos los trimestres fueran como el último.", pais="US"),
    S("us_industria", "produccion", "Producción industrial, Estados Unidos", "% anual", "M",
      [ocde("OCDE con datos de la Reserva Federal", "DF_KEI/USA.M.PRVM.IX.BTE", lambda: anual(kei("USA", MEASURE="PRVM", ACTIVITY="BTE", UNIT_MEASURE="IX")()))],
      "Cuánto cambió en un año lo que producen las fábricas, las minas y las plantas de luz y gas de Estados Unidos.",
      "De los datos de fuera, es el que más se usa para pronosticar lo que exportan las fábricas de México.",
      "La cifra se revisa durante varios meses después de publicarse.", pais="US"),

    # ----------------------------------------------------------------- empleo
    S("mx_desempleo", "empleo", "Tasa de desocupación, México", "% de la PEA", "M", inegi("DESUNI_M_D"),
      "De cada cien personas que trabajan o buscan trabajo (la PEA), cuántas no trabajaron ni una hora y lo buscaron. Sale de la ENOE, con ajuste estacional, es decir, sin lo que se repite cada año.",
      "Casi siempre es baja, pues sin seguro de desempleo pocos pueden darse el lujo de solo buscar.",
      "Una tasa baja no equivale a bienestar, por lo que hay que verla con la informalidad y con la subocupación, la de quienes necesitan trabajar más horas.", nem="DESUNI_M_D"),
    S("mx_informalidad", "empleo", "Informalidad laboral, México", "% de los ocupados", "T",
      microdatos("enoe", "informalidad", "SDEM, emp_ppal = 1 entre ocupados (TIL1)"),
      "De cada cien personas que trabajan, cuántas lo hacen sin la protección de la ley laboral o sin seguridad social, ya sea por su cuenta, en el campo para comer o con un patrón que no las registra.",
      "Da la señal que el desempleo no da, pues muchos de quienes pierden un empleo formal pasan a uno informal y no a la desocupación.",
      "Se calcula aquí con las respuestas de la encuesta de INEGI (los microdatos) y coincide con sus boletines. También hay trabajo informal dentro de empresas formales."),
    S("mx_subocupacion", "empleo", "Subocupación, México", "% de los ocupados", "T",
      microdatos("enoe", "subocupacion", "SDEM, sub_o = 1 entre ocupados"),
      "De cada cien personas que trabajan, cuántas necesitan y pueden trabajar más horas de las que consiguen.",
      "Dice cuánto trabajo disponible queda sin usar, así que cuando es alta hay poca presión para que suban los salarios.",
      "Cambia con la época del año, por lo que se compara con el mismo trimestre del año anterior."),
    S("mx_participacion", "empleo", "Participación económica, México", "% de 15 años y más", "T",
      microdatos("enoe", "participacion", "SDEM, clase1 = 1 entre población de 15 y más"),
      "La parte de la población en edad de trabajar que tiene empleo o lo busca.",
      "Si cae, el desempleo puede bajar por una mala razón, que es la gente que dejó de buscar.",
      "La brecha entre hombres y mujeres es muy amplia, aunque el promedio la esconde."),
    S("mx_imss", "empleo", "Empleo formal en el IMSS, México", "% anual", "M", imss(anual),
      "Cuánto cambió en un año el número de puestos de trabajo registrados en el Instituto Mexicano del Seguro Social, fijos y eventuales.",
      "Sale en los primeros días del mes siguiente, antes que casi todo lo demás. Si crece menos que el número de personas que trabajan, gana terreno la informalidad.",
      "Cuenta puestos y no personas, y también sube cuando una empresa registra a quien ya trabajaba sin seguro. No incluye a los trabajadores del gobierno con ISSSTE.", dec=1),
    S("mx_imss_puestos", "empleo", "Puestos de trabajo en el IMSS", "miles de puestos", "M", imss(lambda d: {p: v / 1000 for p, v in d.items()}),
      "Cuántos puestos de trabajo, fijos y eventuales, están registrados en el IMSS el último día del mes.",
      "Lo que se cita en las noticias como empleos formales nuevos es cuántos puestos se agregaron en doce meses.",
      "Cada diciembre se dan de baja cientos de miles de puestos que vuelven en los meses siguientes, así que se compara con el mismo mes de otro año.", dec=0),
    S("mx_immex", "empleo", "Empleo en la industria exportadora (IMMEX)", "% anual", "M", inegi("IMMEX_M", anual),
      "Cuánto cambió en un año el personal de las maquiladoras y otras empresas que importan materiales para fabricar y exportar.",
      "Es el puente entre la demanda de Estados Unidos y el empleo en México.",
      "También cambia cuando entran o salen empresas del programa, aunque nadie contrate ni despida.", nem="IMMEX_M"),
    S("mx_salario_nominal", "empleo", "Salario por hora en manufacturas, México", "% anual", "M",
      [ocde("OCDE con datos de INEGI", "DF_KEI/MEX.M.H_EARN.GR.C.Y.GY", kei(MEASURE="H_EARN", TRANSFORMATION="GY"))],
      "Cuánto subió en un año el pago por hora en las fábricas, sin descontar la inflación.",
      "Por sí solo dice poco, pues hay que compararlo con lo que subieron los precios.",
      "Solo cubre manufacturas, donde predomina el empleo formal."),
    S("mx_salario_real", "empleo", "Salario real por hora en manufacturas, México", "% anual", "M",
      [ocde("Cálculo propio con datos de INEGI y la OCDE", "mx_salario_nominal deflactado con mx_inflacion", None, None)],
      "Cuánto cambió en un año lo que compra una hora de trabajo en las fábricas.",
      "Si baja de cero, una hora de trabajo compra menos que hace un año. Si sube por mucho tiempo más que lo que se produce en esa hora (la productividad), encarece los costos.",
      "Solo cubre manufacturas, donde predomina el empleo formal, así que no describe al resto de los trabajadores."),
    S("mx_minimo", "empleo", "Salario mínimo general, México", "pesos al día", "M", [banxico("SL11298", "cierre")],
      "Lo menos que se puede pagar por un día de trabajo en casi todo el país. Lo fija una comisión de trabajadores, patrones y gobierno, la Conasami.",
      "Es el piso de los salarios formales y suele cambiar cada enero.",
      "Banxico lo actualiza semanas después, por lo que en enero todavía se lee el del año anterior. En la frontera norte es más alto, y quien trabaja en la informalidad puede ganar menos."),
    S("mx_minimo_real", "empleo", "Salario mínimo, sin inflación, México", "% anual", "M", [banxico("SL11297", "cierre", anual)],
      "Cuánto cambió en un año lo que se puede comprar con el salario mínimo general.",
      "Da un salto en enero, cuando entra el nuevo, y el resto del año se mueve con la inflación.",
      "Dice cuánto mejora quien gana el mínimo, pero no cuántos lo ganan ni qué pasa con los demás salarios.", dec=1),
    S("us_desempleo", "empleo", "Tasa de desempleo, Estados Unidos", "% de la fuerza laboral", "M",
      bls("LNS14000000", lambda d: d, [ocde("OCDE con datos del BLS", "DF_KEI/USA.M.UNEMP", kei("USA", MEASURE="UNEMP"))]),
      "De cada cien personas que trabajan o buscan trabajo en Estados Unidos, cuántas no lo encuentran.",
      "La Fed debe cuidar el empleo además de los precios, por lo que también decide con este dato. De él depende, además, parte del envío de remesas.",
      "Llega tarde, pues suele subir cuando la recesión ya empezó.", pais="US", dec=1),
    S("us_nomina", "empleo", "Nómina no agrícola, Estados Unidos", "miles de empleos, cambio en el mes", "M", bls("CES0000000001", t.diferencia, []),
      "Los empleos que se crearon o se perdieron en el mes, sin contar los del campo.",
      "Es el dato mensual que más mueve al dólar y a los bonos.",
      "La cifra se revisa dos veces y luego una más al año.", pais="US", dec=0),

    # ---------------------------------------------------------------- externo
    S("mx_balanza", "externo", "Balanza comercial, México", "millones de dólares", "M", inegi("BALCOM_M_D"),
      "Lo que México vende al exterior menos lo que compra, solo en mercancías, con ajuste estacional, es decir, sin lo que se repite cada año.",
      "Mejora si sube lo que se vende o si cae lo que se compra, dos noticias que pueden ser opuestas.",
      "Un déficit, es decir, comprar más de lo que se vende, no es malo por sí mismo, pues depende de qué se compra y de cómo se paga.", dec=0, nem="BALCOM_M_D"),
    S("mx_exportaciones", "externo", "Exportaciones de mercancías, México", "miles de millones de dólares", "M",
      [ocde("OCDE con datos de INEGI y Banxico", "DF_KEI/MEX.M.EX.USD._T.Y", kei(MEASURE="EX", UNIT_MEASURE="USD"))],
      "El valor de las mercancías que México vende al exterior cada mes, con ajuste estacional, es decir, sin lo que se repite cada año.",
      "La mayor parte sale de las fábricas, así que sube y baja con la industria de Estados Unidos.",
      "Cuenta el valor completo de cada producto, incluso el de las piezas importadas que lleva.", dec=1),
    S("mx_importaciones", "externo", "Importaciones de mercancías, México", "miles de millones de dólares", "M",
      [ocde("OCDE con datos de INEGI y Banxico", "DF_KEI/MEX.M.IM.USD._T.Y", kei(MEASURE="IM", UNIT_MEASURE="USD"))],
      "El valor de las mercancías que México compra al exterior cada mes, con ajuste estacional, es decir, sin lo que se repite cada año.",
      "La mayoría son materiales y piezas para fabricar, por lo que una caída puede anticipar menos exportaciones.",
      "También suben cuando se encarece el petróleo, aunque se compre lo mismo.", dec=1),
    S("mx_remesas_mes", "externo", "Remesas mensuales", "millones de dólares", "M", [banxico("SE27803")],
      "El dinero que envían a sus familias quienes trabajan en el exterior.",
      "Sigue al empleo de los migrantes en Estados Unidos y sostiene el consumo de muchos hogares.",
      "Cambia mucho con la época del año, pues mayo y diciembre siempre son altos.", dec=0),
    S("mx_ied", "externo", "Inversión extranjera directa, México", "miles de millones de dólares, 12 meses", "T", ied("total"),
      "Lo que empresas de otros países pusieron en doce meses en negocios de México que son suyos o en los que tienen voz: plantas nuevas, ganancias que dejan aquí y préstamos a sus filiales.",
      "A diferencia del dinero que compra bonos o acciones, este no se va de un día para otro.",
      "La mayor parte son ganancias que se quedan en empresas ya instaladas y no plantas nuevas. Además, los trimestres recientes se corrigen varias veces.", dec=1),
    S("mx_ied_nueva", "externo", "Inversión extranjera nueva, México", "miles de millones de dólares, 12 meses", "T", ied("nueva"),
      "La parte de la inversión extranjera directa que es dinero recién llegado para plantas, ampliaciones o compras de empresas. No cuenta ganancias reinvertidas ni préstamos entre filiales.",
      "Permite ver si de verdad llegan proyectos por la cercanía con Estados Unidos, lo que se conoce como nearshoring.",
      "Una sola compra grande cambia el año completo, así que conviene ver varios.", dec=1),
    S("us_imp_mexico", "externo", "Peso de México en las importaciones de Estados Unidos", "% del total, 12 meses", "M", peso_en_eua("2010"),
      "De cada cien dólares que Estados Unidos importa en bienes, cuántos vienen de México.",
      "Al compararlo con China y Canadá se ve quién gana mercado.",
      "Puede subir solo porque otros caen, aunque México no exporte más.", pais="US", dec=1),
    S("us_imp_china", "externo", "Peso de China en las importaciones de Estados Unidos", "% del total, 12 meses", "M", peso_en_eua("5700"),
      "De cada cien dólares que Estados Unidos importa en bienes, cuántos vienen de China.",
      "Su caída abrió espacio para México, Vietnam y otros países.",
      "No capta los bienes chinos que se ensamblan en otro país antes de entrar.", pais="US", dec=1),
    S("us_imp_canada", "externo", "Peso de Canadá en las importaciones de Estados Unidos", "% del total, 12 meses", "M", peso_en_eua("1220"),
      "De cada cien dólares que Estados Unidos importa en bienes, cuántos vienen de Canadá.",
      "Sirve de contraste, pues Canadá comparte con México el tratado comercial, aunque vende otros productos.",
      "Depende mucho del precio del petróleo.", pais="US", dec=1),
    S("mx_viajeros", "externo", "Gasto de viajeros del extranjero, México", "millones de dólares", "M",
      [O("banxico", "Banco de México con datos de INEGI", "SE5855", SIE_URL, lambda: {p: v / 1000 for p, v in t.mensual(f.banxico("SE5855")).items()}, False)],
      "Lo que gastan en México quienes viven en otro país y vienen de visita, aunque sea por unas horas.",
      "Es dinero que entra al país, igual que el de una exportación, y se queda en hoteles, restaurantes y comercios.",
      "Tiene temporada alta y baja, por lo que se compara con el mismo mes de otro año.", dec=0),
    S("us_arancel_mexico", "externo", "Arancel de Estados Unidos a México", "% del valor", "M", arancel_en_eua("mexico"),
      "Por cada cien dólares de mercancías mexicanas que entran a Estados Unidos, cuántos se cobran de arancel, que es el impuesto a lo importado. Se le llama arancel efectivo.",
      "Es un promedio entre lo que no paga, porque cumple con el tratado comercial, y lo que sí. Sube si hay aranceles nuevos o si menos productos entran con el tratado.",
      "Es lo que se declara al entrar y no descuenta devoluciones. Además, lo que deja de venderse por un arancel muy alto ya no cuenta en el promedio, así que puede bajar sin que nadie haya quitado nada.", pais="US", dec=1),
    S("us_arancel_canada", "externo", "Arancel de Estados Unidos a Canadá", "% del valor", "M", arancel_en_eua("canada"),
      "Por cada cien dólares de mercancías canadienses que entran a Estados Unidos, cuántos se cobran de arancel.",
      "Sirve de contraste, pues Canadá está en el mismo tratado comercial que México.",
      "Depende de qué vende cada país: no es lo mismo petróleo que autos o aluminio.", pais="US", dec=1),
    S("us_arancel_china", "externo", "Arancel de Estados Unidos a China", "% del valor", "M", arancel_en_eua("china"),
      "Por cada cien dólares de mercancías chinas que entran a Estados Unidos, cuántos se cobran de arancel.",
      "Cuanto mayor es la distancia con el de México, más ventaja de precio tiene lo que se vende desde aquí.",
      "No cuenta lo chino que se ensambla en otro país antes de entrar.", pais="US", dec=1),
    S("us_arancel", "externo", "Arancel de Estados Unidos a todos los países", "% del valor", "M", arancel_en_eua("todos"),
      "Por cada cien dólares de mercancías que entran a Estados Unidos desde cualquier país, cuántos se cobran de arancel.",
      "Si el de México es menor, lo mexicano entra con ventaja. Lo que cuenta para vender es esa diferencia, y no solo el nivel.",
      "Es el impuesto que se declara al entrar, que no siempre es el que se paga al final.", pais="US", dec=1),
    S("mx_incertidumbre", "externo", "Incertidumbre económica, México", "índice, 100 = 1996 a 2016", "M",
      indice_de_prensa("incertidumbre", "Baker, Bloom y Davis, Economic Policy Uncertainty", "Mexico_Policy_Uncertainty_Data.xlsx", "https://www.policyuncertainty.com/mexico_monthly.html"),
      "Qué tanto hablan El Norte, Reforma y Mural, en una misma nota, de economía, de decisiones de gobierno y de incertidumbre. En 100 está igual que en el promedio de 1996 a 2016.",
      "Cuando no se sabe qué reglas habrá, muchas empresas esperan antes de invertir. Por ello conviene leerla junto con la inversión.",
      "Cuenta palabras en la prensa y no hechos. Además, brinca mucho de un mes a otro, así que se juzga el promedio de tres meses.", dec=0),
    S("us_incertidumbre_comercial", "externo", "Incertidumbre comercial, Estados Unidos", "índice, 100 = 1 de cada 100 notas", "M",
      indice_de_prensa("comercio", "Caldara, Iacoviello, Molligo, Prestipino y Raffo (2020)", "tpu_web_latest.xlsx, TPU", "https://www.matteoiacoviello.com/tpu.htm"),
      "Qué parte de las notas de siete periódicos, casi todos de Estados Unidos, habla de incertidumbre sobre aranceles y comercio. Vale 100 cuando es una de cada cien.",
      "Para México es la que más de cerca toca, pues alrededor de cuatro quintas partes de lo que exporta va a ese país.",
      "Mide cuánto se habla del tema, no cuánto se cobra: puede subir meses antes de que un arancel exista, o sin que llegue a existir.", pais="US", dec=0),
    S("riesgo_geopolitico", "externo", "Riesgo geopolítico", "índice, 100 = 1985 a 2019", "M",
      indice_de_prensa("riesgo", "Caldara e Iacoviello (2022)", "data_gpr_export.xls, GPR", "https://www.matteoiacoviello.com/gpr.htm"),
      "Qué parte de las notas de diez periódicos en inglés habla de guerras, terrorismo y tensiones entre países. En 100 está igual que en el promedio de 1985 a 2019.",
      "Un salto suele llegar a México por el precio del petróleo y por el dólar, al que muchos inversionistas acuden cuando hay miedo.",
      "Mide lo que preocupa a la prensa de Estados Unidos, Canadá y Reino Unido, así que un conflicto lejano para ella casi no aparece.", pais="MUNDO", dec=0),
    S("us_condiciones", "externo", "Condiciones financieras, Estados Unidos", "puntos de crecimiento en un año", "M",
      [O("fed", "Junta de la Reserva Federal", "FCI-G, tres años", "https://www.federalreserve.gov/econres/notes/feds-notes/a-new-index-to-measure-us-financial-conditions-20230630.html", lambda: f.externos("condiciones"))],
      "Cuánto le quitan al crecimiento de Estados Unidos en un año los cambios en las tasas de interés, la bolsa, las casas y el dólar. Si es negativo, se lo dan.",
      "Arriba de cero, el crédito caro frena a la economía de Estados Unidos y, con ella, lo que México le vende. Debajo de cero, la empuja.",
      "Es una regla aproximada y no un pronóstico: supone que cada variable pega siempre igual y deja fuera, por ejemplo, qué tan exigentes son los bancos para prestar.", pais="US"),
    S("petroleo_mexico", "externo", "Mezcla mexicana de petróleo", "dólares por barril", "M",
      [O("banxico", "Banco de México con datos de Pemex", "SI744", SIE_URL, lambda: t.mensual(f.banxico("SI744")), False)],
      "El precio promedio del petróleo que exporta Pemex, que es una mezcla de varios tipos.",
      "Es el precio que cuenta para las finanzas públicas, pues con él se paga lo que México vende.",
      "No dice cuántos barriles se venden, así que el precio puede subir y el ingreso bajar."),
    S("petroleo_wti", "externo", "Petróleo WTI", "dólares por barril", "M",
      [O("eia", "EIA", "RWTC", "https://www.eia.gov/dnav/pet/pet_pri_spt_s1_d.htm", lambda: t.mensual(f.eia_wti()))],
      "El precio del barril que sirve de referencia en Estados Unidos (West Texas Intermediate), en el promedio del mes.",
      "Si sube, el gobierno recibe más por el petróleo que vende, pero también cuesta más importar gasolina.",
      "La mezcla mexicana, que es el petróleo que exporta el país, se vende más barata que el WTI.", pais="MUNDO"),

    # ---------------------------------------------------- finanzas públicas
    S("mx_balance", "finanzas", "Balance del sector público, México", "% del PIB, 12 meses", "M", fiscal("balance"),
      "Lo que recibió el sector público en doce meses menos lo que gastó, como parte del PIB. Junta al gobierno federal, Pemex, la CFE, el IMSS y el ISSSTE.",
      "Un número negativo es un déficit, es decir, el sector público gastó más de lo que recibió y pidió prestada la diferencia.",
      "Es el balance presupuestario. Hacienda publica además una medida más amplia, los requerimientos financieros (RFSP), con un déficit un poco mayor.", dec=1),
    S("mx_balance_primario", "finanzas", "Balance primario del sector público, México", "% del PIB, 12 meses", "M", fiscal("primario"),
      "El balance del sector público sin contar los intereses de la deuda.",
      "Si es positivo, alcanza para pagar una parte de los intereses; si es negativo, todos se pagan con deuda nueva.",
      "Que sea positivo no basta, pues si los intereses crecen más rápido que la economía, la deuda sigue subiendo como parte del PIB.", dec=1),
    S("mx_ingresos", "finanzas", "Ingresos del sector público, México", "% del PIB, 12 meses", "M", fiscal("ingresos"),
      "Todo lo que recibió el sector público en doce meses sin pedir prestado, es decir, impuestos, petróleo, cuotas del IMSS y del ISSSTE y venta de electricidad.",
      "Cuando sube sin que suba la recaudación de impuestos, conviene ver de dónde viene.",
      "Un ingreso que no se repite, como el que a veces entrega Banxico o la venta de un activo, lo sube un año y desaparece al siguiente.", dec=1),
    S("mx_tributarios", "finanzas", "Recaudación de impuestos, México", "% del PIB, 12 meses", "M", fiscal("tributarios"),
      "Lo que recaudó el gobierno federal en doce meses con sus impuestos: sobre la renta (ISR), al valor agregado (IVA), a gasolinas, tabaco y otros (IEPS) y a las importaciones.",
      "Es el ingreso más firme del gobierno, y sube cuando la economía crece, cuando se cobra mejor o cuando cambia una tasa.",
      "No incluye las cuotas del IMSS ni los impuestos de estados y municipios, por lo que es menor que la cifra que compara la OCDE entre países.", dec=1),
    S("mx_gasto", "finanzas", "Gasto del sector público, México", "% del PIB, 12 meses", "M", fiscal("gasto"),
      "Todo lo que pagó el sector público en doce meses, desde sueldos, pensiones y programas hasta obras, lo que reparte a los estados y los intereses de la deuda.",
      "Compáralo con los ingresos, pues la distancia entre los dos es el déficit.",
      "Buena parte ya está comprometida antes de empezar el año, como las pensiones, los intereses y lo que toca por ley a los estados.", dec=1),
    S("mx_intereses", "finanzas", "Intereses de la deuda pública, México", "% del PIB, 12 meses", "M", fiscal("intereses"),
      "Lo que pagó el sector público en doce meses por intereses, comisiones y otros gastos de su deuda, que Hacienda llama costo financiero.",
      "Sube con la deuda y con las tasas, y lo que se va en intereses ya no se puede usar en otra cosa.",
      "Va con retraso, pues la deuda contratada a tasa fija se encarece hasta que vence y se renueva.", dec=1),
    S("mx_deuda", "finanzas", "Deuda neta del sector público, México", "% del PIB", "M", fiscal("deuda"),
      "Lo que deben el gobierno federal, las empresas públicas y la banca de desarrollo, menos el dinero que tienen disponible, como parte del PIB.",
      "Más que el nivel importa hacia dónde va, pues sube cuando la deuda crece más rápido que la economía.",
      "Es la medida de Banxico; la que cita Hacienda, el saldo histórico de los requerimientos (SHRFSP), es más amplia y por ello mayor. Las dos suben también cuando sube el dólar.", dec=1),

    # -------------------------------------------------------------- bienestar
    S("mx_gini", "bienestar", "Desigualdad, coeficiente de Gini", "0 = igualdad, 100 = máxima", "A",
      microdatos("enigh", "gini_deciles", "ing_cor por deciles de hogares, como lo publica INEGI"),
      "Resume en un número qué tan repartido está el ingreso habitual de los hogares, donde 0 es que todos reciben lo mismo y 100, que uno lo recibe todo.",
      "Un punto de cambio es mucho, pues la desigualdad se mueve en décadas.",
      "Las encuestas captan mal a los más ricos, así que subestima la desigualdad.", dec=1),
    S("mx_razon_deciles", "bienestar", "Ingreso del decil más rico entre el más pobre", "veces", "A",
      microdatos("enigh", "razon", "ing_cor promedio, decil X / decil I"),
      "Cuántas veces cabe el ingreso promedio del 10 % de hogares más pobres en el del 10 % más rico.",
      "Es más fácil de comunicar que el Gini y más sensible a lo que pasa en los extremos.",
      "Ordena hogares y no personas, y los hogares pobres suelen ser más grandes o más viejos.", dec=1),
]

for _id, _ind, _nom, _uni, _dec, _mide, _lee, _ojo in [
    ("mx_pobreza", "SI.POV.NAHC", "Pobreza, medición nacional", "% de la población", 1,
     "Las personas con ingreso insuficiente y al menos una carencia social, que puede ser de salud, educación, vivienda, seguridad social, servicios o alimentación.",
     "Conviene mirar por separado el ingreso y las carencias, pues pueden moverse en sentido opuesto.",
     "Sale cada dos años, de la encuesta de ingresos y gastos de los hogares (ENIGH). Desde 2025 la calcula INEGI en lugar del Coneval."),
    ("mx_pobreza_intl", "SI.POV.LMIC", "Pobreza, línea internacional", "% de la población", 1,
     "Las personas que viven con menos del mínimo que fija el Banco Mundial para países de ingreso medio bajo.",
     "Sirve para comparar países, mientras que la medición nacional sirve para evaluar la política en México.",
     "Ese mínimo se corrige cuando se vuelve a medir lo que cuesta vivir en cada país, y con ello cambia toda la serie."),
    ("mx_pib_pc", "NY.GDP.PCAP.PP.KD", "PIB por habitante", "dólares internacionales constantes", 0,
     "Lo que se produce por persona, sin inflación y corregido por las diferencias de precios entre países.",
     "Es la medida básica de desarrollo a largo plazo.",
     "Es un promedio, así que puede crecer sin que mejore la mayoría."),
    ("mx_remesas", "BX.TRF.PWKR.DT.GD.ZS", "Remesas", "% del PIB", 1,
     "El dinero que envían a sus familias quienes trabajan en el exterior, como parte del PIB.",
     "Sostienen el consumo en Michoacán, Guerrero, Zacatecas y otros estados con mucha migración.",
     "En pesos dependen del tipo de cambio, pues con un peso fuerte rinden menos."),
    ("mx_esperanza", "SP.DYN.LE00.IN", "Esperanza de vida", "años", 1,
     "Los años que viviría en promedio alguien nacido hoy con la mortalidad actual.",
     "Resume salud, seguridad y condiciones de vida en un solo número.",
     "La caída de 2020 y 2021 corresponde a la pandemia."),
]:
    SERIES.append(S(_id, "bienestar", _nom, _uni, "A",
                    [O("banco_mundial", "Banco Mundial" + (" con datos de la ENIGH" if _ind.startswith("SI.") else ""), _ind, f"https://data.worldbank.org/indicator/{_ind}?locations=MX",
                       lambda i=_ind: f.banco_mundial(i), not _ind.startswith("SI.POV.NAHC"))], _mide, _lee, _ojo, dec=_dec))

# Series que se calculan con otras ya cargadas.
DERIVADAS = {
    "mx_tasa_real": lambda d: t.resta(d["mx_tasa_objetivo"], d["mx_inflacion"]),
    "mx_tasa_real_ex": lambda d: t.resta(d["mx_tasa_objetivo"], d["mx_esperada_12m"]),
    "mx_implicita": lambda d: t.resta(d["mx_bono10"], d["mx_udi10"]),
    "mx_sorpresa": lambda d: t.resta(d["mx_inflacion_mes"], d["mx_esperada_mes"]),
    "dif_tasas": lambda d: t.resta(d["mx_tasa_objetivo"], d["us_tasa_fed"]),
    "mx_salario_real": lambda d: t.deflacta(d["mx_salario_nominal"], d["mx_inflacion"]),
}

# Cuatro indicadores de las 32 entidades. Los dos primeros se calculan con los microdatos de la ENOE, que es una encuesta, y llevan su margen de error (`muestra`).
# Los otros dos son lo que reportan todas las empresas y todos los bancos: no tienen margen, y su página lo dice. La clave es la del catálogo de INEGI; 00 es el país.
ENTIDADES = {f"{i:02d}": n for i, n in enumerate((
    "Nacional", "Aguascalientes", "Baja California", "Baja California Sur", "Campeche", "Coahuila", "Colima", "Chiapas", "Chihuahua", "Ciudad de México",
    "Durango", "Guanajuato", "Guerrero", "Hidalgo", "Jalisco", "Estado de México", "Michoacán", "Morelos", "Nayarit", "Nuevo León", "Oaxaca", "Puebla",
    "Querétaro", "Quintana Roo", "San Luis Potosí", "Sinaloa", "Sonora", "Tabasco", "Tamaulipas", "Tlaxcala", "Veracruz", "Yucatán", "Zacatecas"))}
SIE_CUADRO = "https://www.banxico.org.mx/SieInternet/consultarDirectorioInternetAction.do?sector={}&accion=consultarCuadro&idCuadro={}&locale=es"
DE_ENOE = dict(fuente="INEGI, microdatos de la ENOE", url="https://www.inegi.org.mx/programas/enoe/15ymas/")
ESTATALES = [
    dict(id="informalidad", nombre="Informalidad laboral", unidad="% de los ocupados", dec=1, muestra=True, **DE_ENOE,
         mide="Ocupados sin la protección de la ley laboral o sin seguridad social, como parte de todos los ocupados del estado.",
         lee="Se compara con la tasa nacional y con el pasado del propio estado, pues las distancias entre unos y otros son enormes y cambian despacio.",
         ojo="Sale de una encuesta, así que cada tasa tiene un margen de error. Son datos originales, sin ajuste estacional."),
    dict(id="desocupacion", nombre="Desocupación", unidad="% de la PEA", dec=1, muestra=True, **DE_ENOE,
         mide="Personas de 15 años y más que no trabajaron y buscaron empleo, como parte de la población económicamente activa del estado.",
         lee="Una tasa baja no siempre es buena noticia, pues en varios estados convive con una informalidad muy alta. Por ello conviene mirar las dos juntas.",
         ojo="En cada estado la muestra capta pocos desocupados, así que la tasa brinca de un trimestre a otro. Además, es dato original y no se compara con la tasa mensual del tema Empleo, que lleva ajuste estacional."),
    dict(id="remesas", nombre="Remesas", unidad="dólares por habitante, en cuatro trimestres", dec=0, muestra=False, fuente="Banco de México, cuadro CE100; los habitantes, de la ENOE de INEGI", url=SIE_CUADRO.format(1, "CE100"),
         mide="El dinero que llegó al estado desde otros países en los últimos cuatro trimestres, entre todos sus habitantes, los que reciben y los que no.",
         lee="Se divide entre los habitantes para comparar a un estado grande con uno chico. Cuanto más alta es la cifra, más depende su consumo de lo que pase con el empleo de los migrantes en Estados Unidos.",
         ojo="Es lo que reportan las empresas que las pagan, y sus cifras son preliminares. El cuadro de Banxico no aclara si el estado es donde se cobró el dinero o donde vive quien lo recibe."),
    dict(id="credito", nombre="Crédito a empresas", unidad="% anual, sin inflación", dec=1, muestra=False, fuente="Banco de México, cuadro CF829, sin la inflación de INEGI", url=SIE_CUADRO.format(19, "CF829"),
         mide="Cuánto cambió en un año, sin inflación, lo que los bancos comerciales tienen prestado a empresas del campo, la industria y los servicios del estado.",
         lee="Si crece, las empresas del estado deben más que hace un año, para invertir o para aguantar. Se lee junto con la parte que no se paga a tiempo.",
         ojo="En un estado chico basta el préstamo de una sola empresa para mover la cifra. El cuadro no aclara si el estado es el de la sede de la empresa o donde usa el dinero, y los tres últimos trimestres son preliminares."),
]

# Avisos que INEGI publicó sobre un estado y un trimestre en particular.
NOTAS_ESTATALES = [
    dict(clave="12", periodo="2023-Q4", url="https://www.inegi.org.mx/contenidos/saladeprensa/boletines/2024/enoe/enoe2024_02.pdf",
         texto="El huracán Otis interrumpió la encuesta en Guerrero el 25 de octubre de 2023. El dato del cuarto trimestre de 2023 sale sobre todo de las entrevistas de octubre y no refleja el impacto del huracán."),
]


def por_habitante(remesas, personas):
    """Dólares de cuatro trimestres por habitante. `remesas` viene en millones de dólares."""
    return {p: sum(x) * 1e6 / personas[p] for p in personas if all((x := [remesas.get(t.corre(p, n), 0) for n in range(4)]))}


def credito_real(saldo, inflacion):
    """Cambio en un año de un saldo al cierre del trimestre, sin la inflación de su último mes."""
    return t.deflacta(t.variacion(saldo, 4), {f"{p[:4]}-Q{int(p[5:]) // 3}": v for p, v in inflacion.items() if int(p[5:]) % 3 == 0})


def estados(inflacion=None):
    """Informalidad, desocupación, remesas y crédito por entidad y trimestre. La primera fila es el país. `ee` es el error estándar de lo que sale de una encuesta y
    `vencido`, la parte del crédito que no se paga a tiempo. Un trimestre que todavía no está va vacío."""
    enoe, pais = f.microdatos("enoe", "estados"), {k: f.microdatos("enoe", k) for k in ("informalidad", "desocupacion", "personas", "ee_informalidad", "ee_desocupacion")}
    banxico = f.por_estado()
    try:
        inflacion = f.inegi("INPCA_M_O") if inflacion is None else inflacion
    except Exception:  # sin la inflación no hay cifra real, y los otros tres indicadores salen igual
        inflacion = {}
    suma = lambda que: {p: sum(x[p] for e, x in banxico[que].items()) for p in banxico[que]["01"]}
    for que in ("credito", "vencido"):
        banxico[que]["00"] = suma(que)
    fila = lambda d, n=4: [None if d.get(p) is None else round(d[p], n) for p in enoe]
    filas = []
    for k, nombre in ENTIDADES.items():
        de = lambda campo: pais[campo] if k == "00" else {p: enoe[p][k][campo] for p in enoe}
        saldo, vencido = banxico["credito"][k], banxico["vencido"][k]
        filas.append(dict(clave=k, nombre=nombre, informalidad=fila(de("informalidad")), desocupacion=fila(de("desocupacion")), remesas=fila(por_habitante(banxico["remesas"][k], de("personas")), 1),
                          credito=fila(credito_real(saldo, inflacion), 2), ee=dict(informalidad=fila(de("ee_informalidad")), desocupacion=fila(de("ee_desocupacion"))),
                          vencido=fila({p: vencido[p] / saldo[p] * 100 for p in vencido}, 2), millones=fila(t.suma_movil(banxico["remesas"][k], 4), 1)))
    return dict(**DE_ENOE, periodos=list(enoe), indicadores=ESTATALES, notas=NOTAS_ESTATALES, filas=filas)


# El PIB por sector, con cifras originales a precios de 2018 (cuadro CR373 del SIE): las que INEGI pone en su boletín por sector y las únicas que suman exacto.
# (número de INEGI, id, nombre, cómo va dentro de una oración, nombre oficial, grupo, serie)
SECTORES = [
    ("11", "campo", "Campo, pesca y bosques", "el campo", "Agricultura, cría y explotación de animales, aprovechamiento forestal, pesca y caza", "primarias", "SR17579"),
    ("21", "mineria", "Minería y petróleo", "la minería y el petróleo", "Minería", "secundarias", "SR17581"),
    ("22", "energia", "Electricidad, agua y gas", "la electricidad, el agua y el gas", "Generación, transmisión, distribución y comercialización de energía eléctrica, suministro de agua y de gas natural por ductos al consumidor final", "secundarias", "SR17582"),
    ("23", "construccion", "Construcción", "la construcción", "Construcción", "secundarias", "SR17583"),
    ("31-33", "fabricas", "Fábricas", "las fábricas", "Industrias manufactureras", "secundarias", "SR17584"),
    ("43", "mayoreo", "Comercio al por mayor", "el comercio al por mayor", "Comercio al por mayor", "terciarias", "SR17607"),
    ("46", "menudeo", "Comercio al por menor", "el comercio al por menor", "Comercio al por menor", "terciarias", "SR17608"),
    ("48-49", "transportes", "Transportes, correos y almacenes", "los transportes", "Transportes, correos y almacenamiento", "terciarias", "SR17609"),
    ("51", "medios", "Telecomunicaciones y medios", "las telecomunicaciones y los medios", "Información en medios masivos", "terciarias", "SR17610"),
    ("52", "bancos", "Bancos y seguros", "los bancos y los seguros", "Servicios financieros y de seguros", "terciarias", "SR17611"),
    ("53", "inmuebles", "Renta y venta de inmuebles", "la renta y venta de inmuebles", "Servicios inmobiliarios y de alquiler de bienes muebles e intangibles", "terciarias", "SR17612"),
    ("54", "profesionales", "Servicios profesionales y técnicos", "los servicios profesionales y técnicos", "Servicios profesionales, científicos y técnicos", "terciarias", "SR17613"),
    ("55", "corporativos", "Oficinas centrales de empresas", "las oficinas centrales de empresas", "Corporativos", "terciarias", "SR17614"),
    ("56", "apoyo", "Apoyo a negocios y limpieza", "los servicios de apoyo a negocios", "Servicios de apoyo a los negocios y manejo de residuos, y servicios de remediación", "terciarias", "SR17615"),
    ("61", "educacion", "Educación", "la educación", "Servicios educativos", "terciarias", "SR17616"),
    ("62", "salud", "Salud y asistencia social", "la salud y la asistencia social", "Servicios de salud y de asistencia social", "terciarias", "SR17617"),
    ("71", "recreacion", "Cultura, deporte y recreación", "la cultura, el deporte y la recreación", "Servicios de esparcimiento culturales y deportivos, y otros servicios recreativos", "terciarias", "SR17618"),
    ("72", "hoteles", "Hoteles y restaurantes", "los hoteles y restaurantes", "Servicios de alojamiento temporal y de preparación de alimentos y bebidas", "terciarias", "SR17619"),
    ("81", "otros", "Reparaciones y otros servicios", "las reparaciones y otros servicios", "Otros servicios excepto actividades gubernamentales", "terciarias", "SR17620"),
    ("93", "gobierno", "Gobierno", "el gobierno", "Actividades legislativas, gubernamentales, de impartición de justicia y de organismos internacionales y extraterritoriales", "terciarias", "SR17621"),
    ("", "impuestos", "Impuestos a los productos", "los impuestos a los productos", "Impuestos a los productos, netos", "", "SR17576")]
PIB_ORIGINAL = "SR17575"


def sectores():
    """El PIB y sus veinte sectores, en millones de pesos de 2018, por trimestre. None si no hay clave para leerlos. Lo que falta se queda vacío."""
    try:
        crudo = {k: t.trimestral(d) for k, d in f.banxico_varias([PIB_ORIGINAL, *(x[-1] for x in SECTORES)]).items()}
    except f.SinClave:
        return None
    periodos = [q for q in crudo[PIB_ORIGINAL] if q >= "2000"]
    fila = lambda serie: [crudo[serie].get(q) for q in periodos]
    return dict(fuente="Banco de México con datos de INEGI", url=SIE_URL, unidad="millones de pesos de 2018, a tasa anual", periodos=periodos, total=fila(PIB_ORIGINAL),
                filas=[dict(clave=c, id=i, nombre=n, texto=x, oficial=o, grupo=g, serie=s, datos=fila(s)) for c, i, n, x, o, g, s in SECTORES])


# Lo que paga el gobierno por pedir prestado a cada plazo, del más corto al más largo: (id, cómo se lee, cómo cabe en un eje, serie).
CURVA = [("cetes28", "1 mes", "1 m"), ("cetes91", "3 meses", "3 m"), ("cetes182", "6 meses", "6 m"), ("cetes364", "1 año", "1 a"), ("bono3", "3 años", "3 a"), ("bono5", "5 años", "5 a"), ("bono10", "10 años", "10 a"),
         ("bono20", "20 años", "20 a"), ("bono30", "30 años", "30 a")]


def curva():
    """La última subasta de cada mes en los nueve plazos, desde que hay bono a 30 años, y el día de la más reciente. None si no hay clave para leerlas."""
    try:
        crudo = {k: sin_ceros(d) for k, d in f.banxico_varias([*SUBASTAS.values()]).items()}
    except f.SinClave:
        return None
    filas = [dict(id=i, nombre=n, corto=x, serie=SUBASTAS[i], dia=max(crudo[SUBASTAS[i]]), datos=[[p, v] for p, v in t.mensual(crudo[SUBASTAS[i]], "cierre").items() if p >= "2006-10"]) for i, n, x in CURVA]
    return dict(fuente="Banco de México", url=SIE_URL, unidad="% anual, resultado de la última subasta del mes", filas=filas)


# Quién compra lo que se produce, con cifras originales a precios de 2018 (cuadro CR364 del SIE). El PIB es la suma de todo menos las importaciones.
DEMANDA = dict(hogares="SR17497", gobierno="SR17498", privada="SR17500", publica="SR17501", exportaciones="SR17502", importaciones="SR17494", existencias="SR17503", discrepancia="SR17504", pib="SR17493")


def demanda():
    """El PIB por quién lo compra, en millones de pesos de 2018, por trimestre. None si no hay clave para leerlo."""
    try:
        crudo = {k: t.trimestral(d) for k, d in f.banxico_varias([*DEMANDA.values()]).items()}
    except f.SinClave:
        return None
    periodos = [q for q in crudo[DEMANDA["pib"]] if q >= "2000"]
    return dict(fuente="Banco de México con datos de INEGI", url=SIE_URL, unidad="millones de pesos de 2018, a tasa anual", periodos=periodos, **{k: [crudo[s].get(q) for q in periodos] for k, s in DEMANDA.items()})


# Último dato diario para la portada, con sus fuentes en orden de preferencia.
DIARIAS = {
    "usdmxn": [lambda: f.banxico("SF43718"), f.bce_usdmxn],
    "mx_tasa_objetivo": [tasa_diaria, lambda: f.bis_tasa("MX")],
    "us_tasa_fed": [f.ny_fed],
    "us_bono10": [f.tesoro_10],
    "petroleo_wti": [f.eia_wti],
    "petroleo_mexico": [lambda: f.banxico("SI744")],
}

# Encuesta de Banxico a especialistas, medianas. La tasa va del cierre del trimestre actual a ocho trimestres adelante.
ENCUESTA = [("Inflación al cierre de {0}", "SR14139", " %"), ("Inflación al cierre de {1}", "SR14146", " %"), ("Subyacente al cierre de {1}", "SR14174", " %"),
            ("PIB de {0}", "SR14448", " %"), ("PIB de {1}", "SR14455", " %"), ("Dólar al cierre de {0}", "SR14770", " pesos"), ("Dólar al cierre de {1}", "SR14777", " pesos")]
ENCUESTA_TASA = ["SR14659", "SR14666", "SR14673", "SR14680", "SR14687", "SR14694", "SR14701", "SR14708", "SR14715"]


def expectativas():
    try:
        u = f.banxico_ultimos([*(s for _, s, _ in ENCUESTA), *ENCUESTA_TASA])
    except f.SinClave:
        return None
    fecha = max(p for p, _ in u.values())
    u = {s: v for s, (p, v) in u.items() if p == fecha}  # solo la encuesta más reciente
    anio, trim = int(fecha[:4]), f"{fecha[:4]}-Q{(int(fecha[5:7]) - 1) // 3 + 1}"
    return dict(fecha=fecha[:7], filas=[dict(nombre=n.format(anio, anio + 1), valor=u[s], unidad=x) for n, s, x in ENCUESTA if s in u],
                tasa=[[t.corre(trim, -i), u[s]] for i, s in enumerate(ENCUESTA_TASA) if s in u])


# Cómo llamar en el calendario a cada familia de nemónicos de INEGI.
CALENDARIO = [("INPCVI", "Inflación quincenal"), ("INPCA_", "Inflación del mes"), ("IGAE", "Actividad económica (IGAE)"), ("PIBPCEO", "PIB, estimación oportuna"),
              ("PIBPC_T", "PIB trimestral"), ("ODGBS", "Oferta y demanda"), ("ACTIND", "Actividad industrial"), ("DESUNI", "Empleo (ENOE)"), ("CONCON", "Confianza del consumidor"),
              ("FORBRU", "Inversión fija"), ("IMCPMI", "Consumo privado"), ("VENMEN", "Ventas al menudeo"), ("IMMEX", "Empleo IMMEX")]


# Nombre, código del BIS y códigos OCDE en orden de preferencia (la zona euro cambia de código al crecer).
PAISES = [("México", "MX", ["MEX"]), ("Estados Unidos", "US", ["USA"]), ("Canadá", "CA", ["CAN"]), ("China", "CN", ["CHN"]),
          ("Zona euro", "XM", ["EA", "EA20"]), ("Brasil", "BR", ["BRA"]), ("Japón", "JP", ["JPN"]), ("Corea del Sur", "KR", ["KOR"])]


def comparacion(series):
    """Último dato por país. Cada celda prueba primero al organismo del propio país y luego a la OCDE o el BIS."""
    areas = "+".join(a for _, _, codigos in PAISES for a in codigos)
    ind = lambda a, **k: f.ocde(KEI, f"{areas}.M.UNEMP+PRVM.....", "2024-01", REF_AREA=a, **k)
    precios = lambda flujo, a: f.ocde(flujo, f"{areas}.M.N.CPI.PA._T.N.GY", "2025-01", REF_AREA=a)
    hecha = (lambda id: lambda: dict(series[id]["datos"]), lambda id: series[id]["fuente"])
    oficial = {
        "México": {k: [(hecha[1](i), hecha[0](i))] for k, i in dict(inflacion="mx_inflacion", tasa="mx_tasa_objetivo", desempleo="mx_desempleo", industria="mx_industria").items()},
        "Estados Unidos": {k: [(hecha[1](i), hecha[0](i))] for k, i in dict(inflacion="us_inflacion", tasa="us_tasa_fed", desempleo="us_desempleo", industria="us_industria").items()},
        "Canadá": dict(inflacion=[("Statistics Canada", lambda: t.variacion(f.statcan(41690973), 12))], tasa=[("Banco de Canadá", lambda: f.banco_canada("V39079"))],
                       desempleo=[("Statistics Canada", lambda: f.statcan(2062815))]),
        "Zona euro": dict(inflacion=[("BCE", lambda: f.bce("HICP/M.U2.N.000000.4D0.ANR"))], tasa=[("BCE", lambda: f.bce("FM/B.U2.EUR.4F.KR.DFR.LEV"))],
                          desempleo=[("Eurostat", f.eurostat_desempleo)]),
        "Brasil": dict(inflacion=[("Banco Central de Brasil", lambda: f.banco_brasil(13522))], tasa=[("Banco Central de Brasil", lambda: f.banco_brasil(432))],
                       desempleo=[("Banco Central de Brasil", lambda: f.banco_brasil(24369))]),
    }

    def pais(x):
        nombre, bis, codigos = x
        respaldo = dict(
            inflacion=[("OCDE", lambda a=a, x=x: precios(x, a)) for a in codigos for x in (P18, P99)],
            tasa=[("BIS", lambda: f.bis_tasa(bis))],
            desempleo=[("OCDE", lambda a=a: ind(a, MEASURE="UNEMP")) for a in codigos],
            industria=[("OCDE", lambda a=a: t.variacion(ind(a, MEASURE="PRVM", ACTIVITY="BTE", UNIT_MEASURE="IX"), 12)) for a in codigos])
        fila = dict(pais=nombre)
        for k in respaldo:
            fila[k] = None
            for quien, leer in oficial.get(nombre, {}).get(k, []) + respaldo[k]:
                try:
                    p, v = list(leer().items())[-1]
                    fila[k] = dict(periodo=p, valor=round(v, 2), fuente=quien)
                    break
                except (IndexError, KeyError, RuntimeError, StopIteration):
                    continue
        return fila
    with ThreadPoolExecutor(len(PAISES)) as hilos:  # cada país espera a su propio organismo, no a los demás
        return list(hilos.map(pais, PAISES))
