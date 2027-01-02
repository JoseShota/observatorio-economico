"""El cambio mensual del IGAE, en su primera cifra, antes de que salga. La especificación y sus razones están en README.md; se fijó antes de ver resultados.

Cada modelo recibe la primera cifra de cada dato (datos/boletines.json) y solo lo que ya había salido en su fecha. El mismo método se usa después de cada dato
nuevo, y de ahí sale cuánto movió el pronóstico cada uno.
"""
import datetime as dt, math, statistics

import numpy as np

from app import transforma as t
from lab.variables.pib import atipicos

MESES, MINIMO = 120, 60
CASTIGOS = (1, 3, 10, 30, 100, 300, 1000)
PRIMERA = "2019-01"  # antes no hay cinco años de boletines
ATRAS = {"igae_previo": "igae", "industria_previa": "industria"}  # datos del mes anterior
PIEZAS = ("mayoreo", "menudeo", "servicios")
DEL_MES = ("eua", "exportaciones", "industria", *PIEZAS)
TODOS = (*ATRAS, *DEL_MES)
# En el orden en que salen. Lo que sale junto se cuenta junto.
PASOS = {"previo": tuple(ATRAS), "eua": ("eua",), "exportaciones": ("exportaciones",), "industria": ("industria",), "comercio": PIEZAS}


# ---------------------------------------------------------------- los datos de un pronóstico
def _valor(d, columna, mes):
    return d["x"][ATRAS[columna]].get(t.corre(mes, 1)) if columna in ATRAS else d["x"][columna].get(mes)


def matriz(d, columnas, objetivo="igae"):
    """Los últimos diez años de un dato y los que lo explican. Un mes entra si ya se conocían todos sus datos, los use o no esta ecuación, y si ninguno de los que usa es extremo."""
    meses = [m for m in (t.corre(d["mes"], i) for i in range(MESES, 0, -1)) if m in d["x"]["igae"] and all(_valor(d, c, m) is not None for c in TODOS)]
    if len(meses) < MINIMO:
        return None
    m = np.array([[d["x"][objetivo][p], *(_valor(d, c, p) for c in columnas)] for p in meses])
    m = m[~atipicos(m)]
    return m[:, 0], m[:, 1:]


def minimos(y, x, nuevo):
    """Mínimos cuadrados con constante, y su valor para un mes nuevo."""
    b = np.linalg.lstsq(np.column_stack([np.ones(len(y)), x]), y, rcond=None)[0]
    return float(b[0] + np.dot(b[1:], nuevo))


def sabe(d):
    """Qué datos del mes ya salieron. `solo` los limita, para repetir el pronóstico con menos."""
    return [c for c in TODOS if c in d.get("solo", TODOS) and _valor(d, c, d["mes"]) is not None]


# ---------------------------------------------------------------- los modelos
def _regla(d):
    v = [d["x"]["igae"][m] for m in (t.corre(d["mes"], i) for i in range(1, MESES + 1)) if m in d["x"]["igae"]]
    return statistics.median(v) if len(v) >= MINIMO else None


def _puente(d):
    ya = sabe(d)
    piezas = ["industria", *(c for c in PIEZAS if c in ya)]
    m = matriz(d, piezas)
    if m is None:
        return None
    nuevo = {c: _valor(d, c, d["mes"]) for c in ya}
    if "industria" not in ya:
        antes = [c for c in ("exportaciones", "eua", "industria_previa") if c in ya]
        y, x = matriz(d, antes, "industria")
        nuevo["industria"] = minimos(y, x, [nuevo[c] for c in antes])
    return minimos(*m, [nuevo[c] for c in piezas])


def _factor(d):
    ya = [c for c in sabe(d) if c in DEL_MES]
    m = matriz(d, ya)
    if m is None:
        return None
    y, x = m
    if not ya:
        return float(y.mean())
    centro, ancho = x.mean(axis=0), x.std(axis=0)
    z = (x - centro) / ancho
    peso = np.linalg.eigh(z.T @ z)[1][:, -1]  # el primer componente principal
    nuevo = (np.array([_valor(d, c, d["mes"]) for c in ya]) - centro) / ancho
    return minimos(y, (z @ peso)[:, None], [nuevo @ peso])


def _todos(d):
    ya = sabe(d)
    m = matriz(d, ya)
    if m is None:
        return None
    y, x = m
    if not ya:
        return float(y.mean())
    centro, ancho = x.mean(axis=0), x.std(axis=0)
    z, base = (x - centro) / ancho, y.mean()
    mejor = None
    for k in CASTIGOS:
        a = np.linalg.solve(z.T @ z + k * np.eye(len(ya)), z.T)
        fuera = (y - base - z @ (a @ (y - base))) / (1 - 1 / len(y) - np.einsum("ij,ji->i", z, a))  # el error de cada mes si no hubiera entrado
        e = float((fuera ** 2).mean())
        if mejor is None or e < mejor[0]:
            mejor = e, a @ (y - base)
    return float(base + mejor[1] @ ((np.array([_valor(d, c, d["mes"]) for c in ya]) - centro) / ancho))


def _promedio(d):
    v = [m(d) for m in (_puente, _factor, _todos)]
    return None if None in v else sum(v) / len(v)


def _oportuno(d):
    return d["oportuno"]


NOMBRES = {"igae": "IGAE", "industria": "Actividad industrial", "mayoreo": "Comercio al por mayor", "menudeo": "Comercio al por menor", "servicios": "Servicios", "exportaciones": "Exportaciones", "eua": "Industria de Estados Unidos"}
I, O = tuple(NOMBRES.values()), "Indicador oportuno de INEGI"
MUESTRAS = [dict(id="todo", nombre="Desde 2019", dentro=lambda p: True, sin=("oportuno",)), dict(id="sin_pandemia", nombre="Desde 2019, sin 2020 ni 2021", dentro=lambda p: p[:4] not in ("2020", "2021"), sin=("oportuno",)),
            dict(id="desde_2022", nombre="Desde 2022", dentro=lambda p: p >= "2022"), dict(id="con_inegi", nombre="Solo cuando también lo estimó INEGI", dentro=lambda p: True)]
OBJETIVOS = {"igae_mes": dict(
    tema="igae", nombre="El IGAE del mes, antes de que salga", unidad="% mensual", error="puntos", regla="normal", contra="oportuno", muestras=MUESTRAS, adelante=0, pasos=1, escala=False, ventana=60, minimo=24,
    momentos={"antes": "Un mes antes", "encuesta": "En la víspera"},
    rivales={k: dict(nombre=nombre, calcula=f, usa=usa) for k, nombre, f, usa in (
        ("promedio", "Promedio de los modelos propios", _promedio, I), ("oportuno", O, _oportuno, (O,)), ("normal", "Lo normal: el cambio mediano de diez años", _regla, ("IGAE",)),
        ("puente", "Puente", _puente, I), ("factor", "Factor común", _factor, I[1:]), ("todos", "Todos los datos", _todos, I))})}


# ---------------------------------------------------------------- lo que se sabía
def corte(datos, ronda, momento):
    """El primer día del segundo mes que sigue, o el día anterior a que salga. Si todavía no ha salido, el motor usa el día de hoy."""
    if momento == "antes":
        return f"{t.corre(ronda, -2)}-01"
    salio = datos["boletines"]["igae"].get(ronda)
    return (dt.date.fromisoformat(salio[1]) - dt.timedelta(1)).isoformat() if salio else f"{t.corre(ronda, -2)}-31"


def rondas(datos, momento):
    b, r, m = datos["boletines"], [], PRIMERA
    while corte(datos, m, "antes") <= datos["hoy"]:
        if t.corre(m, 1) in b["igae"] and (momento == "antes" or m in b["industria"]):
            r.append(m)
        m = t.corre(m, -1)
    return r


def visto(datos, ronda, momento, hasta=None):
    hasta = hasta or min(corte(datos, ronda, momento), datos["hoy"])
    x = {s: {p: v[0] for p, v in datos["boletines"][s].items() if v[1] <= hasta} for s in NOMBRES}
    estima = [v for v in datos["boletines"]["oportuno"].get(ronda, []) if v[1] <= hasta]
    return dict(x=x, mes=ronda, conocido=max(x["igae"]), escala=1, oportuno=estima[-1][0] if estima else None,
                insumos={n: (max(x[s]), x[s][max(x[s])]) for s, n in NOMBRES.items()} | {O: (ronda, estima[-1][0] if estima else None)})


def periodo(ronda, o):
    return ronda


def observado(datos, p):
    x = datos["boletines"]["igae"].get(p)
    return x and x[0]


def carpeta(ronda):
    return ronda


def ventanas(datos, panel, hoy):
    """Un mes antes: desde el día 1 hasta la víspera de la industria. En la víspera: solo el día anterior, que anuncia el calendario de INEGI."""
    abiertas, b = [], datos["boletines"]
    m = t.corre(max(b["igae"]), -1)
    dia = lambda nombre: next((x["fecha"] for x in panel["calendario"] or [] if x["fecha"][:7] == t.corre(m, -2) and nombre in x["nombres"]), None)
    sale = dia("Actividad económica (IGAE)")
    if not sale or not corte(datos, m, "antes") <= hoy < sale:
        return []
    if m not in b["industria"]:
        abiertas.append((m, "antes", {"igae_mes": sale}))
    elif hoy == (dt.date.fromisoformat(sale) - dt.timedelta(1)).isoformat():
        abiertas.append((m, "encuesta", {"igae_mes": sale}))
    return abiertas


# ---------------------------------------------------------------- qué dato lo movió
def movio(datos, ronda, momento):
    """El pronóstico oficial después de cada dato, desde la regla simple: [{paso, sale, datos, valor, cambio}]. Los cambios suman la distancia entre los dos."""
    d, antes, usa, r = visto(datos, ronda, momento), None, [], []
    valor = antes = _regla(d)
    r.append(dict(paso="normal", valor=round(valor, 4), cambio=0.0, sale=None, datos={}))
    ya = sabe(d)
    for paso, columnas in PASOS.items():
        nuevas = [c for c in columnas if c in ya]
        if not nuevas:
            continue
        usa += nuevas
        valor = _promedio(d | dict(solo=usa))
        salio = [datos["boletines"][ATRAS.get(c, c)][t.corre(ronda, 1) if c in ATRAS else ronda][1] for c in nuevas]
        comun = {c: statistics.median(list(d["x"][ATRAS.get(c, c)].values())[-MESES:]) for c in nuevas}
        r.append(dict(paso=paso, valor=round(valor, 4), cambio=round(valor - antes, 4), sale=max(salio), datos={c: dict(valor=_valor(d, c, ronda), comun=round(comun[c], 2)) for c in nuevas}))
        antes = valor
    return r


def recorrido(datos):
    """[(mes, qué movió el pronóstico de la víspera, primera cifra)] de todo el historial."""
    return [(m, movio(datos, m, "encuesta"), observado(datos, m)) for m in rondas(datos, "encuesta") if observado(datos, m) is not None]


def resumen_movio(datos):
    """Cuánto mueve cada dato en promedio, cuántas veces fue el que más movió y cuánto falla el pronóstico con lo que se sabía después de él. También, cuánto se
    ha corregido la primera cifra de los meses que ya tienen un año."""
    filas, orden, muestras = recorrido(datos), ("normal", *PASOS), []
    for s in MUESTRAS[:3]:
        f, pasos = [(x, o) for m, x, o in filas if s["dentro"](m)], []
        for i, paso in enumerate(orden):
            movidas = [abs(y["cambio"]) for x, _ in f for y in x if y["paso"] == paso]
            errores = [o - [y for y in x if orden.index(y["paso"]) <= i][-1]["valor"] for x, o in f]
            pasos.append(dict(paso=paso, n=len(movidas), medio=round(sum(movidas) / len(movidas), 4), mayor=sum(max(x[1:], key=lambda y: abs(y["cambio"]))["paso"] == paso for x, _ in f), recm=round(math.sqrt(sum(e * e for e in errores) / len(f)), 4)))
        muestras.append(dict(muestra=s["id"], nombre=s["nombre"], n=len(f), pasos=pasos))
    hoy, primera = t.variacion(datos["mx_igae_indice"], 1), datos["boletines"]["igae"]
    pares = [(v[0], hoy[p]) for p, v in primera.items() if p in hoy and p <= t.corre(datos["hoy"][:7], 14)]
    return dict(muestras=muestras, correccion=dict(n=len(pares), mediana=round(statistics.median(abs(a - b) for a, b in pares), 4), signo=sum(round(a, 1) * round(b, 1) < 0 for a, b in pares)))


def en_csv(datos):
    """Mes por mes: la regla simple, lo que movió cada dato y el pronóstico al que se llegó. Vacío si ese dato no salió a tiempo."""
    filas = ["periodo,normal," + ",".join(PASOS) + ",pronostico,observado"]
    for m, x, o in recorrido(datos):
        d = {y["paso"]: y["cambio"] for y in x}
        filas.append(",".join(map(str, [m, x[0]["valor"], *(d.get(k, "") for k in PASOS), x[-1]["valor"], o])))
    return "\n".join(filas) + "\n"
