"""Inflación de los 292 productos y servicios del INPC, y cuánto aporta cada uno a la inflación general.

    python -m app.canasta        # guarda en datos/inpc_canasta.json los periodos nuevos de INEGI

Los pesos, los componentes y las canastas están en datos/inpc_canasta_2024.csv. Los índices salen de la página de índices
de precios de INEGI, sin clave. La incidencia sigue el método de INEGI (documento metodológico del INPC 2024, sección 9):

    peso al inicio = ponderador * (índice del producto / su índice en el empalme) / (INPC / INPC en el empalme)
    incidencia     = peso al inicio * variación del producto

El empalme es la segunda quincena de julio de 2024, cuando entró la canasta vigente. La incidencia solo se calcula si el
inicio y el final caen en esa canasta; antes queda el hueco, porque la suma ya no daría la inflación.
"""
import csv, datetime as dt, functools, json, os, re, unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

import httpx

from app import transforma as t

DATOS = Path(__file__).parent.parent / "datos"
CATALOGO, SALIDA = DATOS / "inpc_canasta_2024.csv", DATOS / "inpc_canasta.json"
SERVICIO = "https://www.inegi.org.mx/app"
CUADROS = dict(mensual="112001700030", quincenal="112001600030")
DESDE = dict(mensual=2015, quincenal=2023)          # primer año que se guarda
EMPALME = dict(mensual="2024-08", quincenal="2024-07-q2")  # primer periodo que puede ser inicio de una incidencia
GENERAL = "000"
URL = "https://www.inegi.org.mx/app/indicesdeprecios/"
METODO = "https://www.inegi.org.mx/contenidos/productos/prod_serv/contenidos/espanol/bvinegi/productos/nueva_estruc/889463918639.pdf"

COMPONENTES = dict(alimentos="Alimentos procesados, bebidas y tabaco", mercancias="Mercancías no alimenticias", vivienda="Vivienda", educacion="Colegiaturas",
                   otros_servicios="Otros servicios", frutas_verduras="Frutas y verduras", pecuarios="Carnes, pescado y huevo", energeticos="Energéticos",
                   tarifas="Tarifas autorizadas por el gobierno")
OJO = dict(
    alimentos="Siguen con meses de rezago a las materias primas y al tipo de cambio, y los impuestos a refrescos y cigarros cambian en enero.",
    mercancias="Muchas se importan, así que dependen del tipo de cambio. Las ofertas de noviembre bajan algunos precios que regresan en diciembre.",
    vivienda="La renta y la vivienda propia cambian despacio. Vivienda propia no es un pago: es la renta que pagaría quien vive en su casa.",
    educacion="Las colegiaturas cambian casi siempre con el ciclo escolar, en agosto y septiembre. El resto del año apenas se mueven.",
    otros_servicios="Los salarios pesan mucho en su costo. Los vuelos y los paquetes turísticos suben en vacaciones y bajan después.",
    frutas_verduras="Dependen del clima y de la cosecha. Un alza muy fuerte suele deshacerse, y al año siguiente el mismo producto resta.",
    pecuarios="Dependen del precio de los granos con que se alimenta al ganado, de las enfermedades y del comercio exterior.",
    energeticos="La gasolina lleva impuestos que el gobierno ajusta, y el subsidio de verano mueve la luz cada año: un cambio de un mes puede ser solo calendario.",
    tarifas="Las fija o las autoriza un gobierno. Suben por decisión, de golpe y muchas veces al empezar el año.")
NO_SUBYACENTE = {"frutas_verduras", "pecuarios", "energeticos", "tarifas"}
CANASTAS = dict(inpc="Todo el INPC", consumo_minimo="Canasta de consumo mínimo", canasta_basica="Canasta básica")
ORIGEN = dict(
    inpc="Los 292 productos y servicios que consumen los hogares del país, con el peso que tienen en su gasto.",
    consumo_minimo="Los 170 que INEGI eligió con CONEVAL a partir de las canastas con que se mide la pobreza. Es la que INEGI usa hoy para seguir el gasto esencial.",
    canasta_basica="Los 84 que vienen del pacto de precios de 1988. INEGI la sustituyó en 2020 por la de consumo mínimo, aunque todavía publica su índice.")
# El porcentaje que explica cada producto solo se da en el cambio anual. En un mes o una quincena las alzas y las bajas se cancelan
# en buena parte y unos cuantos productos pasan de 100 %. Lo mismo pasa con una inflación anual menor que esta, en valor absoluto.
MINIMO = 0.5


class CambioDeCanasta(Exception):
    """Lo que publica INEGI ya no corresponde a los pesos guardados: hay que revisar antes de seguir."""


# ---------------------------------------------------------------- lectura de INEGI
def _llano(texto):
    x = "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^a-z0-9ñ ]", " ", x).split())


@functools.cache
def catalogo():
    with CATALOGO.open() as fh:
        return {r["clave"]: dict(clave=r["clave"], producto=r["producto"], ponderador=float(r["ponderador"]), componente=r["componente"],
                                 canasta_basica=r["canasta_basica"] == "1", consumo_minimo=r["consumo_minimo"] == "1") for r in csv.DictReader(fh)}


@functools.cache
def textos():
    """{clave: el producto con su artículo}, para nombrarlo dentro de una oración: el jitomate, los vuelos."""
    with CATALOGO.open() as fh:
        return {r["clave"]: r["texto"] for r in csv.DictReader(fh)}


def ultimos(n):
    """{periodo: valor} de los tres últimos datos que trae cada serie de la estructura."""
    return {f"{x['periodoAño']}-{int(x['periodoMes']):02d}" + (f"-q{x['otroPeriodo']}" if x["otroPeriodo"] != "0" else ""): x["valorNumerico"]
            for x in n["ultimos_3Datos"] if x["valorNumerico"] is not None}


def lee_estructura(j):
    """{clave: (serie, nombre, últimos periodos)}. El cuadro trae los productos en tres clasificaciones: se usa la de objeto del gasto."""
    d = {}
    for n in j["data"]["nodos"]:
        m = re.match(r"(\d{3}) (.+)", n["descripcion"].strip())
        if "por objeto del gasto" not in (n["tematica"] or "") or not (m or n["descripcion"] == "Índice general"):
            continue
        d[m[1] if m else GENERAL] = (str(n["numeroSerie"]), m[2] if m else n["descripcion"], ultimos(n))
    return d


def lee_exportacion(crudo):
    """{serie: {periodo: índice}} del XML de la descarga. 2026/11 es un mes y 2026/11/02, su segunda quincena."""
    d = {}
    for s in ET.fromstring(crudo).iter():
        if s.tag.endswith("}Series"):
            fechas = ((o.get("PERIODO").split("/"), o.get("OBS_VALOR") or "") for o in s)
            d[s.get("INDICADOR")] = {"-".join(p[:2]) + (f"-q{int(p[2])}" if len(p) == 3 else ""): float(v) for p, v in fechas if re.fullmatch(r"[\d.]+", v)}
    return d


def _estructura(frec):
    r = httpx.get(f"{SERVICIO}/api/inp/datos/Estructura/{CUADROS[frec]}", timeout=90)
    r.raise_for_status()
    e = lee_estructura(r.json())
    distintos = {k for k in catalogo().keys() | (e.keys() - {GENERAL}) if k not in e or k not in catalogo() or _llano(e[k][1]) != _llano(catalogo()[k]["producto"])}
    if distintos or GENERAL not in e:
        raise CambioDeCanasta(f"INEGI cambió la lista de productos del INPC ({', '.join(sorted(distintos)[:5]) or 'falta el índice general'})")
    return e


def _exporta(frec, series):
    return exporta(CUADROS[frec], series, DESDE[frec])


def exporta(cuadro, series, desde):
    """Historia de varias series de un cuadro, desde un año."""
    r = httpx.post(f"{SERVICIO}/indicesdeprecios/Exportacion.aspx?INPtipoExporta=XML", timeout=180, data=dict(
        _anioI=desde, _anioF=dt.date.today().year, _orient="vertical", _meta="0", _tipo="Niveles", _info="Índices", _formato="XML",
        _series="e|" + ",".join(series), idEstructura=cuadro, cuadro=cuadro, cvEstructura=cuadro, esquema="INP", pf="inp", titulo="INPC", st="INPC"))
    r.raise_for_status()
    return lee_exportacion(r.content)


def _indices(frec, e):
    """Historia de la descarga más los tres últimos periodos de la estructura, que a veces van una quincena adelante.
    La descarga a veces responde bien pero escribe N/E en series que sí tienen dato: lo que falte se pide otra vez en grupos chicos."""
    d = {k: dict(ultimos) for k, (_, _, ultimos) in e.items()}
    periodos, inicio = [max(d[GENERAL])], f"{DESDE[frec]}-01" + ("-q1" if frec == "quincenal" else "")
    while periodos[0] > inicio:
        periodos.insert(0, t.corre(periodos[0], 1))

    def incompleta(k):
        """El INPC debe tener toda la historia; un producto, desde su primer dato y a más tardar desde el empalme."""
        desde = inicio if k == GENERAL else min(min(d[k]), EMPALME[frec])
        return any(p not in d[k] for p in periodos if p >= desde)

    clave, pide = {serie: k for k, (serie, _, _) in e.items()}, [[serie for serie, _, _ in e.values()]]
    for _ in range(3):
        for grupo in pide:
            for serie, v in _exporta(frec, grupo).items():
                d[clave[serie]] = v | d[clave[serie]]
        faltan = [e[k][0] for k in d if incompleta(k)]
        if not faltan:
            return dict(periodos=periodos, indices={k: [v.get(p) for p in periodos] for k, v in sorted(d.items())})
        pide = [faltan[i:i + 5] for i in range(0, len(faltan), 5)]
    raise CambioDeCanasta(f"la descarga de INEGI llegó incompleta en {len(faltan)} productos")


# ---------------------------------------------------------------- cálculo
class Tabla:
    """Índices de una frecuencia, con las cuentas de peso, variación e incidencia."""

    def __init__(self, frec, periodos, indices, empalme):
        self.frec, self.periodos = frec, periodos
        self.i = {k: {p: x for p, x in zip(periodos, v) if x is not None} for k, v in indices.items()}
        self.base, self.suma = empalme, sum(c["ponderador"] for c in catalogo().values())

    def variacion(self, k, antes, p):
        a, b = self.i[k].get(antes), self.i[k].get(p)
        return (b / a - 1) * 100 if a and b else None

    def peso(self, k, p):
        """Parte del gasto, en %, que representa el producto con los precios de p."""
        if p < EMPALME[self.frec] or p not in self.i[k]:
            return None
        return catalogo()[k]["ponderador"] / self.suma * 100 * (self.i[k][p] / self.base[k]) / (self.i[GENERAL][p] / self.base[GENERAL])

    def fila(self, k, antes, p):
        v, w = self.variacion(k, antes, p), self.peso(k, antes)
        return dict(peso=w, variacion=v, incidencia=None if v is None or w is None else w * v / 100)

    def error(self):
        """Mayor distancia, en puntos de índice, entre el INPC publicado y el que sale de sumar los productos."""
        return max(abs(sum(self.peso(k, p) for k in catalogo()) / 100 - 1) * self.i[GENERAL][p] for p in self.periodos if p >= EMPALME[self.frec])


def tablas(d):
    q = d["quincenal"]
    n = q["periodos"].index(EMPALME["quincenal"])
    empalme = {k: v[n] for k, v in q["indices"].items()}
    return {f: Tabla(f, d[f]["periodos"], d[f]["indices"], empalme) for f in CUADROS}


@functools.cache
def _guardado():
    d = json.loads(SALIDA.read_text())
    return d, tablas(d)


def resume(filas):
    """Un grupo de productos se comporta como uno solo: suma pesos e incidencias, y su variación es el cociente."""
    w, x = sum(f["peso"] for f in filas), sum(f["incidencia"] for f in filas)
    return dict(peso=w, variacion=x / w * 100, incidencia=x)


def _redondea(f):
    return {k: round(v, 6) if isinstance(v, float) else v for k, v in f.items()}


def titular(filas, general, horizonte, canasta, grupo):
    """Título escrito a partir de los datos, para que siga siendo cierto cuando cambien. `filas` va de la mayor incidencia a la menor."""
    if canasta != "inpc":
        v, general = round(grupo["variacion"], 2), round(general, 2)
        cambio = f"{'bajó' if v < 0 else 'subió'} {abs(v):.2f}\u00a0%" if v else "casi no cambió de precio"
        return f"La {CANASTAS[canasta].lower()} {cambio}, {'igual que' if v == general else 'por arriba de' if v > general else 'por debajo de'} la inflación general"
    sube = general > -0.005
    tres = filas[:3] if sube else filas[:-4:-1]
    a, b, c = (n[0].lower() + n[1:] for n in (f["producto"].split(",")[0] for f in tres))
    lista = f"{a}, {b} {'e' if re.match('h?i(?!e)', _llano(c)) else 'y'} {c}"
    suma = sum(f["incidencia"] for f in tres)
    if not sube:
        return f"Los precios bajaron {abs(general):.2f}\u00a0%: lo que más restó fue {lista}"
    if horizonte == "anual" and suma <= general:  # si las bajas de otros cancelan parte, tres productos pueden sumar más que el total
        return f"{lista[0].upper()}{lista[1:]} suman {suma:.2f} de los {general:.2f} puntos de la inflación"
    return f"Lo que más empujó los precios fue {lista}"


def periodos():
    """Los que admiten incidencia, del más nuevo al más viejo, por horizonte."""
    _, T = _guardado()
    pasos = dict(anual=dict(quincenal=24, mensual=12), periodo=dict(quincenal=1, mensual=1))
    return {h: {f: [p for p in reversed(T[f].periodos) if t.corre(p, n) >= EMPALME[f]] for f, n in x.items()} for h, x in pasos.items()}


def consulta(periodo=None, horizonte="anual", canasta="inpc"):
    """Todos los productos de una canasta en un periodo, de la mayor incidencia a la menor. `periodo`: 2026-11 o 2026-12-q1; sin él, el último."""
    d, T = _guardado()
    if horizonte not in ("anual", "periodo"):
        raise ValueError("horizonte desconocido: usa anual o periodo")
    if canasta not in CANASTAS:
        raise ValueError(f"canasta desconocida: usa {', '.join(CANASTAS)}")
    p = periodo or T["quincenal"].periodos[-1]
    x = T["quincenal" if "q" in p else "mensual"]
    antes = t.corre(p, 1 if horizonte == "periodo" else 24 if "q" in p else 12) if re.fullmatch(r"\d{4}-\d{2}(-q[12])?", p) else ""
    if p not in x.periodos or antes not in x.periodos:
        raise KeyError(f"No hay datos para '{periodo}'. Usa un mes ({t.corre(T['mensual'].periodos[0], -12)} a {T['mensual'].periodos[-1]}) "
                       f"o una quincena ({t.corre(T['quincenal'].periodos[0], -24)} a {T['quincenal'].periodos[-1]}).")
    general = x.variacion(GENERAL, antes, p)
    todas = [{k: v for k, v in c.items() if k != "ponderador"} | x.fila(k, antes, p) for k, c in catalogo().items()]
    completa = all(f["incidencia"] is not None for f in todas)
    if not completa:  # sin incidencias completas no hay pesos ni sumas que enseñar
        todas = [f | dict(peso=None, incidencia=None) for f in todas]
    filas = [f for f in todas if canasta == "inpc" or f[canasta]]
    for f in todas:
        f["parte"] = f["incidencia"] / general * 100 if completa and horizonte == "anual" and abs(general) >= MINIMO else None
    grupo = lambda fs: _redondea(resume(fs)) if completa else dict(peso=None, variacion=None, incidencia=None)
    filas.sort(key=lambda f: -(f["incidencia"] if completa else f["variacion"] if f["variacion"] is not None else -1e9))
    return dict(
        titulo=titular(filas, general, horizonte, canasta, resume(filas)) if completa else None,
        periodo=p, contra=antes, horizonte=horizonte, inflacion=round(general, 6), fuente="Cálculo propio con índices y ponderadores del INPC, INEGI", url=URL, metodo=METODO,
        canasta=dict(id=canasta, nombre=CANASTAS[canasta], origen=ORIGEN[canasta], productos=len(filas)) | grupo(filas),
        componentes=[dict(id=c, nombre=n, ojo=OJO[c], subyacente=c not in NO_SUBYACENTE, productos=sum(f["componente"] == c for f in filas)) | grupo([f for f in filas if f["componente"] == c])
                     for c, n in COMPONENTES.items() if any(f["componente"] == c for f in filas)],
        nota=None if completa else "La canasta del INPC cambió en la segunda quincena de julio de 2024. La incidencia solo se calcula cuando los dos periodos usan la canasta vigente.",
        productos=[_redondea(f) for f in filas])


def busca(producto):
    """Clave de INEGI (070) o nombre, completo o en parte, con o sin acentos."""
    q = _llano(producto)
    exactos = [c for c in catalogo().values() if q in (c["clave"], _llano(c["producto"]))]
    r = exactos or [c for c in catalogo().values() if q and q in _llano(c["producto"])]
    if len(r) == 1:
        return r[0]
    if r:
        raise KeyError(f"'{producto}' coincide con varios productos: {', '.join(c['producto'] for c in r[:12])}.")
    raise KeyError(f"No existe el producto '{producto}' en la canasta del INPC.")


def historia(producto):
    """Índice, variación e incidencia mensual y anual de un producto, mes por mes. Los periodos sin dato quedan vacíos."""
    c, x = busca(producto), _guardado()[1]["mensual"]
    filas = []
    for p in x.periodos:
        if p in x.i[c["clave"]]:
            mes, anio = x.fila(c["clave"], t.corre(p, 1), p), x.fila(c["clave"], t.corre(p, 12), p)
            filas.append(_redondea(dict(periodo=p, indice=x.i[c["clave"]][p], variacion_mensual=mes["variacion"], incidencia_mensual=mes["incidencia"],
                                        variacion_anual=anio["variacion"], incidencia_anual=anio["incidencia"])))
    return c | dict(componente=COMPONENTES[c["componente"]], fuente="INEGI, INPC; incidencias calculadas aquí", url=URL, metodo=METODO, datos=filas)


# ---------------------------------------------------------------- actualización
def escribe(d):
    """Un producto por línea, para que los cambios se lean bien en git."""
    lineas = lambda f: ",\n".join(f'"{k}":' + json.dumps(v, separators=(",", ":")) for k, v in d[f]["indices"].items())
    SALIDA.write_text("{" + ",\n".join(f'"{f}":{{"periodos":{json.dumps(d[f]["periodos"], separators=(",", ":"))},\n"indices":{{\n{lineas(f)}}}}}' for f in CUADROS) + "}\n")
    _guardado.cache_clear()


def actualiza():
    """Descarga solo si INEGI publicó o corrigió algo. Antes de guardar comprueba que los productos sigan sumando el INPC."""
    e = {f: _estructura(f) for f in CUADROS}
    if SALIDA.exists():
        T = _guardado()[1]
        if all(abs(T[f].i[k].get(p, 0) - v) < 6e-4 for f in CUADROS for k, (_, _, ultimos) in e[f].items() for p, v in ultimos.items()):
            return False
    d = {f: _indices(f, e[f]) for f in CUADROS}
    for f, x in tablas(d).items():
        if x.error() > 0.005:
            raise CambioDeCanasta(f"los productos ya no reproducen el INPC {f}: INEGI pudo cambiar los ponderadores")
    escribe(d)
    return True


def main():
    avisos = []
    try:
        print("Datos nuevos guardados" if actualiza() else "Sin periodos nuevos")
    except (httpx.HTTPError, CambioDeCanasta, ET.ParseError, KeyError, ValueError, TypeError) as error:
        avisos.append(f"productos del INPC: {type(error).__name__}: {error}")  # se conserva la última copia
    ultimo = _guardado()[1]["quincenal"].periodos[-1]
    if (dt.date.today() - dt.date(int(ultimo[:4]), int(ultimo[5:7]), 15 if ultimo.endswith("1") else 28)).days > 45:
        avisos.append(f"productos del INPC: el último dato es {ultimo}")
    print("Hasta", ultimo, *avisos, sep="\n  ")
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a") as fh:
            fh.write("avisos=" + " | ".join(" ".join(a.split()) for a in avisos) + "\n")


if __name__ == "__main__":
    main()
