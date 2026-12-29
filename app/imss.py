"""Puestos de trabajo registrados en el IMSS, leídos del informe que publica cada mes.

El IMSS no ofrece una API con el total. Lo publica en un PDF, «Informe sobre la afiliación», que trae en un cuadro los puestos de cada mes desde dos o tres años antes.
Aquí se lee ese cuadro y se guarda en datos/imss.json; cada informe corrige lo que haya cambiado del anterior. Lo corre cada día .github/workflows/datos.yml.

    python -m app.imss              busca un informe nuevo
    python -m app.imss --desde 2010 vuelve a leer la historia con los informes que hagan falta. Necesita pypdf
"""
import calendar, datetime as dt, io, json, os, re, sys
from pathlib import Path

import httpx

from app import transforma as t

RUTA = Path(__file__).parent.parent / "datos" / "imss.json"
SITIO = "https://www.imss.gob.mx"
LISTA = f"{SITIO}/conoce-al-imss/informes-estadisticas/informes-afiliacion-imss"
MESES = {m[:3]: i for i, m in enumerate(t.MESES, 1)}
CUADRO = re.compile(r"Cuadro\s+A\.\d+\.?:?\s*Puestos de Trabajo Asegurado por Tipo de Empleo")
RENGLON = re.compile(r"^([A-Z][a-z]{2})-(\d\d)(?:\s+-\2)?((?:\s+[\d,]+){8})\s*$", re.M)  # el de julio de 2021 repite el año en otra línea
TARDA = 45  # días después de los cuales falta un informe
SALE = 15  # días después del cierre del mes en los que ya suele estar


class Cerrado(ValueError):
    """El sitio del IMSS contestó con su filtro contra robots y no con lo que se pidió. Le pasa a las computadoras de GitHub; no se intenta rodearlo."""


def hoy():
    return dt.date.today()


def cierre(p):
    return dt.date(int(p[:4]), int(p[5:]), calendar.monthrange(int(p[:4]), int(p[5:]))[1])


def _raro(r, que):
    """El error de una respuesta que no trae lo que se pidió, con lo que sí trajo: sirve para saber si cambió la página o si no la enseñaron."""
    titulo = re.search(r"<title>\s*([^<]*?)\s*</title>", r.text, re.I)
    trajo = f"contestó {r.status_code} con {len(r.text)} letras" + (f" y el título «{titulo[1][:60]}»" if titulo and titulo[1] else "")
    return Cerrado(f"el sitio no dejó leer: {trajo}") if "incapsula" in r.text.lower() else ValueError(f"{que}: {trajo}")


def informes(html):
    """{mes: dirección} de cada informe que está en la lista."""
    return {f"{a}-{m}": SITIO + ruta for ruta, a, m in re.findall(r'(/sites/all/statics/pdf/informes/afiliacion/\d{4}/[^"\s]*?_(\d{4})-(\d\d)-\d\d\.pdf)', html)}


def lee(texto):
    """{mes: puestos} del cuadro por tipo de empleo, cifras originales. Cada total tiene que ser la suma de permanentes y eventuales."""
    d = {}
    for mes, anio, cifras in RENGLON.findall(texto):
        total, *partes = [int(x.replace(",", "")) for x in cifras.split()[:4]]
        if mes.lower() not in MESES or abs(total - sum(partes)) > 2:
            raise ValueError(f"el cuadro del IMSS cambió: {mes}-{anio} no suma")
        d[f"20{anio}-{MESES[mes.lower()]:02d}"] = total
    if len(d) < 12:
        raise ValueError("no encontré los puestos en el informe del IMSS")
    if any(t.corre(p, 1) not in d for p in sorted(d)[1:]):
        raise ValueError("al cuadro del IMSS le falta un mes")
    return d


def _informe(url):
    from pypdf import PdfReader  # solo lo usa el trabajo diario: la página no lo necesita
    r = httpx.get(url, timeout=90, follow_redirects=True)
    r.raise_for_status()
    if not r.content.startswith(b"%PDF"):
        raise _raro(r, "el informe del IMSS no es un PDF")
    for hoja in reversed(PdfReader(io.BytesIO(r.content)).pages):  # el cuadro va al final; el índice, al principio, repite su nombre
        texto = hoja.extract_text()
        if CUADRO.search(texto):
            return lee(texto)
    raise ValueError("el informe del IMSS ya no trae el cuadro por tipo de empleo")


def guardado():
    return json.loads(RUTA.read_text()) if RUTA.exists() else dict(informe=None, puestos={})


def historia(lista, desde):
    """Junta los informes que hacen falta, del más nuevo al más viejo. Entre dos que traen el mismo mes manda el más nuevo."""
    puestos, falta = {}, max(lista)
    while falta >= desde:
        for mes in sorted(m for m in lista if m >= falta):  # si el de ese mes no abre, sirve el siguiente
            try:
                nuevos = _informe(lista[mes])
                break
            except (httpx.HTTPError, ValueError) as e:
                print(f"  {mes}: {e}")
        else:
            break
        print(f"  informe de {mes}: {min(nuevos)} a {max(nuevos)}")
        puestos = nuevos | puestos
        if min(nuevos) > falta or falta == (falta := t.corre(min(puestos), 1)):
            break
    return {p: v for p, v in puestos.items() if p >= desde}


def escribe(informe, puestos):
    RUTA.write_text(json.dumps(dict(fuente="IMSS, Informe sobre la afiliación, cuadro de puestos de trabajo por tipo de empleo. Cifras originales al último día del mes.", informe=informe, puestos=dict(sorted(puestos.items()))),
                               ensure_ascii=False, indent=0) + "\n")


def main():
    avisos, notas, d = [], [], guardado()
    try:
        r = httpx.get(LISTA, timeout=60, follow_redirects=True)
        r.raise_for_status()
        lista = informes(r.text)
        if not lista:
            raise _raro(r, "la lista de informes cambió")
        ultimo = max(lista)
        if "--desde" in sys.argv:
            escribe(lista[ultimo], historia(lista, sys.argv[sys.argv.index("--desde") + 1] + "-01"))
        elif lista[ultimo] != d["informe"]:
            escribe(lista[ultimo], d["puestos"] | _informe(lista[ultimo]))
    except Cerrado as e:  # el dato es de cada mes: solo se avisa si ya debería haber uno más nuevo que el guardado
        p = max(d["puestos"], default=None)
        (avisos if not p or (hoy() - cierre(t.corre(p, -1))).days > SALE else notas).append(f"IMSS: {e}")
    except Exception as e:  # un informe que no abre no detiene lo demás: se conserva la última copia
        avisos.append(f"IMSS: {type(e).__name__}: {e}")
    p = max(guardado()["puestos"], default=None)
    if not p or (hoy() - dt.date(int(p[:4]), int(p[5:]), 28)).days > 30 + TARDA:
        avisos.append(f"IMSS: el último dato es {p}")
    print("IMSS hasta", p, *notas, *avisos, sep="\n  ")
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a") as fh:
            fh.write("avisos=" + " | ".join(" ".join(a.split()) for a in avisos) + "\n")


if __name__ == "__main__":
    main()
