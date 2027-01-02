"""Lo que viene de fuera: cuánto arancel cobra Estados Unidos, la incertidumbre, el riesgo geopolítico y las condiciones financieras.

Ninguna de estas fuentes tiene una API. Cada una publica un archivo que se corrige o crece cada mes; se leen a diario y se guardan en datos/externos.json.

    arancel       Oficina del Censo de Estados Unidos, archivo mensual de importaciones (IMDB): valor para consumo y arancel calculado, en dólares, de cada país
    incertidumbre Baker, Bloom y Davis: notas de prensa de México sobre incertidumbre económica. 100 es el promedio de 1996 a 2016
    comercio      Caldara, Iacoviello, Molligo, Prestipino y Raffo: notas de prensa de Estados Unidos sobre incertidumbre comercial. 100 es una de cada cien notas
    riesgo        Caldara e Iacoviello: notas de prensa sobre tensiones y conflictos entre países. 100 es el promedio de 1985 a 2019
    condiciones   Junta de la Reserva Federal, FCI-G: lo que las condiciones financieras le quitan, o le dan si es negativo, al crecimiento de Estados Unidos en un año

Los tres índices de prensa se pueden copiar si se cita a sus autores. Las condiciones financieras son del gobierno de Estados Unidos.

    python -m app.externos          lo nuevo
    python -m app.externos --todo   vuelve a leer los aranceles desde 2010 (unos quince minutos). Necesita openpyxl y xlrd
"""
import csv, datetime as dt, io, json, sys, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

from app import transforma as t
from app.avisos import entrega

RUTA = Path(__file__).parent.parent / "datos" / "externos.json"
IMDB = "https://www.census.gov/trade/downloads/{}/Merch/im_m/IMDB{}.ZIP?{}"  # al final va el día: la red que reparte el sitio guarda hasta un año un «no existe»
EPU = "https://www.policyuncertainty.com/media/Mexico_Policy_Uncertainty_Data.xlsx"
TPU = "https://www.matteoiacoviello.com/tpu_files/tpu_web_latest.xlsx"
GPR = "https://www.matteoiacoviello.com/gpr_files/data_gpr_export.xls"
FCI = "https://www.federalreserve.gov/econres/notes/feds-notes/fci_g_public_monthly_3yr.csv"
PAISES = {"2010": "mexico", "1220": "canada", "5700": "china"}  # las claves de país de la Oficina del Censo
EMPIEZA = "2010-01"
REPASA = 36  # cada día se vuelve a leer uno de estos últimos meses: el Censo corrige los recientes una vez al año, y así la corrección entra en cinco semanas
TARDA = dict(arancel=50, incertidumbre=45, comercio=45, riesgo=45, condiciones=65)  # días después de que termina un mes en que ya debería estar


class NoCuadra(Exception):
    """El archivo llegó, pero no con lo que se esperaba."""


# ---------------------------------------------------------------- aranceles
class Remoto(io.RawIOBase):
    """Un archivo que se lee por pedazos: el del Censo pesa 240 megas y aquí hace falta menos de uno."""

    def __init__(self, url, cliente):
        self.url, self.cliente, self.en = url, cliente, 0
        r = self._pide("bytes=-65536")
        self.fin = int(r.headers["content-range"].split("/")[1])
        self.cola = self.fin - len(r.content), r.content

    def _pide(self, rango):
        for intento in range(3):  # el sitio a veces contesta que no existe un archivo que sí está
            try:
                r = self.cliente.get(f"{self.url}-{intento}", headers={"Range": rango})
                if r.status_code == 206:
                    return r
                error = f"{r.status_code}"
            except httpx.HTTPError as e:
                error = type(e).__name__
        raise FileNotFoundError(f"{self.url.split('/')[-1].split('?')[0]}: {error}")

    def seekable(self):
        return True

    def readable(self):
        return True

    def seek(self, a, desde=0):
        self.en = {0: 0, 1: self.en, 2: self.fin}[desde] + a
        return self.en

    def tell(self):
        return self.en

    def readinto(self, b):
        hasta = min(self.fin, self.en + len(b))
        if hasta <= self.en:
            return 0
        x = self.cola[1][self.en - self.cola[0]:hasta - self.cola[0]] if self.en >= self.cola[0] else self._pide(f"bytes={self.en}-{hasta - 1}").content
        b[:len(x)] = x
        self.en += len(x)
        return len(x)


def suma_paises(texto, mes):
    """{país: [importaciones para consumo, arancel calculado]} del mes, en dólares. Cada renglón es un país, en columnas de ancho fijo."""
    x = {k: [0, 0] for k in ["todos", *PAISES.values()]}
    for l in filter(str.strip, texto.splitlines()):
        if l[34:40] != mes.replace("-", ""):
            raise NoCuadra(f"el archivo de {mes} trae {l[34:40]}")
        v = [int(l[55:70]), int(l[85:100])]
        for k in ("todos", PAISES.get(l[:4])):
            if k:
                x[k] = [a + b for a, b in zip(x[k], v)]
    if not all(v for v, _ in x.values()):
        raise NoCuadra(f"falta un país en el archivo de {mes}")
    return x


def arancel(mes, cliente, hoy):
    with zipfile.ZipFile(io.BufferedReader(Remoto(IMDB.format(mes[:4], mes[2:4] + mes[5:], hoy), cliente), 1 << 17)) as z:
        return suma_paises(z.read(next(n for n in z.namelist() if n.upper().endswith("IMP_CTY.TXT"))).decode("latin-1"), mes)


def aranceles(tengo, hoy):
    """Los meses que faltan y el que toca repasar. Un mes que todavía no se publica contesta que no existe."""
    nuevo, recientes = {}, list(tengo)[-REPASA:]
    meses = [m for m in rango(EMPIEZA, t.corre(hoy.isoformat()[:7], 1)) if m not in tengo] + ([recientes[hoy.toordinal() % len(recientes)]] if recientes else [])
    with httpx.Client(timeout=60, follow_redirects=True) as cliente, ThreadPoolExecutor(2) as hilos:  # la primera vez que alguien pide un archivo, tarda veinte segundos
        pedidos = {m: hilos.submit(arancel, m, cliente, hoy) for m in meses}
        for m, p in pedidos.items():
            try:
                nuevo[m] = p.result()
            except FileNotFoundError:
                if m < t.corre(hoy.isoformat()[:7], 3):
                    raise
    return dict(sorted((tengo | nuevo).items()))


def rango(a, b):
    L = []
    while a <= b:
        L.append(a)
        a = t.corre(a, -1)
    return L


# ---------------------------------------------------------------- índices
def _mes(x):
    """El mes de una fecha de Excel, venga como número, como fecha o como texto."""
    if isinstance(x, (int, float)):
        x = dt.date(1899, 12, 30) + dt.timedelta(int(x))
    return str(x)[:7]


def de_filas(filas, mes, valor):
    """{mes: valor} de una hoja. `mes` y `valor` leen un renglón; el que no trae un número no es un dato, como la cita del final."""
    d = {}
    for f in filas:
        try:
            d[mes(f)] = round(float(valor(f)), 3)
        except (TypeError, ValueError):
            continue
    return d


def hoja(cuerpo, nombre=None):
    from openpyxl import load_workbook
    libro = load_workbook(io.BytesIO(cuerpo), read_only=True, data_only=True)
    return [list(f) for f in (libro[nombre] if nombre else libro.worksheets[0]).iter_rows(values_only=True)]


def incertidumbre(cuerpo):
    cabeza, *filas = hoja(cuerpo)
    if [str(x).strip() for x in cabeza[:2]] != ["Year", "Month"]:
        raise NoCuadra(f"las columnas son {cabeza[:3]}")
    return de_filas(filas, lambda f: f"{int(f[0])}-{int(f[1]):02d}", lambda f: f[2])


def comercio(cuerpo):
    cabeza, *filas = hoja(cuerpo, "TPU_MONTHLY")
    n, m = cabeza.index("TPU"), cabeza.index("DATE")
    return de_filas(filas, lambda f: _mes(f[m]), lambda f: f[n])


def riesgo(cuerpo):
    import xlrd
    h = xlrd.open_workbook(file_contents=cuerpo).sheet_by_index(0)
    cabeza = h.row_values(0)
    n, m = cabeza.index("GPR"), cabeza.index("month")
    return de_filas((h.row_values(i) for i in range(1, h.nrows)), lambda f: _mes(f[m]), lambda f: f[n])


def condiciones(cuerpo):
    cabeza, *filas = csv.reader(io.StringIO(cuerpo.decode("utf-8-sig")))
    n = cabeza.index("FCI-G Index (baseline)")
    return de_filas(filas, lambda f: f[cabeza.index("date")][:7], lambda f: f[n])


INDICES = dict(incertidumbre=(EPU, incertidumbre), comercio=(TPU, comercio), riesgo=(GPR, riesgo), condiciones=(FCI, condiciones))


def revisa(nombre, antes, d):
    """Un archivo cortado o que cambió de forma no reemplaza a la copia buena."""
    if len(d) < 200 or list(d) != rango(min(d), max(d)):
        raise NoCuadra(f"{len(d)} meses, de {min(d, default=None)} a {max(d, default=None)}")
    if antes and max(d) < max(antes):
        raise NoCuadra(f"termina en {max(d)} y la copia, en {max(antes)}")
    return d


# ---------------------------------------------------------------- guardar
def guardado():
    return json.loads(RUTA.read_text()) if RUTA.exists() else {}


def escribe(x):
    bloque = lambda d: "{\n" + ",\n".join(f'  "{k}": {json.dumps(v)}' for k, v in d.items()) + "\n }"
    RUTA.write_text("{\n" + ",\n".join(f' "{k}": {bloque(d)}' for k, d in x.items()) + "\n}\n")


def atrasadas(x, hoy):
    fin = lambda m: dt.date.fromisoformat(t.corre(m, -1) + "-01")
    return [f"{k}: el último mes es {max(x[k])}" if x.get(k) else f"{k}: no hay datos" for k, dias in TARDA.items() if not x.get(k) or (hoy - fin(max(x[k]))).days > 30 + dias]


def main():
    x, avisos, hoy = guardado(), [], dt.date.today()
    try:
        x["arancel"] = aranceles({} if "--todo" in sys.argv else x.get("arancel", {}), hoy)
    except Exception as e:  # una fuente que falla no detiene a las otras: se conserva su última copia
        avisos.append(f"arancel: {type(e).__name__}: {e}")
    for nombre, (url, lee) in INDICES.items():
        try:
            r = httpx.get(url, timeout=60, follow_redirects=True)
            r.raise_for_status()
            x[nombre] = revisa(nombre, x.get(nombre), lee(r.content))
        except Exception as e:
            avisos.append(f"{nombre}: {type(e).__name__}: {e}")
    escribe(x)
    avisos += atrasadas(x, hoy)
    print(*[f"{k} hasta {max(d)}" for k, d in x.items()], *avisos, sep="\n")
    entrega(avisos)


if __name__ == "__main__":
    main()
