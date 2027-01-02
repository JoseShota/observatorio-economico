"""El PIB por sector: qué sectores empujan a la economía, cuáles la frenan y la historia de cualquiera de los veinte.

La cuenta es la de la inflación por producto: lo que aporta un sector es lo que pesaba hace un año por lo que cambió desde entonces. Se hace con cifras originales a
precios de 2018, que son las únicas que suman exacto; el cambio de cada sector es el mismo del boletín de INEGI (cuadro 2), y lo comprueba tests/test_sectores.py.
Lo que se elige va en la dirección, /sectores?sector=construccion&periodo=2026-Q3; web/js/elige.js lo cambia sin recargar.
"""
from html import escape
from urllib.parse import urlencode

from app import canasta, renglones as r, sitio, transforma as t
from app.dibujo import mayus, num, pos

N = "\u00a0"
GRUPOS = [("terciarias", "Servicios", "los servicios"), ("secundarias", "Industria", "la industria"), ("primarias", "Campo", "el campo")]
VARIOS = {"mineria", "energia", "medios", "recreacion", "salud"}  # dos cosas o más: «ponen» y no «pone»


# ---------------------------------------------------------------- las cuentas
def _dato(X, valores, q):
    return valores[X["periodos"].index(q)] if q in X["periodos"] else None


def cuenta(X, periodo=None):
    """Cuánto cambió en un año el PIB y cuántos puntos puso cada sector, del que más al que menos. KeyError si no hay con qué comparar ese trimestre."""
    q = periodo or X["periodos"][-1]
    antes, hoy, hace = t.corre(q, 4), _dato(X, X["total"], q), _dato(X, X["total"], t.corre(q, 4))
    if not hoy or not hace:
        raise KeyError(f"No hay datos por sector para «{periodo}». Van de {t.corre(X['periodos'][0], -4)} a {X['periodos'][-1]}.")
    filas = []
    for f in X["filas"]:
        a, b = _dato(X, f["datos"], antes), _dato(X, f["datos"], q)
        if a and b:
            filas.append({k: f[k] for k in ("clave", "id", "nombre", "texto", "oficial", "grupo")} | dict(peso=round(a / hace * 100, 4), cambio=round((b / a - 1) * 100, 4), puntos=round((b - a) / hace * 100, 4)))
    return dict(periodo=q, contra=antes, pib=round((hoy / hace - 1) * 100, 4), fuente=X["fuente"], url=X["url"], nota="Cifras originales, sin ajuste estacional, a precios de 2018. Los puntos se calculan aquí y suman el cambio del PIB.",
                sectores=sorted(filas, key=lambda f: -f["puntos"]))


def historia(X, valores, anios=99):
    """El cambio en un año de un sector, trimestre por trimestre."""
    d = t.variacion({q: v for q, v in zip(X["periodos"], valores) if v}, 4)
    return [[q, round(v, 4)] for q, v in d.items() if pos(q) > pos(X["periodos"][-1]) - anios - .001]


def nivel(X, grupo):
    """Cuánto produce un grupo en cuatro trimestres, con 2018 = 100. Se suman cuatro porque la cifra original cambia mucho con la época del año."""
    d = {q: sum(v) for q, *v in zip(X["periodos"], *(f["datos"] for f in X["filas"] if f["grupo"] == grupo)) if all(v)}
    d = t.suma_movil(d, 4)
    return [[q, round(v / d["2018-Q4"] * 100, 4)] for q, v in d.items()]


# ---------------------------------------------------------------- lo que dicen
def _verbo(f, uno, varios):
    return varios if f["id"] in VARIOS or f["texto"].startswith(("los ", "las ")) else uno


def puntos(v):
    """Puntos con uno o dos decimales: 1.2, pero 0.03, para que no salga un 0.0."""
    return num(abs(v), 1 if abs(v) >= .1 else 2)


def titulo(R):
    """El sector que más empuja, o el que más frena si la economía cae, con la cifra que se lee."""
    v, sectores = round(R["pib"], 1) + 0.0, [f for f in R["sectores"] if f["grupo"]]
    f = sectores[0] if v > 0 else sectores[-1]
    if not v or f["puntos"] * v <= 0:
        return "La economía produce lo mismo que hace un año, pues lo que unos sectores sumaron otros lo restaron" if not v else f"La economía produce {num(abs(v), 1)}{N}% {'más' if v > 0 else 'menos'} que hace un año"
    if v > 0:
        return f"{mayus(f['texto'])} {_verbo(f, 'pone', 'ponen')} {puntos(f['puntos'])} de los {num(v, 1)} puntos que creció el PIB" if f["puntos"] < v else f"{mayus(f['texto'])} {_verbo(f, 'empuja', 'empujan')} el PIB {puntos(f['puntos'])} puntos, y otros sectores lo frenan"
    return f"{mayus(f['texto'])} le {_verbo(f, 'quita', 'quitan')} {puntos(f['puntos'])} puntos al PIB, que cae {num(-v, 1)}{N}%"


def _suma(R, grupo):
    return sum(f["puntos"] for f in R["sectores"] if f["grupo"] == grupo)


def relato(R):
    """Cuántos sectores crecieron y cuánto puso cada gran grupo."""
    L, v = [f for f in R["sectores"] if f["grupo"]], round(R["pib"], 1) + 0.0
    sube, baja = sum(round(f["cambio"], 1) > 0 for f in L), sum(round(f["cambio"], 1) < 0 for f in L)
    dice = f"El PIB {f'creció {num(v, 1)}' if v > 0 else f'cayó {num(-v, 1)}'}{N}% en un año." if v else "El PIB no cambió en un año."
    dice += f" De los {len(L)} sectores, {'creció' if sube == 1 else 'crecieron'} {sube} y {'cayó' if baja == 1 else 'cayeron'} {baja}."
    grupos = sorted(((x, _suma(R, g)) for g, _, x in GRUPOS), key=lambda o: -abs(o[1]))
    for lista, uno, varios in (([o for o in grupos if round(o[1], 2) > 0], "sumó", "sumaron"), ([o for o in grupos if round(o[1], 2) < 0], "restó", "restaron")):
        if lista:
            (x, p), resto = lista[0], [f"{x} {puntos(p)}" for x, p in lista[1:]]
            dice += f" {mayus(x)} {varios if x.startswith('los') else uno} {puntos(p)} puntos" + "".join(f", {o}" for o in resto[:-1]) + (f" y {resto[-1]}" if resto else "") + "."
    return dice


def titulo_sector(f, R, ultimo=True):
    """Cuánto cambió un sector. En un trimestre viejo no se dice «hace un año», porque no es el de hoy."""
    v = round(f["cambio"], 1) + 0.0
    hace = f"{_verbo(f, 'produce', 'producen')} {num(abs(v), 1)}{N}% {'más' if v > 0 else 'menos'} que" if v else f"{_verbo(f, 'produce', 'producen')} lo mismo que"
    hace = hace if f["grupo"] else f"{'suben' if v > 0 else 'bajan'} {num(abs(v), 1)}{N}% frente a" if v else "son iguales a los de"
    return f"{mayus(f['texto'])} {hace} {'hace un año' if ultimo else 'un año antes'}"


def titulo_grupos(d):
    """Cuánto cambió cada gran grupo desde 2018, del que más creció al que menos."""
    x = sorted(((round(v[-1][1] - 100, 1) + 0.0, n) for n, v in d), key=lambda o: -o[0])
    dice = lambda v, n: f"{n} {('crecieron' if n.startswith('los') else 'creció') if v > 0 else ('cayeron' if n.startswith('los') else 'cayó')} {num(abs(v), 1)}{N}%" if v else f"{n} {'están' if n.startswith('los') else 'está'} igual"
    return "Desde 2018, " + ", ".join(dice(*o) for o in x[:-1]) + " y " + dice(*x[-1])


# ---------------------------------------------------------------- la página
def _lista(filas, direccion, tope, elegido=None):
    """`tope` es el mismo en las dos listas, para que las barras se puedan comparar."""
    signo = lambda v, d: ("+" if round(v, d) > 0 else "") + num(round(v, d) + 0.0, d)
    return '<ol class="lista de-productos">' + sitio.titulos("Sector", "Puntos", "Cambio") + "".join(
        f'<li><a href="{direccion(sector=f["id"])}#sector" data-elige{" aria-current=" + chr(34) + "true" + chr(34) if f["id"] == elegido else ""}><span>{escape(f["nombre"])}</span><span class="riel"><i style="width:{abs(f["puntos"]) / tope * 100:.1f}%"></i></span>'
        f'<b>{signo(f["puntos"], 2)}</b><small>{signo(f["cambio"], 1)}{N}%</small></a></li>' for f in filas) + "</ol>"


def resumen(panel, cuantos=4):
    """Para /produccion: los sectores que más mueven el PIB, hacia arriba o hacia abajo, y el enlace a todos. Vacío si no hay datos."""
    X = panel.get("sectores")
    if not X:
        return ""
    R = cuenta(X)
    filas = sorted(R["sectores"], key=lambda f: -abs(f["puntos"]))[:cuantos]
    lista = _lista(sorted(filas, key=lambda f: -f["puntos"]), lambda sector: f"/sectores?sector={sector}", abs(filas[0]["puntos"]) or 1).replace(" data-elige", "")
    return (f'<section class="mueven"><h2>{escape(titulo(R))}</h2><p class="medida">Puntos que sumó o restó y cuánto cambió en un año, {t.periodo(R["periodo"])}. Dato original de INEGI.</p>{lista}'
            f'<p class="sigue"><a href="/sectores">Los veinte sectores del PIB</a></p></section>')


def pagina(panel, elige={}):
    X = panel.get("sectores")
    if not X:
        return sitio.marco("/sectores", "El PIB por sector", "Qué sectores empujan a la economía de México y cuáles la frenan.", '<h1>El PIB por sector</h1><p class="entrada">Los datos por sector llegan en cuanto responde el servidor.</p>', panel)
    avisos, pedido = [], elige.get("periodo") or None
    try:
        R = cuenta(X, pedido)
    except KeyError as e:
        avisos.append(e.args[0].split(". ")[0] + ". Este es el último trimestre.")
        R, pedido = cuenta(X), None
    L, q = R["sectores"], R["periodo"]
    busca = canasta._llano(elige.get("sector", "")).replace("-", " ")
    f = next((x for x in L if busca and busca in (x["id"], canasta._llano(x["nombre"]))), None)
    if busca and not f:
        avisos.append(f"No encontré el sector «{elige['sector']}». Este es el que más mueve el PIB.")
    elegido, f = f, f or max(L, key=lambda x: abs(x["puntos"]))

    def direccion(**cambia):
        x = {k: v for k, v in (dict(sector=elegido["id"] if elegido else "", periodo=pedido) | cambia).items() if v}
        return escape("/sectores" + ("?" + urlencode(x) if x else ""))
    opciones = "".join(f'<option value="{p}"{" selected" if p == q else ""}>{mayus(t.periodo(p))}</option>' for p in reversed(X["periodos"][4:]))
    escondido = f'<input type="hidden" name="sector" value="{elegido["id"]}">' if elegido else ""
    suben, bajan = [x for x in L if round(x["puntos"], 2) >= 0], [x for x in reversed(L) if round(x["puntos"], 2) < 0]
    tope = max(abs(x["puntos"]) for x in L) or 1
    parte = lambda n, filas: f'<section><h2>{n}</h2><p class="medida">Puntos del PIB y cuánto cambió el sector en un año.</p>{_lista(filas, direccion, tope, f["id"])}</section>' if filas else ""

    fila = next(x for x in X["filas"] if x["id"] == f["id"])
    suyo, todo = historia(X, fila["datos"]), historia(X, X["total"])
    serie = lambda id, nombre, datos: dict(id=id, nombre=nombre, unidad="% anual", dec=1, frec="T", datos=datos)
    figura = sitio.figura("Su cambio en un año, junto al de toda la economía", f"Cambio en un año, en %, cada trimestre hasta el {t.periodo(suyo[-1][0])}.",
                          sitio.grafica([serie(f["id"], f["nombre"], suyo), serie("pib", "PIB", todo)], f"Cambio en un año de {f['nombre']}, {num(suyo[-1][1], 1)} %, y del PIB, {num(todo[-1][1], 1)} %, en el {t.periodo(suyo[-1][0])}.",
                                        [f["nombre"], "Toda la economía"], alto=280, anios=10, rangos=True, refs=[dict(v=0, t="")]), f"Dato original, sin inflación. {X['fuente']}.", 3)
    p = f["puntos"]
    cambio = f"{'cambió' if not round(f['cambio'], 1) else 'creció' if f['cambio'] > 0 else 'cayó'} {num(abs(round(f['cambio'], 1)), 1)}{N}%"
    dice = f"{'Hace un año' if q == X['periodos'][-1] else 'Un año antes'} pesaba {num(f['peso'], 1)}{N}% del PIB. Desde entonces {cambio}, así que {'le sumó' if p >= 0 else 'le restó'} {num(abs(p), 2)} puntos."
    grupo = next((n for g, n, _ in GRUPOS if g == f["grupo"]), None)
    dentro = lambda k, v: f"<div><dt>{k}</dt><dd>{v}</dd></div>"
    oficial = f"{escape(f['oficial'])}{f', sector {f['clave']}' if f['clave'] else ''}."
    d = [(x, nivel(X, g)) for g, _, x in GRUPOS]
    grupos = sitio.figura(titulo_grupos(d), "Lo que produce cada gran parte de la economía en cuatro trimestres, sin inflación. 2018 es 100.",
                          sitio.grafica([dict(id=g, nombre=n, unidad="índice, 2018 = 100", dec=1, frec="T", datos=v) for (g, n, _), (_, v) in zip(GRUPOS, d)],
                                        "Producción de cada gran grupo con 2018 igual a 100: " + ", ".join(f"{n}, {num(v[-1][1], 1)}" for (_, n, _), (_, v) in zip(GRUPOS, d)) + ".", [n for _, n, _ in GRUPOS], alto=300, anios=10, rangos=True, refs=[dict(v=100, t="")]),
                          f"Dato original; la suma de cuatro trimestres se calcula aquí. {X['fuente']}.")
    return sitio.marco("/sectores", titulo_sector(f, R, q == X["periodos"][-1]) if elegido else titulo(R), f"{mayus(f['texto'])} en el PIB de México, {t.periodo(q)}. {dice}" if elegido else f"Cuánto puso cada uno de los veinte sectores al crecimiento del PIB de México. {mayus(t.periodo(q))}.", panel=panel, hojas=["temas"], guion="elige",
                       consulta=f"?sector={f['id']}" if elegido else "", cuerpo=f'''<p class="fecha"><a href="/produccion">Producción</a>. {mayus(t.periodo(q))}, contra el mismo trimestre de {R["contra"][:4]}.</p>
<h1>{escape(titulo(R))}</h1>
<div class="relato"><p>{escape(relato(R))}</p></div>{"".join(f'<p class="aviso">{escape(x)}</p>' for x in avisos)}
<form class="controles" action="/sectores" data-elige>{escondido}<label class="elige">Trimestre <select name="periodo" id="periodo">{opciones}</select></label><noscript><button class="boton">Ver</button></noscript></form>
<div class="par iguales">{parte("Lo que empuja", suben)}{parte("Lo que frena", bajan)}</div>
<section id="sector" class="ancla"><h2>{escape(titulo_sector(f, R, q == X["periodos"][-1]))}</h2>
<div class="par"><div>{figura}</div><dl class="lectura">{dentro("La cuenta", dice)}{dentro("Dónde está", grupo) if grupo else ""}{dentro("Cómo lo llama INEGI", oficial)}</dl></div></section>
{grupos}
<section><h2>Cómo leer estos puntos</h2><dl class="lectura en-tres"><div><dt>Qué miden</dt><dd>Cuánto del crecimiento viene de cada sector, que se obtiene al multiplicar lo que pesaba hace un año por lo que cambió. Los veinte, junto con los impuestos a los productos, suman el cambio del PIB.</dd></div>
<div><dt>Cómo se leen</dt><dd>Un sector grande mueve al PIB aunque crezca poco, mientras que uno chico necesita crecer mucho para que se note.</dd></div>
<div><dt>Con qué tener cuidado</dt><dd>Son cifras originales, así que solo se comparan con el mismo trimestre de otro año. Además, se revisan y pueden diferir una décima de la <a href="/serie/mx_pib">cifra desestacionalizada</a>.</dd></div></dl></section>
<p class="cierre">{escape(X["fuente"])}; los puntos se calculan aquí. <a href="/api/sectores?periodo={q}&amp;formato=csv" download="pib_por_sector_{q}.csv">Descargar este trimestre en CSV</a>.</p>''')
