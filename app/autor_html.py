"""/autor, la página desde la que el autor lleva el sitio: aprueba el boletín, entra a su cuaderno y ve si lo que corre solo va al día.

La página es igual para todos y no trae nada privado. Lo que pide clave lo trae web/js/autor.js, después de entrar.
"""
import datetime as dt, functools, json
from html import escape

from app import avisos, boletin, carta, github, imss, pronosticos, revisiones, sitio, transforma as t
from app.dibujo import mayus

PASOS = f"{sitio.REPO}/blob/main/docs/autor.md"
TARDE = 2  # días sin una copia nueva de los datos a partir de los cuales se avisa


@functools.cache
def _guardado():
    """De cuándo es lo último que guardó el trabajo diario. Un despliegue nunca cambia, así que se lee una vez."""
    dia = lambda x: dt.datetime.fromisoformat(x).astimezone(sitio.MEXICO).date().isoformat()
    sellos = [json.loads(a.read_text())["sellado"] for a in (pronosticos.CARPETA / "sellados").glob("*/*.json")]
    return dict(datos=dia(json.loads(revisiones.SEMILLA.read_text())["estado"]["actualizado"]), sello=dia(max(sellos)) if sellos else None, imss=max(imss.guardado()["puestos"], default=None))


def corre_solo():
    """[(qué, cada cuándo, en qué va)] de lo que se actualiza sin que nadie haga nada."""
    g = _guardado()
    dias = (carta.hoy() - dt.date.fromisoformat(g["datos"])).days
    va = lambda antes, x: f"{antes}{t.periodo(x)}" if x else "Todavía nada"
    return [("Cifras y Carta", "Cada mañana. GitHub a veces se retrasa unas horas", va("Última copia, ", g["datos"]) + (f". Lleva {dias} días sin renovarse, así que algo falló" if dias > TARDE else "")),
            ("Pronósticos", "Se guardan antes de que salga el dato y se califican después", va("Último sello, ", g["sello"])),
            ("Empleo del IMSS", "Cada mes, hacia el día 12", va("Va en ", g["imss"])),
            ("Borrador del boletín", "Cada mes, el día 1. Se publica cuando lo apruebas", va("Última edición, ", max(boletin.ediciones(), default=None)))]


def atencion():
    """Si hay algo que atender, qué es y qué hacer. Si no, lo dice, con lo que falló hoy y se está viendo si se arregla solo."""
    atender, mirar = avisos.separa(avisos.guardado(), carta.hoy())
    lista = lambda x: "<ul>" + "".join(f"<li>{escape(mayus(a['texto'].rstrip('.')))}. Desde el {t.periodo(a['desde'])}.</li>" for a in x) + "</ul>"
    if atender:
        return f'<div class="aviso"><p><b>Algo necesita atención.</b> Pídele a Claude que lo revise. El sitio sigue en línea con la última copia buena de cada dato.</p>{lista(atender)}<p><a href="{github.REPOSITORIO}/issues">El aviso en GitHub</a></p></div>'
    if (carta.hoy() - dt.date.fromisoformat(_guardado()["datos"])).days > TARDE:
        return '<p class="aviso"><b>Algo necesita atención.</b> El trabajo diario dejó de correr. Pídele a Claude que lo revise.</p>'
    return "<p>Nada necesita tu atención.</p>" + (f'<details><summary>Lo que falló hace poco y quizá se arregle solo</summary>{lista(mirar)}<p class="ayuda">Si dura {avisos.DURA} días, te llega un aviso.</p></details>' if mirar else "")


def pagina(panel):
    filas = "".join(f"<tr><td>{escape(a)}<small>{escape(b)}</small></td><td>{escape(mayus(c))}</td></tr>" for a, b, c in corre_solo())
    return sitio.marco("/autor", "La mesa del autor", "Desde aquí José Bustamante aprueba el boletín y escribe en su cuaderno.", f'''<h1>La mesa del autor</h1>
<p class="entrada">Aquí José Bustamante aprueba el boletín y escribe en su cuaderno. Lo demás se actualiza solo, y abajo dice en qué va.</p>
<section id="por-aprobar"><h2 class="rotulo">El boletín</h2><div class="mesa-boletin" aria-live="polite"><noscript><p class="aviso">Para aprobar una edición hace falta JavaScript.</p></noscript></div>
<p class="ayuda">Solo entra el autor. La clave se pone una vez en Vercel y se escribe una vez en cada dispositivo. <a href="{PASOS}">Cómo se pone</a></p></section>
<section><h2 class="rotulo">El cuaderno</h2><p>Lees un dato, escribes qué concluyes y apuestas a lo que sigue.</p><p class="acciones"><a class="boton" href="/cuaderno/escribir?autor=1">Escribir la lectura de hoy</a> <a href="/cuaderno">Lo que ya está publicado</a></p></section>
<section><h2 class="rotulo">Lo que corre solo</h2>{atencion()}<table class="texto-tabla fuentes"><tbody>{filas}</tbody></table></section>''',
                       panel, hojas=["boletin", "cuaderno", "datos"], guion="autor", indexa=False)
