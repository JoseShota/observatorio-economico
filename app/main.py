"""Servidor: página web, API para programas y conector MCP para modelos de lenguaje."""
import contextlib, csv, io
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.responses import PlainTextResponse
from fastapi.staticfiles import StaticFiles
from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings

from app import panel as p, revisiones as registro, transforma as t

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


# ---------------------------------------------------------------- MCP
mcp = MCPServer("Observatorio económico de México", instructions=(
    "Series oficiales de la economía mexicana y de sus principales socios. Empieza por `panorama` o `catalogo`. "
    "Cita siempre el periodo y la fuente que acompañan a cada dato, y menciona los `avisos` de calidad si los hay."))


@mcp.tool()
def catalogo(tema: str | None = None) -> list[dict]:
    """Lista las series: id, nombre, unidad, frecuencia, fuente, último dato, qué mide, cómo se lee y sus advertencias.
    Temas: precios, monetaria, produccion, empleo, externo, bienestar."""
    return [ficha(s) for s in p.panel()["series"] if not tema or s["tema"] == tema]


@mcp.tool()
def serie(id: str, desde: str | None = None, hasta: str | None = None, transformacion: str = "nivel") -> dict:
    """Observaciones de una serie. Periodos como 2024-05, 2024-Q2 o 2024.
    transformacion: nivel, diferencia, diferencia_anual, variacion o variacion_anual.
    Ojo: varias series ya vienen en variación anual; mira la unidad antes de transformar."""
    return consulta(id, desde, hasta, transformacion)


@mcp.tool()
def panorama() -> dict:
    """Último dato de cada serie, comparación entre países, calendario de INEGI, consenso y análisis recientes, y estado de las fuentes."""
    x = p.panel()
    return dict(ultimos=[dict(id=s["id"], nombre=s["nombre"], unidad=s["unidad"], periodo=s["datos"][-1][0], valor=s["datos"][-1][1],
                              previo=s["datos"][-2][1], fuente=s["fuente"], avisos=s["avisos"]) for s in x["series"] if len(s["datos"]) > 1],
                diarios=x["diarios"], comparacion=x["comparacion"], calendario=x["calendario"], expectativas=x.get("expectativas"), notas=x["notas"], estado=x["estado"])


@mcp.tool()
def revisiones(id: str | None = None) -> list[dict]:
    """Historial de cambios desde diciembre de 2026: datos nuevos (`antes` vacío) y cifras corregidas por su fuente, con la fecha en que se detectaron.
    Sirve para saber qué se conocía en una fecha dada."""
    return registro.lee(id)[-500:]


# Datos públicos y de solo lectura: se admite cualquier host.
mcp_app = mcp.streamable_http_app(streamable_http_path="/mcp", stateless_http=True, json_response=True,
                                  transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False))


@contextlib.asynccontextmanager
async def vida(_):
    async with mcp.session_manager.run():
        yield


# ---------------------------------------------------------------- API
app = FastAPI(title="Observatorio económico de México", version="0.3", lifespan=vida,
              description="Series económicas de fuentes oficiales, con ficha de lectura y avisos de calidad.")


@app.get("/api/panel", summary="Todo lo que usa la página en una sola respuesta")
def api_panel(respuesta: Response):
    x = p.panel()
    respuesta.headers["Cache-Control"] = "no-store" if p.vencido() else CACHE  # una copia vieja no se guarda en la red
    return x


@app.get("/api/estado", summary="Hora de la última actualización y estado de cada fuente")
def api_estado():
    return p.panel()["estado"]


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


@app.get("/api/revisiones", summary="Datos nuevos y cifras corregidas, con la fecha en que se detectaron")
def api_revisiones(serie: str | None = None):
    return registro.lee(serie)


@app.get("/llms.txt", response_class=PlainTextResponse, include_in_schema=False)
def llms():
    filas = "\n".join(f"- {s['id']}: {s['nombre']} ({s['unidad']}), hasta {s['datos'][-1][0]}" for s in p.panel()["series"] if s["datos"])
    return ("# Observatorio económico de México\n\nConector MCP: /mcp\nEsquema OpenAPI: /openapi.json\n"
            "Catálogo: /api/series\nUna serie: /api/series/{id}?desde=2020-01&transformacion=nivel&formato=csv\n\n## Series\n" + filas + "\n")


app.router.routes.extend(mcp_app.routes)  # atiende /mcp sin redirecciones


# Al final, para que las rutas de arriba tengan prioridad.
app.mount("/", StaticFiles(directory=WEB, html=True), name="web")
