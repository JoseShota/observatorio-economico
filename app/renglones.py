"""Una serie en pocas palabras: cómo se llama, de cuándo es, su cifra y su lugar en diez años. Lo usan /temas, cada página de tema y la de cada serie.

No calcula nada nuevo: lee el panel y su ficha, y escribe siempre igual la misma cosa.
"""
from html import escape

from app import carta, dibujo, fichas, transforma as t
from app.dibujo import mayus, num, pos

N = "\u00a0"  # espacio que no se corta entre la cifra y el signo
# Casi siempre crecen: en una regla su último dato saldría siempre «inusualmente alto». Llevan la línea de sus diez años.
NIVEL = {"mx_reservas", "mx_igae_indice", "mx_exportaciones", "mx_importaciones", "mx_remesas_mes", "mx_pib_pc", "mx_esperanza"}
POCOS = 8  # con menos datos en diez años, «ocho de cada diez» no dice nada
# Qué es la cifra, para quien no conoce la unidad. Lo que no está aquí se escribe como en el catálogo.
QUE = {"%": "", "% anual": "cambio en un año", "% mensual": "cambio en el mes", "% de la PEA": "de quienes trabajan o buscan trabajo", "% de los ocupados": "de quienes tienen trabajo",
       "% de 15 años y más": "de las personas de 15 años y más", "% del total, 12 meses": "del total, suma de 12 meses", "miles de empleos, cambio en el mes": "miles de empleos nuevos en el mes"}


# El nombre dentro de su tema, cuando el del catálogo repite lo que ya dice el grupo o la unidad.
CORTO = dict(us_tasa_fed="Tasa de la Reserva Federal", dif_tasas="Diferencia entre las dos", usdmxn="Dólar", us_bono10="Bono a 10 años, Estados Unidos", mx_esperada_mes="La que se esperaba",
             mx_esperada_mes_siguiente="Inflación del mes siguiente", mx_sorpresa="Sorpresa", mx_razon_deciles="El 10 % más rico frente al más pobre", us_imp_mexico="México", us_imp_china="China", us_imp_canada="Canadá",
             mx_igae="Actividad económica (IGAE)", mx_igae_indice="Nivel de la actividad (IGAE)", mx_adelantado="Indicador adelantado")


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
    """Los decimales con que se escribe: la inflación, las tasas y el dólar llevan dos; la actividad y el empleo, uno."""
    return min(s["dec"], 1) if s["tema"] in ("produccion", "empleo") else s["dec"]


def corto(s):
    """En un sitio sobre México, lo que se aclara es cuando la serie es de otro país."""
    return s["nombre"].removesuffix(", México")


def que(s):
    return QUE.get(s["unidad"], s["unidad"].removeprefix("% "))


def cifra(v, s, signo=False):
    """Una cifra con los decimales de su serie y su signo de por ciento."""
    return ("+" if signo and round(v, dec(s)) > 0 else "") + num(round(v, dec(s)) + 0.0, dec(s)) + (N + "%" if s["unidad"].startswith("%") else "")


def periodo(p):
    """Un periodo en poco espacio: 1.ª quincena de dic 2026, nov 2026, 28 dic 2026, tercer trimestre de 2026, 2024."""
    if "Q" in p or len(p) == 4:
        return t.periodo(p)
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


def cuando(s, a, panel):
    viejo = any(x.startswith(("atrasada", "la fuente no respondió")) for x in s["avisos"])
    return ", ".join(x for x in (mayus(periodo(a["p"])), "promedio hasta hoy" if en_curso(s, a, panel) else "", que(s), "sin actualizar" if viejo else "") if x)


def ventana(datos, anios=10):
    """Los datos de los últimos años, con el mismo corte que la regla."""
    u = datos[-1][0]
    return [o for o in datos if o[0] > str(int(u[:4]) - anios) + u[4:]]


def sin_regla(s, datos):
    return s["id"] in NIVEL or len(ventana(datos)) < POCOS or pos(datos[-1][0]) - pos(datos[0][0]) < 4.9


def lugar(s, a):
    """La palabra que le toca en la regla, o None si no lleva."""
    return None if sin_regla(s, a["datos"]) else dibujo.lugar([v for _, v in ventana(a["datos"])], a["v"], fichas.FICHAS[s["id"]]["rango"])


def desde(datos, arriba):
    """La última vez que estuvo igual o más arriba (o más abajo) que el último dato. None si nunca, en toda la serie."""
    v = datos[-1][1]
    return next((p for p, x in reversed(datos[:-1]) if (x >= v if arriba else x <= v)), None)


def tendencia(datos, d):
    """La línea de los últimos diez años, para lo que no lleva regla. Gris, con el último dato en verde."""
    w = [o for o in datos if pos(o[0]) >= pos(datos[-1][0]) - 10.01]
    lo, hi, a, b = min(v for _, v in w), max(v for _, v in w), pos(w[0][0]), pos(w[-1][0])
    X, Y = lambda p: round((pos(p) - a) / (b - a) * 100, 2), lambda v: round((hi - v) / (hi - lo or 1) * 100, 1)
    ruta = "L".join(f"{X(p)} {Y(v)}" for p, v in w)
    dice = f"De {num(w[0][1], d)} en {t.periodo(w[0][0])} a {num(w[-1][1], d)} en {t.periodo(w[-1][0])}."
    return (f'<div class="tendencia" role="img" aria-label="{escape(dice)}"><svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><path d="M{ruta}"/></svg>'
            f'<i style="left:100%;top:{Y(w[-1][1])}%"></i></div>')


def renglon(s, panel, nombre=None):
    """La serie en un renglón que lleva a su página. Con pocos datos, o si casi siempre crece, la línea de diez años ocupa el lugar de la regla."""
    a = ahora(s, panel)
    h = dibujo.renglon(nombre or corto(s), cuando(s, a, panel), cifra(a["v"], s), a["datos"], a["hoy"], fichas.FICHAS[s["id"]]["rango"], dec(s), f"/serie/{s['id']}", nivel=sin_regla(s, a["datos"]))
    return h.replace('<div class="regla vacia"></div>', tendencia(a["datos"], dec(s)))


def renglones(ids, panel, nombres={}):
    S = series(panel)
    return '<div class="renglones">' + "".join(renglon(S[i], panel, nombres.get(i)) for i in ids if i in S) + "</div>"


def clave(rango=True):
    """Cómo se lee la regla, siempre a la vista."""
    return ('<p class="clave"><span><i class="c-ultimo"></i>último dato</span> <span><i class="c-antes"></i>el anterior</span> <span><i class="c-franja"></i>ocho de cada diez datos de diez años</span>'
            + (' <span><i class="c-corchete"></i>rango de Banxico</span>' if rango else "") + "</p>")
