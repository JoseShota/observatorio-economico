"""Las remesas que llegan a cada estado y el crédito de los bancos a sus empresas, leídos del Sistema de Información Económica de Banxico. No pide clave.

Cada cuadro es una página con sus tres últimos trimestres, que son también los que Banxico todavía corrige. Cada día se leen las dos y se guardan en datos/estados.json.

    python -m app.por_estado          los tres últimos trimestres
    python -m app.por_estado --todo   la historia completa, serie por serie (uno o dos minutos)
"""
import datetime as dt, html, json, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

from app import transforma as t
from app.avisos import entrega

RUTA = Path(__file__).parent.parent / "datos" / "estados.json"
SIE = "https://www.banxico.org.mx/SieInternet/"
CUADRO = SIE + "consultarDirectorioInternetAction.do?sector={}&accion=consultarCuadro&idCuadro={}&locale=es"
SERIE = SIE + "consultasieiqy?series={}&locale=es"
REMESAS, CREDITO = (1, "CE100"), (19, "CF829")
TRIMESTRES = {"Ene-Mar": 1, "Abr-Jun": 2, "Jul-Sep": 3, "Oct-Dic": 4}
NOMBRES = ("Aguascalientes", "Baja California", "Baja California Sur", "Campeche", "Coahuila", "Colima", "Chiapas", "Chihuahua", "Ciudad de México", "Durango", "Guanajuato", "Guerrero", "Hidalgo",
           "Jalisco", "Estado de México", "Michoacán", "Morelos", "Nayarit", "Nuevo León", "Oaxaca", "Puebla", "Querétaro", "Quintana Roo", "San Luis Potosí", "Sinaloa", "Sonora", "Tabasco",
           "Tamaulipas", "Tlaxcala", "Veracruz", "Yucatán", "Zacatecas")
CLAVES = {n: f"{i:02d}" for i, n in enumerate(NOMBRES, 1)} | {"México": "15", "Edo. de México": "15"}  # la clave de INEGI de cada nombre
EMPRESAS = ("I", "II", "III")  # campo, industria y servicios: sin vivienda, consumo, bancos ni gobierno
TARDA = 110  # días después de que termina un trimestre en que los dos cuadros ya deberían traerlo


class NoCuadra(Exception):
    """La página respondió, pero no con lo que se esperaba."""


def numero(x):
    return float(x.replace(",", "")) if re.fullmatch(r"-?[\d,]+(\.\d+)?", x) else None


def llano(pagina):
    """El texto de una página, con cada pieza separada por una barra."""
    x = re.sub(r"<(script|style).*?</\1>", "", pagina, flags=re.S)
    return re.sub(r"[\s|]*\|[\s|]*", "|", html.unescape(re.sub(r"<[^>]+>", "|", x)))


def renglones(pagina):
    """[(serie, título, {trimestre: valor})] de un cuadro, en su orden."""
    filas = []
    for trozo in llano(pagina).split("|Serie:|")[1:]:
        m = re.match(r"(S[A-Z]\d+)\.\|.*?\|Mostrar metadatos de la serie ([^|]+)\|.*?\|Observaciones de [^|]+\|((?:[A-Z][a-z]{2}-[A-Z][a-z]{2} \d{4}\|)+)((?:[^|]+\|)+)", trozo)
        if m:
            periodos = [trimestre(x) for x in m[3].strip("|").split("|")]
            filas.append((m[1], re.sub(r"\s+", " ", m[2]).strip(), dict(zip(periodos, map(numero, m[4].split("|"))))))
    return filas


def trimestre(x):
    return f"{x[-4:]}-Q{TRIMESTRES[x[:7]]}"


def bloque(filas, n, que):
    """Los 32 estados que siguen al renglón `n`. Cada cuadro los ordena a su manera, así que se reconocen por su nombre."""
    b = {}
    for serie, titulo, d in filas[n:n + 32]:
        if titulo not in CLAVES:
            raise NoCuadra(f"{que}: no reconozco el estado «{titulo[:40]}»")
        b[CLAVES[titulo]] = (serie, d)
    if len(b) < 32:
        raise NoCuadra(f"{que}: faltan estados")
    return b


def remesas(filas):
    """{estado: (serie, datos)}, con el total del país en 00."""
    n = next((i for i, x in enumerate(filas) if x[1].upper() == "TOTAL"), None)
    if n is None or n < 32:
        raise NoCuadra("remesas: el cuadro cambió")
    return bloque(filas, n - 32, "remesas") | {"00": (filas[n][0], filas[n][2])}


def credito(filas):
    """{(sector, "total" o "vencido"): bloque} de los tres sectores de empresas."""
    b, sector = {}, None
    for n, (_, titulo, _) in enumerate(filas):
        if m := re.match(r"([IVX]+)\. ", titulo):
            sector = m[1]
        if sector in EMPRESAS and titulo in ("Cartera total", "Cartera vencida"):
            b[sector, "total" if titulo.endswith("total") else "vencido"] = bloque(filas, n + 1, f"crédito, sector {sector}")
    if len(b) != 6:
        raise NoCuadra("crédito: el cuadro cambió")
    return b


def empresas(b, cual):
    """Los tres sectores juntos, en millones de pesos. Un trimestre al que le falta un sector no sale."""
    d = {}
    for e in b["I", cual]:
        partes = [b[s, cual][e][1] for s in EMPRESAS]
        d[e] = {p: round(sum(x[p] for x in partes), 1) for p in partes[0] if all(x.get(p) is not None for x in partes)}
    return d


def _pagina(c, url):
    r = c.get(url, timeout=120)
    r.raise_for_status()
    return r.content.decode("latin-1")


def _historia(c, serie):
    for _ in range(4):
        try:
            x = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]*>", " ", _pagina(c, SERIE.format(serie)))))
            d = {trimestre(p): numero(v) for p, v in re.findall(r"([A-Z][a-z]{2}-[A-Z][a-z]{2} \d{4}) (-?[\d,]+(?:\.\d+)?)(?= |$)", x[x.find("FECHA"):])}
            if serie in x and d:
                return d
        except httpx.HTTPError:
            pass
        time.sleep(2)
    raise NoCuadra(f"la serie {serie} no respondió")


def lee(todo=False):
    """{remesas, credito, vencido}: cada uno {estado: {trimestre: valor}}."""
    with httpx.Client(headers={"User-Agent": "Mozilla/5.0"}, follow_redirects=True) as c, ThreadPoolExecutor(5) as hilos:
        R, C = (f(renglones(_pagina(c, CUADRO.format(*x)))) for f, x in ((remesas, REMESAS), (credito, CREDITO)))
        if todo:
            series = [s for b in (R, *C.values()) for s, _ in b.values()]
            datos = dict(zip(series, hilos.map(lambda s: _historia(c, s), series)))
            R, C = {e: (s, datos[s]) for e, (s, _) in R.items()}, {k: {e: (s, datos[s]) for e, (s, _) in b.items()} for k, b in C.items()}
    return dict(remesas={e: {p: round(v, 3) for p, v in d.items() if v is not None} for e, (_, d) in sorted(R.items())}, credito=empresas(C, "total"), vencido=empresas(C, "vencido"))


def revisa(d):
    """Lo que tiene que cumplirse antes de guardar: los estados suman el total que publica Banxico, no falta un trimestre en medio y la cartera vencida es parte de la total."""
    total = d["remesas"]["00"]
    for p, v in total.items():
        if abs(sum(d["remesas"][f"{e:02d}"].get(p, 0) for e in range(1, 33)) - v) > .5:
            raise NoCuadra(f"las remesas de los estados no suman el total en {p}")
    for k, b in d.items():
        for e, x in b.items():
            if any(t.corre(p, 1) not in x for p in sorted(x)[1:]) or max(x) != max(b["01"]):
                raise NoCuadra(f"{k}: al estado {e} le falta un trimestre")
    if any(v > d["credito"][e][p] for e, x in d["vencido"].items() for p, v in x.items()):
        raise NoCuadra("hay más crédito vencido que crédito")


def guardado():
    return json.loads(RUTA.read_text()) if RUTA.exists() else dict(remesas={}, credito={}, vencido={})


def escribe(d):
    RUTA.write_text("{\n" + ",\n".join(f'"{k}": {{\n' + ",\n".join(f'"{e}": {json.dumps(dict(sorted(x.items())))}' for e, x in b.items()) + "\n}" for k, b in d.items()) + "\n}\n")


def main():
    avisos, d = [], guardado()
    try:
        nuevo = lee("--todo" in sys.argv)
        junto = {k: {e: d[k].get(e, {}) | x for e, x in b.items()} for k, b in nuevo.items()}
        revisa(junto)
        escribe(junto)
    except Exception as e:  # una página que cambia no detiene lo demás: se conserva la última copia
        avisos.append(f"por estado: {type(e).__name__}: {e}")
    d = guardado()
    for k, b in d.items():
        p = max(b.get("01", {}), default=None)
        print(k, "hasta", p)
        if not p or (dt.date.today() - dt.date(int(p[:4]), int(p[-1]) * 3, 28)).days > 92 + TARDA:
            avisos.append(f"por estado: {k} termina en {p}")
    print(*avisos, sep="\n")
    entrega(avisos)


if __name__ == "__main__":
    main()
