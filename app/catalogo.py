"""Catálogo: qué series existen, de dónde salen y cómo se leen.

Cada serie declara una lista de `origenes` en orden de preferencia y se usa el primero que responda.
Primero va siempre el organismo que produce el dato (`directa=True`); los demás son respaldo. `directa=None` marca lo que se calcula aquí.
"""
from concurrent.futures import ThreadPoolExecutor

from app import fuentes as f, transforma as t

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


def tasa_objetivo():
    """Banxico publica su tasa objetivo desde 2008, cuando adoptó ese instrumento; antes, la serie del BIS."""
    propia = t.mensual(f.banxico("SF61745"), "cierre")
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


anual = lambda d: t.variacion(d, 12)

# Lo que Banxico reproduce de INEGI y de Hacienda en su Sistema de Información Económica, con la clave de cada serie. INEGI no da el PIB por sector en sus archivos abiertos.
PIB_GRUPOS = dict(primarias="SR17623", secundarias="SR17624", terciarias="SR17629")  # cuadro CR374, sin inflación y desestacionalizado
FISCALES = dict(balance="SG41", primario="SG40", ingresos="SG8", tributarios="SG10", gasto="SG1", intereses="SG5", deuda="SG193")  # cuadros CG1 y CG7
CREDITO = dict(total="SF235704", consumo="SF235706", vivienda="SF235707", empresas="SF235708")  # cuadro CF835
IED = dict(total="SE30330", nueva="SE30331")  # cuadro CE131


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


def imss(calcula):
    return [O("imss", "IMSS, informe mensual sobre la afiliación", "Cuadro de puestos de trabajo por tipo de empleo, total", "https://www.imss.gob.mx/conoce-al-imss/informes-estadisticas/informes-afiliacion-imss",
              lambda: calcula(f.imss()))]


SERIES = [
    # ---------------------------------------------------------------- precios
    S("mx_inflacion", "precios", "Inflación general, México", "% anual", "M", inegi("INPCA_M_O"),
      "Cuánto cambió en doce meses el costo de lo que compran los hogares del país. Sale del INPC, el índice de precios al consumidor de INEGI.",
      "Compárala con la meta de Banxico: 3 %. Se acepta un punto más o un punto menos.",
      "Un salto puede venir de pocos productos. Antes de concluir, revisa la subyacente, que quita los que más brincan.", nem="INPCA_M_O"),
    S("mx_subyacente", "precios", "Inflación subyacente, México", "% anual", "M", inegi("INPCAS_M_O"),
      "La inflación sin los productos agropecuarios, los energéticos ni las tarifas que fija el gobierno.",
      "Es la tendencia de fondo y lo que más vigila Banxico: cambia despacio.",
      "Sí incluye alimentos procesados. No es igual a la medida de Estados Unidos, que quita todos los alimentos.", nem="INPCAS_M_O"),
    S("mx_inflacion_q", "precios", "Inflación general quincenal, México", "% anual", "Q", inegi("INPCVI_Q_O"),
      "La misma inflación anual, medida cada quincena.",
      "Es el primer aviso: la primera quincena se conoce antes de que acabe el mes.",
      "Dos semanas son pocas. Una promoción o una helada bastan para moverla.", nem="INPCVI_Q_O"),
    S("mx_subyacente_q", "precios", "Inflación subyacente quincenal, México", "% anual", "Q", inegi("INPCVSI_Q_O"),
      "La inflación sin productos del campo, energéticos ni tarifas que fija el gobierno, medida cada quincena.",
      "Si la general salta y esta no, el movimiento viene de productos que suben y bajan mucho.",
      "INEGI publica esta serie en abierto solo desde agosto de 2024.", nem="INPCVSI_Q_O"),
    S("mx_inflacion_mes", "precios", "Inflación del mes, México", "% mensual", "M", inegi("INPCM_M_O"),
      "Cuánto subieron los precios de un mes al siguiente.",
      "Es la cifra que pronostican los especialistas, así que sirve para medir sorpresas.",
      "Cada año se repite un patrón: abril y mayo suelen ser bajos por las tarifas eléctricas de verano, y noviembre alto.", nem="INPCM_M_O"),
    S("mx_esperada_mes", "precios", "Inflación del mes esperada por especialistas", "% mensual", "M", [banxico("SR14223")],
      "Lo que esperan para el mes en curso los especialistas que encuesta Banxico. Es la mediana: la mitad dijo más y la mitad, menos.",
      "Es la vara para saber si el dato publicado fue bueno o malo.",
      "La encuesta se levanta a mitad del mes, cuando ya se conoce parte de la información."),
    S("mx_esperada_mes_siguiente", "precios", "Inflación del mes siguiente esperada por especialistas", "% mensual", "M", [banxico("SR14230")],
      "Lo que esperan para el mes que sigue al de la encuesta los especialistas que consulta Banxico. Es la mediana: la mitad dijo más y la mitad, menos.",
      "Cada dato lleva la fecha de la encuesta, no la del mes pronosticado: el de diciembre habla de enero.",
      "Se responde sin conocer ningún dato de ese mes, así que se equivoca más que la del mes en curso."),
    S("mx_sorpresa", "precios", "Sorpresa de inflación mensual", "puntos porcentuales", "M",
      [O("inegi", "Cálculo propio: INEGI menos la encuesta de Banxico", "mx_inflacion_mes - mx_esperada_mes", INEGI_URL, None, None)],
      "Lo observado menos lo esperado. Positivo: los precios subieron más de lo previsto.",
      "Varias sorpresas seguidas del mismo signo dicen que los pronósticos van atrasados respecto a la realidad.",
      "Una sorpresa aislada suele venir de alimentos o energía."),
    S("mx_esperada_12m", "precios", "Inflación esperada a 12 meses", "% anual", "M", [O("banxico", "Banco de México", "SR14195; en diciembre, SR14146", SIE_URL, esperada_12m)],
      "La inflación que esperan los especialistas para los próximos doce meses. Es la mediana: la mitad dijo más y la mitad, menos.",
      "Si se aleja de 3 %, menos gente confía en que Banxico cumpla su meta, y hacen falta tasas más altas.",
      "Son analistas, no empresas ni hogares, que son quienes fijan precios y salarios."),
    S("mx_inflacion_alimentos", "precios", "Inflación de alimentos, México", "% anual", "M",
      [ocde("OCDE con datos de INEGI", "DF_PRICES_C2018_ALL/MEX.M.N.CPI.PA.CP01.N.GY", alimentos)],
      "Cambio anual en el precio de alimentos y bebidas no alcohólicas.",
      "Pesa más en los hogares pobres, que gastan en comida una parte mayor de su ingreso.",
      "Clima y plagas la mueven mucho; suele revertirse en unos meses."),
    S("us_inflacion", "precios", "Inflación general, Estados Unidos", "% anual", "M",
      bls("CUUR0000SA0", anual, [ocde("OCDE con datos del BLS", "DF_PRICES_ALL/USA.M.N.CPI.PA._T.N.GY", lambda: f.ocde(P99, "USA.M.N.CPI.PA._T.N.GY"))]),
      "Cuánto cambió en un año el costo de lo que compran los hogares de las ciudades de Estados Unidos. Es el dato original, sin ajuste estacional.",
      "Orienta a la Reserva Federal (la Fed), y la tasa que ella fija condiciona el margen de Banxico.",
      "La meta de 2 % de la Fed se define sobre otro índice, el del gasto de los hogares (PCE), que suele correr más bajo.", pais="US"),

    # -------------------------------------------------------------- monetaria
    S("mx_tasa_objetivo", "monetaria", "Tasa objetivo de Banxico", "%", "M",
      [O("banxico", "Banco de México", "SF61745; antes de 2008, BIS", SIE_URL, tasa_objetivo), O("bis", "BIS con datos de Banxico", "WS_CBPOL/D.MX", BIS_URL, lambda: t.mensual(f.bis_tasa("MX"), "cierre"), False)],
      "La tasa a la que Banxico quiere que los bancos se presten a un día. Es su instrumento principal.",
      "Lo que frena o impulsa la economía es la tasa real: la objetivo menos la inflación esperada.",
      "Sus efectos sobre los precios tardan varios trimestres."),
    S("us_tasa_fed", "monetaria", "Tasa de la Reserva Federal, tope del rango", "%", "M",
      [O("ny_fed", "Reserva Federal de Nueva York", "EFFR, targetRateTo", "https://www.newyorkfed.org/markets/reference-rates/effr", lambda: t.mensual(f.ny_fed(), "cierre"))],
      "El tope del rango en que la Reserva Federal quiere que los bancos de Estados Unidos se presten a un día.",
      "Cuando sube y Banxico no la sigue, se estrecha el premio por invertir en pesos.",
      "Antes de diciembre de 2008 no había rango: se muestra la tasa única que buscaba.", pais="US"),
    S("mx_tasa_real", "monetaria", "Tasa real observada, México", "%", "M",
      [O("inegi", "Cálculo propio: tasa objetivo menos inflación anual", "mx_tasa_objetivo - mx_inflacion", INEGI_URL, None, None)],
      "Tasa objetivo menos la inflación anual del mismo mes.",
      "Compárala con la tasa neutral que estima Banxico, la que ni frena ni empuja: por encima frena, por debajo estimula.",
      "Usa inflación pasada. La teoría pide la esperada, que puede contar otra historia cuando hay un salto temporal."),
    S("mx_tasa_real_ex", "monetaria", "Tasa real esperada, México", "%", "M",
      [O("banxico", "Cálculo propio: tasa objetivo menos inflación esperada a 12 meses", "mx_tasa_objetivo - mx_esperada_12m", SIE_URL, None, None)],
      "Tasa objetivo menos la inflación que esperan los especialistas a doce meses.",
      "Es la medida que usa Banxico para decir si su postura es restrictiva, es decir, si frena a la economía.",
      "Depende de que la encuesta refleje lo que piensan quienes toman decisiones."),
    S("dif_tasas", "monetaria", "Diferencial de tasas, México menos Estados Unidos", "puntos porcentuales", "M",
      [O("ny_fed", "Cálculo propio: Banxico menos Fed", "mx_tasa_objetivo - us_tasa_fed", BIS_URL, None, None)],
      "Cuánto más paga la tasa de Banxico que la de la Reserva Federal de Estados Unidos.",
      "Una distancia amplia atrae dinero de corto plazo y sostiene al peso.",
      "Una parte paga el riesgo: hay que leerlo junto con cuánto brinca el dólar."),
    S("mx_cetes28", "monetaria", "Cetes a 28 días", "%", "M", [banxico("SF60633")],
      "Lo que paga el gobierno por pedir prestado a 28 días, según la subasta de cada semana.",
      "Sigue de cerca a la tasa de Banxico. Si se separa, quienes invierten esperan que esa tasa se mueva.",
      "Es promedio del mes: suaviza lo que pasa entre subastas."),
    S("mx_bono10", "monetaria", "Bono a 10 años, México", "%", "M", [ocde("OCDE", "DF_KEI/MEX.M.IRLT", kei(MEASURE="IRLT"))],
      "El rendimiento: el interés que piden los inversionistas por prestarle al gobierno mexicano a diez años.",
      "Si sube mientras Banxico no se mueve, piden más porque esperan inflación o porque dudan de las finanzas públicas.",
      "Depende también de las tasas de largo plazo de Estados Unidos."),
    S("us_bono10", "monetaria", "Bono del Tesoro a 10 años, Estados Unidos", "%", "M",
      [ocde("OCDE; el dato diario viene del Tesoro", "DF_KEI/USA.M.IRLT", kei("USA", MEASURE="IRLT"))],
      "El interés que paga el gobierno de Estados Unidos por pedir prestado a diez años. Es la referencia mundial del dinero a largo plazo.",
      "Cuando sube, encarece hipotecas, créditos a empresas y la deuda de países como México.",
      "Es el promedio del mes: no muestra lo que cambió de un día a otro.", pais="US"),
    S("usdmxn", "monetaria", "Tipo de cambio, pesos por dólar", "pesos por dólar", "M",
      [banxico("SF43718"), O("bce", "Banco Central Europeo, cruce por el euro", "EXR/D.MXN+USD.EUR.SP00.A", "https://data.ecb.europa.eu/", lambda: t.mensual(f.bce_usdmxn()), False)],
      "Cuántos pesos cuesta un dólar, promedio del mes.",
      "Si sube, el peso vale menos, es decir, se deprecia: abarata lo que México exporta y encarece lo que importa.",
      "Para saber si México se encareció frente a otros países sirve el tipo de cambio real, que descuenta lo que subieron los precios en cada uno."),
    S("mx_reservas", "monetaria", "Reservas internacionales", "miles de millones de dólares", "M",
      [banxico("SF43707", "cierre", lambda d: {p: v / 1000 for p, v in d.items()})],
      "Los dólares y otros valores extranjeros que guarda Banxico.",
      "Son un seguro: dan margen si de golpe sale dinero del país.",
      "Suben también por revaluación: lo guardado vale más, sin que entre un solo dólar.", dec=1),

    S("mx_credito", "monetaria", "Crédito de los bancos, México", "% anual", "M", credito("total"),
      "Cuánto cambió en un año, descontada la inflación, lo que los bancos comerciales tienen prestado a personas y empresas.",
      "Si crece más que la economía, empuja al consumo y a la inversión. Si cae, los frena.",
      "Solo cuenta los préstamos que se pagan a tiempo, la cartera vigente, y solo a los bancos comerciales: deja fuera al Infonavit y a otras financieras.", dec=1),
    S("mx_credito_empresas", "monetaria", "Crédito a empresas, México", "% anual", "M", credito("empresas"),
      "Cuánto cambió en un año, sin inflación, lo que los bancos comerciales tienen prestado a empresas que no son financieras.",
      "Se lee junto con la inversión: las empresas piden prestado para ampliar una planta o para aguantar un mal año, y hay que ver cuál de las dos.",
      "Una parte está en dólares: si el dólar sube, el saldo en pesos crece sin un solo préstamo nuevo.", dec=1),
    S("mx_credito_consumo", "monetaria", "Crédito al consumo, México", "% anual", "M", credito("consumo"),
      "Cuánto cambió en un año, sin inflación, lo que las personas deben a los bancos en tarjetas, préstamos de nómina, personales y para comprar coche o aparatos.",
      "Si crece mucho más rápido que lo que ganan los hogares, el consumo se sostiene con deuda.",
      "No incluye lo que prestan las cajas de ahorro, las casas de empeño ni las tiendas que no tienen banco.", dec=1),
    S("mx_credito_vivienda", "monetaria", "Crédito a la vivienda, México", "% anual", "M", credito("vivienda"),
      "Cuánto cambió en un año, sin inflación, lo que las personas deben a los bancos por su casa.",
      "Cambia despacio, porque son préstamos a muchos años. Una caída tarda en verse y tarda en irse.",
      "No incluye al Infonavit ni al Fovissste, que dan buena parte de los créditos de vivienda del país.", dec=1),

    # ------------------------------------------------------------- producción
    S("mx_pib", "produccion", "PIB real, México", "% anual", "T", inegi("PIBPC_T_D", lambda d: t.variacion(d, 4)),
      "Cuánto cambió en un año el valor de todo lo que se produce en el país, sin inflación y con ajuste estacional, es decir, sin lo que se repite cada año.",
      "Réstale el crecimiento de la población para saber si el país mejora por persona.",
      "Se revisa. INEGI publica antes una primera cifra, la estimación oportuna, hecha con menos información.", nem="PIBPC_T_D"),
    S("mx_pib_primarias", "produccion", "PIB del campo, México", "% anual", "T", pib_de("primarias"),
      "Cuánto cambió en un año lo que producen la agricultura, la ganadería, la pesca y los bosques, sin inflación ni lo que se repite cada año. INEGI las llama actividades primarias.",
      "Pesa poco en el total, cerca de 3 %, pero de ahí salen los alimentos: una mala cosecha se nota en los precios.",
      "Depende de la lluvia y de cuándo se cosecha, así que brinca mucho de un trimestre a otro.", dec=1),
    S("mx_pib_secundarias", "produccion", "PIB de la industria, México", "% anual", "T", pib_de("secundarias"),
      "Cuánto cambió en un año lo que producen las minas, la energía, la construcción y las fábricas, sin inflación ni lo que se repite cada año. INEGI las llama actividades secundarias.",
      "Es casi una tercera parte del PIB y la más ligada a Estados Unidos.",
      "Junta cosas que se mueven por razones distintas: los pozos petroleros, la obra pública y las fábricas.", dec=1),
    S("mx_pib_terciarias", "produccion", "PIB de los servicios, México", "% anual", "T", pib_de("terciarias"),
      "Cuánto cambió en un año lo que producen el comercio, los transportes, los bancos, el gobierno y los demás servicios, sin inflación ni lo que se repite cada año. INEGI las llama actividades terciarias.",
      "Son más de la mitad del PIB y donde trabaja la mayoría: si se frenan, la economía se frena.",
      "Cambian menos que la industria, así que un punto aquí mueve al PIB el doble que un punto allá.", dec=1),
    S("mx_igae", "produccion", "Actividad económica mensual (IGAE)", "% anual", "M", inegi("IGAE_M_D", anual),
      "Una aproximación mensual al PIB, con ajuste estacional, es decir, sin lo que se repite cada año.",
      "Adelanta el PIB del trimestre: tres meses de IGAE casi lo determinan.",
      "Un mes no hace tendencia. Mira tres seguidos.", nem="IGAE_M_D"),
    S("mx_igae_indice", "produccion", "Nivel de actividad económica (IGAE)", "índice, 2018 = 100", "M", inegi("IGAE_M_D"),
      "Cuánto se produce en total, comparado con el promedio de 2018.",
      "El nivel dice si ya se recuperó lo perdido; el cambio en un año, no.",
      "INEGI corrige meses anteriores cada vez que publica.", dec=1, nem="IGAE_M_D"),
    S("mx_industria", "produccion", "Actividad industrial, México", "% anual", "M", inegi("ACTIND_M_D", anual),
      "Cuánto cambió en un año lo que producen la minería, la energía, la construcción y las fábricas.",
      "Pesa menos que los servicios, pero suele marcar cuándo la economía cambia de rumbo.",
      "La minería petrolera y la obra pública pueden ocultar lo que hacen las fábricas.", nem="ACTIND_M_D"),
    S("mx_manufactura", "produccion", "Manufacturas, México", "% anual", "M", inegi("INDMANT_M_O"),
      "Cuánto cambió en un año lo que producen las fábricas del país. Es el dato original, sin ajuste estacional.",
      "Sigue de cerca a la industria de Estados Unidos por las cadenas de autos y electrónica.",
      "Semana Santa y los días hábiles mueven la cifra: compara varios meses.", nem="INDMANT_M_O"),
    S("mx_construccion", "produccion", "Construcción, México", "% anual", "M",
      [O("banxico", "Banco de México con datos de INEGI", "SR17539", SIE_URL, lambda: anual(t.mensual(f.banxico("SR17539"))), False)],
      "Cuánto cambió en un año lo que produce la construcción: casas, fábricas, carreteras y otras obras. Sin inflación y con ajuste estacional, es decir, sin lo que se repite cada año.",
      "Es una parte grande de la inversión. Si cae, conviene ver si se frenó la obra pública o la privada.",
      "Una obra pública grande la sube mientras se construye y la baja al terminar. Mira varios meses.", dec=1),
    S("mx_inversion", "produccion", "Inversión fija bruta, México", "% anual", "M", inegi("FORBRU_M_D", anual),
      "Gasto en maquinaria, equipo y construcción. Se llama bruta porque no resta lo que se desgasta.",
      "Es la capacidad de producir mañana. Es lo primero que cae cuando hay incertidumbre.",
      "Se publica más de dos meses después.", nem="FORBRU_M_D"),
    S("mx_consumo", "produccion", "Consumo privado, México", "% anual", "M", inegi("IMCPMI_M_O"),
      "Lo que gastan los hogares en bienes y servicios dentro del país.",
      "Es el componente más grande del PIB: si se frena, la economía se frena.",
      "Se financia con salarios, remesas y crédito. Conviene ver cuál lo sostiene.", nem="IMCPMI_M_O"),
    S("mx_menudeo", "produccion", "Ventas al menudeo, México", "% anual", "M", inegi("VENMEN_M_D", anual),
      "Ventas del comercio al por menor, descontada la inflación.",
      "Es una lectura rápida de lo que compran los hogares, sin los servicios.",
      "No capta buena parte del comercio informal.", nem="VENMEN_M_D"),
    S("mx_confianza", "produccion", "Confianza del consumidor, México", "puntos", "M", inegi("CONCON_M_D"),
      "Cómo ven los hogares su situación y la del país, hoy y a un año.",
      "Por debajo de 50 predominan las respuestas pesimistas. En México casi siempre está por debajo.",
      "Interesa el cambio más que el nivel.", dec=1, nem="CONCON_M_D"),
    S("mx_adelantado", "produccion", "Indicador adelantado compuesto, México", "índice, 100 = tendencia", "M",
      [ocde("OCDE", "DF_KEI/MEX.M.LI", kei(MEASURE="LI"), True)],
      "Combina series que suelen cambiar de rumbo antes que la economía.",
      "Importa la dirección: arriba de 100 y subiendo, la economía está por encima de su tendencia, su paso de largo plazo, y se sigue alejando.",
      "Se recalcula completo cada mes, así que los cambios de rumbo recientes pueden desaparecer."),
    S("us_pib", "produccion", "PIB real, Estados Unidos", "% anual", "T",
      [O("bea", "BEA", "NIPA T1.1.6, línea 1", "https://apps.bea.gov/iTable/", lambda: t.variacion(f.bea_pib(), 4)),
       ocde("OCDE con datos del BEA", "DF_KEI/USA.Q.B1GQ_Q.GY", kei("USA", "Q", MEASURE="B1GQ_Q", TRANSFORMATION="GY"))],
      "Cuánto cambió en un año el valor de todo lo que produce Estados Unidos, sin inflación.",
      "Es el mejor resumen de cuánto pueden comprarle a México desde fuera.",
      "Las noticias citan la tasa anualizada: lo que crecería en un año si todos los trimestres fueran como el último. Es otra cifra.", pais="US"),
    S("us_industria", "produccion", "Producción industrial, Estados Unidos", "% anual", "M",
      [ocde("OCDE con datos de la Reserva Federal", "DF_KEI/USA.M.PRVM.IX.BTE", lambda: anual(kei("USA", MEASURE="PRVM", ACTIVITY="BTE", UNIT_MEASURE="IX")()))],
      "Cuánto cambió en un año lo que producen las fábricas, las minas y las plantas de luz y gas de Estados Unidos.",
      "Es el dato de fuera que más se usa para pronosticar lo que exportan las fábricas de México.",
      "Se revisa durante varios meses.", pais="US"),

    # ----------------------------------------------------------------- empleo
    S("mx_desempleo", "empleo", "Tasa de desocupación, México", "% de la PEA", "M", inegi("DESUNI_M_D"),
      "De cada cien personas que trabajan o buscan trabajo (la PEA), cuántas no trabajaron ni una hora y lo buscaron. Sale de la ENOE, con ajuste estacional, es decir, sin lo que se repite cada año.",
      "Es baja porque sin seguro de desempleo pocos pueden darse el lujo de solo buscar.",
      "No equivale a bienestar: hay que verla con la informalidad y con la subocupación, la de quienes necesitan trabajar más horas.", nem="DESUNI_M_D"),
    S("mx_informalidad", "empleo", "Informalidad laboral, México", "% de los ocupados", "T",
      microdatos("enoe", "informalidad", "SDEM, emp_ppal = 1 entre ocupados (TIL1)"),
      "De cada cien personas que trabajan, cuántas lo hacen sin la protección de la ley laboral o sin seguridad social: por su cuenta y sin registro, en el campo para comer o con un patrón que no las registra.",
      "Es la señal que el desempleo no da: muchos de quienes pierden un empleo formal pasan a uno informal, no a la desocupación.",
      "Calculada aquí con las respuestas de la encuesta de INEGI (los microdatos); coincide con sus boletines. Hay trabajo informal en empresas formales."),
    S("mx_subocupacion", "empleo", "Subocupación, México", "% de los ocupados", "T",
      microdatos("enoe", "subocupacion", "SDEM, sub_o = 1 entre ocupados"),
      "De cada cien personas que trabajan, cuántas necesitan y pueden trabajar más horas de las que consiguen.",
      "Dice cuánto trabajo disponible queda sin usar: si es alta, hay poca presión para que suban los salarios.",
      "Cambia con la época del año: compara con el mismo trimestre del año anterior."),
    S("mx_participacion", "empleo", "Participación económica, México", "% de 15 años y más", "T",
      microdatos("enoe", "participacion", "SDEM, clase1 = 1 entre población de 15 y más"),
      "Parte de la población en edad de trabajar que tiene empleo o lo busca.",
      "Si cae, el desempleo puede bajar por una mala razón: gente que dejó de buscar.",
      "La brecha entre hombres y mujeres es muy amplia y el promedio la esconde."),
    S("mx_imss", "empleo", "Empleo formal en el IMSS, México", "% anual", "M", imss(anual),
      "Cuánto cambió en un año el número de puestos de trabajo registrados en el Instituto Mexicano del Seguro Social, fijos y eventuales.",
      "Sale en los primeros días del mes siguiente, antes que casi todo lo demás. Si crece menos que el número de personas que trabajan, gana terreno la informalidad.",
      "Cuenta puestos y no personas. También sube cuando una empresa registra a quien ya trabajaba sin seguro. No incluye a los trabajadores del gobierno con ISSSTE.", dec=1),
    S("mx_imss_puestos", "empleo", "Puestos de trabajo en el IMSS", "miles de puestos", "M", imss(lambda d: {p: v / 1000 for p, v in d.items()}),
      "Cuántos puestos de trabajo, fijos y eventuales, están registrados en el IMSS el último día del mes.",
      "Mira cuántos se agregaron en doce meses: es la cuenta de empleos formales nuevos que se cita en las noticias.",
      "Cada diciembre se dan de baja cientos de miles de puestos y vuelven en los meses siguientes. Compáralo con el mismo mes de otro año.", dec=0),
    S("mx_immex", "empleo", "Empleo en la industria exportadora (IMMEX)", "% anual", "M", inegi("IMMEX_M", anual),
      "Cuánto cambió en un año el personal de las maquiladoras y otras empresas que importan materiales para fabricar y exportar.",
      "Es el puente entre la demanda de Estados Unidos y el empleo en México.",
      "Cambia cuando entran o salen empresas del programa, no solo cuando contratan.", nem="IMMEX_M"),
    S("mx_salario_nominal", "empleo", "Salario por hora en manufacturas, México", "% anual", "M",
      [ocde("OCDE con datos de INEGI", "DF_KEI/MEX.M.H_EARN.GR.C.Y.GY", kei(MEASURE="H_EARN", TRANSFORMATION="GY"))],
      "Cuánto subió en un año el pago por hora en las fábricas, sin descontar inflación.",
      "Solo dice algo si se compara con los precios.",
      "Solo cubre manufacturas, donde predomina el empleo formal."),
    S("mx_salario_real", "empleo", "Salario real por hora en manufacturas, México", "% anual", "M",
      [ocde("Cálculo propio con datos de INEGI y la OCDE", "mx_salario_nominal deflactado con mx_inflacion", None, None)],
      "Cuánto cambió en un año lo que compra una hora de trabajo en las fábricas.",
      "Si baja de cero, una hora de trabajo compra menos que hace un año. Si sube por mucho tiempo más que lo que se produce en esa hora (la productividad), encarece los costos.",
      "Solo cubre manufacturas, donde predomina el empleo formal."),
    S("us_desempleo", "empleo", "Tasa de desempleo, Estados Unidos", "% de la fuerza laboral", "M",
      bls("LNS14000000", lambda d: d, [ocde("OCDE con datos del BLS", "DF_KEI/USA.M.UNEMP", kei("USA", MEASURE="UNEMP"))]),
      "De cada cien personas que trabajan o buscan trabajo en Estados Unidos, cuántas no lo encuentran.",
      "La Fed debe cuidar el empleo además de los precios, así que también decide con este dato. Afecta además el envío de remesas.",
      "Suele subir cuando la recesión ya empezó.", pais="US", dec=1),
    S("us_nomina", "empleo", "Nómina no agrícola, Estados Unidos", "miles de empleos, cambio en el mes", "M", bls("CES0000000001", t.diferencia, []),
      "Empleos creados o perdidos en el mes fuera del campo.",
      "Es el dato mensual que más mueve al dólar y a los bonos.",
      "Se revisa dos veces y luego una más al año.", pais="US", dec=0),

    # ---------------------------------------------------------------- externo
    S("mx_balanza", "externo", "Balanza comercial, México", "millones de dólares", "M", inegi("BALCOM_M_D"),
      "Lo que México vende al exterior menos lo que compra, solo en mercancías, con ajuste estacional, es decir, sin lo que se repite cada año.",
      "Mejora si sube lo que se vende o si cae lo que se compra. Son noticias opuestas.",
      "Un déficit, comprar más de lo que se vende, no es malo por sí mismo: importa qué se compra y cómo se paga.", dec=0, nem="BALCOM_M_D"),
    S("mx_exportaciones", "externo", "Exportaciones de mercancías, México", "miles de millones de dólares", "M",
      [ocde("OCDE con datos de INEGI y Banxico", "DF_KEI/MEX.M.EX.USD._T.Y", kei(MEASURE="EX", UNIT_MEASURE="USD"))],
      "Valor de las mercancías que México vende al exterior cada mes, con ajuste estacional, es decir, sin lo que se repite cada año.",
      "La mayor parte sale de las fábricas, así que sube y baja con la industria de Estados Unidos.",
      "Cuenta el valor completo de cada producto, también el de las piezas importadas que lleva.", dec=1),
    S("mx_importaciones", "externo", "Importaciones de mercancías, México", "miles de millones de dólares", "M",
      [ocde("OCDE con datos de INEGI y Banxico", "DF_KEI/MEX.M.IM.USD._T.Y", kei(MEASURE="IM", UNIT_MEASURE="USD"))],
      "Valor de las mercancías que México compra al exterior cada mes, con ajuste estacional, es decir, sin lo que se repite cada año.",
      "La mayoría son materiales y piezas para fabricar: una caída puede anticipar menos exportaciones.",
      "Suben también cuando se encarece el petróleo, aunque se compre lo mismo.", dec=1),
    S("mx_remesas_mes", "externo", "Remesas mensuales", "millones de dólares", "M", [banxico("SE27803")],
      "Dinero que envían a sus familias quienes trabajan en el exterior.",
      "Sigue al empleo de los migrantes en Estados Unidos y sostiene el consumo de muchos hogares.",
      "Cambia mucho con la época del año: mayo y diciembre siempre son altos.", dec=0),
    S("mx_ied", "externo", "Inversión extranjera directa, México", "miles de millones de dólares, 12 meses", "T", ied("total"),
      "Lo que empresas de otros países pusieron en doce meses en negocios de México que son suyos o en los que tienen voz: plantas nuevas, ganancias que dejan aquí y préstamos a sus filiales.",
      "Es dinero que no se va de un día para otro, a diferencia del que compra bonos o acciones.",
      "La mayor parte son ganancias que se quedan en empresas ya instaladas, no plantas nuevas. Los trimestres recientes se corrigen varias veces.", dec=1),
    S("mx_ied_nueva", "externo", "Inversión extranjera nueva, México", "miles de millones de dólares, 12 meses", "T", ied("nueva"),
      "La parte de la inversión extranjera directa que es dinero recién llegado: plantas, ampliaciones y compras de empresas. No cuenta ganancias reinvertidas ni préstamos entre filiales.",
      "Es la que dice si de verdad llegan proyectos por la cercanía con Estados Unidos, lo que se conoce como nearshoring.",
      "Una sola compra grande cambia el año completo. Conviene ver varios.", dec=1),
    S("us_imp_mexico", "externo", "Peso de México en las importaciones de Estados Unidos", "% del total, 12 meses", "M", peso_en_eua("2010"),
      "De cada cien dólares que Estados Unidos importa en bienes, cuántos vienen de México.",
      "Compáralo con China y Canadá para ver quién gana mercado.",
      "Puede subir porque otros caen, sin que México exporte más.", pais="US", dec=1),
    S("us_imp_china", "externo", "Peso de China en las importaciones de Estados Unidos", "% del total, 12 meses", "M", peso_en_eua("5700"),
      "De cada cien dólares que Estados Unidos importa en bienes, cuántos vienen de China.",
      "Su caída abrió espacio para México, Vietnam y otros países.",
      "No capta bienes chinos que entran ensamblados desde terceros países.", pais="US", dec=1),
    S("us_imp_canada", "externo", "Peso de Canadá en las importaciones de Estados Unidos", "% del total, 12 meses", "M", peso_en_eua("1220"),
      "De cada cien dólares que Estados Unidos importa en bienes, cuántos vienen de Canadá.",
      "Sirve de contraste con México: mismo tratado comercial, distintos productos.",
      "Depende mucho del precio del petróleo.", pais="US", dec=1),
    S("petroleo_wti", "externo", "Petróleo WTI", "dólares por barril", "M",
      [O("eia", "EIA", "RWTC", "https://www.eia.gov/dnav/pet/pet_pri_spt_s1_d.htm", lambda: t.mensual(f.eia_wti()))],
      "Precio del barril que sirve de referencia en Estados Unidos (West Texas Intermediate), promedio del mes.",
      "Si sube, el gobierno recibe más por el petróleo que vende, pero también cuesta más importar gasolina.",
      "La mezcla mexicana, el petróleo que exporta el país, se vende más barata que el WTI.", pais="MUNDO"),

    # ---------------------------------------------------- finanzas públicas
    S("mx_balance", "finanzas", "Balance del sector público, México", "% del PIB, 12 meses", "M", fiscal("balance"),
      "Lo que recibió el sector público en doce meses menos lo que gastó, como parte del PIB. Junta al gobierno federal, Pemex, la CFE, el IMSS y el ISSSTE.",
      "Si es negativo hay déficit: gastó más de lo que recibió y pidió prestada la diferencia.",
      "Es el balance presupuestario. Hacienda publica otra medida más amplia, los requerimientos financieros (RFSP), con un déficit un poco mayor.", dec=1),
    S("mx_balance_primario", "finanzas", "Balance primario del sector público, México", "% del PIB, 12 meses", "M", fiscal("primario"),
      "El mismo balance, sin contar los intereses de la deuda.",
      "Si es positivo, alcanza para pagar una parte de los intereses. Si es negativo, todos los intereses se pagan con deuda nueva.",
      "Que sea positivo no basta: si los intereses crecen más rápido que la economía, la deuda sigue subiendo como parte del PIB.", dec=1),
    S("mx_ingresos", "finanzas", "Ingresos del sector público, México", "% del PIB, 12 meses", "M", fiscal("ingresos"),
      "Todo lo que recibió el sector público en doce meses sin pedir prestado: impuestos, petróleo, cuotas del IMSS y del ISSSTE y venta de electricidad.",
      "Si sube sin que suba lo que se recauda en impuestos, conviene ver de dónde viene.",
      "Un ingreso que no se repite, como el que a veces entrega Banxico o la venta de un activo, lo sube un año y desaparece al siguiente.", dec=1),
    S("mx_tributarios", "finanzas", "Recaudación de impuestos, México", "% del PIB, 12 meses", "M", fiscal("tributarios"),
      "Lo que recaudó el gobierno federal en doce meses con sus impuestos: sobre la renta (ISR), al valor agregado (IVA), a gasolinas, tabaco y otros (IEPS) y a las importaciones.",
      "Es el ingreso más firme del gobierno. Sube cuando la economía crece, cuando se cobra mejor o cuando cambia una tasa.",
      "No incluye las cuotas del IMSS ni los impuestos de estados y municipios. Por eso es menor que la cifra que compara la OCDE entre países.", dec=1),
    S("mx_gasto", "finanzas", "Gasto del sector público, México", "% del PIB, 12 meses", "M", fiscal("gasto"),
      "Todo lo que pagó el sector público en doce meses: sueldos, pensiones, programas, obras, lo que reparte a los estados y los intereses de la deuda.",
      "Compáralo con los ingresos: la distancia entre los dos es el déficit.",
      "Buena parte ya está comprometida antes de empezar el año: pensiones, intereses y lo que toca por ley a los estados.", dec=1),
    S("mx_intereses", "finanzas", "Intereses de la deuda pública, México", "% del PIB, 12 meses", "M", fiscal("intereses"),
      "Lo que pagó el sector público en doce meses por intereses, comisiones y otros gastos de su deuda. Hacienda lo llama costo financiero.",
      "Lo que se va en intereses no se puede usar en otra cosa. Sube con la deuda y con las tasas.",
      "Va con retraso: la deuda contratada a tasa fija se encarece hasta que vence y se renueva.", dec=1),
    S("mx_deuda", "finanzas", "Deuda neta del sector público, México", "% del PIB", "M", fiscal("deuda"),
      "Lo que deben el gobierno federal, las empresas públicas y la banca de desarrollo, menos el dinero que tienen disponible, como parte del PIB.",
      "Importa hacia dónde va. Sube cuando la deuda crece más rápido que la economía.",
      "Es la medida de Banxico. Hacienda cita otra más amplia, el saldo histórico de los requerimientos (SHRFSP), que es mayor. Las dos suben también cuando sube el dólar.", dec=1),

    # -------------------------------------------------------------- bienestar
    S("mx_gini", "bienestar", "Desigualdad, coeficiente de Gini", "0 = igualdad, 100 = máxima", "A",
      microdatos("enigh", "gini_deciles", "ing_cor por deciles de hogares, como lo publica INEGI"),
      "Resume en un número qué tan repartido está el ingreso habitual de los hogares: 0 si todos reciben lo mismo, 100 si uno lo recibe todo.",
      "Un punto de cambio es mucho: la desigualdad se mueve en décadas.",
      "Las encuestas captan mal a los más ricos, así que subestima la desigualdad.", dec=1),
    S("mx_razon_deciles", "bienestar", "Ingreso del decil más rico entre el más pobre", "veces", "A",
      microdatos("enigh", "razon", "ing_cor promedio, decil X / decil I"),
      "Cuántas veces cabe el ingreso promedio del 10 % de hogares más pobres en el del 10 % más rico.",
      "Más fácil de comunicar que el Gini y sensible a lo que pasa en los extremos.",
      "Ordena hogares, no personas: los hogares pobres suelen ser más grandes o más viejos.", dec=1),
]

for _id, _ind, _nom, _uni, _dec, _mide, _lee, _ojo in [
    ("mx_pobreza", "SI.POV.NAHC", "Pobreza, medición nacional", "% de la población", 1,
     "Personas con ingreso insuficiente y al menos una carencia social: salud, educación, vivienda, seguridad social, servicios o alimentación.",
     "Mira por separado el ingreso y las carencias: pueden moverse en sentido opuesto.",
     "Sale cada dos años, de la encuesta de ingresos y gastos de los hogares (ENIGH). Desde 2025 la calcula INEGI en lugar del Coneval."),
    ("mx_pobreza_intl", "SI.POV.LMIC", "Pobreza, línea internacional", "% de la población", 1,
     "Personas que viven con menos del mínimo que fija el Banco Mundial para países de ingreso medio bajo.",
     "Sirve para comparar países; la nacional sirve para evaluar política en México.",
     "Ese mínimo se corrige cuando se vuelve a medir lo que cuesta vivir en cada país, y entonces cambia toda la serie."),
    ("mx_pib_pc", "NY.GDP.PCAP.PP.KD", "PIB por habitante", "dólares internacionales constantes", 0,
     "Producción por persona, sin inflación y corregida por diferencias de precios entre países.",
     "Es la medida básica de desarrollo a largo plazo.",
     "Es un promedio: puede crecer sin que mejore la mayoría."),
    ("mx_remesas", "BX.TRF.PWKR.DT.GD.ZS", "Remesas", "% del PIB", 1,
     "Dinero que envían a sus familias quienes trabajan en el exterior.",
     "Sostienen el consumo en Michoacán, Guerrero, Zacatecas y otros estados con mucha migración.",
     "En pesos dependen del tipo de cambio: con peso fuerte rinden menos."),
    ("mx_esperanza", "SP.DYN.LE00.IN", "Esperanza de vida", "años", 1,
     "Años que viviría en promedio alguien nacido hoy con la mortalidad actual.",
     "Resume salud, seguridad y condiciones de vida en un solo número.",
     "La caída de 2020 y 2021 es la pandemia."),
]:
    SERIES.append(S(_id, "bienestar", _nom, _uni, "A",
                    [O("banco_mundial", "Banco Mundial" + (" con datos de la ENIGH" if _ind.startswith("SI.") else ""), _ind, f"https://data.worldbank.org/indicator/{_ind}?locations=MX",
                       lambda i=_ind: f.banco_mundial(i), not _ind.startswith("SI.POV.NAHC"))], _mide, _lee, _ojo, dec=_dec))

# Series que se calculan con otras ya cargadas.
DERIVADAS = {
    "mx_tasa_real": lambda d: t.resta(d["mx_tasa_objetivo"], d["mx_inflacion"]),
    "mx_tasa_real_ex": lambda d: t.resta(d["mx_tasa_objetivo"], d["mx_esperada_12m"]),
    "mx_sorpresa": lambda d: t.resta(d["mx_inflacion_mes"], d["mx_esperada_mes"]),
    "dif_tasas": lambda d: t.resta(d["mx_tasa_objetivo"], d["us_tasa_fed"]),
    "mx_salario_real": lambda d: t.deflacta(d["mx_salario_nominal"], d["mx_inflacion"]),
}

# Indicadores de las 32 entidades, calculados con los microdatos de la ENOE. La clave es la del catálogo de entidades de INEGI; 00 es el país.
ENTIDADES = {f"{i:02d}": n for i, n in enumerate((
    "Nacional", "Aguascalientes", "Baja California", "Baja California Sur", "Campeche", "Coahuila", "Colima", "Chiapas", "Chihuahua", "Ciudad de México",
    "Durango", "Guanajuato", "Guerrero", "Hidalgo", "Jalisco", "Estado de México", "Michoacán", "Morelos", "Nayarit", "Nuevo León", "Oaxaca", "Puebla",
    "Querétaro", "Quintana Roo", "San Luis Potosí", "Sinaloa", "Sonora", "Tabasco", "Tamaulipas", "Tlaxcala", "Veracruz", "Yucatán", "Zacatecas"))}
ESTATALES = [
    dict(id="informalidad", nombre="Informalidad laboral", unidad="% de los ocupados", dec=1,
         mide="Ocupados sin la protección de la ley laboral o sin seguridad social, como parte de todos los ocupados del estado.",
         lee="Compara cada estado con la tasa nacional y con su propio pasado. Las distancias entre estados son enormes y cambian despacio.",
         ojo="Sale de una encuesta: unas décimas de diferencia entre dos estados pueden ser solo azar de la muestra. Son datos originales, sin ajuste estacional."),
    dict(id="desocupacion", nombre="Desocupación", unidad="% de la PEA", dec=1,
         mide="Personas de 15 años y más que no trabajaron y buscaron empleo, como parte de la población económicamente activa del estado.",
         lee="Una tasa baja no siempre es buena noticia: en varios estados convive con una informalidad muy alta. Mira las dos juntas.",
         ojo="En cada estado la muestra capta pocos desocupados, así que la tasa brinca de un trimestre a otro. Es dato original: no la compares con la tasa mensual del tema Empleo, que lleva ajuste estacional."),
]

# Avisos que INEGI publicó sobre un estado y un trimestre en particular.
NOTAS_ESTATALES = [
    dict(clave="12", periodo="2023-Q4", url="https://www.inegi.org.mx/contenidos/saladeprensa/boletines/2024/enoe/enoe2024_02.pdf",
         texto="El huracán Otis interrumpió la encuesta en Guerrero el 25 de octubre de 2023. El dato del cuarto trimestre de 2023 sale sobre todo de las entrevistas de octubre y no refleja el impacto del huracán."),
]


def estados():
    """Desocupación e informalidad por entidad y trimestre. La primera fila es el país."""
    enoe = f.microdatos("enoe", "estados")
    pais = {i["id"]: f.microdatos("enoe", i["id"]) for i in ESTATALES}
    return dict(fuente="INEGI, microdatos de la ENOE", url="https://www.inegi.org.mx/programas/enoe/15ymas/", periodos=list(enoe), indicadores=ESTATALES, notas=NOTAS_ESTATALES,
                filas=[dict(clave=k, nombre=n, **{i["id"]: [round(pais[i["id"]][p] if k == "00" else enoe[p][k][i["id"]], 4) for p in enoe] for i in ESTATALES})
                       for k, n in ENTIDADES.items()])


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


# Último dato diario para la portada, con sus fuentes en orden de preferencia.
DIARIAS = {
    "usdmxn": [lambda: f.banxico("SF43718"), f.bce_usdmxn],
    "mx_tasa_objetivo": [lambda: f.banxico("SF61745"), lambda: f.bis_tasa("MX")],
    "us_tasa_fed": [f.ny_fed],
    "us_bono10": [f.tesoro_10],
    "petroleo_wti": [f.eia_wti],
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
              ("PIBPC_T", "PIB trimestral"), ("ACTIND", "Actividad industrial"), ("DESUNI", "Empleo (ENOE)"), ("CONCON", "Confianza del consumidor"),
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
