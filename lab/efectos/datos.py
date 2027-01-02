"""Los insumos de las cuatro estimaciones, guardados en datos/efectos_insumos.json, y la tabla de Banxico con la que se comparan.

    python -m lab.efectos.datos

Se corre a mano cuando Banxico publica un informe trimestral, que es cuando sale una edición nueva de su indicador de holgura: su tabla
tiene otra dirección cada vez y hay que agregarla en HOLGURA. Todo viene de la fuente y nada pide clave.
"""
import html, io, json, math, re

import httpx, openpyxl

from app import canasta, fuentes as f, transforma as t
from lab.variables.datos import SIE, NoCuadra, lee_sie

SALIDA = canasta.DATOS / "efectos_insumos.json"
TRASPASO = canasta.DATOS / "banxico_traspaso.json"
INFORMES = "https://www.banxico.org.mx/TablasWeb/informes-trimestrales/"
DESDE = "1995-12"
# Nombre aquí: serie de Banxico, un trozo de su título y cómo se pasa a un dato por mes.
BANXICO = {
    "general": ("SP1", "I n d i c e G e n e r a l", "igual"), "subyacente": ("SP74625", "Precios al consumidor (INPC) Subyacente", "igual"), "no_subyacente": ("SP74630", "Precios al consumidor (INPC) No Subyacente", "igual"),
    "dolar": ("SF17908", "Fecha de determinación (FIX) Cotizaciones promedio", "igual"), "cetes": ("SF282", "Cetes 28 días Tasa de rendimiento promedio mensual", "igual"), "objetivo": ("SF61745", "Tasa objetivo", "cierre"),
    "esperada": ("SR14195", "Para los próximos 12 meses (mes t), Mediana", "igual"), "esperada_cierre": ("SR14146", "Al cierre del siguiente año (año t+1), Mediana", "igual"),
    "incertidumbre_politica": ("SR15059", "Incertidumbre política interna", "igual"), "incertidumbre_economica": ("SR15060", "Incertidumbre sobre la situación económica interna", "igual"),
    "incertidumbre_cambiaria": ("SR15058", "Incertidumbre cambiaria", "igual"), "mal_momento": ("SR15034", "Coyuntura actual para realizar inversiones (% de respuestas) Mal momento", "igual"),
}
# Las ediciones del indicador de holgura mensual (CP11): el informe en que salió y su tabla. La de 2021 es la última que empieza en 2007.
HOLGURA = {
    "2021-T3": "julio-septiembre-2021/2EC2505D-2B37-4F15-8D92-72412D19F225.html",
    "2024-T2": "abril-junio-2024/52F7CEA0-41CB-498D-9E83-2795FD49A261.html",
    "2026-T3": "julio-septiembre-2026/FE00501B-D44F-4D57-9AD2-A6553F250F46.html",
}
TABLA = "abril-junio-2024/CFC5CE39-4D94-457B-9214-37537ECA3FA4.html"
MATERIAS = "https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/related/CMO-Historical-Data-Monthly.xlsx"
INDUSTRIA = "https://www.federalreserve.gov/releases/g17/Current/ipdisk/ip_sa.txt"
FONDOS = "https://markets.newyorkfed.org/api/rates/unsecured/effr/search.json?type=rate&startDate=2000-07-03&endDate={}"
HUECOS = {"precios_eua": {"2025-10"}}  # el BLS no levantó los precios de octubre de 2025, por el cierre del gobierno de Estados Unidos. Ese mes no se estima ni se rellena.
MESES = {m: i for i, m in enumerate("enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(), 1)}


def baja(url):
    r = httpx.get(url, timeout=90, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0"})
    r.raise_for_status()
    return r.content


def renglones(pagina):
    """Las celdas de cada renglón de una tabla de los informes de Banxico."""
    return [[" ".join(html.unescape(re.sub(r"<[^>]+>", "", c)).split()) for c in re.findall(r"<t[dh].*?</t[dh]>", r, re.S)] for r in re.findall(r"<tr.*?</tr>", pagina, re.S)]


def lee_holgura(pagina):
    """{mes: indicador mensual}. La tabla trae el año, el mes y en la tercera columna el indicador que junta las once series."""
    filas = renglones(pagina)
    if not any(r[:2] == ["Años", "Meses"] and r[2].lower() == "indicador mensual" for r in filas if len(r) > 2):
        raise NoCuadra("la tabla de holgura de Banxico ya no trae el indicador mensual en la tercera columna")
    return {f"{r[0]}-{MESES[r[1].lower()]:02d}": float(r[2]) for r in filas if len(r) > 2 and re.fullmatch(r"\d{4}", r[0]) and r[1].lower() in MESES}


def lee_traspaso(pagina):
    """La Gráfica 1 del recuadro: {muestra: {índice: [[abajo, centro, arriba] de cada mes, del 0 al 48]}}."""
    d = {m: {k: [] for k in ("general", "subyacente", "no_subyacente")} for m in ("2024-05", "2019-12")}
    for r in renglones(pagina):
        if len(r) == 19 and r[0].isdigit():
            v = [float(x) for x in r[1:]]
            for i, k in enumerate(("general", "subyacente", "no_subyacente")):
                for j, m in enumerate(("2024-05", "2019-12")):
                    d[m][k].append(v[6 * i + 3 * j:6 * i + 3 * j + 3])
    if any(len(c) != 49 for m in d.values() for c in m.values()):
        raise NoCuadra("la tabla del traspaso de Banxico no trae los meses 0 a 48")
    return d


def lee_industria(texto):
    """Producción industrial total de Estados Unidos, con ajuste estacional (B50001)."""
    d = {}
    for r in re.findall(r'^"B50001"\s+(\d{4})((?:\s+[\d.]+)+)\s*$', texto, re.M):
        d |= {f"{r[0]}-{i:02d}": float(v) for i, v in enumerate(r[1].split(), 1)}
    return d


def lee_materias(libro):
    """Índice de precios de materias primas sin energéticos del Banco Mundial, en dólares corrientes, 2010 = 100."""
    filas = list(openpyxl.load_workbook(io.BytesIO(libro), read_only=True, data_only=True)["Monthly Indices"].iter_rows(values_only=True))
    if not any(r[3] and str(r[3]).startswith("Non-energy") for r in filas[:10]):
        raise NoCuadra("el archivo del Banco Mundial ya no trae las materias primas sin energéticos en la cuarta columna")
    return {f"{r[0][:4]}-{r[0][5:]}": round(float(r[3]), 4) for r in filas if r[0] and re.fullmatch(r"\d{4}M\d\d", str(r[0]))}


def encadena(crecimientos):
    """Un índice a partir del cambio de cada periodo, con 100 en el anterior al primero."""
    nivel, d = 100.0, {}
    for p, v in sorted(crecimientos.items()):
        nivel *= 1 + v / 100
        d[p] = round(nivel, 6)
    return d


def junta():
    import datetime as dt
    d = {}
    for k, (serie, titulo, como) in BANXICO.items():
        x = lee_sie(baja(SIE.format(serie)).decode("latin-1"), serie, titulo)
        d[k] = t.mensual(x, "cierre") if como == "cierre" else x
    cierre = d.pop("esperada_cierre")  # en diciembre la encuesta no repite la pregunta a 12 meses, porque equivale al cierre del año siguiente
    d["esperada"] = dict(sorted(({p: v for p, v in cierre.items() if p.endswith("-12")} | d["esperada"]).items()))
    diario = json.loads(baja(FONDOS.format(dt.date.today())))["refRates"]
    d["fondos"] = {p: round(v, 4) for p, v in t.mensual(dict(sorted((x["effectiveDate"], x["percentRate"]) for x in diario if x.get("percentRate") is not None))).items()}
    d["fed"] = t.mensual(f.ny_fed(), "cierre")
    d["industria_eua"] = lee_industria(baja(INDUSTRIA).decode())
    d["precios_eua"] = f.ocde("OECD.SDD.TPS,DSD_PRICES@DF_PRICES_ALL,1.0", "USA.M.N.CPI.IX._T.N._Z", DESDE)
    d["materias"] = lee_materias(baja(MATERIAS))
    d["igae"], d["inversion"] = f.inegi("IGAE_M_D"), f.inegi("FORBRU_M_D")
    d["pib"] = f.inegi("PIBPC_T_D")
    d["pib_eua"] = encadena(f.ocde("OECD.SDD.STES,DSD_KEI@DF_KEI,4.0", "USA.Q.B1GQ_Q.....", "1995-Q1", TRANSFORMATION="G1"))
    d = {k: {p: v for p, v in x.items() if p >= ("1995" if "Q" in p else DESDE)} for k, x in d.items()}
    d["holgura"] = {e: lee_holgura(baja(INFORMES + u).decode("utf-8", "replace")) for e, u in HOLGURA.items()}
    revisa(d)
    return d


def revisa(d):
    """Ninguna serie puede traer huecos, salvo los que la fuente dejó, ni valores que no sean números: un modelo los convertiría en resultados."""
    for k, x in [(k, x) for k, x in d.items() if k != "holgura"] + [(f"holgura {e}", x) for e, x in d["holgura"].items()]:
        ps = sorted({*x, *HUECOS.get(k, ())})
        if not ps or HUECOS.get(k, set()) & set(x) or any(t.corre(b, 1) != a for b, a in zip(ps[1:], ps)) or not all(math.isfinite(v) for v in x.values()):
            raise NoCuadra(f"la serie {k} está vacía o tiene huecos")


def escribe(ruta, d):
    """Una serie por renglón, para que los cambios se lean bien en git."""
    j = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
    ruta.write_text("{" + ",\n".join(f'"{k}":{{\n' + ",\n".join(f'"{e}":{j(y)}' for e, y in v.items()) + "}" if k in ("holgura", "2024-05", "2019-12") else f'"{k}":{j(v)}' for k, v in d.items()) + "}\n")


def main():
    d = junta()
    escribe(SALIDA, d)
    escribe(TRASPASO, {"fuente": INFORMES + TABLA} | lee_traspaso(baja(INFORMES + TABLA).decode("utf-8", "replace")))
    for k, x in d.items():
        print(k, *([f"{e}: {min(y)} a {max(y)}" for e, y in x.items()] if k == "holgura" else [min(x), "a", max(x)]))


if __name__ == "__main__":
    main()
