"""La página de datos: un buscador de series, qué cambió, cómo está cada fuente y cómo usar todo esto desde otro programa.

Sale escrita del servidor. web/js/datos.js solo filtra la lista mientras se escribe y copia la dirección del conector.
"""
import datetime as dt, unicodedata
from html import escape

from app import revisiones, sitio, transforma as t
from app.dibujo import mayus, num

TEMAS = [("precios", "/precios", "Precios"), ("monetaria", "/tasas", "Tasas y peso"), ("produccion", "/produccion", "Producción"), ("empleo", "/empleo", "Empleo"),
         ("externo", "/exterior", "Sector externo"), ("finanzas", "/finanzas", "Finanzas públicas"), ("bienestar", "/bienestar", "Bienestar")]
FRECUENCIA = dict(Q="quincenal", M="mensual", T="trimestral", A="anual")
FUENTES = dict(
    inegi=("INEGI, series abiertas", "Precios, producción, empleo, balanza y calendario"), inegi_microdatos=("INEGI, encuestas", "Informalidad, datos por estado, desigualdad e ingreso, calculados con la ENOE y la ENIGH"),
    banxico=("Banco de México", "Tasa, dólar, subastas de Cetes y bonos, crédito, efectivo, remesas, viajeros, inversión extranjera, salario mínimo, encuesta de especialistas, PIB por sector y por quién lo compra, y finanzas públicas"), banxico_anuncios=("Banco de México, comunicados", "Cada decisión de tasa y cómo votó la Junta"),
    imss=("IMSS, informe mensual", "Puestos de trabajo registrados"),
    bls=("EUA, Oficina de Estadísticas Laborales", "Inflación, desempleo y nómina"), bea=("EUA, Oficina de Análisis Económico", "PIB"), ny_fed=("Reserva Federal de Nueva York", "Tasa de la Reserva Federal"),
    tesoro=("EUA, Departamento del Tesoro", "Bono a diez años, cada día"), census=("EUA, Oficina del Censo", "Lo que Estados Unidos importa de cada país"),
    census_arancel=("EUA, Oficina del Censo, archivos del mes", "El arancel que Estados Unidos cobra a cada país"), fed=("Junta de la Reserva Federal", "Condiciones financieras de Estados Unidos"),
    baker_bloom_davis=("Baker, Bloom y Davis", "Incertidumbre económica en México"), caldara_iacoviello=("Caldara e Iacoviello", "Riesgo geopolítico e incertidumbre comercial"), eia=("EUA, Administración de Información Energética", "Petróleo"),
    bce=("Banco Central Europeo", "Tasa e inflación de la zona euro; respaldo del dólar"), eurostat=("Eurostat", "Desempleo de la zona euro"), banco_canada=("Banco de Canadá", "Tasa"), statcan=("Statistics Canada", "Inflación y desempleo"),
    banco_brasil=("Banco Central de Brasil", "Tasa, inflación y desempleo"), ocde=("OCDE", "Comparación entre países y respaldo"), bis=("Banco de Pagos Internacionales", "Tasas de otros bancos centrales y respaldo de Banxico"),
    banco_mundial=("Banco Mundial", "Pobreza, producto por habitante y esperanza de vida"))
# Cambios que no son una corrección de la fuente. Se escriben a mano, después de comprobar qué pasó.
MOTIVOS = {("2026-12-26", "usdmxn"): "ese día la serie dejó de leerse del respaldo, el Banco Central Europeo, y pasó a Banco de México. No es una corrección"}
# Series cuya fuente no corrige, así que una cifra vieja solo cambia si se lee de otro lado.
SIN_CORRECCION = dict(mx_bono10="el resultado de una subasta no se corrige. Cambió de dónde se lee, entre Banco de México y su respaldo, la OCDE")
DIAS = 8
LETRA = "cero una dos tres cuatro cinco seis siete ocho nueve diez".split()


def llano(texto):
    return "".join(x for x in unicodedata.normalize("NFD", texto.lower()) if not unicodedata.combining(x))


def _cuantas(n, una, varias):
    return una if n == 1 else f"{n} {varias}"


def cifra(s, v):
    return num(v, s["dec"]) + ("\u00a0%" if s["unidad"].startswith("%") else "")


def lista(nombres):
    return " y ".join(x for x in (", ".join(nombres[:-1]), *nombres[-1:]) if x)


# ---------------------------------------------------------------- las series
def _fila(s):
    p, v = s["datos"][-1]
    busca = llano(" ".join((s["nombre"], s["id"].replace("_", " "), s.get("texto", ""), s["unidad"], s["fuente"], s["clave"], s["mide"])))
    return (f'<li data-busca="{escape(busca)}"><div><a href="/serie/{s["id"]}">{escape(s["nombre"])}</a><small>{escape(s["fuente"])}, {FRECUENCIA[s["frec"]]} desde {s["datos"][0][0][:4]}</small></div>'
            f'<p><b>{cifra(s, v)}</b><small>{t.periodo(p)}</small></p><a class="baja" href="/api/series/{s["id"]}?formato=csv" download="{s["id"]}.csv" aria-label="Descargar {escape(s["nombre"])} en CSV">CSV</a></li>')


def _series(series):
    grupos = ""
    for tema, ruta, nombre in TEMAS:
        de = [s for s in series if s["tema"] == tema]
        if de:
            grupos += f'<details data-tema><summary>{nombre}, {_cuantas(len(de), "una serie", "series")}</summary><p class="ayuda"><a href="{ruta}">Ver el tema</a></p><ul class="series">{"".join(map(_fila, de))}</ul></details>'
    return f'''<section id="series"><h2>Encuentra una serie</h2>
<label class="buscador" hidden><span>Escribe una palabra, como dólar, empleo o Banxico</span><input type="search" autocomplete="off" spellcheck="false" aria-controls="lista"></label>
<p class="ayuda" id="cuantas" role="status">Están por tema. El nombre abre su página y CSV la descarga completa.</p>
<div id="lista">{grupos}</div>
<p class="ayuda">Los 292 productos de la inflación están en <a href="/productos">Por producto</a> y las 32 entidades, en <a href="/estados">Por estado</a>.</p></section>'''


# ---------------------------------------------------------------- qué cambió
def motivo(r):
    """Por qué cambió una cifra, si no fue una corrección de su fuente."""
    return MOTIVOS.get((r["capturado"], r["serie"])) or (SIN_CORRECCION.get(r["serie"]) if r["antes"] is not None else None)


def cambios(filas):
    """El historial por día, del más nuevo al más viejo: qué dato es nuevo, qué corrigió su fuente y qué cambió por otro motivo.
    Una serie sale una vez en cada grupo, con su periodo más reciente y en cuántos periodos cambió. Puede traer un dato nuevo y corregir los anteriores el mismo día."""
    dias = {}
    for r in filas:
        grupo = "otros" if motivo(r) else "nuevos" if r["antes"] is None else "corregidos"
        de = dias.setdefault(r["capturado"], dict(fecha=r["capturado"], nuevos={}, corregidos={}, otros={}))[grupo]
        previo = de.get(r["serie"])
        de[r["serie"]] = dict(max(previo or r, r, key=lambda x: x["periodo"]), periodos=(previo["periodos"] if previo else 0) + 1)
    return [{k: v if k == "fecha" else list(v.values()) for k, v in dias[f].items()} for f in sorted(dias, reverse=True)]


def _cambio(S, r):
    s = S.get(r["serie"])
    if not s:
        return ""
    nombre, de = f'<a href="/serie/{s["id"]}">{escape(s["nombre"])}</a>', f'de {cifra(s, r["antes"])} a {cifra(s, r["ahora"])}'
    porque = motivo(r)
    cuantos = f'cambió en {r["periodos"]} periodos. El más reciente, {t.periodo(r["periodo"])}, pasó {de}' if r["periodos"] > 1 else f'{t.periodo(r["periodo"])} pasó {de}'
    return f"<li>{nombre}: {cuantos}{'. ' + mayus(porque) if porque else ''}.</li>"


def _que_cambio(S, filas):
    dias = cambios(filas)
    if not dias:
        return '<section id="cambios"><h2>Qué cambió</h2><p class="prosa">Todavía no hay cambios anotados. El registro se revisa cada día.</p></section>'
    n = {k: sum(len(d[k]) for d in dias) for k in ("nuevos", "corregidos", "otros")}
    cuenta = [_cuantas(n[k], *x) for k, x in dict(nuevos=("un dato nuevo", "datos nuevos"), corregidos=("una serie corregida por su fuente", "series corregidas por su fuente"),
                                                  otros=("un cambio de fuente", "cambios de fuente")).items() if n[k]]
    bloques = ""
    for d in dias[:DIAS]:
        nuevos = [f'<a href="/serie/{r["serie"]}">{escape(S[r["serie"]]["nombre"])}</a>, {cifra(S[r["serie"]], r["ahora"])} en {t.periodo(r["periodo"])}' for r in d["nuevos"] if r["serie"] in S]
        partes = (f"<h4>Datos nuevos</h4><ul>{''.join(f'<li>{x}</li>' for x in nuevos)}</ul>" if nuevos else "") + "".join(
            f"<h4>{titulo}</h4><ul>{''.join(_cambio(S, r) for r in d[k])}</ul>" for k, titulo in (("corregidos", "Corregido por su fuente"), ("otros", "Cambio de fuente")) if d[k])
        bloques += f'<div class="dia"><h3>{t.periodo(d["fecha"])}</h3><div>{partes}</div></div>'
    return f'''<section id="cambios"><h2>Qué cambió</h2><p class="prosa">Las estadísticas se corrigen después de publicarse. Por ello, cada día se compara lo que dice la fuente con la copia de ayer y se anota la diferencia, para poder juzgar una decisión con lo que se sabía entonces.
Desde el {t.periodo(dias[-1]["fecha"])}, el registro lleva {lista(cuenta)}.</p>{bloques}
<p class="ayuda"><a href="{sitio.REPO}/blob/main/datos/revisiones.csv">El historial completo</a> está en GitHub.</p></section>'''


# ---------------------------------------------------------------- las fuentes
def _estado(clave, f):
    if clave == "inegi_microdatos":
        return "bien", "Calculado con los archivos de cada encuesta"
    if clave == "imss":  # tampoco se consulta al abrir la página: lo lee el trabajo diario
        return "bien", "Leído de su informe, que se busca cada día"
    if f["ok"]:
        hora = dt.datetime.fromtimestamp(f["consultado"], sitio.MEXICO)
        return "bien", f"<span data-al>Respondió el {hora.day} de {sitio.MESES[hora.month - 1]}, {hora:%H:%M}</span>"
    error = f["error"] or ""
    return ("espera", "Le falta su clave") if error.startswith("falta") else ("espera", "Llegó a su límite de consultas del día, así que se usa el respaldo") if "límite" in error else ("mal", "No respondió, así que se usa el respaldo o la última copia")


def _fuentes(panel, series):
    F = {k: v for k, v in panel["estado"].get("fuentes", {}).items() if k in FUENTES}
    estados = {k: _estado(k, F[k]) for k in FUENTES if k in F}
    mal = [k for k, (e, _) in estados.items() if e != "bien"]
    titulo = f"Las {len(estados)} fuentes respondieron en la última revisión" if not mal else f"{len(estados) - len(mal)} de {len(estados)} fuentes respondieron en la última revisión"
    tabla = lambda claves: "".join(f'<tr><td>{escape(FUENTES[k][0])}<small>{escape(FUENTES[k][1])}</small></td><td>{texto if e == "bien" else f"<b>{texto}</b>"}</td></tr>' for k in claves for e, texto in [estados[k]])
    pon = lambda claves: f'<table class="texto-tabla fuentes"><thead><tr><th>Fuente y qué aporta</th><th>Última revisión</th></tr></thead><tbody>{tabla(claves)}</tbody></table>'
    otras = [s for s in series if s["directa"] is False]
    renglones = lambda de, que: "".join(f"<li>{escape(s['nombre'])}: {escape(que(s))}.</li>" for s in de)
    ayuda = f'<details><summary>{"Las demás fuentes" if mal else "Todas las fuentes"} y qué aporta cada una</summary>{pon([k for k in estados if k not in mal])}</details>'
    ayuda += f'<details><summary>{mayus(_cuantas(len(otras), "una serie", "series"))} por medio de otro organismo</summary><ul>{renglones(otras, lambda s: s["fuente"])}</ul></details>' if otras else ""
    avisos = [s for s in series if s["avisos"]]
    ayuda += f'<details><summary>{mayus(_cuantas(len(avisos), "una serie", "series"))} con aviso de calidad</summary><ul>{renglones(avisos, lambda s: "; ".join(s["avisos"]))}</ul></details>' if avisos else ""
    faltan = panel.get("pendientes") or []
    ayuda += f'<p class="aviso">Sin dato por ahora: {escape(lista([x["nombre"] for x in faltan]))}. Falta la clave de su fuente o llegó a su límite de consultas.</p>' if faltan else ""
    return f'''<section><h2>{titulo}</h2><p class="prosa">Primero se consulta a quien produce el dato. Si no responde, se usa el mismo dato oficial reproducido por otro organismo, y la página lo dice; si tampoco hay respaldo, el hueco se queda como hueco.</p>
{pon(mal) if mal else ""}
<div class="abajo">{ayuda}</div></section>'''


# ---------------------------------------------------------------- el método, la API y el conector
def _usar():
    ejemplos = [("/api/series/mx_inflacion?desde=2020-01&formato=csv", "Una serie, en CSV o JSON"), ("/api/canasta/jitomate", "Un producto de la inflación, desde 2015"), ("/api/estados?estado=Oaxaca", "Un estado, por trimestre"),
                ("/api/carta", "El resumen de hoy, con el origen de cada cifra"), ("/api/pronosticos", "Los pronósticos guardados, con sus bandas y sus errores")]
    filas = "".join(f'<li><a href="{escape(r)}"><code>{escape(r).replace("?", "<wbr>?").replace("&amp;", "<wbr>&amp;")}</code></a><small>{n}</small></li>' for r, n in ejemplos)
    return f'''<section class="prosa"><h2>Cómo se comprueba</h2>
<p>Toda cifra que se calcula aquí lleva una prueba que la compara con un boletín oficial. Además, antes de publicarse, cada serie se revisa por si está atrasada, le faltan periodos o trae un valor imposible. <a href="{sitio.REPO}/blob/main/docs/metodo.md">El método completo y sus límites</a></p></section>
<section class="usar"><div><h2>Para tu programa</h2><p>La API es pública y no pide clave.</p><ul class="ejemplos">{filas}</ul><p class="ayuda"><a href="/docs">Toda la API, para probarla en el navegador</a></p></div>
<div><h2>Para preguntarle a un modelo</h2><p>El conector le da a Claude, o a otro modelo que acepte conectores MCP, los mismos datos de esta página con su periodo y su fuente. Su dirección es esta:</p>
<p class="conector"><code>{sitio.SITIO}/mcp</code><button class="boton" type="button" data-copia="{sitio.SITIO}/mcp" hidden>Copiar</button></p>
<p>En Claude, abre los conectores, elige agregar uno personalizado y pega la dirección. No pide cuenta ni contraseña. <a href="https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp">Los pasos, en la ayuda de Claude</a></p></div></section>'''


def pagina(panel):
    series = [s for s in panel["series"] if s["datos"]]
    directas, calculadas = sum(s["directa"] is True for s in series), sum(s["directa"] is None for s in series)
    otras = len(series) - directas - calculadas
    letra = lambda n: LETRA[n] if n < len(LETRA) else str(n)
    detalle = [f"{letra(calculadas)} se calcula{"n" if calculadas != 1 else ""} aquí con ellas"] * bool(calculadas) + [f"{letra(otras)} {"son" if otras != 1 else "es"} el mismo dato oficial leído por medio de otro organismo"] * bool(otras)
    return sitio.marco("/datos", "Datos y fuentes", f"Las {len(series)} series del observatorio, para buscarlas, descargarlas y ver qué cambió y cómo está cada fuente.", f'''<p data-al class="fecha">Datos revisados el {sitio.revisado(panel)}, hora del centro de México</p>
<h1>{directas} de {len(series)} series llegan directo de quien produce el dato</h1>
<p class="entrada">{mayus(lista(detalle))}{"." if detalle else ""} Aquí puedes buscarlas, descargarlas y ver qué ha cambiado.</p>
{_series(series)}
{_que_cambio({s["id"]: s for s in series}, revisiones.lee())}
{_fuentes(panel, series)}
{_usar()}''', panel, hojas=["datos"], guion="datos")
