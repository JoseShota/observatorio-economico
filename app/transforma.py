"""Transformaciones de series {periodo: valor}. Si falta una observación, el resultado se omite: nunca se rellena."""
MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()


def periodo(p):
    """2026-12-q1, 2026-Q3, 2026-11, 2026-12-24 o 2026, en palabras."""
    anio = p[:4]
    if len(p) == 4:
        return anio
    if "Q" in p:
        return f"{('primer', 'segundo', 'tercer', 'cuarto')[int(p[-1]) - 1]} trimestre de {anio}"
    mes = f"{MESES[int(p[5:7]) - 1]} de {anio}"
    return mes if len(p) == 7 else f"{'primera' if p[-1] == '1' else 'segunda'} quincena de {mes}" if "q" in p else f"{int(p[8:])} de {mes}"


def corre(p, n):
    """Periodo n pasos antes de p."""
    if "Q" in p:
        t = int(p[:4]) * 4 + int(p[-1]) - 1 - n
        return f"{t // 4}-Q{t % 4 + 1}"
    if len(p) == 4:
        return str(int(p) - n)
    if "q" in p:  # quincenas: 2026-12-q1
        t = (int(p[:4]) * 12 + int(p[5:7]) - 1) * 2 + int(p[-1]) - 1 - n
        return f"{t // 24}-{t // 2 % 12 + 1:02d}-q{t % 2 + 1}"
    t = int(p[:4]) * 12 + int(p[5:7]) - 1 - n
    return f"{t // 12}-{t % 12 + 1:02d}"


def mensual(d, como="promedio"):
    g = {}
    for f, v in d.items():
        g.setdefault(f[:7], []).append(v)
    return {k: (v[-1] if como == "cierre" else sum(v) / len(v)) for k, v in g.items()}


def trimestral(d):
    """Un dato fechado en cualquier día de un trimestre, como los del SIE de Banxico, pasa a ese trimestre: 2026-07-01 es 2026-Q3."""
    return {f"{f[:4]}-Q{(int(f[5:7]) + 2) // 3}": v for f, v in d.items()}


def desacumula(d):
    """Lo de cada mes, de una serie que cuenta lo acumulado desde enero, como las finanzas públicas."""
    return {p: v if p.endswith("-01") else v - d[corre(p, 1)] for p, v in d.items() if p.endswith("-01") or corre(p, 1) in d}


def en_pib(d, pib):
    """Una serie mensual como % del PIB. `pib` es el nominal trimestral a tasa anual, como lo publica INEGI: se promedian los cuatro últimos trimestres
    completos en ese mes. Si el más nuevo todavía no sale, se usan los cuatro anteriores."""
    salida = {}
    for p, v in d.items():
        q = corre(f"{p[:4]}-Q{(int(p[5:7]) + 2) // 3}", 0 if int(p[5:7]) % 3 == 0 else 1)
        q = q if q in pib else corre(q, 1)
        if all(corre(q, i) in pib for i in range(4)):
            salida[p] = v / (sum(pib[corre(q, i)] for i in range(4)) / 4) * 100
    return salida


def variacion(d, n):
    return {p: (v / d[corre(p, n)] - 1) * 100 for p, v in d.items() if d.get(corre(p, n))}


def diferencia(d, n=1):
    return {p: v - d[corre(p, n)] for p, v in d.items() if corre(p, n) in d}


def suma_movil(d, n=12):
    return {p: sum(d[corre(p, i)] for i in range(n)) for p in d if all(corre(p, i) in d for i in range(n))}


def razon(a, b):
    return {p: a[p] / b[p] * 100 for p in a if b.get(p)}


def resta(a, b):
    return {p: a[p] - b[p] for p in a if p in b}


def deflacta(crecimiento, inflacion):
    """Crecimiento real a partir de crecimiento nominal e inflación, ambos en % anual."""
    return {p: ((1 + g / 100) / (1 + inflacion[p] / 100) - 1) * 100 for p, g in crecimiento.items() if p in inflacion}


def aplica(d, nombre):
    """Transformaciones que puede pedir un usuario de la API sobre cualquier serie."""
    if nombre in (None, "", "nivel"):
        return d
    p = next(iter(d))
    ciclo = 4 if "Q" in p else 24 if "q" in p else 1 if len(p) == 4 else 12
    if nombre == "diferencia":
        return diferencia(d, 1)
    if nombre == "diferencia_anual":
        return diferencia(d, ciclo)
    if nombre == "variacion":
        return variacion(d, 1)
    if nombre == "variacion_anual":
        return variacion(d, ciclo)
    raise ValueError("transformación desconocida: usa nivel, diferencia, diferencia_anual, variacion o variacion_anual")
