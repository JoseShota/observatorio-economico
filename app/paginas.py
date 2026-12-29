"""Qué función escribe cada página. Recibe el panel y devuelve la página completa; el marco común está en app/sitio.py.

Una página que deja elegir algo (un estado, un producto) recibe además `elige`, lo que viene en la dirección después del signo ?.

Cada página vive en un archivo propio: app/temas.py, app/aprender.py, app/datos.py…
"""
from app import acerca, agenda, aprender, bolsillo, calor, camino, cruza, datos, estados_html, junta, mundo_html, parecidos, productos_html, pronosticos_html, tablero, temas, tuya

RUTAS = temas.RUTAS | {"/productos": productos_html.pagina, "/estados": estados_html.pagina, "/mundo": mundo_html.pagina, "/pronosticos": pronosticos_html.pagina,
                       "/datos": datos.pagina, "/acerca": acerca.pagina} | aprender.RUTAS | {x.RUTA: x.pagina for x in (camino, tuya, junta, cruza, parecidos, calor, bolsillo, agenda, tablero)}
