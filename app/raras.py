"""Lo que casi no se ve: qué series están en su punto más alto o más bajo de diez años. Se revisan todas cada día, sean del tema que sean.

Las condiciones, sus motivos y cuántas es común que haya están en docs/carta.md. Cada cifra lleva su ancla y `carta.valor` la vuelve a leer por otro camino.
"""
from app import dibujo, fichas, transforma as t

N = "\u00a0"
MINIMO = 40  # datos en diez años, es decir, todos los trimestres: con menos, ser el más alto no es raro
FUERA = {"mx_salario_nominal", "mx_salario_real",  # el salto de 2021 y 2022 sigue sin explicación
         "mx_igae_indice", "mx_imss_puestos", "mx_minimo"}  # su cambio en un año ya es otra serie: mx_igae, mx_imss y mx_minimo_real
COMUN = (4, 9)  # de 2012 a 2026, la mitad de los meses tuvo entre cuatro y nueve; una prueba lo vuelve a contar
A_LA_VISTA = 4
# La unidad dentro de una oración. Una cifra que no sea la del dato no cabe aquí, porque no tendría de dónde volver a leerse.
UNIDAD = {"% anual": "", "%": "", "% mensual": "", "% de la PEA": "", "% de la fuerza laboral": "", "% de los ocupados": "", "% de 15 años y más": "", "% del total, 12 meses": "", "% del PIB, 12 meses": " del PIB", "% del PIB": " del PIB", "puntos porcentuales": " puntos", "puntos": " puntos",
          "índice, 100 = tendencia": " puntos", "índice, 1990 = 100": " puntos", "pesos por dólar": " pesos", "dólares por barril": " dólares por barril", "millones de dólares": " millones de dólares",
          "miles de millones de dólares, 12 meses": " mil millones de dólares", "% del valor": "", "índice, 100 = 1996 a 2016": " puntos", "índice, 100 = 1 de cada 100 notas": " puntos",
          "índice, 100 = 1985 a 2019": " puntos", "puntos de crecimiento en un año": " puntos"}


def mide(id, d):
    """Lo que se compara: el dato o, si casi siempre crece, su cambio en un año."""
    return t.aplica(d, "variacion_anual") if id in fichas.CRECEN else d


def decimales(s):
    from app import renglones  # usa la Carta, y la Carta usa este módulo
    return 1 if s["id"] in fichas.CRECEN else renglones.dec(s)


def compara(s):
    """¿Tiene historia para decir que algo es raro?"""
    return s["id"] not in FUERA and len(s["datos"]) > 1 and len(dibujo.ventana(list(mide(s["id"], dict(s["datos"])).items()) or [["0000", 0]])) >= MINIMO and not any(a.startswith("atrasada") for a in s["avisos"])


def extremo(d, dec):
    """(sube, desde cuándo) si el último dato es el más alto o el más bajo de diez años, o None. `desde` es la última vez que estuvo igual o más lejos, y None si nunca lo estuvo.
    Los periodos seguidos con la misma cifra cuentan como uno: una tasa se queda meses en el mismo lugar."""
    v = {p: round(x, dec) for p, x in d.items()}
    *antes, p = v
    while antes and v[antes[-1]] == v[p]:
        antes.pop()
    diez = [v[q] for q, _ in dibujo.ventana([[q, 0] for q in v]) if antes and q <= antes[-1]]
    for sube in (True, False):
        if diez and all(y < v[p] if sube else y > v[p] for y in diez):
            return sube, next((q for q in reversed(antes) if (v[q] >= v[p] if sube else v[q] <= v[p])), None)


def _articulo(texto):
    """«en octubre», pero «en el tercer trimestre» y «en la primera quincena»."""
    return ("el " if texto.startswith(("primer ", "segundo ", "tercer ", "cuarto ")) else "la " if "quincena" in texto else "") + texto


def _quien(s):
    """Con qué nombre empieza la oración."""
    texto = fichas.FICHAS[s["id"]]["texto"].replace(" a 28 días", "")  # el plazo es un número que no es una cifra
    return texto + " de cuatro trimestres" * s["unidad"].startswith("miles de millones de dólares, 12")


def frase(s, p, v, sube, desde, en):
    """Una oración con el dato, su periodo y desde cuándo no estaba así."""
    id, dec, texto, cuando = s["id"], decimales(s), _quien(s), _articulo(en(p))
    sigue = len({round(x, dec) for x in list(mide(id, dict(s["datos"])).values())[-2:]}) == 1
    varias, cambio = texto.startswith(("las ", "los ")), id in fichas.CRECEN or s["unidad"] == "% anual" and s["tema"] != "precios"
    ancla, cifra = f"{id}@{p}{'/variacion_anual' if id in fichas.CRECEN else ''}", lambda y, u: f"{y:,.{dec}f}{u}".replace("-", "−")
    if id == "us_nomina":
        que = f"{'sumó' if v > 0 else 'perdió'} [{cifra(abs(v), '')}]({'' if v > 0 else 'menos '}{ancla}) mil puestos en {cuando}"
    elif cambio:
        que = f"{('crecieron' if varias else 'creció') if v > 0 else 'cayeron' if varias else 'cayó'} [{cifra(abs(v), f'{N}%')}]({'' if v > 0 else 'menos '}{ancla}) en un año en {cuando}" if round(v, dec) else f"no {'cambiaron' if varias else 'cambió'} en un año en {cuando}"
    else:
        va = ("siguen en" if varias else "sigue en") if sigue else ("llegaron a" if varias else "llegó a") if sube else "bajaron a" if varias else "bajó a"
        que = f"{va} [{cifra(v, f'{N}%' if s['unidad'].startswith('%') else '')}]({ancla}){UNIDAD[s['unidad']]} en {cuando}"
    cual = "alto" if sube else "bajo"
    lo = ("lo más" if sube == (v >= 0) else "lo menos") if cambio or id == "us_nomina" else f"lo más {cual}"  # «cayó 23 %, lo más desde…»
    ancla = f"(record {cual} {id}@{p})"
    cola = f"desde {_articulo(t.periodo(desde)).replace(t.periodo(desde), f'[{t.periodo(desde)}]{ancla}')}" if desde else f"desde al menos [{next(iter(mide(id, dict(s['datos']))))[:4]}]{ancla}"
    return f"{dibujo.mayus(texto)} {que}, {lo} {cola}."


def busca(S, en, ya=()):
    """Las series que están en un extremo de diez años: primero la que lleva más tiempo sin estar así. `a_la_vista` marca una por grupo de su tema. `ya`, las que la Carta dice en otra parte."""
    from app import temas
    grupo = {i: n for x in temas.TEMAS for n, (_, ids) in enumerate(x.grupos, 100 * temas.TEMAS.index(x)) for i in ids}
    hay, L = [s for s in S if compara(s)], []
    for s in hay:
        d = mide(s["id"], dict(s["datos"]))
        x, p = extremo(d, decimales(s)), list(d)[-1]
        if x and s["id"] not in ya:
            L.append((-(dibujo.pos(p) - dibujo.pos(x[1]) if x[1] else 999), -dibujo.pos(p), len(L), dict(tipo="dato", serie=s["id"], sube=x[0], quien=dibujo.mayus(_quien(s)), texto=frase(s, p, d[p], *x, en))))
    filas, vistos = [f for *_, f in sorted(L, key=lambda f: f[:3])], set()
    for f in filas:
        f["a_la_vista"] = grupo[f["serie"]] not in vistos and len(vistos) < A_LA_VISTA
        vistos.add(grupo[f["serie"]])
    return dict(comparadas=len(hay), comun=list(COMUN), series=filas)


def otras(n):
    from app import temas
    return "la otra" if n == 1 else f"las otras {temas.cuantos(n)}"


def titulo(n):
    from app import temas
    return "Una serie está en su punto más alto o más bajo de diez años" if n == 1 else f"{dibujo.mayus(temas.cuantos(n)) if n <= 20 else 'Más de veinte'} series están en su punto más alto o más bajo de diez años"
