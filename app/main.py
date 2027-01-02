"""Servidor: página web, API para programas y conector MCP para modelos de lenguaje."""
import contextlib, csv, datetime as dt, hashlib, hmac, inspect, io, os, time, unicodedata
from typing import Annotated, Literal
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings

from app import boletin, borrador, buscadores, canasta as inpc, carta as cartas, carta_html, compartir, cotiza, cuaderno, cuaderno_html, curva_html, demanda_html, estados_html, github, herramientas, lecturas, paginas, panel as p, revisiones as registro, sectores_html, serie_html, sitio, transforma as t, variables

WEB = Path(__file__).parent.parent / "web"
# Vercel guarda la respuesta diez minutos en su red y la renueva en segundo plano: nadie espera a las fuentes.
CACHE = "public, max-age=0, s-maxage=600, stale-while-revalidate=86400"


# ---------------------------------------------------------------- consultas compartidas por API y MCP
def ficha(s):
    return {k: v for k, v in s.items() if k != "datos"} | dict(
        desde=s["datos"][0][0] if s["datos"] else None, hasta=s["datos"][-1][0] if s["datos"] else None,
        ultimo=s["datos"][-1][1] if s["datos"] else None, observaciones=len(s["datos"]))


def busca(id):
    for s in p.panel()["series"]:
        if s["id"] == id:
            return s
    raise KeyError(f"No existe la serie '{id}'. Consulta el catálogo para ver las disponibles.")


def consulta(id, desde=None, hasta=None, transformacion="nivel"):
    s = busca(id)
    d = t.aplica(dict(s["datos"]), transformacion)
    d = {k: round(v, 4) for k, v in d.items() if (not desde or k >= desde) and (not hasta or k <= hasta + "~")}
    return ficha(s) | dict(transformacion=transformacion, datos=[[k, v] for k, v in d.items()])


def _llano(texto):
    return "".join(x for x in unicodedata.normalize("NFD", texto.strip().lower()) if not unicodedata.combining(x))


def consulta_estados(estado=None, desde=None, hasta=None):
    """Una fila por entidad y trimestre. `estado` es el nombre, con o sin acentos, o la clave de INEGI; 00 es el país."""
    e = p.panel()["estados"]
    filas = [x for x in e["filas"] if not estado or _llano(estado) in (_llano(x["nombre"]), x["clave"])]
    if not filas:
        raise KeyError(f"No existe el estado '{estado}'. Opciones: {', '.join(x['nombre'] for x in e['filas'])}.")
    cifra = lambda x, n: {i["id"]: x[i["id"]][n] for i in e["indicadores"]} | {
        f"margen_{k}": None if x["ee"][k][n] is None else round(estados_html.Z90 * x["ee"][k][n], 2) for k in x["ee"]} | dict(remesas_millones=x["millones"][n], credito_vencido=x["vencido"][n])
    return dict(fuente=e["fuente"], url=e["url"], indicadores=e["indicadores"],
                columnas=dict(margen_informalidad="Puntos hacia cada lado de la tasa, con 90 % de confianza, calculados con el método de INEGI", margen_desocupacion="Lo mismo, para la desocupación",
                              remesas_millones="Millones de dólares en los últimos cuatro trimestres", credito_vencido="De cada 100 pesos que deben las empresas, los que no se pagan a tiempo"),
                notas=[x for x in e["notas"] if x["clave"] in {y["clave"] for y in filas} and (not desde or x["periodo"] >= desde) and (not hasta or x["periodo"] <= hasta + "~")],
                datos=[dict(clave=x["clave"], estado=x["nombre"], periodo=q) | cifra(x, n)
                       for x in filas for n, q in enumerate(e["periodos"]) if (not desde or q >= desde) and (not hasta or q <= hasta + "~")])


def por_sector(periodo=None):
    X = p.panel().get("sectores")
    if not X:
        raise KeyError("El PIB por sector no está disponible en este momento.")
    return sectores_html.cuenta(X, periodo)


def por_plazo(periodo=None):
    C = p.panel().get("curva")
    if not C:
        raise KeyError("La curva de tasas no está disponible en este momento.")
    return curva_html.cuenta(C, periodo)


def quien_compra(periodo=None):
    X = p.panel().get("demanda")
    if not X:
        raise KeyError("El PIB por quién lo compra no está disponible en este momento.")
    return demanda_html.cuenta(X, periodo)


# ---------------------------------------------------------------- MCP
mcp = MCPServer(sitio.NOMBRE, instructions=(
    f"{sitio.LEMA}. Series oficiales de la economía mexicana y de sus principales socios. Empieza por `panorama` o `catalogo`. "
    "Cita siempre el periodo y la fuente que acompañan a cada dato, y menciona los `avisos` de calidad si los hay."))


@mcp.tool()
def catalogo(tema: str | None = None) -> list[dict]:
    """Lista las series: id, nombre, unidad, frecuencia, fuente, último dato, qué mide, cómo se lee y sus advertencias.
    Temas: precios, monetaria, produccion, empleo, externo, finanzas, bienestar."""
    return [ficha(s) for s in p.panel()["series"] if not tema or s["tema"] == tema]


@mcp.tool()
def serie(id: str, desde: str | None = None, hasta: str | None = None, transformacion: str = "nivel") -> dict:
    """Observaciones de una serie. Periodos como 2024-05, 2024-Q2 o 2024.
    transformacion: nivel, diferencia, diferencia_anual, variacion o variacion_anual.
    Ojo: varias series ya vienen en variación anual; mira la unidad antes de transformar."""
    return consulta(id, desde, hasta, transformacion)


@mcp.tool()
def estados(estado: str | None = None, periodo: str | None = None) -> dict:
    """Informalidad, desocupación, remesas por habitante y crédito a empresas en las 32 entidades y en el país, por trimestre desde 2023-Q1. Datos originales, sin ajuste estacional.
    Las dos tasas salen de una encuesta y traen su margen de error: una diferencia que cabe en él no es un cambio. Las remesas y el crédito no salen de una encuesta.
    Sin `estado`: todas las entidades en `periodo` (2026-Q3) o en el último disponible. Con `estado` (nombre o clave de INEGI): su historia completa."""
    q = periodo or (None if estado else p.panel()["estados"]["periodos"][-1])
    return consulta_estados(estado, q, q)


@mcp.tool()
def sectores(periodo: str | None = None) -> dict:
    """Qué sectores empujan o frenan el PIB: para cada uno de los veinte, su peso en el PIB de un año antes (%), su cambio en un año (%) y los puntos que puso al crecimiento.
    Cifras originales, sin ajuste estacional ni inflación, por trimestre desde 2001. periodo: 2026-Q3; sin él, el último."""
    return por_sector(periodo)


@mcp.tool()
def demanda(periodo: str | None = None) -> dict:
    """Quién compra lo que produce el país: los puntos que pusieron al crecimiento del PIB el consumo de los hogares, la inversión privada y pública, el gobierno y el comercio con el exterior,
    y cuánto pesaba cada uno un año antes (%). `resto` son los inventarios y la diferencia estadística, que a veces es grande: dilo si pesa.
    Cifras originales, sin ajuste estacional ni inflación, por trimestre desde 2001. periodo: 2026-Q3; sin él, el último."""
    return quien_compra(periodo)


@mcp.tool()
def curva_de_tasas(periodo: str | None = None) -> dict:
    """Lo que paga el gobierno de México por pedir prestado a nueve plazos, de un mes a treinta años, con la última subasta de cada uno, y lo que pagaba un año antes.
    Son tasas nominales en % anual. Las de plazo largo incluyen lo que se cobra por el riesgo, así que no son un pronóstico. periodo: 2026-12, desde 2006-10; sin él, el último mes."""
    return por_plazo(periodo)


@mcp.tool()
def productos(producto: str | None = None, periodo: str | None = None, horizonte: str = "anual", canasta: str = "inpc", limite: int = 40) -> dict:
    """Inflación de los 292 productos y servicios del INPC: peso en el gasto (%), variación (%), incidencia (puntos porcentuales que aporta a la inflación
    general) y parte (% de la inflación que explica, solo en el horizonte anual). Con `producto` (nombre o clave de INEGI): su historia mensual desde 2015.
    Sin él: los de mayor incidencia, en valor absoluto, hasta `limite`, más el total de la canasta y de cada componente.
    periodo: 2026-11 o 2026-12-q1; sin él, el último. horizonte: anual, o periodo (contra el mes o la quincena previa).
    canasta: inpc (292), consumo_minimo (170) o canasta_basica (84). Hay incidencia mensual desde 2024-09 y anual desde 2025-08."""
    if producto:
        return inpc.historia(producto)
    r = inpc.consulta(periodo, horizonte, canasta)
    clave = "variacion" if r["nota"] else "incidencia"
    return r | dict(productos=sorted(r["productos"], key=lambda f: -abs(f[clave] or 0))[:max(limite, 0)])


@mcp.tool()
def pronosticos(objetivo: str | None = None) -> dict:
    """Pronósticos del observatorio y de sus rivales, guardados antes de que saliera el dato, con sus bandas de 50 y 80 % y sus errores.
    objetivo: inflacion_mes (mes en curso), inflacion_mes_siguiente, inflacion_12m (anual, a 12 meses), dolar_mes (promedio del mes siguiente), dolar_12m,
    decision (probabilidad de que Banxico baje, deje igual o suba su tasa) pib_trimestre (cambio trimestral, primera cifra)
    o igae_mes (cambio mensual, primera cifra, con lo que movió cada dato); sin él, los tres de inflación.
    En `sellados` el primero es el vigente; `promedio` es el pronóstico oficial y `promedia`, los modelos que entraron en él. `historial` trae el error de cada competidor (recm, o rps en decision) y sus comparaciones.
    En el dólar, Banxico y el PIB, `reconstruidos` son los últimos rehechos con lo que se sabía: si usas uno, di que no está sellado.
    Da siempre la banda o las tres probabilidades junto con el pronóstico, y no llames mejor a uno si su comparación dice distinguible=false."""
    return variables.responde(p.panel(), objetivo)


@mcp.tool()
def carta(fecha: str | None = None) -> dict:
    """El resumen del día: un titular, tres oraciones sobre la economía completa y siete partes (crecimiento, empleo, precios, el precio del dinero, el tipo de cambio, finanzas públicas y qué vigilar), cada una con su encabezado. Lo escriben reglas, no un modelo.
    En cada parte van primero las frases esenciales; las que llevan `detalle` son para quien quiere saber más. `raras` son las series en su punto más alto o más bajo de diez años; que haya unas cuantas es común (`comun`), así que no las presentes como alarma.
    Cada frase trae su tipo (dato, lectura o pronostico) y `cifras` dice de dónde sale cada número. Las de tipo lectura son interpretación del observatorio: dilo si las usas.
    `fecha` (2026-10-31) reconstruye la de un día anterior, desde 2010; sin ella, la de hoy."""
    return cartas.consulta(p.panel(), dt.date.fromisoformat(fecha) if fecha else None)


@mcp.tool()
def panorama() -> dict:
    """Último dato de cada serie, comparación entre países, calendario de INEGI, Banxico y la Fed, decisiones de Banxico con su votación, consenso y análisis recientes, y estado de las fuentes."""
    x = p.panel()
    return dict(ultimos=[dict(id=s["id"], nombre=s["nombre"], unidad=s["unidad"], periodo=s["datos"][-1][0], valor=s["datos"][-1][1],
                              previo=s["datos"][-2][1], fuente=s["fuente"], avisos=s["avisos"]) for s in x["series"] if len(s["datos"]) > 1],
                diarios=x["diarios"], comparacion=x["comparacion"], calendario=x["calendario"], decisiones=x.get("decisiones"), expectativas=x.get("expectativas"), notas=x["notas"], estado=x["estado"])


@mcp.tool()
def lecturas_del_autor() -> dict:
    """Lo que José Bustamante, autor del sitio, concluye de los datos: su lectura, su apuesta con probabilidad y si se cumplió. Son opiniones suyas, no datos: dilo si las usas."""
    return api_cuaderno(Response())


@mcp.tool()
def revisiones(id: str | None = None) -> list[dict]:
    """Historial de cambios desde diciembre de 2026: datos nuevos (`antes` vacío) y cifras corregidas por su fuente, con la fecha en que se detectaron.
    Sirve para saber qué se conocía en una fecha dada."""
    return registro.lee(id)[-500:]


herramientas.registra(mcp)


# Datos públicos y de solo lectura: se admite cualquier host.
mcp_app = mcp.streamable_http_app(streamable_http_path="/mcp", stateless_http=True, json_response=True,
                                  transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False))


@contextlib.asynccontextmanager
async def vida(_):
    async with mcp.session_manager.run():
        yield


# ---------------------------------------------------------------- API
app = FastAPI(title=sitio.NOMBRE, version="0.4", lifespan=vida,
              description="Series económicas de fuentes oficiales, con ficha de lectura y avisos de calidad.")


@app.get("/api/panel", summary="Todo lo que usa la página en una sola respuesta")
def api_panel(respuesta: Response):
    x = p.panel()
    respuesta.headers["Cache-Control"] = "no-store" if p.vencido() else CACHE  # una copia vieja no se guarda en la red
    return x


@app.get("/api/estado", summary="Hora de la última actualización y estado de cada fuente")
def api_estado():
    return p.panel()["estado"]


_reloj = _clave_vista = 0.0
_de_la_clave = None


@app.get("/api/reloj", include_in_schema=False)
def api_reloj():
    """Lanza el trabajo diario si hoy no ha corrido. Lo llama el reloj de Vercel (vercel.json), porque GitHub lanza los suyos con horas de retraso.
    No pide clave: llamarlo de más no hace nada, pues solo lanza si falta el dato de hoy, una vez cada diez minutos, y el trabajo vuelve a comprobarlo."""
    global _reloj
    lanza = bool(os.environ.get("CUADERNO_GITHUB")) and registro.falta_hoy(dt.datetime.now(dt.timezone.utc)) and time.time() - _reloj > 600
    if lanza:
        _reloj = time.time()
        _responde(lambda: github.pide("POST", "dispatches", event_type="datos"))
    return JSONResponse(dict(lanzado=lanza), headers={"Cache-Control": "no-store"})


@app.get("/api/vigila", include_in_schema=False)
def api_vigila():
    """Lo que solo el sitio puede revisar de sí mismo: si su clave de GitHub sirve y cuánto le queda. Lo lee el trabajo diario. Se pregunta una vez por hora."""
    global _clave_vista, _de_la_clave
    if time.time() - _clave_vista > 3600:
        _de_la_clave, _clave_vista = github.aviso_de_la_clave(cartas.hoy()), time.time()
    return JSONResponse(dict(avisos=[_de_la_clave] if _de_la_clave else []), headers={"Cache-Control": "no-store"})


@app.get("/api/series", summary="Catálogo con la ficha de cada serie")
def api_series(tema: str | None = None):
    return catalogo(tema)


@app.get("/api/series/{id}", summary="Observaciones de una serie, en JSON o CSV")
def api_serie(id: str, desde: str | None = None, hasta: str | None = None, transformacion: str = "nivel",
              formato: str = Query("json", pattern="^(json|csv)$")):
    try:
        r = consulta(id, desde, hasta, transformacion)
    except KeyError as e:
        raise HTTPException(404, e.args[0])
    except ValueError as e:
        raise HTTPException(422, str(e))
    if formato == "json":
        return r
    b = io.StringIO(); w = csv.writer(b); w.writerow(["periodo", id]); w.writerows(r["datos"])
    return PlainTextResponse(b.getvalue(), media_type="text/csv")


@app.get("/api/estados", summary="Informalidad, desocupación, remesas y crédito por entidad federativa, en JSON o CSV")
def api_estados(estado: str | None = None, desde: str | None = None, hasta: str | None = None, formato: str = Query("json", pattern="^(json|csv)$")):
    try:
        r = consulta_estados(estado, desde, hasta)
    except KeyError as e:
        raise HTTPException(404, e.args[0])
    if formato == "json":
        return r
    b = io.StringIO(); w = csv.DictWriter(b, list(r["datos"][0]) if r["datos"] else ["clave", "estado", "periodo"]); w.writeheader(); w.writerows(r["datos"])
    return PlainTextResponse(b.getvalue(), media_type="text/csv")


def _tabla(funcion, formato, nombre, extra, respuesta):
    """JSON completo o las filas en CSV."""
    try:
        r = funcion()
    except KeyError as e:
        raise HTTPException(404, e.args[0])
    except ValueError as e:
        raise HTTPException(422, str(e))
    if formato == "json":
        respuesta.headers["Cache-Control"] = CACHE
        return r
    filas = [{k: r[k] for k in extra} | f for f in r[nombre]]
    b = io.StringIO(); w = csv.DictWriter(b, list(filas[0])); w.writeheader(); w.writerows(filas)
    return PlainTextResponse(b.getvalue(), media_type="text/csv", headers={"Cache-Control": CACHE})


@app.get("/api/sectores", summary="Cuánto pesa, cuánto cambió y cuántos puntos puso al PIB cada sector, en JSON o CSV")
def api_sectores(respuesta: Response, periodo: str | None = None, formato: str = Query("json", pattern="^(json|csv)$")):
    return _tabla(lambda: por_sector(periodo), formato, "sectores", ["periodo", "contra"], respuesta)


@app.get("/api/demanda", summary="Cuántos puntos pusieron al PIB los hogares, la inversión, el gobierno y el exterior, en JSON o CSV")
def api_demanda(respuesta: Response, periodo: str | None = None, formato: str = Query("json", pattern="^(json|csv)$")):
    return _tabla(lambda: quien_compra(periodo), formato, "partes", ["periodo", "contra"], respuesta)


@app.get("/api/curva", summary="Lo que paga el gobierno por pedir prestado a cada plazo, de un mes a treinta años, en JSON o CSV")
def api_curva(respuesta: Response, periodo: str | None = None, formato: str = Query("json", pattern="^(json|csv)$")):
    return _tabla(lambda: por_plazo(periodo), formato, "plazos", ["periodo"], respuesta)


@app.get("/api/canasta", summary="Los 292 productos del INPC: peso, variación e incidencia en la inflación general, en JSON o CSV")
def api_canasta(respuesta: Response, periodo: str | None = None, horizonte: str = Query("anual", pattern="^(anual|periodo)$"),
                canasta: str = Query("inpc", pattern="^(inpc|consumo_minimo|canasta_basica)$"), formato: str = Query("json", pattern="^(json|csv)$")):
    return _tabla(lambda: inpc.consulta(periodo, horizonte, canasta), formato, "productos", ["periodo", "contra"], respuesta)


@app.get("/api/canasta/periodos", summary="Meses y quincenas con incidencia por producto")
def api_canasta_periodos(respuesta: Response):
    respuesta.headers["Cache-Control"] = CACHE
    return inpc.periodos()


@app.get("/api/canasta/{producto}", summary="Historia mensual de un producto, por nombre o clave de INEGI, en JSON o CSV")
def api_canasta_producto(producto: str, respuesta: Response, formato: str = Query("json", pattern="^(json|csv)$")):
    return _tabla(lambda: inpc.historia(producto), formato, "datos", ["clave", "producto"], respuesta)


@app.get("/api/pronosticos", summary="Pronósticos de inflación, del dólar, de Banxico y del PIB sellados antes del dato, con sus bandas y calificaciones")
def api_pronosticos(respuesta: Response, objetivo: str | None = None):
    try:
        r = variables.responde(p.panel(), objetivo)
    except KeyError as e:
        raise HTTPException(404, e.args[0])
    respuesta.headers["Cache-Control"] = "no-store" if p.vencido() else CACHE
    return r


@app.get("/api/pronosticos/historia", summary="Historial reconstruido de cada competidor frente al dato, en JSON o CSV")
def api_pronosticos_historia(respuesta: Response, objetivo: str = "inflacion_mes", momento: str = Query("encuesta", pattern="^(antes|encuesta)$"),
                             formato: str = Query("json", pattern="^(json|csv)$")):
    return _tabla(lambda: dict(objetivo=objetivo, momento=momento, filas=variables.toda_historia(objetivo, momento)), formato, "filas", ["objetivo", "momento"], respuesta)


@app.get("/api/revisiones", summary="Datos nuevos y cifras corregidas, con la fecha en que se detectaron")
def api_revisiones(serie: str | None = None):
    return registro.lee(serie)


# ---------------------------------------------------------------- el cuaderno
class Respuesta(BaseModel):
    ojo: str | None = Field(None, max_length=40)
    texto: str = Field("", max_length=cuaderno.LIMITES["texto"])


class Apuesta(BaseModel):
    serie: str | None = Field(None, max_length=40)
    periodo: str | None = Field(None, max_length=12)
    signo: Literal[">", "<", "="] | None = None
    umbral: float | None = Field(None, allow_inf_nan=False, gt=-1e9, lt=1e9)
    libre: str | None = Field(None, max_length=cuaderno.LIMITES["libre"])
    comprueba: str | None = Field(None, max_length=10)


class Lectura(BaseModel):
    dato: str = Field("", max_length=40)
    fecha: str = Field("", max_length=10)
    respuestas: dict[str, Respuesta] = Field({}, max_length=len(cuaderno.PREGUNTAS))
    lectura: str = Field("", max_length=cuaderno.LIMITES["lectura"])
    cambio: str = Field("", max_length=cuaderno.LIMITES["cambio"])
    apuesta: Apuesta | None = None
    probabilidad: int | None = None


class Leccion(BaseModel):
    fecha: dt.date
    aprendi: str = Field(max_length=cuaderno.LIMITES["texto"])
    cumplio: bool | None = None


class Clave(BaseModel):
    clave: str = Field(max_length=200)


CLAVE_MINIMA, DURA = 16, 180 * 86400


def _clave():
    return os.environ.get("CUADERNO_CLAVE", "").strip()


def _con_clave():
    """¿Está listo para guardar en GitHub desde aquí? Pide las dos variables, y una clave larga: es lo único que separa a cualquiera de escribir en el repositorio."""
    return bool(os.environ.get("CUADERNO_GITHUB")) and len(_clave()) >= CLAVE_MINIMA


def _firma(vence):
    return hmac.new(_clave().encode(), f"cuaderno {vence}".encode(), hashlib.sha256).hexdigest()


def _autor(peticion):
    """Deja pasar solo a quien ya escribió la clave, y solo desde esta misma página."""
    if not _con_clave():
        raise HTTPException(409, "El sitio todavía no tiene las claves para publicar desde aquí.")
    vence, _, firma = peticion.cookies.get("cuaderno", "").partition(".")
    if not (vence.isdigit() and int(vence) > time.time() and hmac.compare_digest(firma.encode(), _firma(vence).encode())):
        raise HTTPException(401, "Escribe tu clave.")
    if peticion.headers.get("sec-fetch-site", "same-origin") != "same-origin":
        raise HTTPException(403, "Solo se publica desde la página del cuaderno.")


def _termina(x):
    """(campos, hoja, el archivo) de lo que mandó la página, o 422 con lo que falta."""
    campos, h, errores = cuaderno.compone(x.model_dump(), p.panel())
    if errores:
        raise HTTPException(422, errores)
    return campos, h, lecturas.arma(h.fecha, campos)


@app.get("/api/cuaderno", summary="Las lecturas del autor, sus apuestas y cómo le ha ido")
def api_cuaderno(respuesta: Response):
    todas, panel = lecturas.todas(), p.panel()
    respuesta.headers["Cache-Control"] = "no-store" if p.vencido() else CACHE
    return dict(nota="Opiniones de José Bustamante, no datos del observatorio. Una apuesta se califica con la primera cifra publicada.", marcador=lecturas.marcador(todas, panel),
                lecturas=[x | dict(resultado=lecturas.resultado(x, panel)) for x in todas])


@app.get("/api/cuaderno/apuesta", summary="Una apuesta sobre un dato: cómo se escribe, cuándo se sabrá, qué tan seguido pasa y, si ya se sabe, si se cumplió")
def api_apuesta(respuesta: Response, serie: str, periodo: str, signo: Literal[">", "<", "="], umbral: float):
    panel, a = p.panel(), dict(serie=serie, periodo=periodo, signo=signo, umbral=umbral)
    respuesta.headers["Cache-Control"] = "no-store" if p.vencido() else CACHE
    try:
        r = cuaderno.apuestas.califica(cuaderno.apuestas.lee(cuaderno.apuestas.escribe(a)), panel)
        return dict(resultado=r) if r["estado"] != "abierta" else cuaderno.una(a, panel) | dict(resultado=None)
    except (KeyError, ValueError) as e:
        raise HTTPException(422, str(e.args[0]))


@app.post("/api/cuaderno/termina", include_in_schema=False)
def api_termina(x: Lectura):
    """Arma el archivo y lo devuelve con qué compararlo. No guarda nada."""
    campos, h, texto = _termina(x)
    return JSONResponse(dict(fecha=h.fecha, texto=texto, html=cuaderno_html.final(campos, h, texto), apuesta=campos.get("regla"), oracion=campos.get("apuesta"), comprueba=campos.get("comprueba"), existe=lecturas.existe(h.fecha),
                             clave=_con_clave(), enlace=lecturas.enlace(h.fecha, texto), nuevo=lecturas.enlace(h.fecha, "")), headers={"Cache-Control": "no-store"})


@app.post("/api/cuaderno/entra", include_in_schema=False)
def api_entra(x: Clave, peticion: Request):
    if not _con_clave():
        raise HTTPException(409, "El sitio todavía no tiene las claves para publicar desde aquí.")
    if not hmac.compare_digest(x.clave.strip().encode(), _clave().encode()):
        time.sleep(1)  # probar muchas claves cuesta tiempo
        raise HTTPException(401, "Esa no es la clave.")
    vence = str(int(time.time()) + DURA)
    r = JSONResponse(dict(listo=True), headers={"Cache-Control": "no-store"})
    r.set_cookie("cuaderno", f"{vence}.{_firma(vence)}", max_age=DURA, path="/api/cuaderno", httponly=True, samesite="strict", secure=peticion.url.hostname not in ("127.0.0.1", "localhost", "testserver"))
    return r


def _responde(funcion):
    """Lo que GitHub contestó, o por qué no se pudo."""
    try:
        return JSONResponse(funcion(), headers={"Cache-Control": "no-store"})
    except github.NoSePudo as e:
        raise HTTPException(502, str(e))
    except ValueError as e:
        raise HTTPException(422, [str(e)])


@app.post("/api/cuaderno/publica", include_in_schema=False)
def api_publica(x: Lectura, peticion: Request):
    """Guarda la lectura de hoy en el repositorio, a nombre del dueño de la clave de GitHub."""
    _autor(peticion)
    _, h, texto = _termina(x)
    if x.fecha != h.fecha:
        raise HTTPException(422, ["Cambió el día mientras escribías. Pulsa otra vez «Terminar y comparar»."])
    return _responde(lambda: dict(enlace=lecturas.guarda(h.fecha, texto)))


@app.post("/api/cuaderno/aprende", include_in_schema=False)
def api_aprende(x: Leccion, peticion: Request):
    """Agrega lo que se aprendió a una lectura que ya se resolvió."""
    _autor(peticion)
    return _responde(lambda: dict(enlace=lecturas.aprende(x.fecha.isoformat(), x.aprendi, x.cumplio)))


# ---------------------------------------------------------------- el boletín por aprobar
class Borrador(BaseModel):
    edicion: str = Field(pattern=r"^\d{4}-\d\d$")
    version: str = Field(max_length=64)
    cambios: dict[str, Annotated[str, Field(max_length=3000)]] = Field({}, max_length=100)


@app.get("/api/cuaderno/boletin", include_in_schema=False)
def api_borrador(peticion: Request):
    """La edición que espera al autor, como va a salir."""
    if not _con_clave():
        return dict(pendiente=None, falta=True)
    _autor(peticion)
    return _responde(lambda: dict(pendiente=borrador.muestra()))


@app.post("/api/cuaderno/boletin/prueba", include_in_schema=False)
def api_prueba_borrador(x: Borrador, peticion: Request):
    _autor(peticion)
    return _responde(lambda: dict(html=borrador.prueba(x.edicion, x.version, x.cambios)))


@app.post("/api/cuaderno/boletin/aprueba", include_in_schema=False)
def api_aprueba_borrador(x: Borrador, peticion: Request):
    """Publica la edición: integra su pull request a main, a nombre del dueño de la clave de GitHub."""
    _autor(peticion)
    return _responde(lambda: borrador.aprueba(x.edicion, x.version, x.cambios))


def _edicion(id):
    """`ultima` es la más reciente."""
    todas = boletin.ediciones()
    if id == "ultima" and todas:
        return todas[0]
    if id not in todas:
        raise HTTPException(404, f"No existe la edición '{id}'.")
    return id


@app.get("/api/boletin", summary="Ediciones del boletín mensual, de la más nueva a la más vieja")
def api_boletines(respuesta: Response):
    respuesta.headers["Cache-Control"] = CACHE
    return [boletin.resumen(i) for i in boletin.ediciones()]


@app.get("/api/boletin/{edicion}", summary="Una edición, con el origen de cada cifra y los datos como estaban al cierre")
def api_boletin(edicion: str, respuesta: Response):
    r = boletin.consulta(_edicion(edicion))
    respuesta.headers["Cache-Control"] = CACHE
    return r


@app.get("/api/boletin/{edicion}/correo", response_class=PlainTextResponse, summary="El correo que anuncia una edición, en Markdown. El primer renglón es el asunto")
def api_correo(edicion: str):
    return PlainTextResponse("\n\n".join(boletin.para_correo(boletin.lee(_edicion(edicion)))), headers={"Cache-Control": CACHE})


@app.get("/boletin.xml", include_in_schema=False)
def rss():
    return Response(boletin.rss(), media_type="application/rss+xml", headers={"Cache-Control": CACHE})


@app.get("/boletin", response_class=HTMLResponse, include_in_schema=False)
@app.get("/boletin/{edicion}", response_class=HTMLResponse, include_in_schema=False)
def pagina_boletin(edicion: str = "ultima"):
    return _html(lambda panel: boletin.pagina(_edicion(edicion), panel))


def _dia(fecha):
    try:
        return fecha and dt.date.fromisoformat(fecha)
    except ValueError:
        raise HTTPException(422, "Escribe la fecha como 2026-10-31.")


def _carta(funcion, fecha, panel):
    try:
        return funcion(panel, _dia(fecha))
    except KeyError as e:
        raise HTTPException(404, e.args[0])


@app.get("/api/carta", summary="La Carta del día, o la de una fecha, con el origen de cada cifra")
def api_carta(respuesta: Response, fecha: str | None = None):
    r = _carta(cartas.consulta, fecha, p.panel())
    respuesta.headers["Cache-Control"] = "no-store" if p.vencido() else CACHE
    return r


@app.get("/carta/escribir", include_in_schema=False)
def escribe_lectura():
    """La dirección de antes. Quien llega por aquí es el autor."""
    return RedirectResponse("/cuaderno/escribir?autor=1")


def _html(escribe):
    """Una página sale al instante con el panel como está. Si ya venció, no se guarda en la red, y es la página quien pide que se vuelvan a consultar las fuentes."""
    vieja = p.vencido()
    return HTMLResponse(escribe(p.copia()), headers={"Cache-Control": "no-store" if vieja else CACHE})


@app.get("/carta", include_in_schema=False)
def carta_de_hoy():
    return RedirectResponse("/", 308)


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
@app.get("/carta/{fecha}", response_class=HTMLResponse, include_in_schema=False)
def pagina_carta(fecha: str | None = None):
    return _html(lambda panel: _carta(carta_html.pagina, fecha, panel))


@app.get("/compartir/{pagina:path}.png", include_in_schema=False)
def imagen_al_compartir(pagina: str):
    """La cifra del día de una página. No espera a las fuentes, porque una red social se cansa en segundos, y si algo falta sale la imagen general."""
    try:
        return Response(compartir.imagen(pagina, p.copia()), media_type="image/png", headers={"Cache-Control": CACHE})
    except (AttributeError, IndexError, KeyError, OSError, StopIteration, TypeError, ValueError, ZeroDivisionError):
        return FileResponse(WEB / compartir.GENERAL[1:], headers={"Cache-Control": "public, max-age=0, s-maxage=60"})


@app.get("/consulta", response_class=HTMLResponse, include_in_schema=False)
def consulta_del_buscador(q: str = ""):
    """El buscador del encabezado: una sola respuesta lleva directo a su página."""
    directo = cotiza.encuentra(q[:80], p.copia())[0]
    return RedirectResponse(directo, 303, headers={"Cache-Control": CACHE}) if directo else _html(lambda panel: cotiza.pagina(q[:80], panel))


@app.get("/serie/{id}", response_class=HTMLResponse, include_in_schema=False)
def pagina_serie(id: str):
    def escribe(panel):
        h = serie_html.pagina(id, panel)
        if not h:
            raise HTTPException(404, f"No existe la serie '{id}'.")
        return h
    return _html(escribe)


def _pagina(funcion):
    """Una página que deja elegir algo lo recibe de la dirección: /estados?estado=oaxaca."""
    def elegida(peticion: Request):
        return _html(lambda panel: funcion(panel, dict(peticion.query_params)))
    return elegida if "elige" in inspect.signature(funcion).parameters else lambda: _html(funcion)


@app.get("/robots.txt", response_class=PlainTextResponse, include_in_schema=False)
def robots():
    return PlainTextResponse(buscadores.robots(), headers={"Cache-Control": CACHE})


@app.get("/sitemap.xml", include_in_schema=False)
def mapa_del_sitio():
    return Response(buscadores.mapa(p.copia()), media_type="application/xml", headers={"Cache-Control": CACHE})


app.include_router(herramientas.api)
app.include_router(herramientas.otras)
for ruta, funcion in paginas.RUTAS.items():
    app.add_api_route(ruta, _pagina(funcion), response_class=HTMLResponse, include_in_schema=False)


# Va después de /cuaderno/escribir, para que no la tome por una fecha.
@app.get("/cuaderno/{fecha}", response_class=HTMLResponse, include_in_schema=False)
def pagina_lectura(fecha: str):
    def escribe(panel):
        h = cuaderno_html.una(_dia(fecha).isoformat(), panel)
        if not h:
            raise HTTPException(404, "No hay una lectura de ese día.")
        return h
    return _html(escribe)


@app.exception_handler(404)
async def no_existe(peticion: Request, error):
    """Quien se equivoca de dirección ve una página; un programa recibe el error de siempre. Si solo sobra la diagonal del final, se le lleva a la buena."""
    buena = "/" + peticion.url.path.strip("/")
    if peticion.method == "GET" and peticion.url.path.endswith("/") and buena != "/":
        return RedirectResponse(buena + (f"?{peticion.url.query}" if peticion.url.query else ""), 308)
    if "text/html" in peticion.headers.get("accept", "") and not peticion.url.path.startswith("/api/"):
        return HTMLResponse(sitio.perdida(peticion.url.path), 404)
    return JSONResponse({"detail": getattr(error, "detail", "No existe.")}, 404)


@app.get("/llms.txt", response_class=PlainTextResponse, include_in_schema=False)
def llms():
    filas = "\n".join(f"- {s['id']}: {s['nombre']} ({s['unidad']}), hasta {s['datos'][-1][0]}" for s in p.panel()["series"] if s["datos"])
    return (f"# {sitio.NOMBRE}: {sitio.LEMA}\n\nConector MCP: /mcp\nEsquema OpenAPI: /openapi.json\n"
            "Catálogo: /api/series\nUna serie: /api/series/{id}?desde=2020-01&transformacion=nivel&formato=csv\nPor estado: /api/estados?estado=Oaxaca&formato=csv\nEl PIB por sector: /api/sectores?periodo=2026-Q3&formato=csv\nQuién compra lo que se produce: /api/demanda?periodo=2026-Q3&formato=csv\nLa curva de tasas: /api/curva?periodo=2026-12&formato=csv\n"
            "Inflación por producto: /api/canasta?periodo=2026-11&horizonte=anual&formato=csv y /api/canasta/jitomate\n"
            "El resumen del día: /api/carta y /api/carta?fecha=2026-10-31\nLas conclusiones del autor y sus apuestas, que son opiniones: /api/cuaderno\nPronósticos de inflación: /api/pronosticos y /api/pronosticos/historia?objetivo=inflacion_mes&momento=encuesta&formato=csv\n"
            "Del dólar, de la próxima decisión de Banxico, del PIB y del IGAE: /api/pronosticos?objetivo=dolar_mes, dolar_12m, decision, pib_trimestre o igae_mes\n"
            "Cuentas: /api/camino?ritmo=3, /api/tu-inflacion, /api/junta?inflacion=subyacente, /api/que-pasa-si?dolar=10&eua=-1, /api/cruza?a=us_industria&b=mx_manufactura, /api/parecidos, /api/calor, /api/pesos?monto=1000&desde=2016-11 y /api/agenda\n\n## Series\n" + filas + "\n")


class SinCuerpo:
    """Un HEAD recibe lo mismo que un GET, pero sin la página. Así preguntan los revisores de enlaces si una dirección existe, y FastAPI solo contesta lo que se declaró."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "HEAD" or scope["path"] == "/mcp":
            return await self.app(scope, receive, send)

        async def manda(x):
            await send(x | dict(body=b"") if x["type"] == "http.response.body" else x)
        await self.app(scope | dict(method="GET"), receive, manda)


app.add_middleware(SinCuerpo)
app.router.routes.extend(mcp_app.routes)  # atiende /mcp sin redirecciones


# Al final, para que las rutas de arriba tengan prioridad.
app.mount("/", StaticFiles(directory=WEB), name="web")
