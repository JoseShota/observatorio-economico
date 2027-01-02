"""Quién lo hace y cómo se comprueba. Es la página para quien llega sin conocer el proyecto y tiene un minuto.

No pide que le crean: cada forma de comprobar lleva al lado un ejemplo de hoy, con el enlace para seguirlo hasta su origen.
"""
import datetime as dt
from html import escape

from app import buscadores, datos, dibujo, pronosticos, revisiones, sitio, transforma as t
from app.dibujo import mayus, num

N = "\u00a0"


def _prueba(titulo, texto, ejemplo):
    return f'<section class="prueba"><div><h2>{titulo}</h2>{texto}</div><div class="ejemplo">{ejemplo}</div></section>'


def _cifra(S):
    """La inflación más reciente, con su clave en INEGI."""
    s = max((S[i] for i in ("mx_inflacion", "mx_inflacion_q") if i in S), key=lambda s: dibujo.pos(s["datos"][-1][0]))
    p, v = s["datos"][-1]
    return f'''<p class="grande-dato"><b>{datos.cifra(s, v)}</b> <span>Inflación anual, {t.periodo(p)}</span></p>
<p>Es el último dato de la serie <code>{escape(s["clave"])}</code>, de {escape(s["fuente"])}{f", publicado el {t.periodo(s['publicado'])}" if s.get("publicado") else ""}. <a href="/serie/{s["id"]}">Su historia y su descarga</a></p>'''


def _apuesta(panel, S):
    """El último pronóstico guardado de la inflación del mes. Abierto, lleva círculo vacío; si el dato ya salió, se dice cuánto faltó."""
    r = pronosticos.consulta(panel, "inflacion_mes")["objetivos"][0]["sellados"][0]
    x = next(x for x in r["pronosticos"] if x["rival"] == pronosticos.OFICIAL)
    sello, mes = dt.datetime.fromisoformat(r["sellado"]).astimezone(sitio.MEXICO).date().isoformat(), t.periodo(r["periodo"])
    if r["observado"] is None:
        cifra, regla = f'<b class="abierta">{num(x["valor"])}{N}%</b> <span>Inflación de {mes}, pronóstico</span>', dibujo.regla(S["mx_inflacion_mes"]["datos"], pronostico=x["valor"])[0]
        texto = f'Se guardó el {t.periodo(sello)} y el dato sale el {t.periodo(r["dato_desde"])}. El círculo abierto es el pronóstico; el punto verde, el último dato, y la raya, el anterior.'
    else:
        error = abs(round(round(r["observado"], 2) - round(x["valor"], 2), 2))
        cifra, regla = f'<b>{num(r["observado"])}{N}%</b> <span>Inflación de {mes}</span>', ""
        texto = f'El pronóstico, guardado el {t.periodo(sello)}, fue de {num(x["valor"])}{N}%. ' + (f"Se equivocó por {num(error)} puntos." if error else "Acertó con los dos decimales.")
    return f'<p class="grande-dato">{cifra}</p>{regla}<p>{texto} <a href="{escape(x["archivo"])}">El archivo guardado</a> y <a href="{escape(x["corrida"])}">la corrida que lo firmó</a></p>'


def _cambio(S):
    """El cambio más reciente que hizo una fuente, de cualquier tipo."""
    dias = datos.cambios(revisiones.lee())
    for d in dias:
        for k in ("corregidos", "otros"):
            for r in d[k]:
                if r["serie"] in S:
                    s = S[r["serie"]]
                    motivo = datos.motivo(r)
                    return (f'<p class="grande-dato"><b class="abierta">{datos.cifra(s, r["antes"])}</b> <span>pasó a {datos.cifra(s, r["ahora"])}</span></p><p>{escape(s["nombre"])}, {t.periodo(r["periodo"])}. '
                            f'Se detectó el {t.periodo(d["fecha"])}{": " + motivo if motivo else ""}. <a href="/datos#cambios">Todos los cambios</a></p>')
    return '<p>Todavía no se ha corregido ninguna. <a href="/datos#cambios">El registro</a> se revisa cada día.</p>'


def _intenta(funcion, *x):
    """Si al ejemplo le falta su serie, la explicación se queda y el ejemplo no sale."""
    try:
        return funcion(*x)
    except (AttributeError, IndexError, KeyError, StopIteration, TypeError, ValueError):
        return ""


def pagina(panel):
    S = {s["id"]: s for s in panel["series"] if s["datos"]}
    repo = sitio.REPO
    return sitio.marco("/acerca", "Quién lo hace y cómo se comprueba", "Laboratorio desarrollado por José Bustamante, economista mexicano. Cada cifra lleva a su fuente y cada pronóstico se guarda antes de conocer el dato.", f'''<h1>Quién lo hace y cómo se comprueba</h1>
<p class="entrada">Soy <a href="https://github.com/JoseShota">José Bustamante</a>, economista por el CIDE, y este es mi observatorio de la economía mexicana. Sirve para saber cómo va, qué la mueve y qué tan común es un dato frente a su propia historia, con cifras oficiales que se actualizan solas.</p>
<p class="entrada">Para que no tengas que creerme, hay cuatro maneras de comprobarlo, cada una con un ejemplo de hoy.</p>
{_prueba("Cada cifra lleva a su origen", f'<p>Los datos se leen del organismo que los produce, ya sea INEGI, el Banco de México o la oficina de estadística de otro país. Al tocar una cifra de la portada aparece de qué serie y de qué fecha salió y, si falta un dato, el hueco se queda y se avisa.</p><p><a href="/datos">Las {len(S)} series y sus fuentes</a></p>', _intenta(_cifra, S))}
{_prueba("Los pronósticos se guardan antes del dato", '<p>GitHub guarda cada pronóstico con fecha y firma, y desde ese momento el archivo ya no se cambia. Cuando sale el dato, le haya ido bien o mal, se califica en público junto a la encuesta de Banxico y a una regla simple.</p><p><a href="/pronosticos">Los aciertos y los errores</a></p>', _intenta(_apuesta, panel, S))}
{_prueba("Las correcciones quedan anotadas", "<p>Las estadísticas se corrigen después de publicarse, por lo que cada día se compara la fuente con la copia de ayer y se anota qué cambió. Así, una decisión se puede juzgar con lo que se sabía cuando se tomó.</p>", _intenta(_cambio, S))}
{_prueba("El código está abierto", f'<p>Todo se puede leer, correr y criticar. Además, lo que se calcula aquí lleva una prueba que lo compara con los boletines oficiales y que se repite con cada cambio.</p>', f'<ul><li><a href="{repo}">El código en GitHub</a></li><li><a href="{repo}/actions/workflows/pruebas.yml">El resultado de las pruebas</a></li><li><a href="{repo}/blob/main/docs/metodo.md">El método y sus límites</a></li><li><a href="{repo}/issues/new">Avisar de un error</a></li></ul>')}
<section class="prosa"><h2>Quién hizo cada parte</h2>
<p>Yo decido qué se mide, cómo se explica y qué se publica, y apruebo cada cambio del código. El programa y los textos fijos los escribió Claude, un modelo de lenguaje, con mis indicaciones y con una guía de estilo que salió de ensayos míos. El historial de GitHub lo muestra cambio por cambio.</p>
<p>El texto diario de la portada no lo escribe un modelo, sino <a href="{repo}/blob/main/docs/carta.md">reglas públicas</a> que vuelven a leer cada cifra de su fuente antes de que salga. Cuando una Carta lleva conclusión, la escribimos en el laboratorio, pues es una manera de evaluar nuestro entendimiento de la economía.</p></section>
<section class="prosa" lang="en"><h2>In English</h2>
<p>I am José Bustamante, an economist trained at CIDE, and this is my live observatory of the Mexican economy. It reads official statistics straight from the agencies that produce them, shows each figure against its own ten-year history, and explains it in plain Spanish. Inflation forecasts are sealed before each release and scored in public. The daily text is written by published rules, not by a language model. <a href="{repo}#in-english">More on GitHub</a></p></section>''',
                       panel, hojas=["datos"], cabeza=buscadores.del_autor())
