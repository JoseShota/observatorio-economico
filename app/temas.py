"""Las páginas de tema y /temas, donde están los indicadores principales en su regla.

Un tema abre con qué pasó, en un título escrito con los datos; sigue una gráfica grande y después todas sus series, cada una en su renglón. El título y el
de la gráfica son reglas: cada uno tiene su condición aquí y su prueba en tests/test_temas.py con datos distintos. La explicación de precios, tasas,
producción y empleo es la de la Carta (app/carta.py), con las mismas cifras comprobadas.
"""
import re
from html import escape

from app import carta, decisiones, dibujo, renglones as r, sitio, transforma as t
from app.dibujo import mayus, num, pos

N = r.N
RANGO = (2, 4)
CARDINAL = "cero un dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciséis diecisiete dieciocho diecinueve veinte".split()
ORDINAL = ["", "", "segunda ", "tercera ", "cuarta ", "quinta ", "sexta ", "séptima ", "octava "]


def cuantos(n):
    return CARDINAL[n] if n < len(CARDINAL) else str(n)


def _v(s):
    """El último dato como se lee en pantalla."""
    return round(s["datos"][-1][1], r.dec(s))


def _reciente(S):
    """La inflación del mes o, si ya empezó otro mes, la de la quincena."""
    m, q = S["mx_inflacion"], S.get("mx_inflacion_q")
    return q if q and q["datos"][-1][0][:7] > m["datos"][-1][0] else m


# ---------------------------------------------------------------- qué pasó en cada tema: el título de la página
def titulo_precios(S, panel):
    v = _v(_reciente(S))
    donde = dibujo.lugar([], v, RANGO)
    return f"Los precios {'suben' if v > 0 else 'bajan'} {num(abs(v))}{N}% en un año, {donde}" if v else f"Los precios no cambian en un año, {donde}"


def titulo_tasas(S, panel):
    d = decisiones.historia(panel.get("decisiones"))[-1]
    banxico = f"Banxico {'mantuvo su tasa en' if not d['cambio'] else 'subió su tasa a' if d['cambio'] > 0 else 'bajó su tasa a'} {num(d['tasa'])}{N}%"
    a = r.ahora(S["usdmxn"], panel)
    antes = dict(map(tuple, a["datos"])).get(t.corre(a["antes"][0] if a["hoy"] else a["p"], 3))
    if not antes:
        return banxico
    cambio = (a["v"] / antes - 1) * 100
    return f"{banxico} y el dólar {'casi no cambia' if abs(cambio) < 1 else ('sube un poco' if cambio > 0 else 'baja un poco') if abs(cambio) < 3 else 'se encarece' if cambio > 0 else 'se abarata'}"


def titulo_produccion(S, panel):
    v, z = _v(S["mx_igae"]), S["mx_igae_indice"]["datos"]
    tope = max(x for _, x in z)
    falta = (1 - z[-1][1] / tope) * 100
    donde = "llega a su nivel más alto" if z[-1][1] == tope else "está casi en su máximo" if falta < .5 else f"está {num(falta, 1)}{N}% debajo de su máximo"
    return f"La economía produce {f'{num(abs(v), 1)}{N}% ' + ('más' if v > 0 else 'menos') + ' que' if v else 'lo mismo que'} hace un año y {donde}"


def titulo_empleo(S, panel):
    v = _v(S["mx_desempleo"])
    if "mx_informalidad" not in S:
        return f"La desocupación es de {num(v, 1)}{N}%"
    i = S["mx_informalidad"]["datos"][-1][1]
    parte = "más de la mitad" if i > 52 else "cerca de la mitad" if i >= 48 else f"{round(i)} de cada cien"
    return f"La desocupación es de {num(v, 1)}{N}%, {'pero' if v < 5 and i >= 48 else 'y'} {parte} de quienes trabajan son informales"


def titulo_finanzas(S, panel):
    """El déficit de doce meses y si es mayor o menor que el de un año antes, con la cifra que se lee."""
    s = S["mx_balance"]
    v, antes = _v(s), r.anio_antes(s, r.ahora(s, panel))
    if not v:
        return "En doce meses, el sector público gastó lo mismo que recibió"
    antes = antes and round(antes, 1)
    cambio = "" if not antes or antes * v < 0 else ", igual que hace un año" if antes == v else f", {'mayor' if abs(v) > abs(antes) else 'menor'} que hace un año"
    return f"El {'déficit' if v < 0 else 'superávit'} del sector público es de {num(abs(v), 1)}{N}% del PIB{cambio}"


PAISES = [("us_imp_mexico", "México"), ("us_imp_china", "China"), ("us_imp_canada", "Canadá")]


def titulo_externo(S, panel):
    v = {n: _v(S[i]) for i, n in PAISES}
    mas, menos = [n for n in v if v[n] > v["México"]], [n for n in v if v[n] < v["México"]]
    if not mas and len(menos) == 2:
        return f"México le vende a Estados Unidos más que China y que Canadá: {num(v['México'], 1)}{N}% de lo que importa"
    if mas:
        return f"{' y '.join(mas)} le {'venden' if len(mas) > 1 else 'vende'} a Estados Unidos más que México, que pone {num(v['México'], 1)}{N}% de lo que importa"
    return f"México pone {num(v['México'], 1)}{N}% de lo que importa Estados Unidos"


def titulo_bienestar(S, panel):
    (a, x), (b, y) = [(p, round(v, 1)) for p, v in S["mx_pobreza"]["datos"][-2:]]
    return f"La pobreza {'bajó' if y < x else 'subió'} de {num(x, 1)} a {num(y, 1)}{N}% de la población entre {a} y {b}" if x != y else f"La pobreza se mantuvo en {num(y, 1)}{N}% de la población entre {a} y {b}"


# ---------------------------------------------------------------- la gráfica grande de cada tema, con su hallazgo
def _diez(datos):
    return [o for o in datos if pos(o[0]) > pos(datos[-1][0]) - 10.001]


def _con(s):
    """La serie con los decimales con que se escribe."""
    return s | dict(dec=r.dec(s))


def figura_precios(S, panel):
    m, s, a = S["mx_inflacion"], S["mx_subyacente"], _reciente(S)
    w = r.ventana(m["datos"])
    arriba, x = sum(round(v, 2) > RANGO[1] for _, v in w), a["datos"][-1]
    marca = dict(p=x[0], v=x[1]) if a is not m else None
    titulo = f"En diez años, la inflación estuvo arriba de 4{N}% en {arriba} de {len(w)} meses" if arriba else f"En diez años, la inflación nunca estuvo arriba de 4{N}%"
    return sitio.figura(titulo, f"Inflación anual en %, cada mes{' y la última quincena' if marca else ''}. La subyacente quita lo más volátil.",
                        sitio.grafica([m, s], f"Diez años de inflación anual. El último dato es {num(x[1])} %, en {t.periodo(x[0])}. La subyacente está en {num(s['datos'][-1][1])} %.", ["General", "Subyacente"],
                                      alto=320, anios=10, rangos=True, banda=list(RANGO), nombre="Rango de Banxico", notas=dibujo.extremos(_diez(m["datos"])), marca=marca),
                        f"Dato original. {m['fuente']}.")


def figura_tasas(S, panel):
    b, f, d = S["mx_tasa_objetivo"], S["us_tasa_fed"], S["dif_tasas"]["datos"]
    v = round(d[-1][1], 2)
    alto, bajo = r.desde(d, True), r.desde(d, False)  # desde cuándo no estaba tan arriba y tan abajo
    lejos = lambda q: q is None or pos(d[-1][0]) - pos(q) > 1
    cola = "" if not (lejos(alto) or lejos(bajo)) else f", {'lo menos' if lejos(bajo) else 'lo más'} desde {t.periodo(q) if (q := bajo if lejos(bajo) else alto) else 'que hay datos, en ' + t.periodo(d[0][0])}"
    titulo = f"Banxico tiene su tasa {num(abs(v))} puntos {'arriba' if v > 0 else 'debajo'} de la Reserva Federal{cola}" if v else "La tasa de Banxico es igual a la de la Reserva Federal"
    return sitio.figura(titulo, "Tasa de cada banco central al cierre del mes, en %. La de la Reserva Federal es el tope de su rango.",
                        sitio.grafica([b, f], f"Tasa de Banxico, hoy en {num(b['datos'][-1][1])} %, y tope de la tasa de la Reserva Federal, hoy en {num(f['datos'][-1][1])} %.", ["Banxico", "Reserva Federal"],
                                      alto=280, anios=10, rangos=True, notas=dibujo.extremos(_diez(b["datos"]))[:1]), f"{b['fuente']} y {f['fuente']}.")


def figura_produccion(S, panel):
    z = _con(S["mx_igae_indice"])
    v = round(z["datos"][-1][1] - 100, 1)
    titulo = f"La economía produce {num(abs(v), 1)}{N}% {'más' if v > 0 else 'menos'} que en el promedio de 2018" if v else "La economía produce lo mismo que en el promedio de 2018"
    return sitio.figura(titulo, "Nivel de la actividad económica (IGAE), sin inflación. El promedio de 2018 es 100.",
                        sitio.grafica([z], f"Nivel de la actividad económica, hoy en {num(z['datos'][-1][1], 1)}.", alto=300, anios=10, rangos=True, refs=[dict(v=100, t="")],
                                      notas=dibujo.extremos(_diez(z["datos"]), 1)[1:]), f"Dato desestacionalizado, es decir, ya sin los efectos de cada temporada. {z['fuente']}.")


def figura_empleo(S, panel):
    m, u = _con(S["mx_desempleo"]), S["us_desempleo"]
    otro = dict(map(tuple, u["datos"]))
    w = [(v, otro[p]) for p, v in r.ventana(m["datos"]) if p in otro]
    n = sum(round(a, 1) < round(b, 1) for a, b in w)
    cual, cuantas = ("menor", n) if n >= len(w) / 2 else ("mayor", sum(round(a, 1) > round(b, 1) for a, b in w))
    titulo = f"En diez años, la desocupación de México fue {cual} que la de Estados Unidos en {cuantas} de {len(w)} meses"
    return sitio.figura(titulo, "Personas que no trabajan y buscan empleo, % de quienes trabajan o buscan trabajo.",
                        sitio.grafica([m, u], f"Desocupación de México, hoy en {num(m['datos'][-1][1], 1)} %, y de Estados Unidos, en {num(u['datos'][-1][1], 1)} %.", ["México", "Estados Unidos"], alto=300, anios=10, rangos=True),
                        f"Datos desestacionalizados, es decir, ya sin los efectos de cada temporada. {m['fuente']} y {u['fuente']}.")


def figura_externo(S, panel):
    L = [S[i] for i, _ in PAISES]
    cambio = {n: round(_diez(s["datos"])[-1][1] - _diez(s["datos"])[0][1], 1) for (_, n), s in zip(PAISES, L)}
    mueve = lambda n: f"{n} {'ganó' if cambio[n] > 0 else 'perdió'} {num(abs(cambio[n]), 1)} puntos" if cambio[n] else f"{n} quedó igual"
    w = _diez(L[0]["datos"])
    return sitio.figura(f"En diez años, {mueve('China')} en las compras de Estados Unidos y {mueve('México')}", f"Parte de las importaciones de bienes de Estados Unidos, %, suma de doce meses. El cambio va de {t.periodo(w[0][0])} a {t.periodo(w[-1][0])}.",
                        sitio.grafica(L, "Parte de las importaciones de Estados Unidos que viene de cada país: " + ", ".join(f"{n}, {num(_v(s), 1)} %" for (_, n), s in zip(PAISES, L)) + ".", [n for _, n in PAISES], alto=320, anios=10, rangos=True),
                        f"Dato original, en dólares; la suma de doce meses se calcula aquí. {L[0]['fuente']}.")


def figura_finanzas(S, panel):
    g, i = _con(S["mx_gasto"]), _con(S["mx_ingresos"])
    va = lambda s: (round(_diez(s["datos"])[0][1], 1), round(s["datos"][-1][1], 1))
    (a, b), (x, y) = va(g), va(i)
    pasa = lambda de, a_: f"pasó de {num(de, 1)} a {num(a_, 1)}" if de != a_ else f"sigue en {num(a_, 1)}"
    pasan = pasa(x, y).replace("pasó", "pasaron").replace("sigue", "siguen")
    return sitio.figura(f"En diez años, el gasto {pasa(a, b)}{N}% del PIB y los ingresos {pasan}{N}%", "Lo que gastó y lo que recibió el sector público en doce meses, % del PIB. La distancia entre las dos líneas es el déficit.",
                        sitio.grafica([g, i], f"Gasto del sector público, {num(b, 1)} % del PIB, e ingresos, {num(y, 1)} %.", ["Gasto", "Ingresos"], alto=300, anios=10, rangos=True),
                        f"Dato original; la suma de doce meses y su parte del PIB se calculan aquí. {g['fuente']}.")


def figura_bienestar(S, panel):
    D = panel["deciles"]
    v = D["valores"]
    filas = "".join(f'<div{" class=" + chr(34) + "orilla" + chr(34) if i in (0, 9) else ""}><span>{"1, más pobre" if not i else "10, más rico" if i == 9 else i + 1}</span><i style="width:{x / max(v) * 100:.1f}%"></i><b>{num(x / 1000, 1)}</b></div>' for i, x in enumerate(v))
    return sitio.figura(f"Un hogar del grupo más rico recibe {num(v[9] / v[0], 0)} veces lo que uno del más pobre",
                        f"Ingreso promedio por hogar en {D['anio']}, miles de pesos por trimestre. Cada grupo, o decil, es uno de cada diez hogares, ordenados por ingreso.",
                        f'<div class="deciles">{filas}</div>', f"Calculado aquí con los microdatos de la ENIGH de INEGI. El promedio de todos es {num(D['promedio'] / 1000, 1)}.")


# ---------------------------------------------------------------- lo que solo lleva un tema
def expectativas(S, panel):
    """La encuesta de Banxico a especialistas: a dónde creen que va la tasa y lo demás. None si no hay clave para leerla."""
    x = panel.get("expectativas")
    if not x or len(x.get("tasa") or []) < 2:
        return ""
    ruta, fin = [round(v, 2) for _, v in x["tasa"]], x["tasa"][-1]
    if len(set(ruta)) == 1:
        titulo = f"Los especialistas esperan que la tasa siga en {num(ruta[0])}{N}% hasta el {t.periodo(fin[0])}"
    else:
        titulo = f"Los especialistas esperan que la tasa {'baje' if ruta[-1] < ruta[0] else 'suba'} de {num(ruta[0])} a {num(ruta[-1])}{N}% al {t.periodo(fin[0])}" if ruta[0] != ruta[-1] else \
            f"Los especialistas esperan que la tasa se mueva y vuelva a {num(ruta[-1])}{N}% al {t.periodo(fin[0])}"
    anios, filas = sorted({p[:4] for p, _ in x["tasa"]}), {"Tasa de Banxico al cierre": {p[:4]: num(v) + N + "%" for p, v in x["tasa"] if p.endswith("Q4")}}
    for y in x["filas"]:  # «Inflación al cierre de 2027» va en el renglón «Inflación al cierre» y en la columna 2027
        que, _, anio = y["nombre"].rpartition(" de ")
        filas.setdefault({"PIB": "Crecimiento del PIB", "Dólar al cierre": "Dólar al cierre, pesos"}.get(que, que), {})[anio] = num(y["valor"], 1 if que == "PIB" else 2) + (N + "%" if "%" in y["unidad"] else "")
        anios = sorted({*anios, anio})
    tabla = "".join(f"<tr><th scope={chr(34)}row{chr(34)}>{escape(q)}</th>{''.join(f'<td>{escape(v.get(a, '—'))}</td>' for a in anios)}</tr>" for q, v in filas.items())
    trimestres = "; ".join(f"{t.periodo(p)}, {num(v)}{N}%" for p, v in x["tasa"])
    return (f'<section class="esperan"><h2>{escape(titulo)}</h2><p class="ayuda">Encuesta de Banxico, {t.periodo(x["fecha"])}. Cada cifra es la mediana, es decir, la respuesta de en medio{'. Una raya quiere decir que no hay dato' if any(a not in v for v in filas.values() for a in anios) else ''}.</p>'
            f'<table><thead><tr><th>Lo que esperan</th>{"".join(f"<th>{a}</th>" for a in anios)}</tr></thead><tbody>{tabla}</tbody></table>'
            f'<details><summary>La tasa, trimestre por trimestre</summary><p class="ayuda">{trimestres}.</p></details></section>')


def plazos(S, panel):
    """La curva de tasas y, abajo, lo que esperan los especialistas."""
    from app import curva_html  # aquí, porque también usa los renglones
    return "".join(intenta(x, S, panel) or "" for x in (curva_html.resumen, expectativas))


def aportan(S, panel):
    """Los sectores que más mueven el PIB, con el enlace a los veinte, y quién compra lo que se produce."""
    from app import demanda_html, sectores_html  # sus páginas usan este módulo
    return "".join(intenta(x, panel) or "" for x in (sectores_html.resumen, demanda_html.resumen))


# ---------------------------------------------------------------- las siete páginas
class Tema:
    def __init__(self, ruta, id, nombre, descripcion, titulo, figura, grupos, partes=(), idea="", sigue="", extra=None, omite=None, principal=None):
        self.ruta, self.id, self.nombre, self.descripcion, self.titulo, self.figura, self.grupos = ruta, id, nombre, descripcion, titulo, figura, grupos
        self.partes, self.idea, self.sigue, self.extra, self.omite, self.principal = partes, idea, sigue, extra, omite, principal


TEMAS = [
    Tema("/precios", "precios", "Precios", "Qué tan rápido suben los precios en México y qué esperan los especialistas.", titulo_precios, figura_precios, [
        ("Cuánto suben en un año", ["mx_inflacion_q", "mx_subyacente_q", "mx_inflacion", "mx_subyacente", "mx_inflacion_alimentos"]),
        ("El último mes", ["mx_inflacion_mes", "mx_sorpresa"]),
        ("Lo que esperan los especialistas y el mercado", ["mx_esperada_mes", "mx_esperada_mes_siguiente", "mx_esperada_12m", "mx_esperada_4a", "mx_implicita"]),
        ("Estados Unidos", ["us_inflacion"])], partes=["precios"], principal="mx_inflacion", omite="Con ello |Lleva ", sigue='<a href="/productos">Qué productos mueven la inflación</a> <a href="/camino">Cuándo regresa a la meta</a> <a href="/tu-inflacion">Tu propia inflación</a>'),
    Tema("/tasas", "monetaria", "Tasas y peso", "Cuánto cuesta el dinero en México: la tasa de Banxico, los bonos, el crédito y el tipo de cambio.", titulo_tasas, figura_tasas, [
        ("Lo que deciden los bancos centrales", ["mx_tasa_objetivo", "us_tasa_fed", "dif_tasas"]),
        ("La tasa, descontada la inflación", ["mx_tasa_real_ex", "mx_tasa_real"]),
        ("Lo que se paga por prestarle al gobierno", ["mx_cetes28", "mx_cetes364", "mx_bono10", "mx_udi10", "us_bono10"]),
        ("El crédito de los bancos y el efectivo, sin inflación", ["mx_credito", "mx_credito_empresas", "mx_credito_consumo", "mx_credito_vivienda", "mx_efectivo"]),
        ("El peso", ["usdmxn", "mx_tcr", "mx_reservas"])], partes=["banxico", "dolar"], principal="mx_tasa_objetivo", omite="La diferencia |Con ello, la diferencia |La decisión se tomó antes |Así, comprar cien |Las remesas |Llegan ", extra=plazos, sigue='<a href="/junta">Qué tasa pediría una regla</a>'),
    Tema("/produccion", "produccion", "Producción", "Cuánto produce México: el PIB y sus sectores, la actividad de cada mes, la industria, el consumo y la inversión.", titulo_produccion, figura_produccion, [
        ("El PIB y sus tres grandes partes", ["mx_pib", "mx_pib_primarias", "mx_pib_secundarias", "mx_pib_terciarias"]),
        ("Toda la economía, mes por mes", ["mx_igae", "mx_igae_indice", "mx_adelantado"]),
        ("La industria", ["mx_industria", "mx_construccion", "mx_manufactura"]),
        ("Quién gasta", ["mx_demanda", "mx_consumo", "mx_inversion", "mx_menudeo", "mx_confianza"]),
        ("Estados Unidos, el principal cliente", ["us_pib", "us_industria"])], partes=["actividad"], principal="mx_igae", extra=aportan, idea="El PIB es la suma de todo lo que se produce, aunque llega tarde y se revisa. Por ello conviene seguir también los indicadores de cada mes, que muestran antes hacia dónde va."),
    Tema("/empleo", "empleo", "Empleo", "Quién trabaja en México y cuánto gana.", titulo_empleo, figura_empleo, [
        ("Quién trabaja", ["mx_desempleo", "mx_informalidad", "mx_subocupacion", "mx_participacion"]),
        ("El empleo formal", ["mx_imss", "mx_imss_puestos", "mx_immex"]),
        ("Cuánto gana", ["mx_minimo", "mx_minimo_real", "mx_salario_real", "mx_salario_nominal"]),
        ("Estados Unidos", ["us_desempleo", "us_nomina"])], partes=["empleo"], principal="mx_desempleo", omite="En México la desocupación ", idea="En México la desocupación casi siempre es baja, por lo que dice poco por sí sola. La señal está más bien en la informalidad, en las horas que se trabajan y en el salario real.",
         sigue='<a href="/estados">La desocupación y la informalidad de cada estado</a>'),
    Tema("/exterior", "externo", "Sector externo", "Qué vende México, a quién, cuánto arancel paga y qué tan incierto está el mundo.", titulo_externo, figura_externo, [
        ("Lo que México vende y compra", ["mx_exportaciones", "mx_importaciones", "mx_balanza"]),
        ("Su lugar en las compras de Estados Unidos", ["us_imp_mexico", "us_imp_china", "us_imp_canada"]),
        ("Lo que cobra Estados Unidos por entrar", ["us_arancel_mexico", "us_arancel_canada", "us_arancel_china", "us_arancel"]),
        ("La inversión que llega de fuera", ["mx_ied", "mx_ied_nueva"]),
        ("Remesas, viajeros y petróleo", ["mx_remesas_mes", "mx_viajeros", "petroleo_mexico", "petroleo_wti"]),
        ("Incertidumbre, riesgo y condiciones financieras", ["mx_incertidumbre", "us_incertidumbre_comercial", "riesgo_geopolitico", "us_condiciones"])], partes=["externo"], principal="us_imp_mexico", idea="Alrededor de cuatro quintas partes de lo que México exporta va a Estados Unidos, por lo que aquí se siente cuando la industria de ese país se frena o se acelera.",
         sigue='<a href="/mundo">México frente a otras siete economías</a>'),
    Tema("/finanzas", "finanzas", "Finanzas públicas", "Cuánto recibe, cuánto gasta y cuánto debe el sector público de México, como parte del PIB.", titulo_finanzas, figura_finanzas, [
        ("Lo que entra y lo que sale", ["mx_balance", "mx_ingresos", "mx_tributarios", "mx_gasto"]),
        ("Lo que se debe", ["mx_deuda", "mx_intereses", "mx_balance_primario"])], principal="mx_balance", idea="Hay déficit cuando se gasta más de lo que se recibe, y lo que falta se pide prestado con intereses. Por ello, el déficit, la deuda y los intereses se leen juntos "
         "y como parte del PIB, que es de donde el país los paga."),
    Tema("/bienestar", "bienestar", "Bienestar", "Pobreza, desigualdad e ingreso de los hogares en México.", titulo_bienestar, figura_bienestar, [
        ("Pobreza", ["mx_pobreza", "mx_pobreza_intl"]),
        ("Desigualdad", ["mx_gini", "mx_razon_deciles"]),
        ("Ingreso y salud", ["mx_pib_pc", "mx_remesas", "mx_esperanza"])], principal="mx_pobreza", idea="La pobreza, la desigualdad y el ingreso se miden cada uno o dos años, así que sirven más para juzgar una década que un trimestre."),
]
DE = {x.id: x for x in TEMAS}


def intenta(funcion, *x):
    """Si a una pieza le falta su serie, esa pieza no sale y lo demás sigue."""
    try:
        return funcion(*x)
    except (AttributeError, IndexError, KeyError, StopIteration, TypeError, ValueError, ZeroDivisionError):
        return None


def parrafos(panel, partes, omite=None, tema=None):
    """Lo que dice la Carta de este tema, sin las oraciones que aquí ya dice un título (`omite`, cómo empiezan). En cursiva, lo que interpretamos.
    `tema` junta las oraciones que la Carta pone en otras partes y son de este: un párrafo por parte. Las de otras series (`aparte`) también llevan el suyo."""
    C = carta.arma(panel)["partes"]
    P = {p["id"]: [f"<b>{escape(p['titulo'])}.</b> " if len(partes) > 1 else ""] + [[f for f in p["frases"] if ("aparte" in f) == cual] for cual in (False, True)] for p in C} | {tema: [""] + [[f for f in p["frases"] if f.get("tema") == tema] for p in C]}
    frase = lambda f: f'<em>{escape(carta.llano(f["texto"]))}</em>' if f["tipo"] == "lectura" else escape(carta.llano(f["texto"]))
    salen = [(P[k][0] if not n else "", [frase(f) for f in L if not (omite and re.match(omite, f["texto"]))]) for k in partes if k in P for n, L in enumerate(P[k][1:])]
    return "".join(f"<p>{nombre}{' '.join(L)}</p>" for nombre, L in salen if L)


def pagina(x, panel):
    from app import serie_html  # aquí, porque también usa los temas
    S = r.series(panel)
    titulo, figura, extra = intenta(x.titulo, S, panel) or x.nombre, intenta(x.figura, S, panel) or "", x.extra and intenta(x.extra, S, panel) or ""
    texto = intenta(parrafos, panel, x.partes, x.omite, x.id) or "" if x.partes else ""
    idea = f"<p>{escape(x.idea)}</p>" if x.idea else ""
    con_rango = any((S.get(i) or {}).get("id") in ("mx_inflacion", "mx_subyacente") for _, ids in x.grupos for i in ids)
    grupos = "".join(r.grupo(n, ids, panel, r.CORTO) for n, ids in x.grupos)
    ficha = intenta(lambda: r.cotizacion(_reciente(S) if x.principal == "mx_inflacion" else S[x.principal], panel, r.CORTO.get(x.principal), serie_html.siguiente(x.principal, panel))) or ""
    return sitio.marco(x.ruta, titulo, x.descripcion, panel=panel, hojas=["temas"], guion="graficas", cuerpo=f'''<div class="abre"><div><p class="fecha">{escape(x.nombre)}.{" <em>En cursiva, lo que interpretamos.</em>" if "<em>" in texto else ""}</p>
<h1>{escape(titulo)}</h1>
<div class="relato">{texto}{idea}</div></div>{ficha}</div>
{figura}{f'<p class="sigue">{x.sigue}</p>' if x.sigue else ""}{extra}
<div class="todas">{r.clave(con_rango)}{r.TITULOS}{grupos}</div>
<p class="cierre">Cada nombre lleva a la página de su serie, donde están toda su historia y la descarga. <a href="/aprender">Cómo leer un dato</a>.</p>''')


# ---------------------------------------------------------------- /temas
PRINCIPALES = [
    ("precios", {"mx_inflacion_q": "Inflación", "mx_subyacente_q": "Inflación subyacente", "mx_esperada_12m": "Inflación esperada a un año"}, [("/productos", "Por producto")]),
    ("monetaria", {"mx_tasa_objetivo": "Tasa de Banxico", "mx_tasa_real_ex": "Tasa de Banxico, sin inflación", "us_tasa_fed": "Tasa de la Reserva Federal", "usdmxn": "Pesos por dólar"}, []),
    ("produccion", {"mx_pib": "PIB", "mx_igae": "Actividad económica, cada mes", "mx_industria": "Industria", "mx_consumo": "Consumo de los hogares", "mx_inversion": "Inversión"}, [("/sectores", "El PIB por sector")]),
    ("empleo", {"mx_desempleo": "Desocupación", "mx_informalidad": "Informalidad", "mx_imss": "Empleo formal en el IMSS", "mx_salario_real": "Salario en las fábricas, sin inflación"}, [("/estados", "Por estado")]),
    ("externo", {"us_imp_mexico": "México en las compras de Estados Unidos", "mx_ied": "Inversión extranjera directa", "mx_remesas_mes": "Remesas", "petroleo_wti": "Petróleo"}, [("/mundo", "México y el mundo")]),
    ("finanzas", {"mx_balance": "Balance del sector público", "mx_deuda": "Deuda pública"}, []),
    ("bienestar", {"mx_pobreza": "Pobreza", "mx_gini": "Desigualdad"}, [])]
MENSUAL = dict(mx_inflacion_q="mx_inflacion", mx_subyacente_q="mx_subyacente")


def _principales(S):
    """Los indicadores de /temas. La inflación es la de la quincena solo si es más nueva que la del mes."""
    m = _reciente(S)["id"] == "mx_inflacion"
    return [(k, {MENSUAL.get(i, i) if m else i: n for i, n in d.items()}, extra) for k, d, extra in PRINCIPALES]


def fuera_de_lo_comun(S, panel):
    """Los indicadores principales que están en uno de los extremos de su regla, o fuera del rango de Banxico, con su palabra."""
    L = []
    for _, d, _ in _principales(S):
        for i, n in d.items():
            if i in S and (donde := r.lugar(S[i], r.ahora(S[i], panel))) and donde not in ("alto", "bajo", "normal") and not donde.startswith("dentro"):
                L.append((n, donde))
    return L


def titulo_cuadro(S, panel):
    n = len(fuera_de_lo_comun(S, panel))
    return "Ningún indicador principal está fuera de lo común" if not n else "Un indicador principal está fuera de lo común" if n == 1 else f"{mayus(cuantos(n))} indicadores principales están fuera de lo común"


def cuadro(panel):
    S = r.series(panel)
    titulo, fuera = intenta(titulo_cuadro, S, panel) or "La economía de México, por tema", intenta(fuera_de_lo_comun, S, panel) or []
    cuales = "; ".join(f"<b>{escape(n)}</b>, {escape(donde)}" for n, donde in fuera)
    grupos = ""
    for k, d, extra in _principales(S) if "mx_inflacion" in S else PRINCIPALES:
        x = DE[k]
        enlaces = [(x.ruta, f"Las {sum(len(ids) for _, ids in x.grupos)} series de {x.nombre}"), *extra]
        grupos += r.grupo(x.nombre, d, panel, d, enlace=x.ruta, cola=f'<p class="mas">{" ".join(f"<a href={chr(34)}{u}{chr(34)}>{escape(n)}</a>" for u, n in enlaces)}</p>')
    return sitio.marco("/temas", titulo, "Los indicadores principales de la economía mexicana, cada uno frente a sus últimos diez años.", panel=panel, hojas=["temas"], cuerpo=f'''<h1>{escape(titulo)}</h1>
<p class="entrada">{f"{cuales}." if cuales else "Cada renglón compara el último dato con los de diez años."}</p>
<div class="todas cuadro">{r.clave()}{r.TITULOS}{grupos}</div>
<p class="cierre">Un indicador está fuera de lo común cuando es más alto, o más bajo, que nueve de cada diez datos de los últimos diez años, o cuando sale del rango de Banxico. Eso no dice si la noticia es buena o mala.</p>''')


RUTAS = {x.ruta: (lambda panel, x=x: pagina(x, panel)) for x in TEMAS} | {"/temas": cuadro}
