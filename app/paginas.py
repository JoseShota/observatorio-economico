"""Qué función escribe cada página. Recibe el panel y devuelve la página completa; el marco común está en app/sitio.py.

Una página que deja elegir algo (un estado, un producto) recibe además `elige`, lo que viene en la dirección después del signo ?.

Las que siguen en `ANTES` todavía se dibujan en el navegador con el módulo de web/js/ que dice su renglón. Cuando una se rediseña, sale de ahí y entra
en `RUTAS` con su función, en un archivo propio: app/temas.py, app/aprender.py, app/datos.py…
"""
from html import escape

from app import estados_html, mundo_html, productos_html, sitio, temas

# ruta: (módulo de web/js/, su argumento, título, descripción)
ANTES = {
    "/pronosticos": ("laboratorio", None, "Pronósticos de inflación", "Pronósticos guardados antes del dato y calificados en público, junto a la encuesta de Banxico."),
    "/aprender": ("aprender", None, "Cómo leer la economía", "Cinco preguntas para entender cualquier dato económico, con las cifras de hoy."),
    "/datos": ("datos", None, "Datos y fuentes", "De dónde sale cada serie, qué cambió y cómo descargarla.")}


def _antes(ruta):
    modulo, argumento, titulo, descripcion = ANTES[ruta]
    return lambda panel: sitio.marco(ruta, titulo, descripcion, f'<h1>{escape(titulo)}</h1><p class="entrada">{escape(descripcion)}</p>', panel, hojas=["antes"], guion="app",
                                     datos=f'data-modulo="{modulo}"' + (f' data-argumento="{argumento}"' if argumento else ""))


def acerca(panel):
    return sitio.marco("/acerca", "Quién lo hace y cómo se comprueba", "Autor, método y código del Observatorio económico de México.", f'''<h1>Quién lo hace y cómo se comprueba</h1>
<div class="prosa"><p class="entrada">Este observatorio lo hace José Bustamante, economista por el CIDE. Reúne series oficiales de la economía mexicana, las explica y pone a prueba sus propios pronósticos.</p>
<h2>De dónde salen los datos</h2><p>Primero del organismo que los produce: INEGI, Banxico y la oficina de estadística de cada país. Si se usa un respaldo, la página lo dice. Un hueco se queda como hueco. <a href="/datos">Todas las fuentes</a></p>
<h2>Quién escribe los textos</h2><p>La Carta de cada día la escriben reglas públicas, no un modelo de lenguaje, y cada cifra se vuelve a leer de su fuente antes de salir. <a href="{sitio.REPO}/blob/main/docs/carta.md">Las reglas de la Carta</a></p>
<h2>Cómo se califican los pronósticos</h2><p>Se guardan antes de que salga el dato y ya no se cambian. Después se comparan en público con la encuesta de Banxico y con una regla simple. <a href="/pronosticos">Los aciertos y los errores</a></p>
<h2>El código</h2><p>Todo está en <a href="{sitio.REPO}">GitHub</a>, con sus pruebas.</p></div>''', panel)


RUTAS = {r: _antes(r) for r in ANTES} | temas.RUTAS | {"/productos": productos_html.pagina, "/estados": estados_html.pagina, "/mundo": mundo_html.pagina, "/acerca": acerca}
