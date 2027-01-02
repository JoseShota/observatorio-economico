"""La página de una serie, /serie/{id}: su último dato en su regla, cómo se lee, toda su historia y de dónde sale.

Sirve igual para todas las del catálogo. Lo que dice el título de la gráfica y las oraciones de arriba son reglas; su prueba está en tests/test_temas.py.
"""
import re
from html import escape

from app import buscadores, carta, catalogo, cruza, decisiones, dibujo, fichas, renglones as r, revisiones, sitio, temas, transforma as t
from app.dibujo import mayus, num

N = r.N
FRECUENCIA = dict(Q="Un dato cada quincena.", M="Un dato cada mes.", T="Un dato cada trimestre.", A="Un dato cada año o cada dos.")
UN_ANIO = dict(Q=24, M=12, T=4)
# Con qué nombre del calendario sale cada serie de INEGI, por el principio de su nemónico. Va primero lo que no está en el calendario con su propio nombre.
SALE_CON = [("INPC", "Inflación del mes"), ("INDMANT", "Actividad industrial")]
DECIDE = dict(mx_tasa_objetivo="Decisión de Banxico", us_tasa_fed="Decisión de la Reserva Federal")


def _nemonicos():
    return {s["id"]: s["nem"] for s in catalogo.SERIES if s["nem"]}


def siguiente(id, panel):
    """El día en que sale el siguiente dato, si está en el calendario oficial."""
    if id in DECIDE:
        return next((x["fecha"] for x in decisiones.guardado()["proximas"] if x["nombre"] == DECIDE[id] and x["fecha"] > carta.hoy().isoformat()), None)
    nem = _nemonicos().get(id)
    nombre = nem and next((n for clave, n in catalogo.CALENDARIO + SALE_CON if nem.startswith(clave)), None)
    return next((x["fecha"] for x in panel.get("calendario") or [] if nombre in x["nombres"]), None) if nombre else None


def _el(p):
    """Un periodo con su artículo: la primera quincena de…, el tercer trimestre de…, noviembre de…"""
    return ("la " if "q" in p else "el " if "Q" in p else "") + t.periodo(p)


def _en(p):
    return "en " + _el(p)


def cambio(s, a):
    """Qué cambió, en una o dos oraciones: contra el dato anterior y contra un año antes."""
    d = r.dec(s)
    v, x = round(a["v"], d), round(a["antes"][1], d)
    if s["frec"] == "A":
        antes, ahora_ = f"de {a['antes'][0]} a {a['p']}", r.cifra(v, s)
        return f"{mayus(antes)} {'subió' if v > x else 'bajó'} de {num(x, d)} a {ahora_}." if v != x else f"{mayus(antes)} se mantuvo en {ahora_}."
    ref = t.corre(a["p"][:7] if a["hoy"] is not None else a["p"], UN_ANIO[s["frec"]])
    hace = dict(map(tuple, a["datos"])).get(ref)
    if a["hoy"] is not None:  # un día se compara con promedios de un mes, y se dice
        return f"El promedio de {t.periodo(a['antes'][0])} fue de {r.cifra(x, s)}" + (f" y el de {t.periodo(ref)}, de {r.cifra(hace, s)}." if hace is not None else ".")
    en = mayus(_en(a["p"]))
    frase = f"{en} {'subió' if v > x else 'bajó'} de {num(x, d)} a {r.cifra(v, s)}." if v != x else f"{en} se mantuvo en {r.cifra(v, s)}."
    return frase + (f" Un año antes era de {r.cifra(hace, s)}." if hace is not None else "")


def titulo_historia(s, a):
    """Lo que se ve en toda la serie: si hoy es su punto más alto o más bajo, o cuáles fueron."""
    D, d = a["datos"] + ([[a["p"], a["v"]]] if a["hoy"] is not None else []), r.dec(s)
    v = round(D[-1][1], d)
    alto, bajo = ((p, round(x, d)) for p, x in (f(D[:-1], key=lambda o: o[1]) for f in (max, min)))  # el mes exacto, que es el que lleva letrero en la gráfica
    for (p, x), pasa, cual in ((alto, v >= alto[1], "alto"), (bajo, v <= bajo[1], "bajo")):
        if pasa:
            return f"Está en su punto más {cual} desde que empieza la serie, {_en(D[0][0])}" if v != x else f"Está en su punto más {cual}, igual que {_en(p)}"
    return f"Desde {_el(D[0][0])}, lo más alto fue {r.cifra(alto[1], s)}, {_en(alto[0])}, y lo más bajo, {r.cifra(bajo[1], s)}, {_en(bajo[0])}"


def acompana(s, S):
    """La primera serie con la que conviene leerla, si se mide en lo mismo y puede ir en la misma gráfica."""
    return next((S[i] for i in fichas.FICHAS[s["id"]]["junto"] if i in S and S[i]["unidad"] == s["unidad"] and S[i]["frec"] == s["frec"]), None)


def historia(s, a, S):
    otra, f, d = acompana(s, S), fichas.FICHAS[s["id"]], r.dec(s)
    s, otra = s | dict(dec=d, datos=a["datos"]), otra and otra | dict(dec=r.dec(otra))
    completa = a["datos"] + ([[a["p"], a["v"]]] if a["hoy"] is not None else [])
    opciones = dict(alto=320, rangos=s["frec"] != "A", notas=[o for o in dibujo.extremos(completa, d) if o["p"] != a["p"]])
    if f["rango"]:
        opciones |= dict(banda=f["rango"], nombre="Rango de Banxico")
    elif s["id"] in REFERENCIA:
        opciones["refs"] = [REFERENCIA[s["id"]]]
    elif min(v for _, v in s["datos"]) < 0:
        opciones["refs"] = [dict(v=0, t="")]
    if a["hoy"] is not None:
        opciones["marca"] = dict(p=a["p"], v=a["v"])
    grafica = sitio.grafica([s, otra] if otra else [s], f"{s['nombre']}: {r.cifra(a['v'], s)} en {t.periodo(a['p'])}. La primera observación es de {t.periodo(s['datos'][0][0])}.",
                            [r.corto(s), r.corto(otra)] if otra else (), **opciones)
    pie = f"Hasta {_el(s['calculada'])}, y donde INEGI no da el dato en abierto, se calcula aquí con sus índices." if s.get("calculada") else ""
    return sitio.figura(titulo_historia(s, a), f"{MEDIDA.get(s['unidad'], mayus(s['unidad']))}{', promedio de cada mes y último día' if a['hoy'] is not None else ''}.", grafica, " ".join(x for x in (fichas.clase(s["id"]), pie, f"{s['fuente']}.") if x))


MEDIDA = {"%": "Tasa en %", "% anual": "Cambio en un año, en %", "% mensual": "Cambio en el mes, en %"}
REFERENCIA = dict(mx_confianza=dict(v=50, t="50: tantas respuestas buenas como malas"), mx_adelantado=dict(v=100, t="Tendencia"), mx_igae_indice=dict(v=100, t="Promedio de 2018"))


def tabla(s):
    """Todos los datos, del más nuevo al más viejo: un renglón por año, o por mes si es quincenal."""
    d, D = r.dec(s), dict(map(tuple, s["datos"]))
    if s["frec"] == "A":
        return "<table><thead><tr><th>Año</th><th>Dato</th></tr></thead><tbody>" + "".join(f"<tr><th scope='row'>{p}</th><td>{num(v, d)}</td></tr>" for p, v in reversed(D.items())) + "</tbody></table>"
    partes = dict(M=[f"-{m:02d}" for m in range(1, 13)], T=[f"-Q{i}" for i in range(1, 5)], Q=["-q1", "-q2"])[s["frec"]]
    nombres = dict(M=[m[:3] for m in t.MESES], T=["Trim. 1", "Trim. 2", "Trim. 3", "Trim. 4"], Q=["1.ª quincena", "2.ª quincena"])[s["frec"]]
    renglones = sorted({p[:7] if s["frec"] == "Q" else p[:4] for p in D}, reverse=True)
    filas = "".join(f"<tr><th scope='row'>{dibujo.corto(x) if len(x) == 7 else x}</th>" + "".join(f"<td>{num(D[x + y], d) if x + y in D else ''}</td>" for y in partes) + "</tr>" for x in renglones)
    return f"<table><thead><tr><th>{'Mes' if s['frec'] == 'Q' else 'Año'}</th>{''.join(f'<th>{n}</th>' for n in nombres)}</tr></thead><tbody>{filas}</tbody></table>"


def correcciones(s, anotadas):
    """Lo que la fuente cambió después de publicarlo, según nuestro registro."""
    if s["directa"] is None:
        return "<p>Esta serie se calcula con otras, así que cambia cuando la fuente corrige una de ellas.</p>"
    x = [y for y in anotadas if y["antes"] is not None]
    if not x:
        return "<p>Ninguna cifra ha cambiado desde el 26 de diciembre de 2026, cuando empezó nuestro registro.</p>"
    d, ultimas = r.dec(s), sorted(x, key=lambda y: (y["capturado"], y["periodo"]), reverse=True)[:12]
    filas = "".join(f"<tr><th scope='row'>{t.periodo(y['periodo'])}</th><td>{num(y['antes'], d)}</td><td>{num(y['ahora'], d)}</td><td>{dibujo.corto(y['capturado'])}</td></tr>" for y in ultimas)
    cuantas = f"{len(x)} cifras cambiaron" if len(x) > 1 else "Una cifra cambió"
    return (f"<p>{cuantas} desde el 26 de diciembre de 2026, cuando empezó nuestro registro{f'. Estas son las {len(ultimas)} más recientes' if len(x) > len(ultimas) else ''}.</p>"
            f"<div class='ancha'><table><thead><tr><th>Periodo</th><th>Antes</th><th>Ahora</th><th>Lo vimos el</th></tr></thead><tbody>{filas}</tbody></table></div>")


# La herramienta o el pronóstico que contesta lo que uno se pregunta al ver cada serie.
_META, _TASA, _TUYA, _SUELDO = ("/camino", "Cuándo regresa la inflación a la meta"), ("/junta", "Qué tasa pediría una regla"), ("/tu-inflacion", "Tu propia inflación"), ("/bolsillo?cuenta=sueldo", "Si te alcanzó el aumento")
SIGUE = {i: (_META, _TUYA) for i in ("mx_inflacion", "mx_inflacion_q")} | {i: (_META,) for i in ("mx_subyacente", "mx_subyacente_q")} | {i: (_TASA,) for i in ("mx_tasa_real", "mx_tasa_real_ex")} | {i: (_SUELDO,) for i in ("mx_salario_nominal", "mx_salario_real", "mx_minimo", "mx_minimo_real")} | dict(
    mx_inflacion_mes=(("/pronosticos", "Qué esperamos para el mes que sigue"), _TUYA), mx_inflacion_alimentos=(_TUYA,), mx_tasa_objetivo=(_TASA, ("/pronosticos/banxico", "Qué tan probable es que Banxico la mueva")),
    mx_esperada_4a=(_META,), mx_cetes364=(("/pronosticos/banxico", "Qué tan probable es que Banxico la mueva"),),
    mx_cetes28=(("/bolsillo?cuenta=ahorro", "Si tu ahorro le gana a la inflación"),), usdmxn=(("/pronosticos/dolar", "Entre cuánto y cuánto puede quedar"), ("/cruza?a=usdmxn&amp;b=mx_subyacente", "Si el dólar llega a los precios")),
    **dict.fromkeys(("mx_igae", "mx_igae_indice"), (("/pronosticos/igae", "Qué esperamos para este mes"),)),
    mx_pib=(("/sectores", "Qué sectores lo mueven"), ("/pronosticos/pib", "Qué esperamos para este trimestre")), **dict.fromkeys(("mx_pib_primarias", "mx_pib_secundarias", "mx_pib_terciarias", "mx_construccion"), (("/sectores", "Los veinte sectores del PIB"),)))


def _con_unidad(v, s):
    """La cifra con su unidad en pocas palabras, o None si no cabe: un número solo no dice nada."""
    u, n = s["unidad"], num(v, r.dec(s))
    if u.startswith("%"):
        return f"{n}{N}%{' del PIB' if u.startswith('% del PIB') else ''}"
    if u in ("puntos porcentuales", "millones de dólares", "miles de millones de dólares", "miles de puestos"):
        return f"{n} {u}"
    return f"{n} {u.split()[0]}" if u.startswith(("pesos", "dólares")) else None


def pestana(s, a, panel):
    """El título en la pestaña, en un buscador y al compartir: qué es, cuánto vale y de cuándo es."""
    p, cifra = t.periodo(a["p"]), _con_unidad(a["v"], s)
    cuando = f"el {p}" if a["hoy"] is not None else f"en lo que va de {p}" if r.en_curso(s, a, panel) else f"en {dict(T='el ', Q='la ').get(s['frec'], '')}{p}"
    return f"{s['nombre']}: {cifra} {cuando}" if cifra else s["nombre"]


def _formula(clave, S):
    """La clave de la fuente. En las calculadas, cada serie que se usa lleva a su página."""
    return re.sub(r"\b[a-z]+_?[a-z_0-9]+\b", lambda m: f'<a href="/serie/{m[0]}">{escape(r.corto(S[m[0]]))}</a>' if m[0] in S else m[0], escape(clave)).replace(" - ", " menos ")


def pagina(id, panel):
    """La página completa, o None si no existe la serie."""
    S = r.series(panel)
    if id not in S:
        return None
    s, a = S[id], r.ahora(S[id], panel)
    x, f, d = temas.DE[s["tema"]], fichas.FICHAS[id], r.dec(s)
    sin, donde = r.sin_regla(s, a["datos"]), r.lugar(s, a)
    sale = siguiente(id, panel)
    junto = [i for i in f["junto"] if i in S]
    vecinas = [i for _, ids in x.grupos if id in ids for i in ids if i != id and i in S and i not in junto]
    meses = cruza.mensuales(S)
    otra = id in meses and next((i for i in [*junto, *vecinas, *meses] if i in meses and i != id), None)
    origen = "Se calcula aquí" if s["directa"] is None else "Directo de su fuente" if s["directa"] else "Por medio de un respaldo"
    liga = lambda texto: f'<a href="{escape(s["url"])}">{escape(texto)}</a>' if s["url"].startswith("https://") else escape(texto)
    publicado = f"El último salió el {t.periodo(s['publicado'])}." if s.get("publicado") else ""
    fila = lambda a_, b: f"<div><dt>{a_}</dt><dd>{b}</dd></div>" if b else ""
    return sitio.marco(f"/serie/{id}", pestana(s, a, panel), s["mide"], panel=panel, hojas=["temas"], guion="graficas", cabeza=buscadores.de_serie(s), cuerpo=f'''<p class="fecha"><a href="{x.ruta}">{escape(x.nombre)}</a></p>
<h1 class="de-serie">{escape(s["nombre"])}</h1>
<p class="cambio">{f"<strong>{mayus(donde)}{'' if 'rango' in donde else ' frente a sus últimos diez años'}.</strong> " if donde else ""}{escape(cambio(s, a))}</p>
{f'<p class="sigue">{" ".join(f"<a href={chr(34)}{ruta}{chr(34)}>{nombre}</a>" for ruta, nombre in SIGUE[id])}</p>' if id in SIGUE else ""}
<div class="ficha"><div class="ultimo-dato">{r.cotizacion(s, panel, "Último dato", sale, enlace=False)}{"" if sin else r.clave(bool(f["rango"]))}</div>
<dl class="lectura">{fila("Qué mide", escape(s["mide"]))}{fila("Cómo se lee", escape(s["lee"]))}{fila("Con qué tener cuidado", escape(s["ojo"]))}</dl></div>
{f'<p class="aviso">Aviso de datos: {escape("; ".join(s["avisos"]))}.</p>' if s["avisos"] else ""}{historia(s, a, S)}
<div class="descarga"><a class="boton" href="/api/series/{id}?formato=csv" download="{id}.csv">Descargar CSV</a> <a class="boton" href="/tablero?agrega={id}">Vigilarla</a> {f'<a class="boton" href="/cruza?a={id}&amp;b={otra}">Cruzarla con otra</a> ' if otra else ""}<a href="/api/series/{id}">Para programas, en JSON</a></div>
<div class="todas">{r.grupo("Conviene leerla con", junto, panel)}{r.grupo(f"Otras de {x.nombre}", vecinas, panel)}
</div>
<section class="origen"><h2>De dónde sale</h2><dl class="lectura">{fila("Fuente", f"{origen}: {liga(s['fuente'])}." if s["directa"] is not None else liga(s["fuente"]) + ".")}{fila("Clave", _formula(s["clave"], S))}{fila("Qué tipo de dato es", escape(fichas.clase(id)))}
{fila("Cada cuándo", " ".join(y for y in ("Hay dato de cada día hábil; la serie guarda el promedio de cada mes." if a["hoy"] is not None else FRECUENCIA[s["frec"]], publicado,
      (f"La siguiente decisión es el {t.periodo(sale)}." if id in DECIDE else f"El siguiente sale el {t.periodo(sale)}.") if sale else "") if y))}</dl>
<details><summary>Todos los datos, desde {t.periodo(s["datos"][0][0])}</summary><div class="ancha datos" tabindex="0" role="region" aria-label="Todos los datos">{tabla(s)}</div></details>
<details><summary>Cifras que cambiaron después de publicarse</summary>{correcciones(s, revisiones.lee(id))}</details></section>''')
