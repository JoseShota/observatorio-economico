"""Una serie en pocas palabras: cómo se llama, de cuándo es, su cifra y su lugar en diez años. Lo usan /temas, cada página de tema y la de cada serie.

No calcula nada nuevo: lee el panel y su ficha, y escribe siempre igual la misma cosa.
"""
from html import escape

from app import carta, cotiza, dibujo, fichas, transforma as t
from app.dibujo import mayus, num, pos, tendencia, ventana

N = "\u00a0"  # espacio que no se corta entre la cifra y el signo
POCOS = 8  # con menos datos en diez años, «ocho de cada diez» no dice nada
# Qué es la cifra, para quien no conoce la unidad. Lo que no está aquí se escribe como en el catálogo.
QUE = {"%": "", "% anual": "cambio en un año", "% mensual": "cambio en el mes", "% de la PEA": "de quienes trabajan o buscan trabajo", "% de los ocupados": "de quienes tienen trabajo",
       "% de 15 años y más": "de las personas de 15 años y más", "% del total, 12 meses": "del total, suma de 12 meses", "miles de empleos, cambio en el mes": "miles de empleos nuevos en el mes",
       "% del PIB, 12 meses": "del PIB, suma de 12 meses", "miles de millones de dólares, 12 meses": "miles de millones de dólares en 12 meses"}


# El nombre dentro de su tema, cuando el del catálogo repite lo que ya dice el grupo o la unidad.
CORTO = dict(us_tasa_fed="Tasa de la Reserva Federal", dif_tasas="Diferencia entre las dos", usdmxn="Dólar", us_bono10="Bono a 10 años, Estados Unidos", mx_esperada_mes="Para el mes de la encuesta",
             mx_esperada_mes_siguiente="Para el mes siguiente", mx_esperada_12m="A 12 meses", mx_sorpresa="Diferencia con lo que se esperaba", mx_razon_deciles="El 10 % más rico frente al más pobre", us_imp_mexico="México", us_arancel_mexico="México", us_arancel_canada="Canadá", us_arancel_china="China", us_arancel="Todos los países", us_imp_china="China", us_imp_canada="Canadá",
             mx_igae="Actividad económica (IGAE)", mx_igae_indice="Nivel de la actividad (IGAE)", mx_adelantado="Indicador adelantado",
             mx_pib="PIB", mx_pib_primarias="El campo", mx_pib_secundarias="La industria", mx_pib_terciarias="Los servicios", mx_credito="Todo el crédito", mx_credito_empresas="A empresas", mx_credito_consumo="Al consumo",
             mx_credito_vivienda="A la vivienda", mx_imss="Empleo formal en el IMSS", mx_ied_nueva="La parte que es dinero nuevo", mx_balance="Balance: ingresos menos gasto", mx_balance_primario="Balance sin contar intereses", mx_ingresos="Ingresos",
             mx_tributarios="Solo impuestos", mx_gasto="Gasto", mx_intereses="Intereses de la deuda", mx_deuda="Deuda neta",
             mx_esperada_4a="De uno a cuatro años", mx_implicita="A 10 años, según los bonos", mx_udi10="Bono a 10 años, sin inflación (Udibono)", mx_efectivo="Billetes y monedas", mx_minimo_real="Salario mínimo, sin inflación", mx_viajeros="Gasto de viajeros del extranjero")


def series(panel):
    """Las series con datos, por su clave. INEGI solo da en abierto la inflación quincenal desde agosto de 2024 y con huecos; igual que en la Carta, lo que
    falta se calcula con sus índices, y `calculada` dice hasta cuándo."""
    S = {s["id"]: s for s in panel["series"] if len(s["datos"]) > 1}
    for i, indice in carta.QUINCENALES.items():
        if i in S:
            propios = dict(map(tuple, S[i]["datos"]))
            todos = {p: v for p, v in carta._quincenas(indice, 24).items() if p <= max(propios)} | propios
            S[i] = S[i] | dict(datos=[[p, todos[p]] for p in sorted(todos)], calculada=t.corre(min(propios), 1))
    return S


def dec(s):
    """Los decimales con que se escribe: la inflación, las tasas y el dólar llevan dos; la actividad y el empleo, uno. Un salario en pesos lleva sus centavos."""
    return min(s["dec"], 1) if s["tema"] in ("produccion", "empleo") and not s["unidad"].startswith("pesos") else s["dec"]


def corto(s):
    """En un sitio sobre México, lo que se aclara es cuando la serie es de otro país."""
    return s["nombre"].removesuffix(", México")


def que(s):
    return QUE.get(s["unidad"], s["unidad"].removeprefix("% "))


def cifra(v, s, signo=False):
    """Una cifra con los decimales de su serie y su signo de por ciento."""
    return ("+" if signo and round(v, dec(s)) > 0 else "") + num(round(v, dec(s)) + 0.0, dec(s)) + (N + "%" if s["unidad"].startswith("%") else "")


def periodo(p):
    """Un periodo en poco espacio: 1.ª quincena de dic 2026, nov 2026, 28 dic 2026, 3.er trimestre de 2026, 2024."""
    if "Q" in p:
        return f"{p[-1]}.{'er' if p[-1] in '13' else 'º'} trimestre de {p[:4]}"
    if len(p) == 4:
        return p
    return f"{p[-1]}.ª quincena de {dibujo.corto(p[:7])}" if "q" in p else dibujo.corto(p)


def ahora(s, panel):
    """El último dato y contra qué se compara. Si hay dato del día, es ese, y el promedio del mes en curso no cuenta porque todavía cambia."""
    diario, datos = (panel.get("diarios") or {}).get(s["id"]), s["datos"]
    if diario and fichas.FICHAS[s["id"]]["resume"] == fichas.PROMEDIO:
        completos = [o for o in datos if o[0] < diario["fecha"][:7]]
        if len(completos) > 1:
            return dict(p=diario["fecha"], v=diario["valor"], hoy=diario["valor"], datos=completos, antes=completos[-1])
    return dict(p=datos[-1][0], v=datos[-1][1], hoy=None, datos=datos, antes=datos[-2])


def en_curso(s, a, panel):
    """¿El último dato es el promedio de un mes que todavía no termina?"""
    return a["hoy"] is None and fichas.FICHAS[s["id"]]["resume"] == fichas.PROMEDIO and a["p"] == panel["estado"]["actualizado"][:7]


def cuando(s, a, panel, sin=()):
    """De cuándo es el dato y qué mide. `sin` es lo que ya dice el encabezado de su grupo."""
    viejo = any(x.startswith(("atrasada", "la fuente no respondió")) for x in s["avisos"])
    return mayus(", ".join(x for x in (periodo(a["p"]), "promedio hasta hoy" if en_curso(s, a, panel) else "", que(s), "sin actualizar" if viejo else "") if x and x not in sin))


def sin_regla(s, datos):
    return s["id"] in fichas.CRECEN or len(ventana(datos)) < POCOS or pos(datos[-1][0]) - pos(datos[0][0]) < 4.9


def lugar(s, a):
    """La palabra que le toca en la regla, o None si no lleva."""
    return None if sin_regla(s, a["datos"]) else dibujo.lugar([v for _, v in ventana(a["datos"])], a["v"], fichas.FICHAS[s["id"]]["rango"])


def desde(datos, arriba):
    """La última vez que estuvo igual o más arriba (o más abajo) que el último dato. None si nunca, en toda la serie."""
    v = datos[-1][1]
    return next((p for p, x in reversed(datos[:-1]) if (x >= v if arriba else x <= v)), None)


def renglon(s, panel, nombre=None, sin=(), clave=False):
    """La serie en un renglón que lleva a su página. Con pocos datos, o si casi siempre crece, la línea de diez años ocupa el lugar de la regla. Su clave sale solo en el buscador, que es donde se usa."""
    a = ahora(s, panel)
    return dibujo.renglon(nombre or corto(s), cuando(s, a, panel, sin), cifra(a["v"], s), a["datos"], a["hoy"], fichas.FICHAS[s["id"]]["rango"], dec(s), f"/serie/{s['id']}", nivel=sin_regla(s, a["datos"]),
                       clave=cotiza.clave(s["id"]) if clave else "", contra=_contra(a))


def _contra(a):
    """De qué mes es el promedio contra el que se compara el precio de un día, o nada si la comparación es con el dato anterior."""
    return dibujo.corto(a["antes"][0])[:3] if a["hoy"] is not None else ""


def antes(s, a):
    """De dónde viene la cifra, en un renglón."""
    return dibujo.antes(a["v"], a["antes"][1], dec(s), _contra(a))


def cambio(s, a):
    """El cambio, con su unidad y desde dónde. El precio de un día se compara con el promedio del último mes completo, y se dice."""
    return dibujo.cambio(a["v"], a["antes"][1], dec(s), N + "%" if s["unidad"].startswith("%") else "", _contra(a))


def anio_antes(s, a):
    """El dato de un año antes, o None. En una serie anual, el anterior ya lo es."""
    ref = t.corre(a["p"][:7] if a["hoy"] is not None else a["p"], dict(Q=24, M=12, T=4)[s["frec"]]) if s["frec"] != "A" else None
    return dict(map(tuple, a["datos"])).get(ref) if ref else None


def cotizacion(s, panel, nombre=None, sale=None, enlace=True):
    """La ficha de una serie, como la de una acción: último, cambio y desde dónde, hace un año, sus extremos de diez años y cuándo sale el siguiente."""
    a, d = ahora(s, panel), dec(s)
    v = [x for _, x in ventana(a["datos"])] + ([a["v"]] if a["hoy"] is not None else [])
    fila = lambda k, x: f"<div><dt>{k}</dt><dd>{x}</dd></div>" if k and x else ""
    hace = anio_antes(s, a)
    regla = tendencia(a["datos"] + ([[a["p"], a["v"]]] if a["hoy"] is not None else []), d) if sin_regla(s, a["datos"]) else dibujo.regla(a["datos"], a["hoy"], fichas.FICHAS[s["id"]]["rango"], d)[0]
    lo, hi = cifra(min(v), s).removesuffix(N + "%"), cifra(max(v), s)
    titulo = escape(nombre or corto(s))
    anios = min(10, round(pos(a["p"]) - pos(s["datos"][0][0])))
    return (f'<aside class="recuadro cotiza"><h2>{f"<a href={chr(34)}/serie/{s['id']}{chr(34)}>{titulo}</a>" if enlace else titulo}<span class="clave-de">{cotiza.clave(s["id"])}</span></h2>'
            f'<p class="precio"><b>{cifra(a["v"], s)}</b> {cambio(s, a)}</p><p class="medida">{escape(cuando(s, a, panel))}</p>{regla}<dl>'
            + fila(f"Promedio de {dibujo.corto(a['antes'][0])}" if a["hoy"] is not None else "", cifra(a["antes"][1], s)) + fila("Hace un año", hace is not None and cifra(hace, s))
            + fila(f"En {anios} años" if anios > 1 else "", anios > 1 and f"{lo} a {hi}") + fila("Siguiente dato", sale and dibujo.corto(sale)) + fila("Fuente", escape(s["fuente"].split(";")[0])) + "</dl></aside>")


TITULOS = '<div class="renglon titulos" aria-hidden="true"><span>Serie</span><span>Último</span><span>Antes</span><span>Lo común en diez años</span><span>Dónde queda</span></div>'


def renglones(ids, panel, nombres={}, sin=(), clave=False):
    S = series(panel)
    return '<div class="renglones">' + "".join(renglon(S[i], panel, nombres.get(i), sin, clave) for i in ids if i in S) + "</div>"


def grupo(titulo, ids, panel, nombres={}, enlace="", cola=""):
    """Un grupo de renglones bajo su encabezado. Lo que comparten todos, de cuándo son y qué miden, se dice una vez ahí y no en cada renglón."""
    S = series(panel)
    suyas = [S[i] for i in ids if i in S]
    if not suyas:
        return ""
    comun = [x[0] for x in ([periodo(ahora(s, panel)["p"]) for s in suyas], [que(s) for s in suyas]) if len(suyas) > 1 and len(set(x)) == 1 and x[0]]
    nombre = f'<a href="{enlace}">{escape(titulo)}</a>' if enlace else escape(titulo)
    return (f'<section class="grupo"><h2>{nombre}{f" <small>{escape(mayus(', '.join(comun)))}</small>" if comun else ""}</h2>{renglones(ids, panel, nombres, comun)}{cola}</section>')


def clave(rango=True):
    """Cómo se lee la regla, siempre a la vista."""
    return ('<p class="clave"><span><i class="c-ultimo"></i>último dato</span> <span><i class="c-antes"></i>el anterior</span> <span><i class="c-franja"></i>lo común: ocho de cada diez datos en diez años</span>'
            + (' <span><i class="c-oficial"></i>rango de Banxico</span>' if rango else "") + "</p>")
