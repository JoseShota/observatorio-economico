"""Las decisiones de Banxico con su fecha y su votación, y los días en que deciden Banxico y la Reserva Federal.

La serie de la tasa dice cuánto vale, no cuándo se decidió ni si hubo desacuerdo. Eso sale de la lista de anuncios de Banxico, de cada
anuncio en PDF y de los calendarios de los dos bancos centrales. Se guarda en datos/decisiones.json; el sitio solo relee la lista, para
enterarse de una decisión el mismo día. Lo corre cada día .github/workflows/datos.yml. El rango de la tasa neutral se anota a mano cuando
Banxico lo cambia en un informe trimestral.

    pip install pypdf
    python -m app.decisiones     # guarda las votaciones y las fechas nuevas
"""
import datetime as dt, functools, html, io, json, os, re
from pathlib import Path

import httpx

RUTA = Path(__file__).parent.parent / "datos" / "decisiones.json"
PRONOSTICOS = RUTA.with_name("banxico_pronosticos.json")
SITIO_BANXICO, SITIO_FED = "https://www.banxico.org.mx", "https://www.federalreserve.gov"
LISTA = f"{SITIO_BANXICO}/publicaciones-y-prensa/anuncios-de-las-decisiones-de-politica-monetaria/anuncios-politica-monetaria-t.html"
CALENDARIO_BANXICO = SITIO_BANXICO + "/canales/canal_1_{mes:02d}{anio}_es.json"
CALENDARIO_FED = f"{SITIO_FED}/monetarypolicy/fomccalendars.htm"
DESDE = "2008-01-21"  # cuando Banxico adoptó la tasa a un día como su objetivo
VOTOS_DESDE = "2018"
PRONOSTICOS_DESDE = "2021-08"  # desde entonces cada anuncio trae el cuadro completo
MESES_FED = "January February March April May June July August September October November December".split()


# ---------------------------------------------------------------- lectores
def lee_lista(pagina):
    """Anuncios del más viejo al más nuevo: fecha, cambio en puntos base, tasa que quedó y enlace. La lista solo da la tasa cuando no cambió;
    las demás se obtienen al sumar los cambios, y cada pausa sirve para comprobar la cuenta."""
    filas = []
    for r in re.findall(r"<tr.*?</tr>", pagina, flags=re.S | re.I):
        fecha, texto = re.search(r"(\d\d)/(\d\d)/(\d\d)", r), html.unescape(re.sub(r"<[^>]+>", " ", r))
        enlace = re.search(r'href="(/publicaciones[^"]+\.pdf)"', r, flags=re.I)
        if not fecha or "tasa objetivo" not in texto.lower():
            continue
        dia = f"20{fecha[3]}-{fecha[2]}-{fecha[1]}"
        quieta, movida = re.search(r"sin cambio en ([\d.]+)", texto), re.search(r"(aument|increment|disminu|reduc)\w* en (\d+) puntos base", texto)
        if dia >= DESDE and (quieta or movida):
            filas.append(dict(fecha=dia, cambio=0 if quieta else int(movida[2]) * (1 if movida[1] in ("aument", "increment") else -1),
                              tasa=float(quieta[1]) if quieta else None, url=SITIO_BANXICO + enlace[1] if enlace else LISTA))
    filas.sort(key=lambda x: x["fecha"])
    antes = next(x["tasa"] - sum(y["cambio"] for y in filas[:i]) / 100 for i, x in enumerate(filas) if x["tasa"] is not None)
    for x in filas:
        antes = round(antes + x["cambio"] / 100, 2)
        if x["tasa"] is not None and abs(x["tasa"] - antes) > .001:
            raise ValueError(f"las decisiones de Banxico no cuadran el {x['fecha']}: la lista dice {x['tasa']} y la cuenta da {antes}")
        x["tasa"] = antes
    return filas


def lee_votos(texto):
    """Quién votó por otra cosa y cuál. {'unanimidad': True}, o cuántos a favor y la lista de los demás con la tasa que querían. None si el anuncio no lo dice."""
    x = " ".join(texto.split())
    if re.search(r"por unanimidad", x):
        return dict(unanimidad=True)
    m = re.search(r"Vot(?:aron|ó) a favor de la decisión (.*?)\. (Vot(?:aron|ó) .*?)(?:Pronósticos de|El Banco de México|Informe|$)", x)
    if not m:
        return None
    contra = []
    for y in re.finditer(r"Vot(?:aron|ó) (?:a favor de|por) (.*?a un día (?:a|en) un nivel de|.*?a un día en|.*?) ?([\d.]+) ?%,? ([^.]+)\.", m[2]):
        contra.append(dict(nombres=_nombres(y[3]), tasa=float(y[2])))
    return dict(unanimidad=False, favor=len(_nombres(m[1])), contra=contra) if contra else None


def _nombres(x):
    return [n.strip() for n in re.split(r",? y |, ", x) if n.strip()]


def lee_pronosticos(texto):
    """La inflación general que Banxico espera, por trimestre, del cuadro que trae cada anuncio desde agosto de 2021. Son variaciones anuales del índice
    promedio de cada trimestre y las primeras ya son datos. {} si el anuncio no trae el cuadro."""
    fila = re.search(r"^\s*(?:INPC\s*)?Actual\s*\([^)]*\d{4}\)\s*1/\s+([\d. ]+?)\s*$", texto, flags=re.M)
    trimestres = re.search(r"^\s*((?:I|II|III|IV)(?: +(?:I|II|III|IV))+)\s*$", texto, flags=re.M)
    anios = sorted({int(a) for r in re.findall(r"^\s*(20\d\d(?: +20\d\d)*)\s*$", texto, flags=re.M) for a in r.split()})
    if not (fila and trimestres and anios):
        return {}
    inicio, valores = anios[0] * 4 + ["I", "II", "III", "IV"].index(trimestres[1].split()[0]), [float(v) for v in fila[1].split()]
    return {f"{(inicio + i) // 4}-Q{(inicio + i) % 4 + 1}": v for i, v in enumerate(valores)}


def lee_calendario_banxico(j):
    """Días de decisión y de minutas ya anunciados."""
    que = {"Anuncio de la Decisión de Política Monetaria": "Decisión de Banxico", "Minuta": "Minuta de Banxico"}
    for grupos in j["webFutureResources"].values():
        for g in grupos:
            for r in g.get("futureResources", []):
                nombre = next((n for clave, n in que.items() if r["title"].startswith(clave)), None)
                if nombre:
                    d, m, a = r["referenceDate"].split("/")
                    yield dict(fecha=f"{a}-{m}-{d}", nombre=nombre)


def lee_calendario_fed(pagina):
    """El segundo día de cada reunión, que es cuando anuncia su tasa. Se salta la reunión de estrategia, donde no hay decisión."""
    trozos = re.split(r">(\d{4}) FOMC Meetings<", pagina)
    for anio, trozo in zip(trozos[1::2], trozos[2::2]):
        for r in re.split(r'fomc-meeting__month[^"]*">', trozo)[1:]:
            mes, dias = re.search(r"<strong>([A-Za-z/]+)</strong>", r), re.search(r'fomc-meeting__date[^"]*">\s*(?:\d+-)?(\d+)\*?\s*<', r)
            if mes and dias and "Strategy Meeting</p>" not in r:
                nombre = mes[1].split("/")[-1]
                m = next((i for i, x in enumerate(MESES_FED, 1) if x.startswith(nombre)), None)
                if m:
                    yield dict(fecha=f"{anio}-{m:02d}-{int(dias[1]):02d}", nombre="Decisión de la Reserva Federal")


# ---------------------------------------------------------------- lo que usa el sitio
@functools.cache
def guardado():
    return json.loads(RUTA.read_text())


@functools.cache
def pronosticos():
    """Lo que Banxico esperaba para la inflación general en cada anuncio, del más viejo al más nuevo: fecha, url e inflacion {trimestre: %}."""
    return json.loads(PRONOSTICOS.read_text())


def neutral(corte):
    """El rango de la tasa real neutral que Banxico tenía publicado en esa fecha."""
    return next((x for x in reversed(guardado()["neutral"]) if x["desde"] <= corte), None)


def historia(recientes=()):
    """Todas las decisiones guardadas y, encima, las recién leídas."""
    return sorted(({x["fecha"]: x for x in guardado()["banxico"]} | {x["fecha"]: x for x in recientes or ()}).values(), key=lambda x: x["fecha"])


def junta(lista):
    """Lo recién leído de la lista, con las votaciones guardadas."""
    votos = {x["fecha"]: x.get("votos") for x in guardado()["banxico"]}
    return [x | dict(votos=votos.get(x["fecha"])) for x in lista]


# ---------------------------------------------------------------- actualización diaria
def _baja(url):
    r = httpx.get(url, timeout=40, follow_redirects=True)
    r.raise_for_status()
    return r


def _texto(url):
    from pypdf import PdfReader  # solo hace falta aquí, no en el sitio
    return "\n".join(p.extract_text() for p in PdfReader(io.BytesIO(_baja(url).content)).pages)


def votos_de(url):
    return lee_votos(_texto(url))


def actualiza_pronosticos(lista):
    """Agrega el cuadro de los anuncios que todavía no están. Devuelve los avisos."""
    hechos, avisos = pronosticos() if PRONOSTICOS.exists() else [], []
    nuevos = [x for x in lista if x["fecha"] >= PRONOSTICOS_DESDE and x["fecha"] not in {y["fecha"] for y in hechos}]
    for x in nuevos:
        try:
            cuadro = lee_pronosticos(_texto(x["url"]))
        except Exception as e:  # un PDF que no abre no debe detener lo demás
            cuadro = avisos.append(f"pronósticos del {x['fecha']}: {type(e).__name__}: {e}")
        if cuadro:
            hechos = hechos + [dict(fecha=x["fecha"], url=x["url"], inflacion=cuadro)]
        elif cuadro is not None:
            avisos.append(f"pronósticos del {x['fecha']}: el cuadro no se pudo leer")
    if nuevos:
        PRONOSTICOS.write_text("[\n" + ",\n".join(json.dumps(x, ensure_ascii=False) for x in sorted(hechos, key=lambda x: x["fecha"])) + "\n]\n")
        pronosticos.cache_clear()
    return avisos


def main():
    hoy, avisos, d = dt.date.today(), [], guardado()
    vistas = {x["fecha"] for x in d["banxico"]}
    try:
        d["banxico"] = junta(lee_lista(_baja(LISTA).content.decode("utf-8", "replace")))
    except (httpx.HTTPError, ValueError, StopIteration) as e:
        avisos.append(f"decisiones de Banxico: {type(e).__name__}: {e}")
    for x in d["banxico"]:
        reciente = (hoy - dt.date.fromisoformat(x["fecha"])).days < 40
        if x["fecha"] >= VOTOS_DESDE and not x["votos"] and (reciente or x["fecha"] not in vistas):  # algunos anuncios viejos no dicen quién votó
            try:
                x["votos"] = votos_de(x["url"])
            except Exception as e:  # un PDF que no abre no debe detener lo demás
                avisos.append(f"votación del {x['fecha']}: {type(e).__name__}: {e}")
            if not x["votos"] and reciente:
                avisos.append(f"votación del {x['fecha']}: el anuncio no se pudo leer")
    avisos += actualiza_pronosticos(d["banxico"])
    fechas = []
    try:
        for i in range(12):
            m = hoy.month - 1 + i
            fechas += lee_calendario_banxico(json.loads(_baja(CALENDARIO_BANXICO.format(mes=m % 12 + 1, anio=hoy.year + m // 12)).content.decode("utf-8-sig")))
        fechas += lee_calendario_fed(_baja(CALENDARIO_FED).text)
        fechas = sorted((x for x in fechas if x["fecha"] >= hoy.isoformat()), key=lambda x: (x["fecha"], x["nombre"]))
        if {"Decisión de Banxico", "Decisión de la Reserva Federal"} <= {x["nombre"] for x in fechas}:
            d["proximas"] = fechas
        else:
            avisos.append("calendario de decisiones: falta un banco central")
    except (httpx.HTTPError, ValueError, KeyError) as e:
        avisos.append(f"calendario de decisiones: {type(e).__name__}: {e}")
    lineas = lambda k: f'"{k}":[\n' + ",\n".join(json.dumps(x, ensure_ascii=False) for x in d[k]) + "\n]"
    RUTA.write_text("{" + ",\n".join(lineas(k) for k in ("banxico", "proximas", "neutral")) + "}\n")
    print(len(d["banxico"]), "decisiones,", sum(bool(x["votos"]) for x in d["banxico"]), "con votación;", len(d["proximas"]), "fechas próximas", *avisos, sep="\n  ")
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a") as fh:
            fh.write("avisos=" + " | ".join(" ".join(a.split()) for a in avisos) + "\n")


if __name__ == "__main__":
    main()
