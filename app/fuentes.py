"""Conectores a las APIs públicas. Cada lector devuelve {periodo: valor}.

Periodos: YYYY-MM-DD (diario), YYYY-MM, YYYY-Qn, YYYY.
Cada respuesta cruda se guarda en SQLite con su hora de descarga. Si una fuente falla,
se sigue usando la última respuesta buena y el error queda registrado en `estado()`.
"""
import csv, io, json, os, sqlite3, threading, time, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

import httpx

from app import decisiones

# En Vercel solo se puede escribir en /tmp.
RUTA_CACHE = Path(os.environ.get("CACHE_DB") or ("/tmp/cache.sqlite" if os.environ.get("VERCEL") else Path(__file__).parent.parent / "cache.sqlite"))
# Segundos que una respuesta se considera vigente, según el ritmo y los límites de cada API.
VIGENCIA = dict(banxico=600, banxico_anuncios=600, inegi=600, inegi_api=600, bls=6 * 3600, bea=6 * 3600, eia=3600, ny_fed=3600, tesoro=3600, census=6 * 3600,
                imss=600, bce=3600, eurostat=3600, banco_canada=3600, statcan=3600, banco_brasil=3600, ocde=3600, bis=12 * 3600, banco_mundial=24 * 3600)
_candado, _candado_parseo = threading.Lock(), threading.Lock()
_por_url: dict[str, threading.Lock] = {}
_estado: dict[str, dict] = {}


class SinClave(Exception):
    """La fuente pide un token que no está configurado."""


def _llave(fuente, variable):
    llave = os.environ.get(variable, "").strip()
    if not llave:
        _anota(fuente, ok=None, error=f"falta {variable}")
        raise SinClave(fuente)
    return llave


def _db():
    con = sqlite3.connect(RUTA_CACHE, timeout=30)
    con.execute("CREATE TABLE IF NOT EXISTS crudo (url TEXT PRIMARY KEY, cuerpo BLOB, bajado REAL)")
    return con


def estado():
    with _candado:
        return {k: dict(v) for k, v in _estado.items()}


def _anota(fuente, **k):
    with _candado:
        _estado.setdefault(fuente, dict(ok=None, consultado=None, error=None)).update(k)


def _traer(fuente, url, headers=None, cuerpo=None, revisa=None, clave=None):
    """GET, o POST si hay `cuerpo`. `revisa` rechaza respuestas 200 que en realidad son errores.
    `clave` identifica la respuesta en la memoria cuando la URL lleva un secreto."""
    clave = clave or url + (json.dumps(cuerpo) if cuerpo else "")
    with _candado:
        turno = _por_url.setdefault(clave, threading.Lock())
    with turno:  # dos series que usan el mismo archivo no lo bajan dos veces
        con = _db()
        try:
            return _consulta(con, fuente, url, headers, cuerpo, revisa, clave)
        finally:
            con.close()


def _consulta(con, fuente, url, headers, cuerpo, revisa, clave):
    fila = con.execute("SELECT cuerpo, bajado FROM crudo WHERE url=?", (clave,)).fetchone()
    if fila and time.time() - fila[1] < VIGENCIA[fuente]:
        _anota(fuente, ok=True, consultado=fila[1], error=None)
        return fila[0]
    error = None
    for intento in range(2):
        try:
            r = httpx.post(url, json=cuerpo, timeout=25) if cuerpo else httpx.get(url, headers=headers, timeout=25, follow_redirects=True)
            r.raise_for_status()
            error = revisa and revisa(r.content)
            if error:
                break
            con.execute("INSERT OR REPLACE INTO crudo VALUES (?,?,?)", (clave, r.content, time.time()))
            con.commit()
            _anota(fuente, ok=True, consultado=time.time(), error=None)
            return r.content
        except httpx.HTTPError as e:
            # Nunca se registra la URL: puede llevar una clave.
            error = f"HTTP {e.response.status_code}" if isinstance(e, httpx.HTTPStatusError) else type(e).__name__
            if isinstance(e, httpx.HTTPStatusError) and e.response.status_code < 500 and e.response.status_code != 429:
                break  # un 4xx no se arregla repitiendo
            time.sleep(2 * (intento + 1))
    _anota(fuente, ok=False, error=error)
    if fila:
        return fila[0]
    raise RuntimeError(f"{fuente}: {error} y no hay respaldo")


def ocde(flujo, clave, desde="2000-01", **filtro):
    url = f"https://sdmx.oecd.org/public/rest/data/{flujo}/{clave}?startPeriod={desde}&format=csvfile"
    filas = csv.DictReader(io.StringIO(_traer("ocde", url).decode()))
    d = {r["TIME_PERIOD"]: float(r["OBS_VALUE"]) for r in filas
         if r["OBS_VALUE"] and all(r[k] == v for k, v in filtro.items())}
    return dict(sorted(d.items()))


_bis = (None, {})


def bis_tasa(pais):
    """Tasas de política diarias. El BIS publica un solo archivo con todos los países."""
    global _bis
    crudo = _traer("bis", "https://data.bis.org/static/bulk/WS_CBPOL_csv_flat.zip")
    with _candado_parseo:
        if _bis[0] != hash(crudo):
            z, todo = zipfile.ZipFile(io.BytesIO(crudo)), {}
            with z.open(z.namelist()[0]) as fh:
                filas = csv.reader(io.TextIOWrapper(fh, "utf-8"))
                cab = [c.split(":")[0] for c in next(filas)]
                fr, ar, pe, ob = (cab.index(c) for c in ("FREQ", "REF_AREA", "TIME_PERIOD", "OBS_VALUE"))
                for r in filas:
                    if r[fr][0] == "D" and r[ar][:2] in BIS_PAISES and r[ob] not in ("", "NaN"):
                        todo.setdefault(r[ar][:2], {})[r[pe]] = float(r[ob])
            _bis = (hash(crudo), {k: dict(sorted(v.items())) for k, v in todo.items()})
    return _bis[1][pais]


BIS_PAISES = {"MX", "CA", "CN", "XM", "BR", "JP", "KR"}


def banco_mundial(indicador, pais="MX"):
    url = f"https://api.worldbank.org/v2/country/{pais}/indicator/{indicador}?format=json&per_page=100"
    return dict(sorted((x["date"], x["value"]) for x in json.loads(_traer("banco_mundial", url))[1] if x["value"] is not None))


def bls(serie):
    """Buró de Estadísticas Laborales. Sin clave: 25 consultas al día por dirección IP. Con BLS_KEY: 500 y veinte años."""
    anio, llave = time.gmtime().tm_year, os.environ.get("BLS_KEY")
    cuerpo = dict(seriesid=["CUUR0000SA0", "LNS14000000", "CES0000000001"], startyear=str(anio - (19 if llave else 9)), endyear=str(anio))
    crudo = _traer("bls", "https://api.bls.gov/publicAPI/v2/timeseries/data/", cuerpo=cuerpo | (dict(registrationkey=llave) if llave else {}),
                   clave=f"bls {cuerpo}",
                   revisa=lambda c: None if json.loads(c)["status"] == "REQUEST_SUCCEEDED" else "límite diario de consultas alcanzado")
    fila = next(x for x in json.loads(crudo)["Results"]["series"] if x["seriesID"] == serie)
    return dict(sorted((f"{x['year']}-{x['period'][1:]}", float(x["value"])) for x in fila["data"]
                       if x["period"] != "M13" and x["value"] not in ("-", "")))


def bea_pib():
    """PIB real de EUA (NIPA T1.1.6, línea 1)."""
    llave = _llave("bea", "BEA_KEY")
    crudo = _traer("bea", "https://apps.bea.gov/api/data?method=GetData&DataSetName=NIPA&TableName=T10106&Frequency=Q&Year=ALL"
                          f"&ResultFormat=JSON&UserID={llave}", clave="bea T10106",
                   revisa=lambda c: None if "Data" in json.loads(c).get("BEAAPI", {}).get("Results", {}) else "clave rechazada")
    return dict(sorted((f"{x['TimePeriod'][:4]}-{x['TimePeriod'][4:]}", float(x["DataValue"].replace(",", "")))
                       for x in json.loads(crudo)["BEAAPI"]["Results"]["Data"] if x["LineNumber"] == "1"))


def eia_wti():
    """Administración de Información Energética, veinte años diarios. DEMO_KEY es su clave pública de prueba."""
    url = ("https://api.eia.gov/v2/petroleum/pri/spt/data/?frequency=daily&data[0]=value&facets[series][]=RWTC"
           "&sort[0][column]=period&sort[0][direction]=desc&length=5000")
    crudo = _traer("eia", url + "&api_key=" + (os.environ.get("EIA_KEY") or "DEMO_KEY"), clave=url)
    return dict(sorted((x["period"], float(x["value"])) for x in json.loads(crudo)["response"]["data"] if x["value"] is not None))


def ny_fed():
    """Objetivo de la Reserva Federal: tope del rango desde diciembre de 2008, objetivo puntual antes."""
    url = ("https://markets.newyorkfed.org/api/rates/unsecured/effr/search.json?type=rate&startDate=2000-07-03&endDate="
           + time.strftime("%Y-%m-%d", time.gmtime()))
    return dict(sorted((x["effectiveDate"], x.get("targetRateTo") or x["targetRateFrom"])
                       for x in json.loads(_traer("ny_fed", url))["refRates"] if x.get("targetRateFrom") is not None))


def tesoro_10():
    """Curva diaria del Tesoro de EUA, año en curso. El archivo de un año aparece con su primer día hábil: en enero, mientras no está, sirve el del anterior."""
    hoy = time.gmtime()
    for anio in (hoy.tm_year, hoy.tm_year - 1)[:2 if hoy.tm_mon == 1 else 1]:
        try:
            texto = _traer("tesoro", "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/"
                                     f"{anio}/all?type=daily_treasury_yield_curve&field_tdr_date_value={anio}&page&_format=csv").decode()
        except RuntimeError:
            if hoy.tm_mon > 1 or anio < hoy.tm_year:
                raise
            continue
        d = {f"{x['Date'][6:]}-{x['Date'][:2]}-{x['Date'][3:5]}": float(x["10 Yr"]) for x in csv.DictReader(io.StringIO(texto)) if x["10 Yr"]}
        if d:
            return dict(sorted(d.items()))
    return {}


_census = (None, {})


def census_importaciones(pais):
    """Importaciones de bienes de EUA por origen, millones de dólares sin ajuste. Un archivo con todos los países."""
    global _census
    crudo = _traer("census", "https://www.census.gov/foreign-trade/balance/country.xlsx")
    with _candado_parseo:
        if _census[0] != hash(crudo):
            import openpyxl
            filas = openpyxl.load_workbook(io.BytesIO(crudo), read_only=True).active.iter_rows(min_row=2, max_col=15, values_only=True)
            d = {}
            for r in filas:
                for mes, v in enumerate(r[3:15], 1):
                    if v:  # los meses por publicar vienen en cero
                        d.setdefault(r[1], {})[f"{r[0]}-{mes:02d}"] = float(v)
            _census = (hash(crudo), d)
    return dict(sorted(_census[1][pais].items()))


def bce(clave):
    texto = _traer("bce", f"https://data-api.ecb.europa.eu/service/data/{clave}?startPeriod=2024-01-01&format=csvdata").decode()
    return dict(sorted((x["TIME_PERIOD"], float(x["OBS_VALUE"])) for x in csv.DictReader(io.StringIO(texto)) if x["OBS_VALUE"]))


def eurostat_desempleo(geo="EA21"):
    j = json.loads(_traer("eurostat", "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/une_rt_m"
                          f"?geo={geo}&s_adj=SA&age=TOTAL&unit=PC_ACT&sex=T&lastTimePeriod=12&format=JSON"))
    lugar = {v: k for k, v in j["dimension"]["time"]["category"]["index"].items()}
    return dict(sorted((lugar[int(i)], v) for i, v in j["value"].items()))


def bce_usdmxn():
    """Pesos por dólar a partir de los tipos de referencia diarios del BCE para el peso y el dólar frente al euro."""
    texto = _traer("bce", "https://data-api.ecb.europa.eu/service/data/EXR/D.MXN+USD.EUR.SP00.A?startPeriod=2008-01-01&format=csvdata").decode()
    d = {"MXN": {}, "USD": {}}
    for x in csv.DictReader(io.StringIO(texto)):
        if x["OBS_VALUE"]:
            d[x["CURRENCY"]][x["TIME_PERIOD"]] = float(x["OBS_VALUE"])
    return {p: v / d["USD"][p] for p, v in sorted(d["MXN"].items()) if p in d["USD"]}


def banco_canada(serie):
    j = json.loads(_traer("banco_canada", f"https://www.bankofcanada.ca/valet/observations/{serie}/json?recent=30"))
    return dict(sorted((x["d"], float(x[serie]["v"])) for x in j["observations"] if x[serie].get("v")))


def statcan(vector):
    crudo = _traer("statcan", "https://www150.statcan.gc.ca/t1/wds/rest/getDataFromVectorsAndLatestNPeriods",
                   cuerpo=[dict(vectorId=vector, latestN=26)])
    return dict(sorted((x["refPer"][:7], x["value"]) for x in json.loads(crudo)[0]["object"]["vectorDataPoint"] if x["value"] is not None))


def banco_brasil(serie):
    """Último año hasta hoy. La Selic trae fechas futuras (vigencia de la meta), por eso se acota el final."""
    ahora = time.time()
    ini, fin = (time.strftime("%d/%m/%Y", time.gmtime(ahora - s)) for s in (380 * 86400, 0))
    url = f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{serie}/dados?formato=json&dataInicial={ini}&dataFinal={fin}"
    d = {}
    for x in json.loads(_traer("banco_brasil", url)):
        dia, mes, anio = x["data"].split("/")
        d[f"{anio}-{mes}-{dia}"] = float(x["valor"])
    return dict(sorted(d.items()))


def microdatos(encuesta, campo):
    """Indicadores que calcula app/microdatos.py con los archivos de la ENOE y la ENIGH."""
    ruta = Path(__file__).parent.parent / "datos" / "microdatos.json"
    _anota("inegi_microdatos", ok=True, consultado=ruta.stat().st_mtime)
    return {p: v[campo] for p, v in sorted(json.loads(ruta.read_text())[encuesta].items())}


def externos(campo):
    """Aranceles e índices que no tienen una API. Los guarda app/externos.py. Cada uno se anota a nombre de quien lo calcula."""
    ruta = Path(__file__).parent.parent / "datos" / "externos.json"
    _anota(dict(arancel="census_arancel", incertidumbre="baker_bloom_davis", condiciones="fed").get(campo, "caldara_iacoviello"), ok=True, consultado=ruta.stat().st_mtime)
    return json.loads(ruta.read_text())[campo]


def por_estado():
    """Remesas y crédito de cada estado. Los guarda app/por_estado.py, que lee los cuadros de Banxico."""
    ruta = Path(__file__).parent.parent / "datos" / "estados.json"
    return json.loads(ruta.read_text())


def imss():
    """Puestos de trabajo registrados en el IMSS. Los guarda app/imss.py, que lee su informe mensual."""
    ruta = Path(__file__).parent.parent / "datos" / "imss.json"
    _anota("imss", ok=True, consultado=ruta.stat().st_mtime)
    return dict(sorted(json.loads(ruta.read_text())["puestos"].items()))


def banxico(serie):
    llave = _llave("banxico", "BANXICO_TOKEN")
    crudo = _traer("banxico", f"https://www.banxico.org.mx/SieAPIRest/service/v1/series/{serie}/datos", {"Bmx-Token": llave})
    return lee_banxico(json.loads(crudo))


def banxico_varias(series):
    """La historia de varias series en una sola consulta: {serie: {fecha: valor}}. El SIE admite veinte por consulta."""
    llave, salida = _llave("banxico", "BANXICO_TOKEN"), {}
    for i in range(0, len(series), 20):
        crudo = _traer("banxico", f"https://www.banxico.org.mx/SieAPIRest/service/v1/series/{','.join(series[i:i + 20])}/datos", {"Bmx-Token": llave})
        salida |= {s["idSerie"]: lee_banxico(dict(bmx=dict(series=[s]))) for s in json.loads(crudo)["bmx"]["series"]}
    return salida


def lee_banxico(j):
    d = {}
    for x in j["bmx"]["series"][0].get("datos", []):
        if x["dato"] not in ("N/E", ""):
            dia, mes, anio = x["fecha"].split("/")
            d[f"{anio}-{mes}-{dia}"] = float(x["dato"].replace(",", ""))
    return dict(sorted(d.items()))


def banxico_ultimos(series):
    """Último dato de varias series en una sola consulta: {serie: (periodo, valor)}."""
    llave = _llave("banxico", "BANXICO_TOKEN")
    url = "https://www.banxico.org.mx/SieAPIRest/service/v1/series/" + ",".join(series) + "/datos/oportuno"
    salida = {}
    for s in json.loads(_traer("banxico", url, {"Bmx-Token": llave}))["bmx"]["series"]:
        d = lee_banxico(dict(bmx=dict(series=[s])))
        if d:
            salida[s["idSerie"]] = list(d.items())[-1]
    return salida


INEGI_XML = "https://www.inegi.org.mx/servicios/xml/"


def banxico_anuncios():
    """Decisiones de política monetaria, como las publica Banxico en su página. No pide clave."""
    return decisiones.lee_lista(_traer("banxico_anuncios", decisiones.LISTA, revisa=lambda c: None if b"tasa objetivo" in c else "la lista de anuncios cambió").decode("utf-8", "replace"))


def inegi(nemonico):
    """Serie histórica que INEGI publica en XML abierto. Lista: https://www.inegi.org.mx/servicios/feeds.html"""
    return lee_inegi(_traer("inegi", f"{INEGI_XML}{nemonico}_H.xml"))[0]


def inegi_publicado(nemonico):
    """Fecha en que INEGI actualizó la serie."""
    return lee_inegi(_traer("inegi", f"{INEGI_XML}{nemonico}_H.xml"))[1]


def lee_inegi(crudo):
    raiz = ET.fromstring(crudo.decode("utf-8-sig"))
    frec, d = raiz.findtext("METADATA/Freq[2]"), {}
    for o in raiz.iter("Obs"):
        p, v = o.get("TimePeriod").split("/"), o.get("CurrentValue")
        if not v:
            continue
        if len(p) == 3:                       # quincenal: 2026/12/01 es la primera quincena de diciembre
            k = f"{p[0]}-{p[1]}-q{int(p[2])}"
        elif len(p) == 1:
            k = p[0]
        else:
            k = f"{p[0]}-Q{int(p[1])}" if frec == "Trimestral" else f"{p[0]}-{p[1]}"
        d[k] = float(v)
    dia, mes, anio = raiz.findtext("METADATA/LastUpdate").split("/")
    return dict(sorted(d.items())), f"{anio}-{mes}-{dia}"


def inegi_calendario():
    """Próximas fechas de publicación: [(fecha, [nemónicos])]."""
    raiz = ET.fromstring(_traer("inegi", INEGI_XML + "Calendario.xml").decode("utf-8-sig"))
    fechas = {}
    for x in raiz.iter("Date1"):
        dia, mes, anio = x.get("PublicationDate").split("/")
        fechas.setdefault(f"{anio}-{mes}-{dia}", []).extend(n.strip() for n in x.get("nemonics").split(","))
    return sorted(fechas.items())


def inegi_api(indicador, banco="BIE-BISE", area="00"):
    """API de indicadores con clave, para lo que no está en los XML abiertos."""
    llave = _llave("inegi_api", "INEGI_TOKEN")
    url = f"https://www.inegi.org.mx/app/api/indicadores/desarrolladores/jsonxml/INDICATOR/{indicador}/es/{area}/false/{banco}/2.0/"
    j = json.loads(_traer("inegi_api", f"{url}{llave}?type=json", clave=url))
    return dict(sorted((x["TIME_PERIOD"].replace("/", "-"), float(x["OBS_VALUE"])) for x in j["Series"][0]["OBSERVATIONS"] if x["OBS_VALUE"]))
