"""El sitio de tests/pantallas.py con un GitHub de mentira, para que tests/cuaderno.cjs pruebe a publicar sin tocar el repositorio.

    CUADERNO_CLAVE=... CUADERNO_GITHUB=... python -m uvicorn tests.cuaderno:app --port 8125     # sin las variables, como si no hubiera claves
"""
import base64

from app import lecturas
from tests.pantallas import app

GUARDADO = {a.stem: a.read_text() for a in lecturas.CARPETA.glob("*.md") if a.stem < "2026-12-28"}  # la de hoy no está


def _github(metodo, fecha, **cuerpo):
    if metodo == "GET":
        return dict(content=base64.b64encode(GUARDADO[fecha].encode()).decode(), sha=str(hash(GUARDADO[fecha])))
    if fecha in GUARDADO and cuerpo.get("sha") != str(hash(GUARDADO[fecha])):
        raise lecturas.NoSePudo("Ya hay una lectura guardada con esta fecha.")
    GUARDADO[fecha] = base64.b64decode(cuerpo["content"]).decode()
    return dict(commit=dict(html_url=f"https://github.com/ejemplo/commit/{fecha}"))


lecturas._github, lecturas.existe = _github, lambda fecha: fecha in GUARDADO


@app.get("/prueba/guardado/{fecha}")
def guardado(fecha: str):
    return dict(texto=GUARDADO.get(fecha))


app.router.routes.insert(0, app.router.routes.pop())  # antes que los archivos de web/, que responden a todo lo demás
