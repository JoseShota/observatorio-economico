"""El boletín por correo. La lista vive en Buttondown, no aquí: el formulario le manda la dirección directo a él y este servidor nunca la ve.

    forma()                    el formulario con su aviso corto; vacío mientras falte algo de lo que pide la ley
    prepara(asunto, texto)     al aprobar una edición, deja su correo como borrador en Buttondown. Enviarlo es siempre decisión del autor

Pedir un correo obliga a decir quién lo pide, su domicilio y para qué (artículos 15 y 16 de la Ley Federal de Protección de Datos Personales en Posesión de
los Particulares). Esos dos datos son del autor y van en variables de entorno, no en el repositorio, que es público. docs/autor.md dice cómo se ponen.
"""
import os
from html import escape

import httpx

LISTA, API, BORRADORES = "https://buttondown.com/api/emails/embed-subscribe/", "https://api.buttondown.com/v1/emails", "https://buttondown.com/emails"


def _lee(variable, defecto=""):
    return os.environ.get(variable, "").strip() or defecto


def responsable():
    """Dónde encontrar al responsable de la lista, o None si falta algún dato: sin ellos no se piden correos."""
    x = dict(domicilio=_lee("AVISO_DOMICILIO"), correo=_lee("AVISO_CORREO"))
    return x if all(x.values()) else None


def forma():
    x = responsable()
    if not x:
        return ""
    return f'''<section class="par" id="suscribe"><div><h2>Recíbelo por correo</h2></div><div><form class="suscripcion" action="{LISTA}{escape(_lee("BUTTONDOWN_USUARIO", "ofertaymirada"))}" method="post">
<label for="correo">Tu correo</label><div><input type="email" id="correo" name="email" required autocomplete="email"><input type="hidden" name="embed" value="1"><button class="boton">Suscribirme</button></div></form>
<p>Sale una vez al mes. Después de suscribirte te llega un mensaje para confirmar.</p>
<p class="ayuda">José Bustamante, con domicilio en {escape(x["domicilio"])}, usa tu correo solo para mandarte el boletín. Cada envío trae un enlace para darte de baja. <a href="/privacidad">Aviso de privacidad</a></p></div></section>'''


def prepara(asunto, texto):
    """El enlace a los borradores si quedó guardado, "" si Buttondown no lo aceptó y None si no hay clave. Nunca detiene la publicación, que para entonces ya se hizo."""
    clave = _lee("BUTTONDOWN_API_KEY")
    if not clave:
        return None
    try:
        r = httpx.post(API, json=dict(subject=asunto, body="<!-- buttondown-editor-mode: plaintext -->" + texto, status="draft"), headers={"Authorization": f"Token {clave}"}, timeout=10)
    except httpx.HTTPError:
        return ""
    return BORRADORES if r.is_success else ""
