"""Qué pasa si: cuánto cambiarían los precios, la tasa de Banxico y el PIB si el dólar o Estados Unidos se mueven.

Las estimaciones son de lab/efectos, que las deja en datos/efectos.json con su margen de 90 %; aquí solo se multiplican por lo que alguien elige. No son
pronósticos: dicen qué ha pasado en promedio después de un movimiento así. Los títulos salen de reglas:

- Un efecto «no se distingue de cero» si su margen de 90 % incluye el cero. Así se dice en todas partes, sin importar qué tan grande sea el centro.
- Si con un decimal el cambio es cero, «casi no se movería».
- «Sale casi lo mismo que a Banxico» solo si se cumple la prueba fijada en lab/efectos/README.md.
- La mitad de lo que llega en dos años se cuenta desde el primer mes en que el efecto ya es la mitad del de 24 meses.

docs/herramientas.md explica cada cuenta.
"""
import functools, json
from html import escape

from app import controles, dibujo, glosario, renglones as r, sitio, transforma as t
from app.canasta import DATOS
from app.dibujo import mayus, num

RUTA, NOMBRE, PREGUNTA = "/que-pasa-si", "Qué pasa si", "¿Cuánto llega del dólar a los precios y cuánto pesa Estados Unidos?"
N = r.N
DOLAR, EUA = (-20, 40), (-4, 4)  # hasta dónde llega cada deslizador
MESES, ANO = 24, 12
ANTES = 3  # meses contra los que se mide cuánto se ha movido el dólar, igual que en la Carta
RECUADRO = "https://www.banxico.org.mx/publicaciones-y-prensa/informes-trimestrales/recuadros/%7B{}%7D.pdf"
BANXICO = dict(dolar=RECUADRO.format("6A8AD7AA-8778-B81A-7E5E-9567DE49D126"), eua=RECUADRO.format("633F188C-B018-1648-E098-FE58677D8BEE"), inversion=RECUADRO.format("63899F93-619D-0F97-7652-6833AF464F5C"))
PUBLICADO = dict(eua=(.18, .24))  # Gráfica 2a del recuadro de 2022, mes 12: brecha de Estados Unidos y de México tras un choque de demanda de allá
OTRAS = dict(hasta_2019="Solo hasta 2019", sin_cierre="Sin el año del cierre", constante="Con una constante en la ecuación", otra_manera="Otro método")


@functools.lru_cache(maxsize=1)
def guardado():
    return json.loads((DATOS / "efectos.json").read_text())


@functools.lru_cache(maxsize=1)
def banxico():
    return json.loads((DATOS / "banxico_traspaso.json").read_text())


# ---------------------------------------------------------------- la cuenta
def por(efecto, cuanto):
    """Un efecto por un movimiento: centro y margen, con el menor primero."""
    return dict(centro=efecto["centro"] * cuanto, banda=sorted(b * cuanto for b in efecto["banda"]))


def distinto(x):
    """Si su margen no incluye el cero."""
    return x["banda"][0] > 0 or x["banda"][1] < 0


def al_mes(curva, h):
    return dict(centro=curva["centro"][h], banda=[b[h] for b in curva["banda"]])


def movido(panel):
    """Cuánto se ha movido el dólar contra su promedio de hace tres meses, en %. None si falta ese mes."""
    s = next(s for s in panel["series"] if s["id"] == "usdmxn")
    a, d = r.ahora(s, panel), dict(map(tuple, s["datos"]))
    ref = t.corre(a["p"][:7], ANTES)
    return dict(hoy=a["v"], cuando=a["p"], de=ref, cambio=(a["v"] / d[ref] - 1) * 100) if ref in d else None


def escenario(dolar, eua):
    """Lo que cambiaría en un año. La tasa es la única cadena: lo que el dólar suma a la subyacente, por lo que Banxico suele reaccionar a ella."""
    g = guardado()
    general, subyacente = (por(al_mes(g["dolar"]["indices"][i], ANO), dolar) for i in ("general", "subyacente"))
    reaccion = g["banxico"]["central"]["inflacion"]["un_ano"]
    extremos = [a * b for a in subyacente["banda"] for b in reaccion["banda"]]
    return dict(general=general, subyacente=subyacente, tasa=dict(centro=subyacente["centro"] * reaccion["centro"], banda=[min(extremos), max(extremos)]), pib=por(g["eua"]["central"], eua))


def fuera(dolar):
    """Aviso de que lo elegido va más allá de lo que hay en los datos con que se estimó. Estados Unidos no lo necesita: su deslizador no se sale."""
    menor, mayor = guardado()["dolar"]["rango"]
    if menor[1] <= dolar <= mayor[1]:
        return ""
    p, x = mayor if dolar > 0 else menor
    return f"En los datos, lo más que ha {'subido' if x > 0 else 'bajado'} el dólar en un año es {num(abs(x), 1)}{N}%, en {t.periodo(p)}. Más allá, la cuenta supone que todo sigue en la misma proporción."


# ---------------------------------------------------------------- lo que dice
def _puntos(x):
    x = round(abs(x), 1)
    return f"{num(x, 0 if x == int(x) else 1)} {'punto' if x == 1 else 'puntos'}"


def margen(x, dec=1):
    return f"{num(x['banda'][0], dec)} a {num(x['banda'][1], dec)}"


def _mas(x):
    return "más" if x > 0 else "menos"


def titulo(dolar, eua, E):
    if not dolar and not eua:
        return "Mueve el dólar o a Estados Unidos para ver qué cambiaría en México"
    if not dolar:
        x = E["pib"]
        si = f"Si Estados Unidos crece {_puntos(eua)} {_mas(eua)}"
        return f"{si}, México crecería {_puntos(x['centro'])} {_mas(x['centro'])}" if distinto(x) and round(x["centro"], 1) else f"{si}, no se distingue qué haría el PIB de México"
    x, si = E["general"], f"Si el dólar se queda {num(abs(dolar), 0)}{N}% más {'caro' if dolar > 0 else 'barato'}"
    if not round(x["centro"], 1):
        return f"{si}, la inflación casi no se movería en un año"
    if not distinto(x):
        return f"{si}, no se distingue un cambio en la inflación"
    return f"{si}, {'sumaría' if x['centro'] > 0 else 'restaría'} {_puntos(x['centro'])} a la inflación en un año"


def mitad(curva):
    """El primer mes en que ya llegó la mitad de lo que llega en dos años."""
    c = curva["centro"]
    return next(h for h in range(1, MESES + 1) if c[h] / c[MESES] >= .5)


def titulo_otras(V):
    """Si alguna manera de medirlo no distingue el efecto de cero, se dice; si todas lo distinguen, entre qué valores va."""
    no = [k for k in OTRAS if not distinto(V[k])]
    if no == ["otra_manera"]:
        return "Con otro método, el efecto no se distingue de cero"
    if no:
        return f"En {len(no)} de las {len(OTRAS)} otras maneras de medirlo, el efecto no se distingue de cero"
    c = [10 * x["centro"] for x in V.values()]
    return f"Con otras maneras de medirlo va de {num(min(c), 1)} a {num(max(c), 1)} puntos"


def titulo_eua(x):
    return f"Por cada punto que crece Estados Unidos, México crece {num(x['centro'], 1)}" if distinto(x) else "No se distingue cuánto pesa Estados Unidos en el PIB de México"


def titulo_banxico(b):
    i, f = b["inflacion"]["un_ano"], b["fed"]["un_ano"]
    dice = f"Banxico sube su tasa {num(i['centro'], 1)} puntos por cada punto de inflación subyacente" if distinto(i) else "No se distingue cómo reacciona Banxico a la inflación"
    return dice + (", y también sigue a la Reserva Federal" if distinto(f) and f["centro"] > 0 else "")


def titulo_inversion(x):
    return (f"Más incertidumbre {'frena' if x['centro'] < 0 else 'acompaña a'} la inversión: {_puntos(x['centro'])} {_mas(x['centro'])} de crecimiento en un año" if distinto(x) else
            "No se distingue que la incertidumbre frene a la inversión")


# ---------------------------------------------------------------- para la portada, la imagen, la API y el conector
def _defecto(panel):
    m = movido(panel)
    return int(round(min(max(m["cambio"], DOLAR[0]), DOLAR[1]))) if m else 10


def resumen(panel):
    d = _defecto(panel)
    E, m = escenario(d, 0), movido(panel)
    x = E["general"]
    return dict(titulo=titulo(d, 0, E) if d else "El dólar casi no se ha movido en tres meses", cifra=f"{'+' if round(x['centro'], 1) > 0 else ''}{num(round(x['centro'], 1) + 0.0, 1)}", nombre="Puntos de inflación en un año, por el dólar",
                cuando=t.periodo(m["cuando"] if m else guardado()["dolar"]["hasta"]), nota=f"El margen va de {margen(x)} puntos.", fuente="estimación propia")


def consulta(dolar=10.0, eua=0.0):
    """Lo que cambiaría en un año, y las estimaciones de donde sale."""
    if not all(a <= v <= b for v, (a, b) in ((dolar, DOLAR), (eua, EUA))):
        raise ValueError(f"`dolar` va de {DOLAR[0]} a {DOLAR[1]} (%) y `eua`, de {EUA[0]} a {EUA[1]} (puntos).")
    g, E = guardado(), escenario(dolar, eua)
    sale = lambda x, dec=2: dict(centro=round(x["centro"], dec), margen_90=[round(b, dec) for b in x["banda"]], se_distingue_de_cero=distinto(x))
    b, c = g["banxico"]["central"], g["inversion"]["central"]
    return dict(titulo=titulo(dolar, eua, E), dolar=dolar, eua=eua, en_un_ano=dict(inflacion_general=sale(E["general"]), inflacion_subyacente=sale(E["subyacente"]), tasa_de_banxico=sale(E["tasa"]), pib_de_mexico=sale(E["pib"])),
                por_cada_10_de_dolar={i: dict(a_12_meses=sale(por(al_mes(x, 12), 10)), a_24_meses=sale(por(al_mes(x, 24), 10))) for i, x in g["dolar"]["indices"].items()},
                otras_maneras_a_12_meses={i: {k: sale(por(x, 10)) for k, x in v.items()} for i, v in g["dolar"]["variantes"].items()},
                pib_por_punto_de_eua=sale(g["eua"]["central"]), tasa_por_punto_de_subyacente=sale(b["inflacion"]["un_ano"]), tasa_por_punto_de_la_fed=sale(b["fed"]["un_ano"]),
                inversion_por_10_puntos_de_incertidumbre=sale(al_mes(c, 12)), muestra=dict(dolar=[g["dolar"]["desde"], g["dolar"]["hasta"]], pib=g["eua"]["central"]["hasta"], banxico=b["hasta"], inversion=c["hasta"]),
                nota="Es lo que ha pasado en promedio después de un movimiento así. El margen de 90 % es del promedio, no de todo lo que puede pasar. No es un pronóstico, y los efectos del dólar y de Estados Unidos no se suman.", aviso=fuera(dolar) or None,
                fuente="Estimación propia con datos de Banxico, INEGI, la Reserva Federal, el BLS, el BEA y el Banco Mundial", metodo=f"{sitio.REPO}/blob/main/lab/efectos/README.md")


# ---------------------------------------------------------------- la página
def camino(dolar, alto=270):
    """Lo que ese movimiento sumaría al nivel de precios, mes por mes durante dos años, con el margen de la general."""
    I = guardado()["dolar"]["indices"]
    linea = {i: [dolar * v for v in I[i]["centro"][:MESES + 1]] for i in ("general", "subyacente")}
    abajo, arriba = ([dolar * v for v in b[:MESES + 1]] for b in I["general"]["banda"])
    todos = [0, *abajo, *arriba, *linea["general"], *linea["subyacente"]]
    aire = (max(todos) - min(todos) or 1) * .08
    lo, hi = min(todos) - aire, max(todos) + aire
    X, Y = lambda h: round(h / MESES * 100, 2), lambda v: round((hi - v) / (hi - lo) * 100, 2)
    ticks, dec = dibujo.marcas(lo, hi)
    finales = sorted([Y(d[-1]), i, d[-1]] for i, d in enumerate(linea.values()))
    if finales[1][0] - finales[0][0] < 3100 / alto:  # que un número no tape al otro
        finales[1][0] = finales[0][0] + 3100 / alto
    dice = f"Con el dólar {num(abs(dolar), 0)} % más {'caro' if dolar > 0 else 'barato'}, los precios en general cambiarían {num(linea['general'][12], 1)} % en un año y {num(linea['general'][24], 1)} % en dos; los subyacentes, {num(linea['subyacente'][12], 1)} y {num(linea['subyacente'][24], 1)} %."
    s = [f'<div class="lienzo" role="img" aria-label="{escape(dice)}" style="--alto:{alto}px;--der:52px"><div>']
    s += [f'<i class="raya{" fuerte" * (v == 0)}" style="top:{Y(v)}%"></i>' + (f'<span class="y" style="top:{Y(v)}%">{num(v, dec)}</span>' if all(abs(Y(v) - f[0]) > 3200 / alto for f in finales) else "") for v in ticks]
    s += [f'<i class="reja" style="left:{X(h)}%"></i><span class="x" style="left:{X(h)}%">{h}{" meses" * (h == 6)}</span>' for h in (6, 12, 18)]
    puntos = lambda d: "L".join(f"{X(h)} {Y(v)}" for h, v in d)
    s.append('<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">' + f'<path class="margen" d="M{puntos(enumerate(arriba))}L{puntos(reversed(list(enumerate(abajo))))}Z"/>'
             + "".join(f'<path class="t{i}" d="M{puntos(enumerate(d))}"/>' for i, d in reversed(list(enumerate(linea.values())))) + "</svg>")
    s += [f'<i class="p1" style="left:100%;top:{Y(v)}%"></i><b class="u1" style="left:100%;top:{y:.2f}%">{num(v, 1)}</b>' for y, _, v in finales]  # sin verde, que es solo para el último dato
    return sitio.leyenda(["Precios en general", "Subyacentes"]) + "".join(s) + "</div></div>"


def _fila(nombre, ayuda, x, unidad=""):
    signo = "+" if round(x["centro"], 1) > 0 else ""
    return f'<tr><th scope="row">{nombre}<small>{ayuda}</small></th><td><b>{signo}{num(round(x["centro"], 1) + 0.0, 1)}</b></td><td>{margen(x) if distinto(x) or round(x["centro"], 1) else "0"}{unidad}</td></tr>'


def _cuadro(dolar, eua, E):
    filas = ""
    if dolar:
        filas += (_fila("Inflación general", "Por el dólar.", E["general"]) + _fila("Inflación subyacente", "Por el dólar.", E["subyacente"])
                  + _fila("Tasa de Banxico", "Si reacciona a esa subyacente como acostumbra.", E["tasa"]))
    if eua:
        filas += _fila("Crecimiento del PIB", "Por Estados Unidos.", E["pib"])
    return f'<table class="cuenta"><thead><tr><th>En un año</th><th>Puntos</th><th>Margen</th></tr></thead><tbody>{filas}</tbody></table>' if filas else ""


def _contra_banxico(g):
    """Lo que publicó Banxico y lo que sale aquí con las mismas dos muestras, y la nuestra, que llega más lejos. Por cada 10 % de dólar, a 12 meses."""
    B, D = banxico(), g["dolar"]
    celda = lambda v: f"<td>{num(10 * v, 1)}</td>"
    filas = ""
    for i, nombre in (("general", "General"), ("subyacente", "Subyacente")):
        for m in ("2019-12", "2024-05"):
            filas += f'<tr><th scope="row">{nombre}, hasta {t.periodo(m)}</th>{celda(B[m][i][ANO][1])}{celda(D["replica"]["muestras"][m][i]["centro"][ANO])}</tr>'
        filas += f'<tr><th scope="row">{nombre}, hasta {t.periodo(D["hasta"])}</th><td>sin publicar</td><td><b>{num(10 * D["indices"][i]["centro"][ANO], 1)}</b></td></tr>'
    return f'<table class="cuenta"><thead><tr><th>Muestra</th><th>Banxico</th><th>Aquí</th></tr></thead><tbody>{filas}</tbody></table>'


def _otras(g):
    V = g["dolar"]["variantes"]
    una = lambda x: f'<td>{num(10 * x["centro"], 1)}<small>{margen(por(x, 10))}</small></td>'
    central = {i: al_mes(g["dolar"]["indices"][i], ANO) for i in V}
    filas = f'<tr><th scope="row">La de esta página</th>{una(central["general"])}{una(central["subyacente"])}</tr>' + "".join(f'<tr><th scope="row">{n}</th>{una(V["general"][k])}{una(V["subyacente"][k])}</tr>' for k, n in OTRAS.items())
    return f'<table class="cuenta con-margen"><thead><tr><th>Cómo se mide</th><th>General</th><th>Subyacente</th></tr></thead><tbody>{filas}</tbody></table>'


def pagina(panel, elige={}):
    k, g = controles.Controles(RUTA, elige), guardado()
    dolar, eua = k.numero("dolar", _defecto(panel), *DOLAR, dec=0), k.numero("eua", -1, *EUA)
    E, m = escenario(dolar, eua), movido(panel)
    h1, D = titulo(dolar, eua, E), g["dolar"]
    relato = []
    if dolar and distinto(E["general"]) and round(E["general"]["centro"], 1):
        relato.append(f"Con su margen de error, de {margen(E['general'])} puntos{'' if distinto(D['variantes']['general']['otra_manera']) else ', y medido de otra manera no se distingue de cero'}.")
    if m:
        relato.append(f"El dólar costó {num(m['hoy'])} pesos el {t.periodo(m['cuando'])}, {num(abs(m['cambio']), 1)}{N}% {_mas(m['cambio'])} que el promedio de {t.periodo(m['de'])}." if len(m["cuando"]) > 7 else
                      f"El dólar costó en promedio {num(m['hoy'])} pesos en {t.periodo(m['cuando'])}, {num(abs(m['cambio']), 1)}{N}% {_mas(m['cambio'])} que en {t.periodo(m['de'])}.")
    relato.append(fuera(dolar))
    curva, e, b, i = D["indices"]["general"], g["eua"], g["banxico"]["central"], g["inversion"]["central"]
    grafica = sitio.figura(f"La mitad de lo que llega en dos años ya llegó a los {mitad(curva)} meses", f"Lo que un dólar {num(abs(dolar), 0)}{N}% más {'caro' if dolar > 0 else 'barato'} cambiaría en los precios, en %, según los meses que pasen. La franja es el margen de la general.",
                           camino(dolar), f"Estimación propia con datos de Banxico, INEGI, la Reserva Federal, el BLS y el Banco Mundial, de {t.periodo(D['desde'])} a {t.periodo(D['hasta'])}.") if dolar else ""
    cuadro = (f'<section><h2>Qué cambiaría en un año</h2><p class="ayuda">Lo que se agrega o se quita, en puntos, a lo que habría pasado sin ese movimiento.</p>{_cuadro(dolar, eua, E)}'
              f'<p class="ayuda">El margen es de 90{N}% y dice qué tan bien se conoce el promedio, no todo lo que puede pasar. Los efectos del dólar y de Estados Unidos no se suman, pues suelen moverse juntos y cada cuenta ya trae parte de la otra.</p></section>') if dolar or eua else ""
    cambios = f'<div class="par"><div>{grafica}</div>{cuadro}</div>' if grafica else cuadro
    us, mx = PUBLICADO["eua"]
    ev, al_ano = e["variantes"], al_mes(i, ANO)
    return sitio.marco(RUTA, h1, "Cuánto cambiarían la inflación, la tasa de Banxico y el PIB de México si se mueven el dólar o la economía de Estados Unidos, con su margen de error.", panel=panel, hojas=["temas", "herramientas"], guion="elige", consulta=k.consulta(), cuerpo=f'''<p class="fecha"><a href="/herramientas">Herramientas</a>. {NOMBRE}. Es lo que ha pasado en promedio, no un pronóstico.</p>
<h1 id="que-pasa-si">{escape(h1)}</h1>
<div class="relato"><p>{" ".join(x for x in relato if x)}</p></div>
{k.forma(k.desliza("dolar", "El dólar cambia y ahí se queda", *DOLAR, 1, f"{N}%", 0), k.desliza("eua", "Estados Unidos crece de más, o de menos", *EUA, .5, " puntos"), nombre="Tus supuestos")}
{cambios}
<div class="par iguales"><section><h2>{"Con sus mismos datos, sale casi lo mismo que a Banxico" if D["replica"]["cumple"] else "Con sus mismos datos, no sale lo mismo que a Banxico"}</h2>
<p class="ayuda">Puntos que suma a los precios, en un año, un dólar 10{N}% más caro. Repetimos el modelo del <a href="{BANXICO["dolar"]}">recuadro que Banxico publicó en 2024</a> y luego le agregamos los meses que faltaban.</p>{_contra_banxico(g)}</section>
<section><h2>{escape(titulo_otras(D["variantes"]["general"]))}</h2>
<p class="ayuda">La misma cuenta, por cada 10{N}% y en un año, hecha de otras maneras. Abajo de cada cifra va su margen.</p>{_otras(g)}
<p class="ayuda">El otro método no describe toda la economía: compara lo que subieron los precios en los doce meses que siguieron a cada movimiento del dólar. Que no lo distinga no prueba que sea cero: dice que es chico frente a todo lo demás que mueve a los precios.</p></section></div>
<section class="prosa"><h2>{escape(titulo_eua(e["central"]))}</h2>
<p>El margen va de {margen(e["central"])}. Se mide con el PIB de los dos países desde 1996, sin los trimestres de la pandemia, cuando los dos cayeron por la misma causa. Con ellos sería de {num(ev["con_pandemia"]["centro"], 1)} y solo desde 2008, de {num(ev["desde_2008"]["centro"], 1)}. En <a href="{BANXICO["eua"]}">otro ejercicio de Banxico</a>, un empujón a la demanda de allá mueve a México {num(mx / us, 1)} veces lo que mueve a Estados Unidos. Nada de esto separa lo que Estados Unidos causa de lo que les pasa a los dos a la vez.</p>
<h2>{escape(titulo_banxico(b))}</h2>
<p>Eso, en un año y en promedio desde 2008, con un margen de {margen(b["inflacion"]["un_ano"])} puntos. Por cada punto que sube la Reserva Federal, {f"la tasa de aquí sube {num(b['fed']['un_ano']['centro'], 1)}" if distinto(b["fed"]["un_ano"]) else f"la cuenta da {num(b['fed']['un_ano']['centro'], 1)}, pero su margen incluye el cero"}. Banxico llegó a algo parecido: su tasa se mueve con la de allá cuando lo que cambia es la economía de Estados Unidos, y no cuando solo cambia la tasa. En <a href="/junta">La Junta</a> puedes ver qué pediría una regla.</p>
<h2>{escape(titulo_inversion(al_ano))}</h2>
<p>La medida es cuántos especialistas señalan a la incertidumbre de aquí como lo que más estorba para crecer, en la encuesta de Banxico. Cuando sube 10 puntos, el crecimiento anual de la {glosario.liga("inversion", "inversión")} cambia {num(al_ano["centro"], 1)} puntos un año después, con un margen de {margen(al_ano)}. Banxico <a href="{BANXICO["inversion"]}">sí encontró un freno</a> en 2020, con un índice propio que no publica como dato. Puede ser que la encuesta mida otra cosa, así que esto no lo desmiente, pero tampoco alcanza para poner aquí un deslizador.</p>
<h2>Con qué tener cuidado</h2>
<p>Son promedios de lo que ya pasó. Un dólar que sube porque Estados Unidos se frena no hace lo mismo que uno que sube por algo de aquí, y estas cuentas no los distinguen. Tampoco saben cuánto va a durar el movimiento, y suponen que el doble de movimiento tiene el doble de efecto.</p></section>
<p class="cierre">Las reglas se escribieron antes de ver los resultados y lo que cambió está anotado, en <a href="{sitio.REPO}/blob/main/lab/efectos/README.md">cómo se estimó</a>. Se vuelve a estimar cuando Banxico publica un informe trimestral. Para programas: <a href="/api/que-pasa-si?dolar=10&amp;eua=-1">/api/que-pasa-si</a>.</p>''')
