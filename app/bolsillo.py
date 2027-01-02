"""Calculadoras para el bolsillo: cuatro cuentas que se hacen con la inflación de INEGI y una tasa de interés.

- precios: cuánto dinero de hoy hace falta para comprar lo que se compraba en otra fecha.
- sueldo: si un aumento alcanzó para los precios.
- renta: cuánto sube una renta que se ajusta con la inflación, y el tope de la Ciudad de México.
- ahorro: cuánto queda de una inversión después del impuesto retenido y de la inflación.

El INPC del mes es el índice oficial desde 2000 (`app/indice.py`). La retención del ISR y el tope de la renta son leyes: cada una lleva su año y su fuente, y se
cambian a mano cuando cambia la ley.
"""
from html import escape

from app import canasta, controles, dibujo, indice, renglones as r, sitio, temas, transforma as t
from app.dibujo import mayus, num

RUTA, NOMBRE, PREGUNTA = "/bolsillo", "Calculadoras", "¿Le ganó tu dinero a los precios?"
N = r.N
CUENTAS = dict(precios="Pesos de antes y de hoy", sueldo="Tu aumento de sueldo", renta="Tu renta", ahorro="Tu ahorro")
# Tasa anual que se retiene sobre el capital, no sobre el interés. {año: (%, artículo, enlace)}
RETENCION = {2027: (.68, "artículo 24 de la Ley de Ingresos de la Federación para 2027", "https://dof.gob.mx/nota_detalle_popup.php?codigo=5803757")}
RENTA_CDMX = "https://jefaturadegobierno.cdmx.gob.mx/comunicacion/nota/publica-gobierno-de-la-ciudad-de-mexico-reformas-al-codigo-civil-y-la-ley-de-vivienda-para-frenar-el-aumento-excesivo-en-rentas"
# Lo que dice de cada una un buscador. La gente las busca por lo que hacen.
DESCRIBE = dict(precios="Calculadora de inflación de México: convierte pesos de antes a pesos de hoy, mes por mes, y mira qué cosas subieron más.",
                sueldo="Calculadora de aumento de sueldo: cuánto tendrías que ganar hoy en México para comprar lo mismo que antes, según la inflación.",
                renta="Calculadora de aumento de renta en México: cuánto sube con la inflación un contrato que se ajusta cada año y cuál es el tope en la Ciudad de México.",
                ahorro="Calculadora de ahorro: si una inversión en Cetes, o a la tasa que escribas, le gana a la inflación después de la retención de ISR.")
COSAS = ("014", "031", "022", "214", "145", "144", "138", "265", "199")  # tortilla, huevo, pollo, gasolina, gas, luz, renta, fondas y consulta médica


pesos = lambda v: ("−" if v < -.5 else "") + "$" + num(abs(v), 0)


# ---------------------------------------------------------------- las cuentas
def factor(desde, hasta=None):
    """Por cuánto se multiplicaron los precios entre dos meses."""
    m = indice.meses()
    return m[hasta or max(m)] / m[desde]


def cosas(desde):
    """Cuánto subieron algunas cosas de todos los días. INEGI da los índices por producto desde 2015."""
    x, nombres = canasta._guardado()[1]["mensual"], canasta.textos()
    ultimo = max(p for p in x.periodos if p in x.i[canasta.GENERAL])
    L = [dict(clave=c, nombre=nombres[c], sube=(x.i[c][ultimo] / x.i[c][desde] - 1) * 100) for c in COSAS if desde in x.i[c] and ultimo in x.i[c]]
    return sorted(L, key=lambda z: -z["sube"])


def tope_renta():
    """La inflación con que cerró el último año completo: {anio, valor}, y para qué año es el tope."""
    a = indice.anual(indice.meses())
    p = max(p for p in a if p.endswith("-12"))
    return dict(cierre=p, valor=a[p], vale=int(p[:4]) + 1)


def retencion(anio):
    """La que toca a ese año o, si todavía no está en la tabla, la más cercana."""
    k = anio if anio in RETENCION else min(RETENCION, key=lambda x: (abs(x - anio), -x))
    return k, *RETENCION[k]


def ahorro(monto, tasa, inflacion, retiene, meses=12):
    """Interés simple del plazo, menos lo retenido, en pesos de hoy."""
    interes, isr = monto * tasa / 100 * meses / 12, monto * retiene / 100 * meses / 12
    precios = (1 + inflacion / 100) ** (meses / 12)
    final = monto + interes - isr
    return dict(interes=interes, isr=isr, final=final, real=final / precios, gana=final / precios - monto, gana_pct=(final / precios / monto - 1) * 100, empata=(precios - 1) * 100 * 12 / meses + retiene)


def gano_cetes(cetes):
    """Para cada mes: lo que rindieron Cetes a 28 días durante los doce meses siguientes, menos la inflación de esos meses. Antes de impuestos."""
    m, d = indice.meses(), {}
    for p in cetes:
        q = [t.corre(p, -i) for i in range(12)]
        fin = t.corre(p, -12)
        if all(x in cetes for x in q) and fin in m and p in m:
            rinde = 1
            for x in q:
                rinde *= 1 + cetes[x] / 1200
            d[fin] = (rinde / (m[fin] / m[p]) - 1) * 100
    return d


# ---------------------------------------------------------------- lo que dice
def titulo_precios(monto, desde, f):
    return f"Lo que costaba {pesos(monto)} en {t.periodo(desde)} hoy cuesta {pesos(monto * f)}"


def titulo_sueldo(antes, hoy, desde, f):
    real = (hoy / antes / f - 1) * 100
    if abs(real) < .5:
        return f"Tu sueldo rinde casi lo mismo que en {t.periodo(desde)}"
    return f"Tu sueldo rinde {num(abs(real), 1)}{N}% {'más' if real > 0 else 'menos'} que en {t.periodo(desde)}"


def titulo_renta(renta, f):
    return f"Con la inflación, una renta de {pesos(renta)} pasa a {pesos(renta * f)}"


def titulo_ahorro(a, monto):
    if abs(a["gana_pct"]) < .05:
        return "Tu ahorro empata con la inflación"
    return f"Tu ahorro le {'gana' if a['gana'] > 0 else 'pierde'} a la inflación por {num(abs(a['gana_pct']), 1)}{N}%"


def titulo_cetes(d):
    v = [x for x in d.values()]
    n = round(sum(x > 0 for x in v) / len(v) * 10)
    return "Cetes le ha ganado siempre a la inflación" if all(x > 0 for x in v) else f"Cetes le ganó a la inflación en {temas.CARDINAL[n]} de cada diez periodos de un año"


# ---------------------------------------------------------------- cada calculadora
def _fechas(k, defecto):
    """Mes y año, en dos listas que funcionan igual en cualquier teléfono."""
    m = indice.meses()
    a, b = min(m), max(m)
    anio = k.numero("anio", int(defecto[:4]), int(a[:4]), int(b[:4]), 0)
    mes = k.numero("mes", int(defecto[5:]), 1, 12, 0)
    p = max(a, min(b, f"{anio}-{mes:02d}"))
    k.v["anio"], k.v["mes"] = p[:4], str(int(p[5:]))
    campos = k.lista("mes", "Mes", {str(i + 1): mayus(n) for i, n in enumerate(t.MESES)}) + k.lista("anio", "Año", {str(y): str(y) for y in range(int(b[:4]), int(a[:4]) - 1, -1)})
    return p, campos


def _tabla(filas, total=None):
    f = lambda n, v, ayuda="": f'<tr><th scope="row">{n}{f"<small>{ayuda}</small>" if ayuda else ""}</th><td>{v}</td></tr>'
    return f'<table class="cuenta suma"><tbody>{"".join(f(*x) for x in filas)}</tbody>{f"<tfoot>{f(*total)}</tfoot>" if total else ""}</table>'


def _linea(id, nombre, unidad, datos, dec=0):
    return dict(id=id, nombre=nombre, unidad=unidad, dec=dec, frec="M", datos=datos)


def _precios(k, panel):
    monto = k.numero("monto", 1000, 1, 100000000, 0)
    p, fechas = _fechas(k, t.corre(max(indice.meses()), 120))
    f, m, fin = factor(p), indice.meses(), max(indice.meses())
    L = cosas(p)
    tope = max([abs(x["sube"]) for x in L] + [(f - 1) * 100, 1])
    fila = lambda n, v, este=False: f'<li{" aria-current=" + chr(34) + "true" + chr(34) if este else " class=" + chr(34) + "baja" + chr(34) if v < 0 else ""}><span>{escape(mayus(n))}</span><span class="riel"><i style="width:{abs(v) / tope * 100:.1f}%"></i></span><b>{num(v, 0)}{N}%</b></li>'
    todas = sorted([(x["nombre"], x["sube"], False) for x in L] + [("todos los precios", (f - 1) * 100, True)], key=lambda x: -x[1])
    subio = f"<section><h2>Unas cosas subieron más que otras</h2><p class='ayuda'>Cambio de precio desde {t.periodo(p)}.</p><ul class='lista de-cosas'>{''.join(fila(*x) for x in todas)}</ul></section>" if L else "<section><h2>Producto por producto</h2><p class='ayuda'>INEGI publica el índice de cada producto desde 2015, así que con una fecha más reciente aquí salen la tortilla, la gasolina y otros siete.</p></section>"
    d = [[q, round(monto * factor(p, q))] for q in m if q >= p]
    figura = sitio.figura("El dinero que hacía falta, mes por mes", f"Pesos para comprar lo que {pesos(monto)} compraban en {t.periodo(p)}.", sitio.grafica([_linea("pesos", "Hacía falta", "pesos", d)], f"De {pesos(monto)} a {pesos(monto * f)}.", alto=250), "Calculado con el INPC de INEGI, dato original.") if len(d) > 2 else ""
    anios = (int(fin[:4]) * 12 + int(fin[5:]) - int(p[:4]) * 12 - int(p[5:])) / 12
    ritmo = f" Es un ritmo de {num((f ** (1 / anios) - 1) * 100, 1)}{N}% al año." if anios >= 2 else ""
    return (titulo_precios(monto, p, f), f"<p>Los precios subieron {num((f - 1) * 100, 1)}{N}% entre {t.periodo(p)} y {t.periodo(fin)}.{ritmo} Visto al revés, {pesos(monto)} de hoy compran lo que compraban {pesos(monto / f)} en esa fecha.</p>",
            k.escribe("monto", "Cantidad", antes="$", min=1, step=1, inputmode="numeric") + fechas, f'<div class="par"><section>{figura}</section>{subio}</div>')


def _sueldo(k, panel):
    antes, hoy = k.numero("antes", 12000, 1, 100000000, 0), k.numero("hoy", 12600, 1, 100000000, 0)
    p, fechas = _fechas(k, t.corre(max(indice.meses()), 12))
    f, m, fin = factor(p), indice.meses(), max(indice.meses())
    falta = antes * f - hoy
    d = [[q, round(antes / factor(p, q))] for q in m if q >= p]
    figura = sitio.figura(f"Sin aumento, {pesos(antes)} se habrían vuelto {pesos(antes / f)}", f"Lo que alcanzaba a comprar el mismo sueldo cada mes, en pesos de {t.periodo(p)}.", sitio.grafica([_linea("sueldo", "Alcanzaba para", "pesos", d)], f"De {pesos(antes)} a {pesos(antes / f)}.", alto=250), "Calculado con el INPC de INEGI, dato original.") if len(d) > 2 else ""
    tabla = _tabla([("Tu sueldo entonces", pesos(antes), mayus(t.periodo(p)) + "."), ("Lo que subieron los precios", f"{num((f - 1) * 100, 1)}{N}%", f"De {t.periodo(p)} a {t.periodo(fin)}."), ("Para comprar lo mismo", pesos(antes * f)), ("Tu sueldo de hoy", pesos(hoy), f"Subió {num((hoy / antes - 1) * 100, 1)}{N}%." if hoy >= antes else f"Bajó {num((1 - hoy / antes) * 100, 1)}{N}%.")],
                   ("Te falta" if falta > 0 else "Te sobra", pesos(abs(falta))))
    return (titulo_sueldo(antes, hoy, p, f), f"<p>Para comprar lo mismo que en {t.periodo(p)}, tendría que ser de {pesos(antes * f)}{f', así que te faltan {pesos(falta)} al mes' if falta > .5 else f', así que le ganaste {pesos(-falta)} al mes' if falta < -.5 else ''}.</p>",
            k.escribe("antes", "Tu sueldo de antes", antes="$", min=1, step=1, inputmode="numeric") + fechas + k.escribe("hoy", "Tu sueldo de hoy", antes="$", min=1, step=1, inputmode="numeric"), f'<div class="par"><section>{figura}</section><section><h2>La cuenta</h2>{tabla}</section></div>')


def _renta(k, panel):
    renta = k.numero("renta", 12000, 1, 100000000, 0)
    p, fechas = _fechas(k, t.corre(max(indice.meses()), 12))
    f, fin, tope = factor(p), max(indice.meses()), tope_renta()
    a = indice.anual(indice.meses())
    d = [[q, round(v, 2)] for q, v in a.items() if q >= t.corre(fin, 120)]
    figura = sitio.figura("La inflación anual es lo que sube una renta ajustada cada año", "Inflación anual, en %.", sitio.grafica([_linea("inflacion", "Inflación anual", "% anual", d, 2)], f"Hoy en {num(d[-1][1])} %.", alto=250, banda=[2, 4], nombre="Rango de Banxico"), "INEGI, dato original. Calculada aquí con el índice.")
    pasa = (f - 1) * 100 > tope["valor"] + .005
    ley = (f'<section><h2>En la Ciudad de México hay un tope</h2><p class="explica">La renta de una vivienda no puede subir más que la inflación del año anterior, según el artículo 2448 D del Código Civil de la ciudad. Para {tope["vale"]} cuenta la de {t.periodo(tope["cierre"])}, que fue de '
           f'<b>{num(tope["valor"])}{N}%</b>. Una renta de {pesos(renta)} puede llegar a <b>{pesos(renta * (1 + tope["valor"] / 100))}</b>.</p>{f"<p class='ayuda'>La cuenta de arriba da más que ese tope.</p>" if pasa else ""}'
           f'<p class="ayuda">El tope de {tope["vale"] + 1} se conocerá en enero de ese año, cuando INEGI publique la inflación de diciembre. Desde el 19 de junio de 2027 rige una ley nueva, que también usa la inflación y mantiene el tope aunque cambie el inquilino. Puedes leer <a href="{RENTA_CDMX}">la regla vigente</a>, ya que esto no es asesoría legal.</p></section>')
    return (titulo_renta(renta, f), f"<p>Los precios subieron {num((f - 1) * 100)}{N}% entre {t.periodo(p)} y {t.periodo(fin)}, lo que equivale a {pesos(renta * (f - 1))} más al mes. Es la cuenta de un contrato que se ajusta con el INPC.</p>",
            k.escribe("renta", "Renta al mes", antes="$", min=1, step=1, inputmode="numeric") + fechas, f'<div class="par"><section>{figura}</section>{ley}</div>')


def _ahorro(k, panel):
    S = r.series(panel)
    cetes, espera = S["mx_cetes28"], S["mx_esperada_12m"]
    ahora = r.ahora(cetes, panel)
    monto, tasa = k.numero("monto", 10000, 1, 100000000, 0), k.numero("tasa", round(ahora["v"], 2), 0, 40, 2)
    inflacion, meses = k.numero("inflacion", round(espera["datos"][-1][1], 2), -5, 40, 2), k.numero("meses", 12, 1, 60, 0)
    anio, retiene, articulo, enlace = retencion(int(panel["estado"]["actualizado"][:4]) + (panel["estado"]["actualizado"][5:7] == "12"))
    a = ahorro(monto, tasa, inflacion, retiene, meses)
    d = gano_cetes(dict(map(tuple, cetes["datos"])))
    figura = sitio.figura(titulo_cetes(d), "Rendimiento de Cetes a 28 días reinvertidos un año, menos la inflación de ese año, en %. Antes de impuestos.", sitio.grafica([_linea("real", "Cetes menos inflación", "%", [[p, round(v, 2)] for p, v in d.items()], 1)], f"El último año, {num(list(d.values())[-1], 1)} %.", alto=250, refs=[dict(v=0, t="Empate")], notas=dibujo.extremos([[p, v] for p, v in d.items()], 1, " %")), f"Calculado aquí con {cetes['fuente']} e INEGI.") if len(d) > 24 else ""
    tabla = _tabla([("Lo que inviertes", pesos(monto)), ("Interés", "+" + pesos(a["interes"]), f"{num(tasa)}{N}% anual, {'un año' if meses == 12 else f'{meses} meses' if meses > 1 else 'un mes'}."), ("Retención de ISR", "−" + pesos(a["isr"]), f"{num(retiene)}{N}% del capital en {anio}, a cuenta del impuesto."), ("Lo que recibes", pesos(a["final"])), ("Lo que se comen los precios", "−" + pesos(a["final"] - a["real"]) if a["final"] >= a["real"] else "+" + pesos(a["real"] - a["final"]), f"Con {num(inflacion)}{N}% de inflación.")],
                   ("En pesos de hoy", pesos(a["real"])))
    de_donde = f"La tasa es la de {cetes['nombre']} en {r.periodo(ahora['p'])} y la inflación, la que esperan los especialistas a doce meses."
    return (titulo_ahorro(a, monto), f"<p>{pesos(monto)} terminan en {pesos(a['final'])}, que compran lo que hoy {pesos(a['real'])}. Para empatar con los precios hace falta una tasa de {num(a['empata'])}{N}%. {de_donde if 'tasa' not in k.elige and 'inflacion' not in k.elige else ''}</p>",
            k.escribe("monto", "Cantidad", antes="$", min=1, step=1, inputmode="numeric") + k.escribe("tasa", "Tasa anual", despues="%", min=0, max=40, step=.01, inputmode="decimal") + k.escribe("meses", "Meses", min=1, max=60, step=1, inputmode="numeric") + k.escribe("inflacion", "Inflación en un año", despues="%", min=-5, max=40, step=.01, inputmode="decimal"),
            f'<div class="par"><section>{figura}</section><section><h2>La cuenta</h2>{tabla}<p class="ayuda">La retención es la del <a href="{enlace}">{articulo}</a>. No es una recomendación de inversión.</p></section></div>')


HACE = dict(precios=_precios, sueldo=_sueldo, renta=_renta, ahorro=_ahorro)


# ---------------------------------------------------------------- la página
def direccion(cual):
    """La de cada calculadora. La primera es la de la página."""
    return RUTA if cual == "precios" else f"{RUTA}?cuenta={cual}"


def resumen(panel):
    p = t.corre(max(indice.meses()), 120)
    f = factor(p)
    return dict(titulo=titulo_precios(1000, p, f), cifra=pesos(1000 * f), nombre="Lo que hoy cuesta lo que valía mil pesos hace diez años", cuando=t.periodo(max(indice.meses())), fuente="INEGI, calculado aquí")


def consulta(monto=1000, desde=None, hasta=None):
    if not 0 < monto <= 1e12:
        raise ValueError("`monto` tiene que ser mayor que cero.")
    m = indice.meses()
    hasta, desde = hasta or max(m), desde or t.corre(max(m), 120)
    for p in (desde, hasta):
        if p not in m:
            raise KeyError(f"No hay INPC de {p}. Va de {min(m)} a {max(m)}, por mes: AAAA-MM.")
    f = factor(desde, hasta)
    return dict(monto=monto, desde=desde, hasta=hasta, equivale=round(monto * f, 2), inflacion_acumulada=round((f - 1) * 100, 2), fuente="Cálculo propio con el INPC de INEGI, dato original", url=indice.URL)


def pagina(panel, elige={}):
    k = controles.Controles(RUTA, elige)
    cual = k.opcion("cuenta", "precios", CUENTAS)
    h1, relato, campos, cuerpo = HACE[cual](k, panel)
    pestanas = '<div class="seg" role="group" aria-label="Qué calculadora">' + "".join(f'<a href="{direccion(x)}" data-elige{" aria-current=" + chr(34) + "true" + chr(34) if x == cual else ""}>{escape(n)}</a>' for x, n in CUENTAS.items()) + "</div>"
    # Sin más que la calculadora elegida, la dirección es la corta: con los supuestos de fábrica escritos, cada mes sería otra.
    consulta = k.consulta() if any(x in k.v and x != "cuenta" for x in elige) else direccion(cual).removeprefix(RUTA)
    return sitio.marco(RUTA, h1, DESCRIBE[cual], panel=panel, hojas=["temas", "herramientas"], guion="elige", consulta=consulta, cuerpo=f'''<p class="fecha"><a href="/herramientas">Herramientas</a>. {NOMBRE}. Con el INPC hasta {t.periodo(max(indice.meses()))}.</p>
{pestanas}
<h1 id="bolsillo">{escape(h1)}</h1>
<div class="relato">{relato}</div>
{k.forma(campos, nombre=CUENTAS[cual])}
{cuerpo}
<p class="cierre">Calculado aquí con el <a href="{indice.URL}">INPC de INEGI</a>. Lo que escribes queda en la dirección de la página, así que puedes guardarla. Para programas: <a href="/api/pesos?monto=1000&amp;desde=2016-11">/api/pesos</a>. <a href="{sitio.REPO}/blob/main/docs/herramientas.md">Cómo se hace la cuenta</a>.</p>''')
