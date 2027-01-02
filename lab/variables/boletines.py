"""La primera cifra de cada indicador mensual de INEGI, tomada del boletín con que salió. Queda en datos/boletines.json.

    python -m lab.variables.boletines              # agrega los boletines nuevos; lo corre cada día datos.yml y necesita pypdf
    python -m lab.variables.boletines --historia   # vuelve a leer todos desde enero de 2014: son cerca de 860 y tarda unos minutos

INEGI corrige sus series cada mes, y en su página solo está la última versión. El boletín, en cambio, no cambia: dice qué se publicó y qué día. De cada uno se
toma el cambio mensual con ajuste estacional. Se lee de dos maneras, en el cuadro o las flechas y en la oración, y si no dicen lo mismo no se guarda.

Cada dato es [cambio en %, día en que salió, boletín]. De `oportuno`, el indicador con que INEGI se adelanta al IGAE, cada mes tiene una lista, porque lo estima dos
veces. `eua` es la industria de Estados Unidos: la primera edición de la OCDE que trae el mes y, desde 2027, lo que había el día que apareció.
"""
import datetime as dt, io, json, re, sys
from concurrent.futures import ThreadPoolExecutor

import httpx

from app import canasta, fuentes as f, transforma as t
from app.avisos import entrega
from lab.variables import datos as insumos

SALIDA = canasta.DATOS / "boletines.json"
RAIZ = "https://www.inegi.org.mx/contenidos/saladeprensa/boletines/"
DESDE = "2014-01"  # el primer mes del que INEGI conserva boletines
MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
# Cada boletín: qué series trae y cuántos meses después de su mes sale.
TIPOS = {"igae": (("igae",), 2), "industria": (("industria",), 2), "comercio": (("mayoreo", "menudeo"), 2), "servicios": (("servicios",), 2), "exportaciones": (("exportaciones",), 1), "oportuno": (("oportuno",), 1)}
SERIES = tuple(s for series, _ in TIPOS.values() for s in series) + ("eua",)
# El de agosto de 2023 ya no está en la página de INEGI. La cifra es la que copió ese mes el Centro de Estudios de las Finanzas Públicas de la Cámara de Diputados: 0.48 %.
SIN_BOLETIN = {"igae": {"2023-06": [0.5, "2023-08-25", "https://www.cefp.gob.mx/ixDOCs/2017/212-230830.pdf"]}}
NoCuadra = insumos.NoCuadra


def ruta(tipo, mes):
    """Dónde está el boletín de un tipo que salió en `mes`. INEGI cambió de nombre tres carpetas y equivocó el año de dos archivos."""
    anio, m = mes.split("-")
    carpeta = dict(igae="igae", industria="imai" if mes >= "2022" else "actind", comercio="emec", servicios="ems", exportaciones="comext_o" if mes >= "2025" else "balcom_o", oportuno="ioae")[tipo]
    archivo = {"comext_o": "balcom_o"}.get(carpeta, carpeta)
    return f"{anio}/{carpeta}/{archivo}{'2022' if tipo == 'industria' and mes in ('2023-01', '2023-02') else anio}_{m}.pdf"


# ---------------------------------------------------------------- cómo se lee un boletín
N = r"(\(\s*-\s*\)\s*|[-−]\s*)?(\d+(?:\.\d+)?)"  # el signo, que hasta 2021 iba entre paréntesis, y el número
PCT = r"\s*(?:%|por ciento)"
BAJA = r"disminu|ca[yií]|descen|d?ecre[cm]|retro|redu|baj[aóo]|contra[cj]|negativ|p[eé]rdida"
SUBE = r"aument|(?<!de)cre[ci]|increment|alza|avan[zc]|ascen|subi|elev|acrecent|repunt"
QUIETO = r"no (?:present|registr|report|mostr|tuv|observ|vari|hubo)\w*|sin (?:cambio|variaci)|nul[ao]|se mantuv|permaneci"
INGRESOS = r"Ingresos (?:totales )?por (?:la prestación de servicios|suministro de bienes y servicios)[*\d/]* "


def texto(pdf):
    """El boletín en un solo renglón."""
    import logging
    from pypdf import PdfReader
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    return re.sub(r"\s+", " ", " ".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(pdf)).pages)).strip()


def _num(signo, n):
    return -float(n) if signo and float(n) else float(n)


def oracion(x, viejo):
    """El primer porcentaje de una oración. Si no lleva signo se lo da el verbo; hasta 2021 «una variación de 0.9%», sin verbo ni signo, es un aumento."""
    m, q = re.search(N + PCT, x), re.search(QUIETO, x, re.I)
    if q and (not m or q.start() < m.start()):
        return 0.0
    if not m or m[1]:
        return m and _num(m[1], m[2])
    verbos = [(v.start(), s) for s, p in ((-1, BAJA), (1, SUBE)) for v in re.finditer(p, x[:m.start()], re.I)]
    return max(verbos)[1] * float(m[2]) if verbos else float(m[2]) if viejo else None


def _flechas(x, antes, cuantos=1):
    """Los primeros cambios mensuales de un recuadro con flechas, donde cada mensual va seguido de su anual."""
    par = rf"[▲▼●■=\s]*{N} ?%[▲▼●■=\s]*{N} ?%\s*"
    m = re.search(antes + par * cuantos, x)
    return m and [_num(*m.group(4 * i + 1, 4 * i + 2)) for i in range(cuantos)]


def _oraciones(x, sujeto, viejo, largo=160):
    return [v for m in re.finditer(sujeto, x) for v in [oracion(x[m.end():m.end() + largo], viejo)] if v is not None]


def lecturas(tipo, x, salio):
    """Lo que dice un boletín, leído de cada manera posible: [[un valor por serie], ...]."""
    viejo, r = salio < "2022", []
    if tipo in ("igae", "industria"):
        r += [_flechas(x, rf"(?:{'|'.join(MESES)}) \d+\.\d ")]
    if tipo == "igae":
        m = re.search(rf"(?:IGAE|Actividad Económica Global|Indicador Global de la Actividad Económica|Total) (?:\d+\.\d )?{N} {N} Actividades [Pp]rimarias", x) if "2015-02" <= salio < "2025" else None
        r += [m and [_num(m[1], m[2])], _oraciones(x, r"(?:Actividad Económica \(IGAE\) ?\d? |\b[Ee]l IGAE )(?!permite|se actualiza|a tasa|no incluye|,)", viejo)[:1]]
    elif tipo == "industria":
        r += [_oraciones(x, r"(?:Producción Industrial del país|Actividad Industrial \(IMAI\),? ?\d?|desestacionalizadas,? ?\d? ?,? ?(?:la actividad industrial|el IMAI)),? (?!presenta |permite)", viejo)[:1]]
    elif tipo == "servicios":
        m = re.search(rf"{INGRESOS}{N} {N}", x, re.I) if salio < "2025" else None  # desde 2025 ese cuadro es de cifras originales
        r += [_flechas(x, r"(?:mensual anual ?){4}"), m and [_num(m[1], m[2])], _oraciones(x, r"[Ii]ngresos (?:[Tt]otales )?(?:reales )?(?:obtenidos )?por (?:la prestación|[Ss]uministro de [Bb]ienes y [Ss]ervicios),? de los [Ss]ervicios [Pp]rivados no [Ff]inancieros,? ", viejo)[:1],
              _oraciones(x, r"algún tipo de estos servicios, ", True)[:1]]
    elif tipo == "comercio":
        m = re.search(rf"{INGRESOS}{N} {N} {N} {N}", x, re.I)
        mayor, menor = _flechas(x, r"Al por mayor "), _flechas(x, r"Al por menor ")
        r += [mayor and menor and mayor + menor, _flechas(x, r"(?:mensual anual ?){2}", 2), m and [_num(m[1], m[2]), _num(m[5], m[6])]]
        m = re.search(r"(?:ventas|Ingresos1? por suministro de bienes y servicios) en l[oa]s (?:establecimientos|empresas) comerciales al por (mayor|menor) (.{5,90}?),? (?:y|en tanto que|mientras que)(?: los correspondientes)? al por (?:mayor|menor) (.{5,60})", x, re.I)
        if m and viejo:
            a, b = oracion(m[2], True), oracion(m[3], True)
            r += [[a, b] if m[1].lower() == "mayor" else [b, a]]
        a, b = (_oraciones(x, rf"empresas comerciales al por {k}, los ingresos ?\d? reales por suministro de bienes y servicios ?\d? ", viejo)[:1] for k in ("mayor", "menor"))
        r += [a and b and a + b]
        m = re.search(rf"([A-Z]\w+ {N} %) los ingresos por suministro de bienes y servicios del comercio al por mayor,? y (\w+ {N} %) los del comercio al por menor", x)
        r += [m and [oracion(m[1], viejo), oracion(m[4], viejo)]]
    elif tipo == "exportaciones":
        for m in re.finditer(r"exportaciones totales (?:de mercancías |desestacionalizadas )?(.{0,60}?(?:mensual|mes previo).{0,70})", x, re.I):
            if "anual" not in m[1].split("mensual")[0]:
                r += [[oracion(m[1], viejo)]]
    return [[round(v, 2) for v in y] for y in r if y and None not in y]


def una(tipo, x, salio):
    """Lo que dice el boletín, si todas las lecturas coinciden. Un cuadro trae un decimal y su oración puede traer dos."""
    r = lecturas(tipo, x, salio)
    if not r or any(abs(a - b) > .051 for y in r for a, b in zip(y, r[0])):
        raise NoCuadra(f"no se pudo leer el boletín de {tipo} de {salio[:7]}: {r}")
    return r[0]


def oportuno(x, salio):
    """{mes: cambio mensual} del indicador oportuno: el mes nuevo y su segunda estimación del anterior."""
    if salio < "2021-06":
        return {}
    i = max(x.find("respecto al mes anterior)"), x.find("(variación porcentual mensual)"))
    y, r = x[i:i + 900], {}
    for p in (t.corre(salio[:7], 2), t.corre(salio[:7], 1)):
        mes = MESES[int(p[5:]) - 1]
        m = re.search(rf"(?:{p.replace('-', '/')}|{mes} (?:de )?{p[:4]}) {N} {N} {N}", y, re.I)  # límite inferior, estimación y límite superior
        if m:
            r[p] = _num(m[3], m[4])
        elif (m := re.search(rf"IGAE (?:[a-z]+ {N} {N} {N} )?{mes} {N}", y, re.I)):  # desde 2025, la estimación va primero
            r[p] = _num(m[7], m[8])
    if i < 0 or len(r) < 2:
        raise NoCuadra(f"no se pudo leer el indicador oportuno de {salio[:7]}")
    return r


def dia(x, mes):
    """El día en que salió, como está impreso. Si falta, el último del mes: así nunca cuenta como conocido antes de tiempo."""
    for d, m, a in re.findall(rf"(\d{{1,2}}) de ({'|'.join(MESES)}) (?:de )?(20\d\d)", x[:4000], re.I):
        if f"{a}-{MESES.index(m.lower()) + 1:02d}" == mes:
            return f"{mes}-{int(d):02d}"
    return (dt.date.fromisoformat(t.corre(mes, -1) + "-01") - dt.timedelta(1)).isoformat()


def mide(x, mes, rezago):
    """El mes del que habla. En enero de 2014 el IGAE salió tres meses después y no dos."""
    for n in (rezago, rezago + 1):
        p = t.corre(mes, n)
        if re.search(rf"{MESES[int(p[5:]) - 1]}\s*(?:p/)? (?:de )?{p[:4]}", x[:6000], re.I):
            return p
    raise NoCuadra(f"el boletín de {mes} no dice de qué mes es")


def lee_boletin(tipo, mes, pdf):
    """[(serie, mes que mide, [cambio, día en que salió, boletín])]"""
    x, r = texto(pdf), ruta(tipo, mes)
    salio = dia(x, mes)
    if tipo == "oportuno":
        return [(tipo, p, [v, salio, r]) for p, v in oportuno(x, salio).items()]
    return [(s, mide(x, mes, TIPOS[tipo][1]), [v, salio, r]) for s, v in zip(TIPOS[tipo][0], una(tipo, x, salio))]


# ---------------------------------------------------------------- la copia guardada
def lee(crudo=None):
    return json.loads(SALIDA.read_text() if crudo is None else crudo)


def escribe(d):
    """Un mes por renglón, para que lo nuevo se lea bien en git."""
    j = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
    SALIDA.write_text("{" + ",\n".join(f'"{s}":{{\n' + ",\n".join(f'"{p}":{j(v)}' for p, v in sorted(d[s].items())) + "}" for s in SERIES) + "}\n")


def agrega(d, nuevos):
    """Una primera cifra no se reemplaza. Las estimaciones del indicador oportuno se acumulan."""
    for s, p, v in nuevos:
        if s != "oportuno":
            d[s].setdefault(p, v)
        elif v[2] not in [y[2] for y in d[s].setdefault(p, [])]:
            d[s][p] = sorted(d[s][p] + [v], key=lambda y: y[1])


def baja(tipo, mes, cliente):
    """El PDF, o nada si todavía no sale: INEGI contesta con una página en lugar de un error."""
    r = cliente.get(RAIZ + ruta(tipo, mes))
    r.raise_for_status()
    return r.content if r.content[:4] == b"%PDF" else None


def _meses(desde, hasta):
    while desde <= hasta:
        yield desde
        desde = t.corre(desde, -1)


def historia(hoy, carpeta=None):
    """Todos los boletines y las ediciones de la OCDE. Con `carpeta` se usan los que ya se bajaron."""
    d, faltan = {s: {} for s in SERIES}, []
    pares = [(k, m) for k in TIPOS for m in _meses(DESDE if k != "oportuno" else "2021-06", hoy[:7])]
    with httpx.Client(timeout=60) as c, ThreadPoolExecutor(6) as hilos:
        archivo = lambda x: (carpeta / ruta(*x).split("/")[-1]) if carpeta else None
        trae = lambda x: archivo(x).read_bytes() if carpeta and archivo(x).exists() else baja(*x, c)
        for (k, m), pdf in zip(pares, hilos.map(trae, pares)):
            try:
                agrega(d, lee_boletin(k, m, pdf)) if pdf else faltan.append(f"no está el boletín de {k} de {m}")
            except NoCuadra as e:
                faltan.append(str(e))
    for s, x in SIN_BOLETIN.items():
        d[s] = x | d[s]
    for edicion, x in insumos.ediciones(insumos.EDICIONES["eua"]).items():
        for p, v in x.items():
            if p >= "2013-10":
                d["eua"].setdefault(p, [round(v, 2), f"{edicion[:4]}-{edicion[4:]}-01", f"OCDE, edición {edicion[:4]}-{edicion[4:]}"])
    return d, faltan


def al_dia(d, hoy, trae, eua, hoy_en_inegi):
    """Agrega lo que salió este mes y el anterior, y devuelve lo que falta. `trae(tipo, mes)` da el PDF o nada; `eua` es {mes: cambio} como está hoy; y `hoy_en_inegi`,
    {serie: {mes: cambio}} de los archivos de datos, con los que se comprueba la lectura."""
    faltan, leidos = [], {v[2] for s in d.values() for x in s.values() for v in (x if isinstance(x[0], list) else [x])}
    for tipo in TIPOS:
        for mes in (t.corre(hoy[:7], 1), hoy[:7]):
            if ruta(tipo, mes) in leidos:
                continue
            try:
                pdf = trae(tipo, mes)
                if not pdf:
                    if mes < hoy[:7]:  # todos salen dentro de su mes
                        faltan.append(f"no está el boletín de {tipo} de {mes}")
                    continue
                nuevos = lee_boletin(tipo, mes, pdf)
                for s, p, v in nuevos:
                    otro = hoy_en_inegi.get(s, {})
                    if otro and p == max(otro) and abs(otro[p] - v[0]) > .06:
                        raise NoCuadra(f"el boletín de {tipo} de {mes} dice {v[0]} y los datos de INEGI {otro[p]:.2f}")
                agrega(d, nuevos)
            except (httpx.HTTPError, NoCuadra, ValueError) as e:
                faltan.append(f"{type(e).__name__}: {e}")
    agrega(d, [("eua", p, [round(v, 2), hoy, f"OCDE, {hoy}"]) for p, v in eua.items() if p > max(d["eua"])])
    return faltan


def main():
    hoy, todo = dt.date.today().isoformat(), "--historia" in sys.argv
    avisos = []
    d = lee() if SALIDA.exists() else {}
    if todo:
        vivos = {p: v for p, v in d.get("eua", {}).items() if "edición" not in v[2]}  # lo que se tomó en vivo no se vuelve a tomar
        d, faltan = historia(hoy)
        d["eua"] |= vivos
        print(*faltan, sep="\n")
    antes = sum(map(len, d.values()))

    def hoy_en(nombre):
        try:
            return t.variacion(f.inegi(nombre), 1)
        except (httpx.HTTPError, RuntimeError, ValueError, SyntaxError) as e:
            avisos.append(f"{nombre}: {type(e).__name__}: {e}")
            return {}
    try:
        eua = insumos.industria_eua()
    except (httpx.HTTPError, KeyError, ValueError, RuntimeError) as e:
        eua = {}
        avisos.append(f"industria de Estados Unidos: {type(e).__name__}: {e}")
    with httpx.Client(timeout=60) as c:
        avisos += al_dia(d, hoy, lambda tipo, mes: baja(tipo, mes, c), eua, dict(igae=hoy_en("IGAE_M_D"), industria=hoy_en("ACTIND_M_D"), menudeo=hoy_en("VENMEN_M_D")))
    escribe(d)
    print(f"{sum(map(len, d.values())) - antes} datos nuevos; IGAE hasta {max(d['igae'])}, industria hasta {max(d['industria'])}, exportaciones hasta {max(d['exportaciones'])}", *avisos, sep="\n")
    entrega(avisos)


if __name__ == "__main__":
    main()
