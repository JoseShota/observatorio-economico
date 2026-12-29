"""Comprueba las claves configuradas sin mostrarlas: python -m app.claves"""
import os

import httpx

from app import fuentes as f, pronosticos

SERIES_BANXICO = ["SF61745", "SF43718", "SF60633", "SF43707", "SE27803"]


def _banxico():
    r = httpx.get("https://www.banxico.org.mx/SieAPIRest/service/v1/series/" + ",".join(SERIES_BANXICO),
                  headers={"Bmx-Token": os.environ["BANXICO_TOKEN"]}, timeout=30)
    r.raise_for_status()
    return "; ".join(f"{x['idSerie']} = {x['titulo']}" for x in r.json()["bmx"]["series"])


def _cuaderno():
    r = httpx.get(pronosticos.REPOSITORIO.replace("https://github.com/", "https://api.github.com/repos/"), headers={"Authorization": f"Bearer {os.environ['CUADERNO_GITHUB'].strip()}"}, timeout=30)
    r.raise_for_status()
    return f"alcanza {r.json()['full_name']}" + ("" if len(os.environ.get("CUADERNO_CLAVE", "").strip()) >= 16 else "; falta CUADERNO_CLAVE, de 16 letras o más")


PRUEBAS = {
    "BANXICO_TOKEN": _banxico,
    "INEGI_TOKEN": lambda: "población total: " + str(list(f.inegi_api("1002000001", "BISE").items())[-1]),
    "BLS_KEY": lambda: "desempleo de EUA: " + str(list(f.bls("LNS14000000").items())[-1]),
    "BEA_KEY": lambda: "PIB real de EUA: " + str(list(f.bea_pib().items())[-1]),
    "EIA_KEY": lambda: "petróleo WTI: " + str(list(f.eia_wti().items())[-1]),
    "CUADERNO_GITHUB": _cuaderno,
}

if __name__ == "__main__":
    for nombre, prueba in PRUEBAS.items():
        if not os.environ.get(nombre):
            print(f"–  {nombre}: sin configurar")
            continue
        try:
            print(f"OK {nombre}: {prueba()}")
        except Exception as e:
            print(f"X  {nombre}: no funcionó ({type(e).__name__})")
