"""Lo que el sitio lee y guarda en su propio repositorio cuando lo pide el autor: sus lecturas (app/lecturas.py) y el boletín que aprueba (app/borrador.py).

Usa la clave `CUADERNO_GITHUB`, que solo alcanza este repositorio y solo puede leer y escribir su contenido. docs/autor.md dice cómo se hace.
"""
import base64, datetime as dt, os

import httpx

from app import transforma as t

REPOSITORIO = "https://github.com/JoseShota/observatorio-economico"
API = REPOSITORIO.replace("https://github.com/", "https://api.github.com/repos/")
RAMA = "main"
QUEDAN = 30  # días antes de que venza la clave en que se empieza a avisar


class NoSePudo(Exception):
    """GitHub no aceptó lo que se pidió. El mensaje es para el autor; `estado` es el número con que contestó GitHub, o None si no contestó."""
    def __init__(self, mensaje, estado=None):
        super().__init__(mensaje)
        self.estado = estado


def _contesta(metodo, ruta, dice=None, params=None, **cuerpo):
    try:
        r = httpx.request(metodo, f"{API}/{ruta}", params=params, json=cuerpo or None, timeout=20,
                          headers={"Authorization": f"Bearer {os.environ['CUADERNO_GITHUB'].strip()}", "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"})
    except httpx.HTTPError:
        raise NoSePudo("GitHub no respondió. Tu texto sigue en este dispositivo; inténtalo en un minuto.")
    if r.is_error:
        comunes = dict.fromkeys((401, 403), "GitHub no aceptó la clave del sitio: venció o no tiene permiso para escribir en el repositorio.") | {404: "La clave del sitio no alcanza a ver el repositorio."}
        raise NoSePudo((comunes | (dice or {})).get(r.status_code, f"GitHub contestó con un error ({r.status_code}). Inténtalo en un minuto."), r.status_code)
    return r


def pide(metodo, ruta, dice=None, params=None, **cuerpo):
    """La respuesta de GitHub a `ruta`, que va después del nombre del repositorio. `dice` cambia el mensaje de un error: {404: "…"}."""
    r = _contesta(metodo, ruta, dice, params, **cuerpo)
    return {} if r.status_code == 204 else r.json()  # 204: lanzar un trabajo no devuelve nada


def aviso_de_la_clave(hoy):
    """Qué le pasa a la clave del sitio, o None si sirve y le queda más de un mes. GitHub dice en cada respuesta cuándo vence."""
    if not os.environ.get("CUADERNO_GITHUB"):
        return None
    try:
        vence = _contesta("GET", f"branches/{RAMA}").headers.get("github-authentication-token-expiration")
    except NoSePudo as x:
        return f"La clave de GitHub del sitio ya no sirve ({x.estado}), así que no se puede publicar desde /autor" if x.estado in (401, 403, 404) else None
    if not vence or (dt.date.fromisoformat(vence[:10]) - hoy).days > QUEDAN:
        return None
    return f"La clave de GitHub del sitio vence el {t.periodo(vence[:10])}. Se renueva con los pasos de {REPOSITORIO}/blob/main/docs/autor.md"


def lee(ruta, rama=RAMA, dice=None):
    """(texto, versión) de un archivo. La versión se le devuelve a GitHub al guardar, para no pisar un cambio que no se vio."""
    x = pide("GET", f"contents/{ruta}", dice, dict(ref=rama))
    return base64.b64decode(x["content"]).decode(), x["sha"]


def guarda(ruta, texto, mensaje, rama=RAMA, version=None, dice=None):
    """Guarda un archivo y devuelve el commit. Sin `version` solo puede ser nuevo: GitHub rechaza el cambio si ya existe."""
    return pide("PUT", f"contents/{ruta}", dice, message=mensaje, branch=rama, content=base64.b64encode(texto.encode()).decode(), **(dict(sha=version) if version else {}))["commit"]
