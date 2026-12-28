import numpy as np
import pytest

from lab.inflacion import bosque, bvar


@pytest.fixture
def ligeros(monkeypatch):
    """El bosque y el VAR bayesiano tardan minutos en recorrer todo el historial. Donde se prueba el sello y no los modelos, se cambian por versiones
    simples que usan los mismos datos. Los de verdad se prueban en test_factores_bosque_bvar.py y en test_los_resultados_publicados_se_repiten."""
    def paseo(y):
        return np.vstack([np.diff(y, axis=0).mean(0), np.eye(y.shape[1]), np.zeros((y.shape[1] * (bvar.REZAGOS - 1), y.shape[1]))]), None
    monkeypatch.setattr(bosque, "bosque", lambda x, y, nuevo: float(y.mean() + nuevo.mean()))
    monkeypatch.setattr(bvar, "estima", paseo)
    for f in (bosque._pronostica, bvar._pronostica):
        f.cache_clear()
    yield
    for f in (bosque._pronostica, bvar._pronostica):
        f.cache_clear()
