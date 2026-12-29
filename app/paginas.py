"""Qué función escribe cada página. Recibe el panel y devuelve la página completa; el marco común está en app/sitio.py.

Las que siguen en `ANTES` todavía se dibujan en el navegador con el módulo de web/js/ que dice su renglón. Cuando una se rediseña, sale de ahí y entra
en `RUTAS` con su función, en un archivo propio: app/temas.py, app/aprender.py, app/datos.py…
"""
from html import escape

from app import acerca, datos, sitio

# ruta: (módulo de web/js/, su argumento, título, descripción)
ANTES = {
    "/precios": ("temas", "precios", "Precios", "Qué tan rápido suben los precios en México y qué esperan los especialistas."),
    "/productos": ("productos", None, "Inflación por producto", "Cuánto pesa, cuánto cambió y cuánto aporta a la inflación cada uno de los 292 productos del INPC."),
    "/tasas": ("temas", "monetaria", "Tasas y peso", "Cuánto cuesta el dinero en México: la tasa de Banxico, los bonos y el tipo de cambio."),
    "/produccion": ("temas", "produccion", "Producción", "Cuánto produce México: PIB, actividad mensual, industria, consumo e inversión."),
    "/empleo": ("temas", "empleo", "Empleo", "Quién trabaja en México y cuánto gana."),
    "/estados": ("estados", None, "Empleo por estado", "Desocupación e informalidad en las 32 entidades de México."),
    "/exterior": ("temas", "externo", "Sector externo", "Qué vende México, a quién y con qué lo compara Estados Unidos."),
    "/bienestar": ("temas", "bienestar", "Bienestar", "Pobreza, desigualdad e ingreso de los hogares en México."),
    "/mundo": ("mundo", None, "México y el mundo", "México frente a otras siete economías: inflación, tasas, desempleo e industria."),
    "/pronosticos": ("laboratorio", None, "Pronósticos de inflación", "Pronósticos guardados antes del dato y calificados en público, junto a la encuesta de Banxico."),
    "/aprender": ("aprender", None, "Cómo leer la economía", "Cinco preguntas para entender cualquier dato económico, con las cifras de hoy.")}


def _antes(ruta):
    modulo, argumento, titulo, descripcion = ANTES[ruta]
    return lambda panel: sitio.marco(ruta, titulo, descripcion, f'<h1>{escape(titulo)}</h1><p class="entrada">{escape(descripcion)}</p>', panel, hojas=["antes"], guion="app",
                                     datos=f'data-modulo="{modulo}"' + (f' data-argumento="{argumento}"' if argumento else ""))


def temas(panel):
    filas = "".join(f'<li><a href="{r}">{escape(n)}</a>. {escape(ANTES[r][3])}</li>' for r, n in sitio.TEMAS)
    return sitio.marco("/temas", "Temas", "La economía de México por tema.", f'<h1>Temas</h1><div class="prosa"><ul>{filas}</ul></div>', panel)


RUTAS = {r: _antes(r) for r in ANTES} | {"/temas": temas, "/datos": datos.pagina, "/acerca": acerca.pagina}
