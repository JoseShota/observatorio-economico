"""Lo que hay que saber de cada serie para escribir sobre ella sin equivocarse. Es lo fijo: no cambia cuando llega un dato.

El catálogo (app/catalogo.py) dice de dónde sale una serie y cómo se lee. Aquí va lo que necesita una regla para redactar:

    texto       cómo se llama dentro de una oración, con su artículo
    ajuste      "original", "desestacionalizado" (sin los efectos de cada temporada) o None si no aplica, como en una tasa
    real        "real" (sin inflación), "nominal" o None si no aplica
    calculo     qué se calculó aquí sobre el dato de la fuente, o None
    resume      cómo se pasa de días a meses: "promedio del mes" o "cierre del mes"
    rango       [de, a] contra el que se compara, y rango_texto con su nombre
    meses       cuántos meses hay que promediar para juzgarla: 3 si brinca de un mes a otro
    junto       las series con las que conviene leerla
    tarda       días entre el fin del periodo y su publicación; negativo si se conoce antes de que termine

El ajuste se comprobó en el nemónico de INEGI (terminan en _D las desestacionalizadas y en _O las originales) y en el campo ADJUSTMENT de la OCDE.
"""
ORIGINAL, AJUSTADO, REAL, NOMINAL = "original", "desestacionalizado", "real", "nominal"
PROMEDIO, CIERRE = "promedio del mes", "cierre del mes"
ANUAL, AQUI, ENCUESTA = "la variación anual se calcula aquí", "se calcula aquí", "se calcula aquí con los microdatos"
EN_PIB = "la suma de doce meses y su parte del PIB se calculan aquí"
ARANCEL = "el arancel entre el valor de lo importado se divide aquí"
BANXICO = dict(rango=[2, 4], rango_texto="el rango de Banxico")
# Niveles que casi siempre crecen: su último dato saldría siempre «inusualmente alto», así que van sin regla y se miden por su cambio en un año.
CRECEN = {"mx_igae_indice", "mx_reservas", "mx_exportaciones", "mx_importaciones", "mx_remesas_mes", "mx_pib_pc", "mx_esperanza", "mx_imss_puestos", "mx_minimo", "mx_viajeros"}

# La clave corta de cada serie, como las de una pantalla de cotizaciones. Sale en las tablas, y se escribe en el buscador del encabezado.
CLAVES = dict(
    mx_inflacion="INFL", mx_subyacente="SUBY", mx_inflacion_q="INFLQ", mx_subyacente_q="SUBYQ", mx_inflacion_mes="INFLM", mx_esperada_mes="ESPM", mx_esperada_mes_siguiente="ESPMS", mx_sorpresa="SORP",
    mx_esperada_12m="ESP12", mx_inflacion_alimentos="ALIM", us_inflacion="INFLEU", mx_tasa_objetivo="BANX", us_tasa_fed="FED", mx_tasa_real="REALOB", mx_tasa_real_ex="REAL", dif_tasas="DIFTAS", mx_cetes28="CETES",
    mx_bono10="BONO10", us_bono10="TESORO", usdmxn="USDMXN", mx_reservas="RESERV", mx_pib="PIB", mx_igae="IGAE", mx_igae_indice="IGAEN", mx_industria="INDUST", mx_manufactura="MANUF", mx_inversion="INVER",
    mx_consumo="CONSUM", mx_menudeo="MENUD", mx_confianza="CONFI", mx_adelantado="ADELAN", us_pib="PIBEU", us_industria="INDEU", mx_desempleo="DESOC", mx_informalidad="INFOR", mx_subocupacion="SUBOC",
    mx_participacion="PARTI", mx_immex="IMMEX", mx_salario_nominal="SALAR", mx_salario_real="SALREA", us_desempleo="DESEU", us_nomina="NOMINA", mx_balanza="BALAN", mx_exportaciones="EXPOR", mx_importaciones="IMPOR",
    mx_remesas_mes="REMES", us_imp_mexico="EUMEX", us_imp_china="EUCHN", us_imp_canada="EUCAN", petroleo_wti="WTI", mx_gini="GINI", mx_razon_deciles="DECIL", mx_pobreza="POBRE", mx_pobreza_intl="POBINT",
    mx_pib_pc="PIBPC", mx_remesas="REMPIB", mx_esperanza="VIDA",
    mx_pib_primarias="PIBCAM", mx_pib_secundarias="PIBIND", mx_pib_terciarias="PIBSER", mx_construccion="CONSTR", mx_imss="IMSS", mx_imss_puestos="IMSSN", mx_credito="CRED", mx_credito_empresas="CREDEM",
    mx_credito_consumo="CREDCO", mx_credito_vivienda="CREDVI", mx_ied="IED", mx_ied_nueva="IEDNUE", mx_balance="BALPUB", mx_balance_primario="PRIMAR", mx_ingresos="INGPUB", mx_tributarios="IMPUES",
    mx_gasto="GASPUB", mx_intereses="INTER", mx_deuda="DEUDA",
    mx_esperada_4a="ESP4A", mx_implicita="IMPLIC", mx_cetes364="CET1A", mx_udi10="UDI10", mx_tcr="TCREAL", mx_efectivo="EFECT", mx_demanda="DEMAND", mx_minimo="MINIMO", mx_minimo_real="MINREA", mx_viajeros="VIAJE",
    petroleo_mexico="MEZCLA", us_arancel_mexico="ARAMEX", us_arancel_canada="ARACAN", us_arancel_china="ARACHN", us_arancel="ARANC", mx_incertidumbre="INCERT", us_incertidumbre_comercial="INCCOM",
    riesgo_geopolitico="RIESGO", us_condiciones="CONFIN")


def F(texto, ajuste=None, real=None, calculo=None, resume=None, rango=None, rango_texto=None, meses=1, junto=(), tarda=None):
    return dict(texto=texto, ajuste=ajuste, real=real, calculo=calculo, resume=resume, rango=rango, rango_texto=rango_texto, meses=meses, junto=list(junto), tarda=tarda)


FICHAS = dict(
    # precios
    mx_inflacion=F("la inflación", ORIGINAL, junto=["mx_subyacente"], tarda=9, **BANXICO),
    mx_subyacente=F("la inflación subyacente", ORIGINAL, junto=["mx_inflacion"], tarda=9, **BANXICO),
    mx_inflacion_q=F("la inflación de la quincena", ORIGINAL, junto=["mx_subyacente_q"], tarda=8, **BANXICO),
    mx_subyacente_q=F("la inflación subyacente de la quincena", ORIGINAL, junto=["mx_inflacion_q"], tarda=8, **BANXICO),
    mx_inflacion_mes=F("la inflación del mes", ORIGINAL, junto=["mx_esperada_mes"], tarda=9),
    mx_esperada_mes=F("la inflación del mes que esperan los especialistas", junto=["mx_inflacion_mes"], tarda=1),
    mx_esperada_mes_siguiente=F("la inflación que esperan los especialistas para el mes siguiente", tarda=1),
    mx_sorpresa=F("la sorpresa de inflación", ORIGINAL, calculo=AQUI, junto=["mx_inflacion_mes", "mx_esperada_mes"], tarda=9),
    mx_esperada_12m=F("la inflación esperada a doce meses", junto=["mx_inflacion"], tarda=1, **BANXICO),
    mx_esperada_4a=F("la inflación esperada de uno a cuatro años", junto=["mx_esperada_12m", "mx_implicita"], tarda=1, **BANXICO),
    mx_implicita=F("la inflación implícita a diez años", calculo=AQUI, resume=PROMEDIO, junto=["mx_esperada_4a", "mx_bono10", "mx_udi10"], tarda=0),
    mx_inflacion_alimentos=F("la inflación de alimentos", ORIGINAL, junto=["mx_inflacion"], tarda=9),
    us_inflacion=F("la inflación de Estados Unidos", ORIGINAL, calculo=ANUAL, junto=["mx_inflacion"], tarda=14),
    # tasas y peso
    mx_tasa_objetivo=F("la tasa de Banxico", real=NOMINAL, resume=CIERRE, junto=["us_tasa_fed", "mx_tasa_real_ex"], tarda=-31),
    us_tasa_fed=F("la tasa de la Reserva Federal", real=NOMINAL, resume=CIERRE, junto=["mx_tasa_objetivo"], tarda=-31),
    mx_tasa_real=F("la tasa real observada", real=REAL, calculo=AQUI, resume=CIERRE, tarda=9),
    mx_tasa_real_ex=F("la tasa real", real=REAL, calculo=AQUI, resume=CIERRE, junto=["mx_tasa_objetivo", "mx_esperada_12m"], tarda=1),
    dif_tasas=F("la diferencia de tasas con Estados Unidos", real=NOMINAL, calculo=AQUI, resume=CIERRE, junto=["usdmxn"], tarda=-31),
    mx_cetes28=F("la tasa de Cetes a 28 días", real=NOMINAL, resume=PROMEDIO, junto=["mx_tasa_objetivo"], tarda=0),
    mx_cetes364=F("la tasa de Cetes a un año", real=NOMINAL, resume=PROMEDIO, junto=["mx_tasa_objetivo", "mx_cetes28"], tarda=0),
    mx_bono10=F("la tasa del bono mexicano a diez años", real=NOMINAL, resume=PROMEDIO, junto=["us_bono10"], tarda=0),
    mx_udi10=F("la tasa del bono a diez años sin inflación", real=REAL, resume=PROMEDIO, junto=["mx_bono10", "mx_implicita"], tarda=0),
    us_bono10=F("la tasa del bono del Tesoro a diez años", real=NOMINAL, resume=PROMEDIO, tarda=0),
    usdmxn=F("el dólar", real=NOMINAL, resume=PROMEDIO, junto=["dif_tasas"], tarda=0),
    mx_tcr=F("el tipo de cambio real", ORIGINAL, REAL, junto=["usdmxn", "mx_exportaciones"], tarda=63),
    mx_reservas=F("las reservas internacionales", ORIGINAL, NOMINAL, resume=CIERRE, tarda=5),
    mx_credito=F("el crédito de los bancos", ORIGINAL, REAL, calculo=ANUAL, junto=["mx_tasa_objetivo", "mx_consumo"], tarda=31),
    mx_credito_empresas=F("el crédito a empresas", ORIGINAL, REAL, calculo=ANUAL, junto=["mx_credito", "mx_inversion"], tarda=31),
    mx_credito_consumo=F("el crédito al consumo", ORIGINAL, REAL, calculo=ANUAL, junto=["mx_credito", "mx_consumo"], tarda=31),
    mx_credito_vivienda=F("el crédito a la vivienda", ORIGINAL, REAL, calculo=ANUAL, junto=["mx_credito", "mx_construccion"], tarda=31),
    mx_efectivo=F("el dinero en efectivo", ORIGINAL, REAL, calculo=ANUAL, junto=["mx_consumo", "mx_informalidad"], tarda=31),
    # producción
    mx_pib=F("la economía", AJUSTADO, REAL, calculo=ANUAL, junto=["mx_igae"], tarda=54),
    mx_pib_primarias=F("la producción del campo", AJUSTADO, REAL, calculo=ANUAL, junto=["mx_pib", "mx_inflacion_alimentos"], tarda=54),
    mx_pib_secundarias=F("la producción de la industria", AJUSTADO, REAL, calculo=ANUAL, junto=["mx_pib", "mx_industria"], tarda=54),
    mx_pib_terciarias=F("la producción de los servicios", AJUSTADO, REAL, calculo=ANUAL, junto=["mx_pib", "mx_menudeo"], tarda=54),
    mx_igae=F("la economía", AJUSTADO, REAL, calculo=ANUAL, junto=["mx_igae_indice"], tarda=54),
    mx_igae_indice=F("el nivel de la economía", AJUSTADO, REAL, junto=["mx_igae"], tarda=54),
    mx_industria=F("la industria", AJUSTADO, REAL, calculo=ANUAL, junto=["mx_manufactura", "us_industria"], tarda=41),
    mx_manufactura=F("la producción de las fábricas", ORIGINAL, REAL, meses=3, junto=["us_industria"], tarda=41),
    mx_construccion=F("la construcción", AJUSTADO, REAL, calculo=ANUAL, meses=3, junto=["mx_inversion", "mx_industria"], tarda=41),
    mx_inversion=F("la inversión", AJUSTADO, REAL, calculo=ANUAL, meses=3, junto=["mx_consumo"], tarda=65),
    mx_demanda=F("la demanda total", AJUSTADO, REAL, calculo=ANUAL, junto=["mx_pib", "mx_importaciones"], tarda=80),
    mx_consumo=F("el consumo de los hogares", ORIGINAL, REAL, meses=3, junto=["mx_salario_real", "mx_remesas_mes"], tarda=65),
    mx_menudeo=F("las ventas al menudeo", AJUSTADO, REAL, calculo=ANUAL, meses=3, junto=["mx_consumo"], tarda=50),
    mx_confianza=F("la confianza del consumidor", AJUSTADO, junto=["mx_consumo"], tarda=7),
    mx_adelantado=F("el indicador adelantado", AJUSTADO, junto=["mx_igae"], tarda=15),
    us_pib=F("la economía de Estados Unidos", AJUSTADO, REAL, calculo=ANUAL, junto=["us_industria"], tarda=30),
    us_industria=F("la industria de Estados Unidos", AJUSTADO, REAL, calculo=ANUAL, junto=["mx_manufactura"], tarda=17),
    # empleo
    mx_desempleo=F("la desocupación", AJUSTADO, meses=3, junto=["mx_informalidad", "mx_subocupacion"], tarda=25),
    mx_informalidad=F("la informalidad", ORIGINAL, calculo=ENCUESTA, junto=["mx_desempleo"], tarda=55),
    mx_subocupacion=F("la subocupación", ORIGINAL, calculo=ENCUESTA, junto=["mx_desempleo"], tarda=55),
    mx_participacion=F("la participación laboral", ORIGINAL, calculo=ENCUESTA, junto=["mx_desempleo"], tarda=55),
    mx_imss=F("el empleo formal", ORIGINAL, calculo=ANUAL, junto=["mx_informalidad", "mx_igae"], tarda=8),
    mx_imss_puestos=F("el número de puestos en el IMSS", ORIGINAL, junto=["mx_imss"], tarda=8),
    mx_immex=F("el empleo en la industria exportadora", ORIGINAL, calculo=ANUAL, junto=["mx_manufactura"], tarda=54),
    mx_salario_nominal=F("el salario en las fábricas, sin descontar la inflación", AJUSTADO, NOMINAL, meses=3, junto=["mx_salario_real"]),
    mx_salario_real=F("el salario en las fábricas, descontada la inflación", AJUSTADO, REAL, calculo=AQUI, meses=3, junto=["mx_consumo"]),
    mx_minimo=F("el salario mínimo", ORIGINAL, NOMINAL, junto=["mx_minimo_real"], tarda=33),
    mx_minimo_real=F("el salario mínimo, descontada la inflación", ORIGINAL, REAL, calculo=ANUAL, junto=["mx_minimo", "mx_inflacion"], tarda=33),
    us_desempleo=F("el desempleo de Estados Unidos", AJUSTADO, junto=["us_nomina"], tarda=7),
    us_nomina=F("el empleo de Estados Unidos", AJUSTADO, calculo="el cambio en el mes se calcula aquí", meses=3, junto=["us_desempleo"], tarda=7),
    # sector externo
    mx_balanza=F("la balanza comercial", AJUSTADO, NOMINAL, meses=3, junto=["mx_exportaciones", "mx_importaciones"], tarda=24),
    mx_exportaciones=F("las exportaciones", AJUSTADO, NOMINAL, meses=3, junto=["us_industria"], tarda=24),
    mx_importaciones=F("las importaciones", AJUSTADO, NOMINAL, meses=3, junto=["mx_exportaciones"], tarda=24),
    mx_remesas_mes=F("las remesas", ORIGINAL, NOMINAL, junto=["us_desempleo", "usdmxn"], tarda=32),
    mx_ied=F("la inversión extranjera", ORIGINAL, NOMINAL, calculo="la suma de cuatro trimestres se calcula aquí", junto=["mx_ied_nueva", "mx_inversion"], tarda=55),
    mx_ied_nueva=F("la inversión extranjera nueva", ORIGINAL, NOMINAL, calculo="la suma de cuatro trimestres se calcula aquí", junto=["mx_ied"], tarda=55),
    us_imp_mexico=F("el peso de México en lo que importa Estados Unidos", ORIGINAL, NOMINAL, calculo="la suma de doce meses se calcula aquí", junto=["us_imp_china", "us_imp_canada"], tarda=37),
    us_imp_china=F("el peso de China en lo que importa Estados Unidos", ORIGINAL, NOMINAL, calculo="la suma de doce meses se calcula aquí", junto=["us_imp_mexico"], tarda=37),
    us_imp_canada=F("el peso de Canadá en lo que importa Estados Unidos", ORIGINAL, NOMINAL, calculo="la suma de doce meses se calcula aquí", junto=["us_imp_mexico"], tarda=37),
    mx_viajeros=F("el gasto de los viajeros del extranjero", ORIGINAL, NOMINAL, junto=["usdmxn", "mx_tcr"], tarda=45),
    us_arancel_mexico=F("el arancel efectivo de Estados Unidos a México", ORIGINAL, calculo=ARANCEL, junto=["us_arancel", "us_arancel_china", "us_imp_mexico"], tarda=38),
    us_arancel_canada=F("el arancel efectivo de Estados Unidos a Canadá", ORIGINAL, calculo=ARANCEL, junto=["us_arancel_mexico", "us_imp_canada"], tarda=38),
    us_arancel_china=F("el arancel efectivo de Estados Unidos a China", ORIGINAL, calculo=ARANCEL, junto=["us_arancel_mexico", "us_imp_china"], tarda=38),
    us_arancel=F("el arancel efectivo de Estados Unidos a todos los países", ORIGINAL, calculo=ARANCEL, junto=["us_arancel_mexico", "us_incertidumbre_comercial"], tarda=38),
    mx_incertidumbre=F("la incertidumbre económica en México", meses=3, junto=["mx_inversion", "us_incertidumbre_comercial"], tarda=3),
    us_incertidumbre_comercial=F("la incertidumbre comercial en Estados Unidos", meses=3, junto=["us_arancel", "mx_exportaciones"], tarda=3),
    riesgo_geopolitico=F("el riesgo geopolítico", meses=3, junto=["petroleo_wti", "usdmxn"], tarda=3),
    us_condiciones=F("el freno de las condiciones financieras de Estados Unidos", junto=["us_tasa_fed", "us_bono10", "us_industria"], tarda=22),
    petroleo_mexico=F("el petróleo mexicano", real=NOMINAL, resume=PROMEDIO, junto=["petroleo_wti", "mx_ingresos"], tarda=0),
    petroleo_wti=F("el petróleo", real=NOMINAL, resume=PROMEDIO, junto=["petroleo_mexico"], tarda=0),
    # finanzas públicas
    mx_balance=F("el balance del sector público", ORIGINAL, calculo=EN_PIB, junto=["mx_balance_primario", "mx_intereses"], tarda=30),
    mx_balance_primario=F("el balance del sector público sin intereses", ORIGINAL, calculo=EN_PIB, junto=["mx_balance", "mx_intereses"], tarda=30),
    mx_ingresos=F("lo que recibe el sector público", ORIGINAL, calculo=EN_PIB, junto=["mx_gasto", "mx_tributarios"], tarda=30),
    mx_tributarios=F("la recaudación de impuestos", ORIGINAL, calculo=EN_PIB, junto=["mx_ingresos", "mx_igae"], tarda=30),
    mx_gasto=F("el gasto del sector público", ORIGINAL, calculo=EN_PIB, junto=["mx_ingresos", "mx_intereses"], tarda=30),
    mx_intereses=F("lo que cuestan los intereses de la deuda", ORIGINAL, calculo=EN_PIB, junto=["mx_deuda", "mx_bono10"], tarda=30),
    mx_deuda=F("la deuda del sector público", ORIGINAL, calculo="su parte del PIB se calcula aquí", junto=["mx_balance", "mx_intereses"], tarda=30),
    # bienestar
    mx_gini=F("la desigualdad", ORIGINAL, calculo=ENCUESTA, junto=["mx_razon_deciles"]),
    mx_razon_deciles=F("la distancia entre los hogares más ricos y los más pobres", ORIGINAL, calculo=ENCUESTA, junto=["mx_gini"]),
    mx_pobreza=F("la pobreza", ORIGINAL, junto=["mx_gini"]),
    mx_pobreza_intl=F("la pobreza con la línea internacional", ORIGINAL, junto=["mx_pobreza"]),
    mx_pib_pc=F("el producto por habitante", ORIGINAL, REAL, junto=["mx_pobreza"]),
    mx_remesas=F("las remesas como parte de la economía", ORIGINAL, junto=["mx_remesas_mes"]),
    mx_esperanza=F("la esperanza de vida", ORIGINAL, junto=["mx_pobreza"]))


def clase(id):
    """Qué tipo de dato es, en una línea: original o desestacionalizado, con o sin inflación, y si algo se calculó aquí."""
    f = FICHAS[id]
    partes = [f"dato {f['ajuste']}" if f["ajuste"] else None, {REAL: "descontada la inflación", NOMINAL: "sin descontar la inflación"}.get(f["real"]), f["resume"]]
    return " ".join(x[0].upper() + x[1:] + "." for x in (", ".join(p for p in partes if p), f["calculo"]) if x)
