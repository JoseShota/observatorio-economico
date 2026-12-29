"""Qué función escribe cada página. Recibe el panel y devuelve la página completa; el marco común está en app/sitio.py.

Una página que deja elegir algo (un estado, un producto) recibe además `elige`, lo que viene en la dirección después del signo ?.

Las que siguen en `ANTES` todavía se dibujan en el navegador con el módulo de web/js/ que dice su renglón. Cuando una se rediseña, sale de ahí y entra
en `RUTAS` con su función, en un archivo propio: app/temas.py, app/aprender.py, app/datos.py…
"""
from html import escape

from app import acerca, datos, estados_html, mundo_html, productos_html, pronosticos_html, sitio, temas

# ruta: (módulo de web/js/, su argumento, título, descripción)
ANTES = {
    "/aprender": ("aprender", None, "Cómo leer la economía", "Cinco preguntas para entender cualquier dato económico, con las cifras de hoy.")}


def _antes(ruta):
    modulo, argumento, titulo, descripcion = ANTES[ruta]
    return lambda panel: sitio.marco(ruta, titulo, descripcion, f'<h1>{escape(titulo)}</h1><p class="entrada">{escape(descripcion)}</p>', panel, hojas=["antes"], guion="app",
                                     datos=f'data-modulo="{modulo}"' + (f' data-argumento="{argumento}"' if argumento else ""))


RUTAS = {r: _antes(r) for r in ANTES} | temas.RUTAS | {"/productos": productos_html.pagina, "/estados": estados_html.pagina, "/mundo": mundo_html.pagina, "/pronosticos": pronosticos_html.pagina,
                                                       "/datos": datos.pagina, "/acerca": acerca.pagina}
