"""Los insumos de los pronósticos del dólar, de Banxico y del PIB, guardados en datos/variables.json y datos/pib_fotos.json.

    python -m lab.variables.datos              # agrega lo nuevo de cada fuente; lo corre cada día datos.yml
    python -m lab.variables.datos --historia   # vuelve a armar las fotos del PIB anteriores a 2027 con las ediciones de la OCDE

variables.json trae series que no se corrigen: el FIX de cada día, las subastas de Cetes, la tasa de la Reserva Federal, los precios y la encuesta de Banxico.
Las de Banxico se piden a la consulta pública de su sistema de información (la que usa Excel), que no necesita clave.

pib_fotos.json trae las que sí se corrigen: por cada pronóstico del PIB, cómo se veían sus insumos ese día. Las pasadas salen de las ediciones que guarda
la OCDE; las nuevas las toma este programa cuando se abre la ventana. Una foto no se vuelve a tomar.

Corre sin requirements-lab.txt: no debe importar numpy ni lo demás.
"""
import csv, datetime as dt, html, io, json, os, re, sys

import httpx

from app import canasta, fuentes as f, transforma as t

SALIDA, FOTOS = canasta.DATOS / "variables.json", canasta.DATOS / "pib_fotos.json"
SIE = "https://www.banxico.org.mx/SieInternet/consultasieiqy?series={}&locale=es"
PRECIOS_OCDE = "OECD.SDD.TPS,DSD_PRICES@DF_PRICES_ALL,1.0"
DESDE = "1995-12"  # el cambio de precios de enero de 1996 necesita diciembre
# Nombre aquí: número de serie de Banxico, un trozo de su título, para notar si un día cambian, y desde cuándo se guarda.
BANXICO = {
    "fix": ("SF43718", "Fecha de determinación (FIX)", DESDE), "cetes28": ("SF60633", "Cetes a 28 días - Tasa de rendimiento - Fecha subasta", "2006"), "cetes91": ("SF60634", "Cetes a 91 días - Tasa de rendimiento - Fecha subasta", "2006"),
    "dolar_1": ("SR14798", "promedio del mes, Siguiente mes (mes t+1) Mediana", "1999"), "dolar_12": ("SR14875", "promedio del mes, Dentro de doce meses (mes t+12) Mediana", "1999"),
    "pib_trimestre": ("SR17157", "variación desestacionalizada del PIB en el Trimestre Indicado Cifras en por ciento, Trimestre actual (trimestre t) Mediana", "2014"),
    **{f"tasa_{que}_{k}": (f"SR{14721 + 3 * k + i}", f"{('Trimestre actual (trimestre t)', 'Siguiente trimestre (trimestre t+1)')[k]}, {titulo}", "2013")
       for k in (0, 1) for i, (que, titulo) in enumerate((("alza", "Por encima de la tasa objetivo"), ("igual", "Igual a la tasa objetivo"), ("baja", "Por debajo de la tasa objetivo")))},
}
# Las cuatro series del PIB en las ediciones de la OCDE. `retraso`: a principios de un mes se conoce hasta tantos meses antes, según los calendarios de INEGI y la Reserva Federal.
EDICIONES = {"pib": "MEX.Q.B1GQ_Q...", "industria": "MEX.M.PRVM.IX.BTE.", "menudeo": "MEX.M.TOVM...", "eua": "USA.M.PRVM.IX.BTE."}
RETRASO = dict(industria=3, menudeo=3, eua=2)
OCDE = "https://sdmx.oecd.org/public/rest/data/OECD.SDD.STES,DSD_STES_REVISIONS@DF_STES_REVISIONS,4.0/{}?format=csvfile"
PRIMERA_FOTO = "2006-Q4"  # entre octubre de 2000 y septiembre de 2006 la OCDE guardó el PIB sin ajuste estacional
EN_VIVO = "2026-Q4"  # desde este trimestre las fotos se toman el día que toca
MESES, TRIMESTRES = 160, 48  # lo que guarda cada foto: la ventana de diez años y lo que hace falta para sus rezagos


class NoCuadra(Exception):
    """La fuente respondió, pero no con lo que se esperaba."""


# ---------------------------------------------------------------- lectores
def lee_sie(pagina, serie, titulo):
    """{periodo: valor} de la consulta pública de Banxico. Los días sin dato vienen como N/E y se omiten."""
    x = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]*>", " ", pagina)))
    if serie not in x or titulo not in x[:x.find("FECHA")]:
        raise NoCuadra(f"la serie {serie} de Banxico ya no se llama igual")
    d = {}
    for fecha, v in re.findall(r"((?:\d\d?/)+\d{4}) (-?[\d,]+\.?\d*)(?= |$)", x[x.find("FECHA"):]):
        d["-".join(f"{int(y):02d}" for y in reversed(fecha.split("/")))] = float(v.replace(",", ""))
    return dict(sorted(d.items()))


def sie(nombre):
    serie, titulo, desde = BANXICO[nombre]
    r = httpx.get(SIE.format(serie), timeout=60)
    r.raise_for_status()
    return {p: v for p, v in lee_sie(r.content.decode("latin-1"), serie, titulo).items() if p >= desde}


def fed():
    """La tasa de la Reserva Federal, solo los días en que cambió."""
    d, antes = {}, None
    for p, v in f.ny_fed().items():
        if v != antes:
            d[p] = antes = v
    return d


def _desde(d):
    return {p: v for p, v in d.items() if p >= DESDE}


LECTORES = {k: (lambda k=k: sie(k)) for k in BANXICO} | dict(
    fed=fed, inpc_mes=lambda: _desde(f.inegi("INPCM_M_O")), ipc_eua=lambda: f.ocde(PRECIOS_OCDE, "USA.M.N.CPI.IX._T.N._Z", DESDE))


# ---------------------------------------------------------------- las copias guardadas
def lee(texto=None):
    """{serie: {periodo: valor}}"""
    d = json.loads(SALIDA.read_text() if texto is None else texto)
    return d | dict(fix={f"{m}-{dia}": v for m, dias in d["fix"].items() for dia, v in dias.items()})


def escribe(d):
    """Una serie por renglón, y el FIX un mes por renglón, para que los cambios se lean bien en git."""
    j, meses = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":")), {}
    for p, v in d["fix"].items():
        meses.setdefault(p[:7], {})[p[8:]] = v
    filas = [f'"{k}":{j(v)}' for k, v in sorted(d.items()) if k != "fix"] + ['"fix":{\n' + ",\n".join(f'"{m}":{j(v)}' for m, v in meses.items()) + "}"]
    SALIDA.write_text("{" + ",\n".join(filas) + "}\n")


def lee_fotos(texto=None):
    return json.loads(FOTOS.read_text() if texto is None else texto)


def escribe_fotos(d):
    j = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
    FOTOS.write_text('{"primera":{\n' + ",\n".join(f'"{k}":{j(v)}' for k, v in sorted(d["primera"].items())) + '},\n"fotos":{\n' + ",\n".join(f'"{k}":{j(v)}' for k, v in sorted(d["fotos"].items())) + "}}\n")


# ---------------------------------------------------------------- las fotos del PIB
def mes_final(trimestre):
    return f"{trimestre[:4]}-{int(trimestre[-1]) * 3:02d}"


def trimestre_de(mes):
    return f"{mes[:4]}-Q{(int(mes[5:7]) + 2) // 3}"


def mes_del_corte(trimestre, momento):
    """El mes en cuyos primeros días se hace el pronóstico: el segundo del trimestre, o el que sigue a su cierre."""
    return t.corre(mes_final(trimestre), 1 if momento == "antes" else -1)


def _recorta(crecimiento, hasta, cuantos):
    """Los últimos `cuantos` cambios hasta un periodo, como [primero, [valores]]. Sin huecos."""
    k = [p for p in crecimiento if p <= hasta][-cuantos:]
    if not k or any(t.corre(b, 1) != a for b, a in zip(k[1:], k)):
        raise NoCuadra("hay huecos en una serie del PIB")
    return [k[0], [round(crecimiento[p], 3) for p in k]]


def foto(crecimientos, trimestre, momento, origen, completa=False):
    """Lo que se sabía. `crecimientos` es {serie: {periodo: cambio en % contra el periodo anterior}}. Con `completa`, falla si a algo le falta lo que ya debería conocerse."""
    corte, r = mes_del_corte(trimestre, momento), dict(origen=origen)
    for s, d in crecimientos.items():
        hasta = t.corre(trimestre, 1) if s == "pib" else t.corre(corte, RETRASO[s])
        if completa and hasta not in d:
            raise NoCuadra(f"{s} todavía no llega a {hasta}")
        r[s] = _recorta(d, hasta, TRIMESTRES if s == "pib" else MESES)
    return r


def abre(serie):
    """{periodo: cambio} de una serie de una foto."""
    p, d = serie[0], {}
    for v in serie[1]:
        d[p] = v
        p = t.corre(p, -1)
    return d


def ediciones(clave):
    """{edición AAAAMM: {periodo: cambio en % contra el periodo anterior}}"""
    crudas = {}
    for r in csv.DictReader(io.StringIO(f._traer("ocde", OCDE.format(clave)).decode())):
        if r["OBS_VALUE"]:
            crudas.setdefault(r["EDITION"], {})[r["TIME_PERIOD"]] = float(r["OBS_VALUE"])
    return {e: t.variacion(dict(sorted(d.items())), 1) for e, d in sorted(crudas.items())}


def historia():
    """Las fotos y la primera cifra de cada trimestre hasta el último ya publicado, con las ediciones de la OCDE."""
    todas, fotos, primera = {s: ediciones(k) for s, k in EDICIONES.items()}, {}, {}
    for e, d in todas["pib"].items():
        for q, v in d.items():
            if q >= PRIMERA_FOTO and q < EN_VIVO and q not in primera:
                primera[q] = dict(valor=round(v, 3), origen=f"OCDE, edición {e[:4]}-{e[4:]}")
    q = PRIMERA_FOTO
    while q < EN_VIVO:
        for momento in ("antes", "encuesta"):
            hasta = mes_del_corte(q, momento).replace("-", "")
            usa = {s: max(e for e in v if e <= hasta) for s, v in todas.items()}
            origen = "OCDE, edición " + " y ".join(sorted({f"{e[:4]}-{e[4:]}" for e in usa.values()}))
            fotos[f"{q}-{momento}"] = foto({s: todas[s][e] for s, e in usa.items()}, q, momento, origen)
        q = t.corre(q, -1)
    return dict(primera=primera, fotos=fotos)


def en_vivo():
    """Las cuatro series como están hoy en INEGI y en la OCDE."""
    eua = f.ocde("OECD.SDD.STES,DSD_KEI@DF_KEI,4.0", "USA.M......", MEASURE="PRVM", ACTIVITY="BTE", UNIT_MEASURE="IX")
    return dict(pib=f.inegi("PIB_T_D"), industria=t.variacion(f.inegi("ACTIND_M_D"), 1), menudeo=t.variacion(f.inegi("VENMEN_M_D"), 1), eua=t.variacion(eua, 1))


def al_dia(guardadas, encuesta, series, hoy):
    """Agrega la foto de cada ventana abierta y la primera cifra de cada trimestre que ya salió. Lo que ya estaba no se toca. Devuelve lo que aún no se puede tomar."""
    faltan, q = [], EN_VIVO
    while mes_final(q) <= hoy[:7] or t.corre(mes_final(q), 2) <= hoy[:7]:  # los trimestres que ya empezaron
        if q in series["pib"] and q not in guardadas["primera"]:
            guardadas["primera"][q] = dict(valor=round(series["pib"][q], 3), origen=f"INEGI, {hoy}")
        for momento in ("antes", "encuesta"):
            clave, pregunta = f"{q}-{momento}", t.corre(mes_final(q), 2 if momento == "antes" else 0)
            tarde = q in series["pib"] or (momento == "antes" and hoy[:7] > mes_del_corte(q, momento))
            if clave in guardadas["fotos"] or tarde or pregunta not in encuesta:
                continue
            try:
                guardadas["fotos"][clave] = foto(series, q, momento, f"INEGI y OCDE, {hoy}", completa=True)
            except NoCuadra as e:
                faltan.append(f"{clave}: {e}")
        q = t.corre(q, -1)
    return faltan


# ---------------------------------------------------------------- cada día
def junta(previa, nueva):
    """Lo nuevo encima de lo guardado. Una respuesta que trae menos historia que la copia no se acepta."""
    if len(nueva) < .98 * len(previa) or max(nueva, default="") < max(previa, default=""):
        raise NoCuadra(f"llegaron {len(nueva)} datos y había {len(previa)}")
    return dict(sorted((previa | nueva).items()))


def main():
    hoy, avisos = dt.date.today().isoformat(), []
    errores = (httpx.HTTPError, NoCuadra, KeyError, ValueError, TypeError, RuntimeError)
    guardado = lee() if SALIDA.exists() else {}
    antes = sum(map(len, guardado.values()))
    for k, baja in LECTORES.items():
        try:
            guardado[k] = junta(guardado.get(k, {}), baja())
        except errores as e:
            avisos.append(f"{k}: {type(e).__name__}: {e}")  # se conserva la última copia
    escribe(guardado)
    fotos = historia() if "--historia" in sys.argv else lee_fotos()
    if "--historia" in sys.argv and FOTOS.exists():  # las que se tomaron en vivo no se rehacen
        fotos = {k: v | {q: x for q, x in lee_fotos()[k].items() if q >= EN_VIVO} for k, v in fotos.items()}
    try:
        faltan = al_dia(fotos, guardado["pib_trimestre"], en_vivo(), hoy)
        print(*(f"falta la foto {x}" for x in faltan), sep="\n")
    except errores as e:
        avisos.append(f"fotos del PIB: {type(e).__name__}: {e}")
    escribe_fotos(fotos)
    print(f"{sum(map(len, guardado.values())) - antes} datos nuevos; FIX hasta {max(guardado['fix'])}; {len(fotos['fotos'])} fotos del PIB, la última {max(fotos['fotos'])}", *avisos, sep="\n")
    if (dt.date.today() - dt.date.fromisoformat(max(guardado["fix"]))).days > 10:
        avisos.append(f"el último FIX es del {max(guardado['fix'])}")
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a") as fh:
            fh.write("avisos=" + " | ".join(" ".join(a.split()) for a in avisos) + "\n")


if __name__ == "__main__":
    main()
