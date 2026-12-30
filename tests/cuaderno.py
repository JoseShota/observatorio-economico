"""El sitio de tests/pantallas.py con un GitHub de mentira, para que tests/cuaderno.cjs pruebe a publicar sin tocar el repositorio.

    CUADERNO_CLAVE=... CUADERNO_GITHUB=... python -m uvicorn tests.cuaderno:app --port 8125     # sin las variables, como si no hubiera claves
"""
from app import github, lecturas
from tests.github_falso import GitHub, borrador
from tests.pantallas import app

PRINCIPAL = {f"lecturas/{a.name}": a.read_text() for a in lecturas.CARPETA.glob("*.md") if a.stem < "2026-12-28"}  # la de hoy no está
mentira = GitHub(PRINCIPAL, {7: dict(rama="claude/boletin", archivos=borrador())})
github.pide, lecturas.existe = mentira.pide, lambda fecha: f"lecturas/{fecha}.md" in PRINCIPAL


@app.get("/prueba/guardado/{ruta:path}")
def guardado(ruta: str):
    return dict(texto=PRINCIPAL.get(ruta))


app.router.routes.insert(0, app.router.routes.pop())  # antes que los archivos de web/, que responden a todo lo demás
