"""Qué función escribe cada página. Recibe el panel y devuelve la página completa; el marco común está en app/sitio.py.

Una página que deja elegir algo (un estado, un producto) recibe además `elige`, lo que viene en la dirección después del signo ?.

Cada página vive en un archivo propio: app/temas.py, app/aprender.py, app/datos.py…
"""
from app import acerca, aprender, autor_html, cuaderno_html, datos, estados_html, herramientas, igae_html, mundo_html, privacidad, productos_html, pronosticos_html, sectores_html, temas, variables_html

RUTAS = temas.RUTAS | {"/productos": productos_html.pagina, "/estados": estados_html.pagina, "/sectores": sectores_html.pagina, "/mundo": mundo_html.pagina, "/pronosticos": pronosticos_html.pagina,
                       "/pronosticos/dolar": variables_html.dolar, "/pronosticos/banxico": variables_html.banxico, "/pronosticos/pib": variables_html.pib, "/pronosticos/igae": igae_html.pagina,
                       "/datos": datos.pagina, "/acerca": acerca.pagina, "/privacidad": privacidad.pagina, "/autor": autor_html.pagina,
                       "/cuaderno": cuaderno_html.pagina, "/cuaderno/escribir": cuaderno_html.escribir} | aprender.RUTAS | herramientas.RUTAS
