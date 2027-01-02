"""Arma el panel, lo valida y lo renueva cuando vence.

Una página sale al instante con la última copia y, si tiene más de diez minutos, pide /api/estado, que rearma el panel; si salió
un dato nuevo, lo avisa (web/js/marco.js). La API y el conector sí esperan el panel nuevo. Al arrancar, la copia es la de
web/datos/panel.json. Sirve igual en un servidor permanente que en Vercel.
"""
import datetime as dt, json, os, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from app import catalogo as c, decisiones, fichas, fuentes as f, revisiones, transforma as t

RAIZ = Path(__file__).parent.parent
SEMILLA = revisiones.SEMILLA
VENCE = int(os.environ.get("SEGUNDOS_VIGENCIA", 600))
INICIO = {"A": "1990", "T": "2000", "M": "2000", "Q": "2000"}
ATRASO = {"Q": 45, "M": 130, "T": 230, "A": 1500}  # días sin dato nuevo antes de avisar

_panel = json.loads(SEMILLA.read_text()) if SEMILLA.exists() else dict(series=[], estado={})
_falla = 0.0
_obra = threading.Lock()


def _fin(periodo, frec):
    mes = 12 if frec == "A" else int(periodo[-1]) * 3 if frec == "T" else int(periodo[5:7])
    return dt.date(int(periodo[:4]), mes, 15 if periodo.endswith("q1") else 28)


def valida(serie):
    """Avisos de calidad. No ocultan la serie: se muestran junto a ella."""
    avisos, datos = [], dict(serie["datos"])
    if not datos:
        return ["sin datos"]
    ultimo = list(datos)[-1]
    if (dt.date.today() - _fin(ultimo, serie["frec"])).days > ATRASO[serie["frec"]]:
        avisos.append(f"atrasada: el último dato es de {t.periodo(ultimo)}")
    if serie["frec"] != "A":
        huecos = [p for p in list(datos)[1:] if t.corre(p, 1) not in datos]
        if huecos:
            avisos.append("faltan datos antes de " + ", ".join(t.periodo(p) for p in huecos[-3:]))
    if serie["unidad"] in ("%", "% anual") and any(abs(v) > 100 for v in datos.values()):
        avisos.append("valores fuera de un rango razonable")
    return avisos


def _lee(s):
    """Primer origen que responda: (datos, origen, fallas)."""
    fallas = []
    for o in s["origenes"]:
        try:
            return o["leer"](), o, fallas
        except f.SinClave:
            continue
        except Exception as e:
            fallas.append(f"{s['id']} en {o['fuente']}: {type(e).__name__}: {e}")
    return None, None, fallas


def _diaria(lectores):
    for leer in lectores:
        try:
            fecha, valor = list(leer().items())[-1]
            return dict(fecha=fecha, valor=round(valor, 4))
        except Exception:
            continue


def _calendario():
    """Lo que publica INEGI y los días en que deciden Banxico y la Fed."""
    hoy, dias = dt.date.today().isoformat(), {}
    for fecha, nemonicos in f.inegi_calendario():
        dias.setdefault(fecha, []).extend(n for clave, n in c.CALENDARIO if any(x.startswith(clave) for x in nemonicos))
    for x in decisiones.guardado()["proximas"]:
        dias.setdefault(x["fecha"], []).append(x["nombre"])
    return [dict(fecha=k, nombres=v) for k, v in sorted(dias.items()) if k > hoy and v][:12]


def construye():
    simples = [s for s in c.SERIES if s["id"] not in c.DERIVADAS]
    with ThreadPoolExecutor(8) as hilos:
        diarios = {k: hilos.submit(_diaria, v) for k, v in c.DIARIAS.items()}
        aparte = {k: hilos.submit(v) for k, v in dict(calendario=_calendario, expectativas=c.expectativas, estados=c.estados, sectores=c.sectores, demanda=c.demanda, curva=c.curva,
                                                      decisiones=lambda: decisiones.junta(f.banxico_anuncios())[-8:]).items()}
        hilos.submit(f.bis_tasa, "CN")  # medio millón de filas que usa la comparación entre países: que se vayan leyendo
        leidas = dict(zip([s["id"] for s in simples], hilos.map(_lee, simples)))
        diarios = {k: v.result() for k, v in diarios.items() if v.result()}
    crudos = {k: v[0] for k, v in leidas.items() if v[0] is not None}
    fallas, series = [x for v in leidas.values() for x in v[2]], []
    previas = {x["id"]: x for x in _panel["series"]}
    for s in c.SERIES:
        if s["id"] in c.DERIVADAS:
            origen = s["origenes"][0]
            try:
                datos = c.DERIVADAS[s["id"]](crudos)
            except KeyError as e:
                if not leidas.get(e.args[0], (0, 0, 1))[2]:  # si solo falta una clave no es una falla
                    continue
                fallas.append(f"{s['id']}: falta {e}")
                datos = None
        else:
            datos, origen, _ = leidas[s["id"]]
        if datos is None:
            if s["id"] in previas:  # la fuente falló: se conserva la última copia, con aviso
                aviso = "la fuente no respondió, se muestra la última copia"
                series.append(previas[s["id"]] | dict(avisos=[a for a in previas[s["id"]]["avisos"] if a != aviso] + [aviso]))
            continue
        fila = {k: s[k] for k in ("id", "tema", "nombre", "unidad", "frec", "pais", "dec", "mide", "lee", "ojo")} | fichas.FICHAS[s["id"]] | dict(clase=fichas.clase(s["id"]))
        fila.update(directa=origen["directa"], fuente=origen["etiqueta"], clave=origen["clave"], url=origen["url"],
                    datos=[[p, round(v, 4)] for p, v in datos.items() if p[:4] >= INICIO[s["frec"]]])
        if s["nem"]:
            fila["publicado"] = f.inegi_publicado(s["nem"])
        fila["avisos"] = valida(fila)
        series.append(fila)
    extras = {}
    for nombre, hace in dict(comparacion=lambda: c.comparacion({s["id"]: s for s in series}), **{k: v.result for k, v in aparte.items()}).items():
        try:
            extras[nombre] = hace()
        except Exception as e:
            extras[nombre] = _panel.get(nombre)
            fallas.append(f"{nombre}: {type(e).__name__}: {e}")
    encuestas = json.loads((RAIZ / "datos" / "microdatos.json").read_text())["enigh"]
    anio = max(encuestas)
    pendientes = [dict(id=s["id"], nombre=s["nombre"], fuente=s["origenes"][0]["etiqueta"]) for s in c.SERIES if s["id"] not in {x["id"] for x in series}]
    return dict(series=series, **extras, diarios=diarios, pendientes=pendientes,
                deciles=dict(anio=anio, valores=[round(x) for x in encuestas[anio]["deciles"]], promedio=round(encuestas[anio]["promedio"])),
                revisiones=revisiones.ultimas(60), notas=json.loads((RAIZ / "datos" / "notas.json").read_text()),
                estado=dict(actualizado=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), fuentes=f.estado(), fallas=fallas))


def vencido():
    hecho = _panel["estado"].get("actualizado")
    return not hecho or (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(hecho)).total_seconds() > VENCE


def panel():
    """Panel vigente. Si venció, una petición lo rearma y las demás esperan ese resultado.
    Tras una falla completa se entrega el anterior y no se vuelve a intentar durante un minuto."""
    global _panel, _falla
    if vencido():
        with _obra:
            if vencido() and time.time() - _falla > 60:
                try:
                    nuevo = construye()
                    if len(nuevo["series"]) < len(_panel["series"]) * 0.8:  # no cambiar un panel completo por uno roto
                        raise RuntimeError("; ".join(nuevo["estado"]["fallas"][:5]))
                    _panel = nuevo
                except Exception as e:
                    _falla = time.time()
                    _panel["estado"]["fallas"] = [f"{type(e).__name__}: {e}"]
    return _panel


def copia():
    """El panel como está, sin esperar a las fuentes. Para lo que no puede tardar: una página o la imagen que pide una red social."""
    return _panel


def guarda():
    """Arma el panel aquí mismo y lo deja como copia inicial de la página."""
    p = construye()
    revisiones.escribe(p)
    return p


if __name__ == "__main__":
    p = guarda()
    for s in p["series"]:
        print(f"{s['id']:24s}{len(s['datos']):5d}  {s['datos'][-1][0]:11s}{s['datos'][-1][1]:>12}  {'*' if s['directa'] else ' '} {s['fuente'][:36]:37s}{'; '.join(s['avisos'])}")
    print("directas:", sum(s["directa"] is True for s in p["series"]), "de", len(p["series"]), "| pendientes:", [x["id"] for x in p["pendientes"]])
    print("diarios:", p["diarios"]); print("fallas:", p["estado"]["fallas"])
    print("calendario:", p["calendario"][:4])
    for r in p["comparacion"]:
        print(r["pais"], {k: (v and (v["periodo"], v["valor"], v["fuente"])) for k, v in r.items() if k != "pais"})
