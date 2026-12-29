"""El camino de la inflación: a dónde llega si los precios suben a un ritmo dado, qué meses salen de la cuenta y qué ritmo pide cada meta.

Es una cuenta y no un pronóstico: el ritmo lo pone quien mira la página. La cuenta va por quincenas, con el INPC de INEGI:

    alza de una quincena = lo que esa quincena del año ha subido en promedio en diez años + (ritmo elegido - promedio de diez años) / 24

Así diciembre sube más que mayo, como siempre, y las 24 quincenas juntas dan el ritmo elegido. Los umbrales de los títulos están en docs/herramientas.md.
"""
import math
from html import escape

from app import canasta, controles, decisiones, dibujo, indice, sitio, transforma as t
from app.dibujo import mayus, num, pos

RUTA, NOMBRE, PREGUNTA = "/camino", "El camino de la inflación", "¿Cuándo regresa la inflación a la meta?"
N = "\u00a0"
RANGO, META = (2, 4), 3
ANIOS, ADELANTE = 10, 36  # años con los que se mide la costumbre de cada quincena, y quincenas que se proyectan
# Productos que un gobierno, una cosecha o un mercado mueven de golpe. Se elige uno y cuánto cambia; su peso en el gasto es el de hoy.
GOLPES = {"214": "La gasolina regular", "144": "La electricidad", "145": "El gas LP", "014": "La tortilla", "070": "El jitomate", "022": "El pollo", "018": "La carne de res",
          "031": "El huevo", "224": "El transporte colectivo", "138": "La renta", "265": "La comida en fondas"}


# ---------------------------------------------------------------- la cuenta
def costumbre(q, anios=ANIOS):
    """Cuánto sube cada quincena del año, en logaritmos y en promedio de los últimos años. La clave es mes y quincena: 12-q1."""
    g = {}
    for p in sorted(q)[-24 * anios:]:
        g.setdefault(p[5:], []).append(math.log(q[p] / q[t.corre(p, 1)]))
    return {k: sum(v) / len(v) for k, v in g.items()}


def proyecta(q, ritmo, n=ADELANTE, golpe=0.0):
    """El índice, con `n` quincenas más al ritmo elegido (% anual). `golpe` es un cambio de una sola vez en la primera, en %."""
    k = costumbre(q)
    ajuste = (math.log(1 + ritmo / 100) - sum(k.values())) / 24
    d, p = dict(q), max(q)
    for i in range(n):
        s = t.corre(p, -1)
        d[s] = d[p] * math.exp(k[s[5:]] + ajuste) * (1 + golpe / 100 if not i else 1)
        p = s
    return d


def ritmo_normal(q, anios=ANIOS):
    P = sorted(q)
    return ((q[P[-1]] / q[P[-1 - 24 * anios]]) ** (1 / anios) - 1) * 100


def pide(q, periodo, meta, n=48):
    """El ritmo con el que la inflación anual de un mes o un trimestre llega a `meta`. Se busca partiendo a la mitad, porque a más ritmo siempre hay más inflación."""
    def llega(r):
        m = indice.a_meses(proyecta(q, r, n))
        return indice.anual(indice.a_trimestres(m) if "Q" in periodo else m)[periodo]
    a, b = -30.0, 60.0
    for _ in range(44):
        c = (a + b) / 2
        a, b = (c, b) if llega(c) < meta else (a, c)
    return (a + b) / 2


def _final(q, periodo, desde):
    """Cuánto está el promedio de un mes o trimestre arriba de la quincena `desde`, en veces."""
    m = indice.a_meses(q)
    return (indice.a_trimestres(m) if "Q" in periodo else m)[periodo] / q[desde]


def otras_veces(q, periodo, ritmo):
    """En cuántos años, desde la misma quincena y hasta el mismo mes, los precios subieron así de poco o menos. (veces, años que hay)."""
    p = max(q)
    tope = _final(proyecta(q, ritmo, 48), periodo, p)
    atras = []
    for i in range(1, 40):
        antes, luego = t.corre(p, 24 * i), t.corre(periodo, (4 if "Q" in periodo else 12) * i)
        try:
            atras.append(_final(q, luego, antes))
        except KeyError:
            if atras:
                break
    return sum(x <= tope + 1e-9 for x in atras), len(atras)


def choque(producto, cuanto):
    """Lo que mueve a la inflación que un producto cambie `cuanto` %: su peso de hoy por su cambio."""
    T = canasta._guardado()[1]["quincenal"]
    w = T.peso(producto, T.periodos[-1])
    return dict(peso=w, efecto=w * cuanto / 100)


def camino(ritmo=float(META), golpe=0.0, q=None):
    """Todo lo que dice la página, mes por mes."""
    q = q or indice.quincenas()
    d = proyecta(q, ritmo, golpe=golpe)
    m, ultimo = indice.a_meses(d), max(indice.a_meses(q))
    A, M = indice.anual(m), t.variacion(m, 1)
    meses = [dict(periodo=p, anual=A[p], entra=M[p], sale=M[t.corre(p, 12)], a_medias=p == max(q)[:7]) for p in sorted(m) if p > ultimo]
    return dict(ritmo=ritmo, golpe=golpe, desde=max(q), ahora=indice.anual(q)[max(q)], mes=ultimo, mes_anual=A[ultimo], meses=meses,
                trimestres={p: v for p, v in indice.anual(indice.a_trimestres(m)).items() if p >= indice.trimestre(max(q))})


# ---------------------------------------------------------------- lo que dice
def dentro(v):
    return RANGO[0] <= round(v, 2) <= RANGO[1]


def vuelve(ahora, meses):
    """(qué pasa con el rango, en qué mes): vuelve, sigue, sale o nunca."""
    D = [dentro(x["anual"]) for x in meses]
    if not dentro(ahora):
        i = next((i for i in range(len(D)) if all(D[i:])), None)
        return ("nunca", None) if i is None else ("vuelve", meses[i]["periodo"])
    i = next((i for i, x in enumerate(D) if not x), None)
    return ("sigue", None) if i is None else ("sale", meses[i]["periodo"])


def frase(c):
    que, mes = vuelve(c["ahora"], c["meses"])
    fin = t.periodo(c["meses"][-1]["periodo"])
    return {"nunca": f"la inflación no regresa al rango de Banxico, al menos hasta {fin}", "vuelve": f"la inflación regresa al rango de Banxico en {t.periodo(mes)}" if mes else "",
            "sigue": f"la inflación sigue dentro del rango de Banxico hasta {fin}", "sale": f"la inflación se sale del rango de Banxico en {t.periodo(mes)}" if mes else ""}[que]


def titulo(c):
    return f"Si los precios suben a un ritmo de {num(c['ritmo'], 1)}{N}% anual, {frase(c)}"


def _banxico():
    """El último cuadro de pronósticos de Banxico."""
    P = decisiones.pronosticos()
    return P[-1] if P else None


def contra_banxico(c, B):
    """El camino frente a lo que espera Banxico, en los trimestres completos que siguen: (veces arriba, veces abajo, cuántos). Una décima es ruido del redondeo."""
    comunes = [p for p in c["trimestres"] if p in B["inflacion"]][:5]
    dif = [round(c["trimestres"][p], 1) - B["inflacion"][p] for p in comunes]
    return sum(x > .101 for x in dif), sum(x < -.101 for x in dif), len(dif)


def titulo_figura(c, B):
    if not B:
        return f"A ese ritmo, la inflación llega a {num(c['meses'][-1]['anual'])}{N}% en {t.periodo(c['meses'][-1]['periodo'])}"
    arriba, abajo, n = contra_banxico(c, B)
    if not arriba and not abajo:
        return "Ese camino es el mismo que espera Banxico"
    cual, veces = ("arriba", arriba) if arriba >= abajo else ("abajo", abajo)
    return f"Ese camino va {cual} de lo que espera Banxico en {veces} de los próximos {n} trimestres"


def titulo_base(meses):
    """El mes que más ayuda y el que más estorba: lo que sale de la cuenta contra lo que entra."""
    doce = [x for x in meses[:13] if not x["a_medias"]][:12]
    g = lambda x: round(x["sale"], 2) - round(x["entra"], 2)
    ayuda, estorba = max(doce, key=g), min(doce, key=g)
    mes = lambda x: t.periodo(x["periodo"]).split(" de ")[0]
    if g(ayuda) <= .02:
        return f"Ningún mes ayuda, pues siempre entra tanto o más de lo que sale, sobre todo en {mes(estorba)}"
    if g(estorba) >= -.02:
        return f"Todos los meses ayudan, sobre todo {mes(ayuda)}"
    return f"{mayus(mes(ayuda))} es el mes que más ayuda y {mes(estorba)}, el que más estorba"


def metas(q, B):
    """Los ritmos que piden la meta, el tope del rango y lo que espera Banxico."""
    p = max(q)
    anio = int(p[:4]) + (p[5:7] > "06")
    L = [(f"{anio}-12", META, f"Cerrar {anio} en 3{N}%, la meta"), (f"{anio}-12", RANGO[1], f"Cerrar {anio} en 4{N}%, el tope del rango")]
    if B:
        futuros = [x for x in B["inflacion"] if x > indice.trimestre(p)]
        for x in dict.fromkeys(futuros[:1] + [y for y in futuros if y == f"{anio}-Q4"]):
            L.append((x, B["inflacion"][x], f"Lo que espera Banxico para el {t.periodo(x)}: {num(B['inflacion'][x], 1)}{N}%"))
    salida = []
    for periodo, meta, nombre in L:
        r = pide(q, periodo, meta)
        veces, de = otras_veces(q, periodo, r)
        salida.append(dict(periodo=periodo, meta=meta, nombre=nombre, ritmo=r, veces=veces, de=de))
    return salida


def aciertos(P, observado):
    """Cómo le fue a cada pronóstico de Banxico a un año: el del último anuncio de cada trimestre contra lo que pasó cuatro trimestres después."""
    ultimo = {indice.trimestre(x["fecha"]): x for x in P}
    L = [dict(hecho=k, para=(q := t.corre(k, -4)), dijo=x["inflacion"][q], fue=round(observado[q], 1)) for k, x in ultimo.items() if t.corre(k, -4) in observado and t.corre(k, -4) in x["inflacion"]]
    return L


def titulo_aciertos(L):
    error = sum(abs(x["fue"] - x["dijo"]) for x in L) / len(L)
    menos = sum(x["dijo"] < x["fue"] for x in L)
    lado = f"casi siempre esperaba menos inflación de la que hubo" if menos >= .75 * len(L) else "casi siempre esperaba más de la que hubo" if sum(x["dijo"] > x["fue"] for x in L) >= .75 * len(L) else "falla hacia los dos lados"
    return f"A un año, Banxico se ha equivocado por {num(error, 1)} puntos en promedio y {lado}"


# ---------------------------------------------------------------- los dibujos
def abanico(P, observado, alto=300):
    """Lo que pasó y, en gris, lo que Banxico esperaba en el último anuncio de cada año y en el más nuevo."""
    ultimo = P[-1]
    S = [(pos(p), v) for p, v in observado.items() if p >= min(P[0]["inflacion"])]
    vistas = list({x["fecha"][:4]: x for x in P[:-1] if x["fecha"][:4] < ultimo["fecha"][:4]}.values()) + [ultimo]
    lineas = [(x, [(pos(p), v) for p, v in x["inflacion"].items() if p >= indice.trimestre(x["fecha"])]) for x in vistas]
    todos = [v for _, v in S] + [v for _, d in lineas for _, v in d]
    lo, hi = min(todos + [2]), max(todos)
    m = (hi - lo) * .08
    lo, hi, a, b = lo - m, hi + m, S[0][0], max(d[-1][0] for _, d in lineas)
    X, Y = lambda x: round((x - a) / (b - a) * 100, 2), lambda v: round((hi - v) / (hi - lo) * 100, 2)
    ticks, dt = dibujo.marcas(lo, hi)
    s = [f'<i class="rango" style="top:{Y(4)}%;height:{Y(2) - Y(4):.2f}%"></i><span class="dentro" style="top:{Y(2)}%">Rango de Banxico</span>']
    s += [f'<i class="raya" style="top:{Y(v)}%"></i><span class="y" style="top:{Y(v)}%">{num(v, dt)}</span>' for v in ticks]
    s += [f'<span class="x{" sobra" if y % 2 else ""}" style="left:{X(y)}%">{y}</span>' for y in range(math.ceil(a), math.floor(b) + 1) if 2 < X(y) < 97]
    ruta = lambda d: "M" + "L".join(f"{X(x)} {Y(v)}" for x, v in d)
    s.append('<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">' + "".join(f'<path class="{"dijo-hoy" if x is ultimo else "dijo"}" d="{ruta(d)}"/>' for x, d in lineas) + f'<path class="t0" d="{ruta(S)}"/></svg>')
    for x, d in lineas:  # el letrero va del lado por donde no pasa la línea de lo observado
        previo = observado.get(t.corre(indice.trimestre(x["fecha"]), 1), 0)
        lado = "" if x is ultimo else " baja" if previo > d[0][1] - .15 else " sube"
        s.append(f'<span class="letrero-dijo{lado}" style="left:{X(d[0][0])}%;top:{Y(d[0][1])}%">{escape(dibujo.corto(x["fecha"][:7]))}</span>')
    s.append(f'<i class="p0" style="left:{X(S[-1][0])}%;top:{Y(S[-1][1])}%"></i>')
    dice = f"Inflación de cada trimestre, {num(S[-1][1], 1)} % en el último, y lo que Banxico esperaba en {len(vistas)} anuncios. El más nuevo termina en {num(lineas[-1][1][-1][1], 1)} %."
    return f'<div class="lienzo abanico" role="img" aria-label="{escape(dice)}" style="--alto:{alto}px"><div>{"".join(s)}</div></div>'


def _figura(c, B):
    q = indice.anual(indice.meses())
    desde = t.corre(c["mes"], 36)
    visto = dict(id="visto", nombre="Inflación observada", unidad="% anual", dec=2, frec="M", datos=[[p, round(v, 2)] for p, v in q.items() if p >= desde])
    sigue = dict(id="camino", nombre="Con tu ritmo", unidad="% anual", dec=2, frec="M", datos=[[c["mes"], round(c["mes_anual"], 2)]] + [[x["periodo"], round(x["anual"], 2)] for x in c["meses"]])
    series, nombres = [visto, sigue], ["Lo que ha pasado", "Con tu ritmo"]
    if B:
        fin = pos(c["meses"][-1]["periodo"]) + .1
        espera = [[p, v] for p, v in B["inflacion"].items() if p >= indice.trimestre(c["desde"]) and pos(p) <= fin]
        if len(espera) > 1:
            series.append(dict(id="banxico", nombre="Lo que espera Banxico", unidad="% anual, promedio del trimestre", dec=1, frec="T", datos=espera))
            nombres.append(f"Lo que espera Banxico, {dibujo.corto(B['fecha'][:7])}")
    return sitio.figura(titulo_figura(c, B), "Inflación anual de cada mes, en %. La de Banxico es el promedio de cada trimestre.",
                        sitio.grafica(series, f"La inflación anual fue de {num(c['mes_anual'])} % en {t.periodo(c['mes'])}. Con tu ritmo sería de {num(c['meses'][-1]['anual'])} % en {t.periodo(c['meses'][-1]['periodo'])}.", nombres,
                                      alto=310, banda=list(RANGO), nombre="Rango de Banxico", marca=dict(p=c["desde"], v=round(c["ahora"], 2)) if c["desde"][:7] > c["mes"] else None), "Dato original de INEGI hasta " + t.periodo(c["desde"]) + "; lo que sigue es la cuenta con tu ritmo.")


# ---------------------------------------------------------------- la página
def resumen(panel):
    c = camino()
    return dict(titulo=titulo(c), cifra=f"{num(c['ahora'])}{N}%", nombre="Inflación anual", cuando=t.periodo(c["desde"]), fuente="INEGI")


def consulta(ritmo=3.0, producto=None, cambio=0.0):
    """Para la API y el conector."""
    if not (-20 <= ritmo <= 100 and -100 < cambio <= 1000):
        raise ValueError("`ritmo` va de −20 a 100 y `cambio`, de −99 a 1000, en %.")
    golpe = choque(canasta.busca(producto)["clave"], cambio) if producto and cambio else None
    q, B = indice.quincenas(), _banxico()
    c = camino(ritmo, golpe["efecto"] if golpe else 0.0)
    r = lambda x: round(x, 4) if isinstance(x, float) else x
    return dict(titulo=titulo(c), nota="Es una cuenta con el INPC y no un pronóstico, pues el ritmo lo elige quien pregunta.", ritmo=ritmo, ritmo_diez_anios=r(ritmo_normal(q)), ultimo_dato=dict(periodo=c["desde"], inflacion_anual=r(c["ahora"])),
                golpe=golpe and dict(producto=canasta.busca(producto)["producto"], cambio=cambio, peso=r(golpe["peso"]), efecto=r(golpe["efecto"])),
                meses=[{k: r(v) for k, v in x.items()} for x in c["meses"]], trimestres={k: r(v) for k, v in c["trimestres"].items()}, banxico=B,
                metas=[{k: r(v) for k, v in x.items()} for x in metas(q, B)], fuente="Cálculo propio con el INPC de INEGI y los pronósticos de Banco de México", url=indice.URL)


def pagina(panel, elige={}):
    q, B = indice.quincenas(), _banxico()
    k = controles.Controles(RUTA, elige)
    ritmo, que, cuanto = k.numero("ritmo", float(META), -2, 12), k.opcion("que", "214", GOLPES), k.numero("cuanto", 0, -50, 50, 0)
    g = choque(que, cuanto)
    c = camino(ritmo, g["efecto"], q)
    normal, antes = ritmo_normal(q), ((q["2019-12-q2"] / q["2009-12-q2"]) ** .1 - 1) * 100
    P = sorted(q)
    presets = {3.0: f"3.0{N}%, la meta", round((q[P[-1]] / q[P[-25]] - 1) * 100, 1): "Como el último año", round(normal, 1): "Como en diez años", round(antes, 1): "Como de 2010 a 2019"}
    h1 = titulo(c)
    if cuanto:
        texto = canasta.textos()[que]
        golpe = (f'<p>{mayus(texto)} pesa {num(g["peso"], 1)}{N}% del gasto de los hogares. Si {"sube" if cuanto > 0 else "baja"} {abs(cuanto)}{N}% de golpe, los precios en conjunto {"suben" if cuanto > 0 else "bajan"} {num(abs(g["efecto"]))}{N}%. '
                 f'<em>Ese cambio se queda en la inflación anual doce meses y luego sale solo, aunque el precio no regrese.</em></p>')
    else:
        golpe = ""
    filas = "".join(f'<tr{" class=" + chr(34) + "fuera" + chr(34) if not dentro(x["anual"]) else ""}><th scope="row">{mayus(dibujo.corto(x["periodo"]))}{"<small>una quincena ya se conoce</small>" if x["a_medias"] and max(q).endswith("q1") else ""}</th>'
                    f'<td>{num(x["sale"])}</td><td>{num(x["entra"])}</td><td><b>{num(x["anual"])}</b></td></tr>' for x in c["meses"][:13])
    M = metas(q, B)
    fila = lambda x: (f'<tr><th scope="row"><a href="{escape(k.liga(ritmo=round(min(max(x["ritmo"], -2), 12), 1), cuanto=0))}" data-elige>{escape(x["nombre"])}</a></th><td><b>{num(x["ritmo"], 1)}{N}%</b></td>'
                      f'<td>{"nunca" if not x["veces"] else "siempre" if x["veces"] == x["de"] else str(x["veces"])} {f"en {x["de"]} años" if x["veces"] in (0, x["de"]) else f"de {x["de"]} años"}</td></tr>')
    O = {p: v for p, v in indice.anual(indice.a_trimestres(indice.meses())).items()}
    L = aciertos(decisiones.pronosticos(), O) if B else []
    juicio = ""
    if L:
        ultimo, luego = L[-1], [abs(x["fue"] - x["dijo"]) for x in L if x["hecho"] >= "2023"]
        juicio = f'''<section>{sitio.figura(titulo_aciertos(L), "Inflación anual, promedio de cada trimestre, en %. En gris, lo que Banxico esperaba al cierre de cada año; punteado, su último pronóstico.", abanico(decisiones.pronosticos(), O),
            "Banco de México, cuadro de pronósticos de cada anuncio desde agosto de 2021; INEGI, lo observado. Los pronósticos de 2021 y 2022 salen peor porque casi nadie en el mundo esperaba el alza de precios de esos años.")}
<p class="ayuda">En el caso más nuevo, a fines del {t.periodo(ultimo["hecho"])} esperaba {num(ultimo["dijo"], 1)}{N}% para el {t.periodo(ultimo["para"])} y la inflación fue de {num(ultimo["fue"], 1)}{N}%. Con ese ya son {len(L)} los pronósticos a un año que se pueden calificar, uno por trimestre{f". En los hechos desde 2023, el error promedio es de {num(sum(luego) / len(luego), 1)} puntos" if len(luego) > 3 else ""}.</p></section>'''
    return sitio.marco(RUTA, h1, "Mueve el ritmo de los precios y mira a dónde llega la inflación, qué meses salen de la cuenta y qué ritmo pide la meta.", panel=panel, hojas=["temas", "herramientas"], guion="elige", consulta=k.consulta(), cuerpo=f'''<p class="fecha"><a href="/herramientas">Herramientas</a>. {NOMBRE}. Es una cuenta y no un pronóstico.</p>
<h1 id="camino">{escape(h1)}</h1>
<div class="relato"><p>Hoy la inflación anual es de {num(c["ahora"])}{N}%, en la {t.periodo(c["desde"])}. El ritmo lo eliges tú, y la cuenta reparte el alza de un año entre sus quincenas como se ha repartido en los últimos diez, por lo que diciembre sube más que mayo.</p>{golpe}</div>
{k.forma(k.desliza("ritmo", "Ritmo de los precios", -2, 12, .1, f"{N}% anual"), k.botones("ritmo", "Ritmos conocidos", presets),
         k.lista("que", "Y además, de golpe", GOLPES), k.desliza("cuanto", "cambia", -50, 50, 5, f"{N}%", 0), nombre="Elige un ritmo")}
{_figura(c, B)}
<div class="par"><section><h2>{escape(titulo_base(c["meses"]))}</h2>
<p class="ayuda">La inflación anual suma doce meses, así que cada mes entra uno nuevo y sale el del año pasado. Si el alza que sale es mayor que la que entra, la inflación baja, y a eso se le llama <a href="/aprender#efecto-base">efecto base</a>.</p>
<table class="cuenta con-fuera"><thead><tr><th>Mes</th><th>Sale, %</th><th>Entra, %</th><th>Inflación anual, %</th></tr></thead><tbody>{filas}</tbody></table>
<p class="ayuda">En negritas, los meses fuera del rango de 2 a 4{N}%.</p></section>
<section><h2>Qué ritmo pide cada meta</h2>
<p class="ayuda">Es el ritmo que hace falta desde hoy. Para saber si es realista, la última columna dice en cuántos años desde 2000 los precios subieron así de despacio, o menos, en estos mismos meses.</p>
<table class="cuenta"><thead><tr><th>Para lograr esto</th><th>Hace falta</th><th>Ha pasado</th></tr></thead><tbody>{"".join(map(fila, M))}</tbody></table>
<p class="ayuda">En los últimos diez años el ritmo fue de {num(normal, 1)}{N}%, mientras que de 2010 a 2019 fue de {num(antes, 1)}{N}%. <a href="/pronosticos">Lo que pronostica el observatorio</a> va aparte.</p></section></div>
{juicio}
<p class="cierre">Calculado aquí con el <a href="{indice.URL}">INPC de INEGI</a>. Para programas: <a href="/api/camino?ritmo={ritmo}">/api/camino</a>. <a href="{sitio.REPO}/blob/main/docs/herramientas.md">Cómo se hace la cuenta</a>.</p>''')
