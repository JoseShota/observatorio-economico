"""El sitio con la última copia guardada y sin consultar a nadie, para que lo recorra tests/pantallas.cjs.

    python -m uvicorn tests.pantallas:app --port 8123
"""
import json

from app import panel, revisiones
from app.main import app  # noqa: F401  la sirve uvicorn

panel._panel = json.loads(revisiones.SEMILLA.read_text())
panel.vencido = lambda: False
