"""La sección Herramientas: su portada, sus páginas, su API y sus funciones del conector MCP. Cada herramienta vive en su archivo y tiene lo mismo:

    RUTA, NOMBRE, PREGUNTA    dónde está, cómo se llama y qué contesta
    pagina(panel, elige)      la página; `elige` es lo que viene en la dirección
    resumen(panel)            la respuesta de hoy en una frase y una cifra, para la portada y la imagen al compartir
    consulta(…)               lo mismo en datos, para la API y el conector

Los métodos y los umbrales están en docs/herramientas.md.
"""
from html import escape

from fastapi import APIRouter, HTTPException, Request, Response

from app import agenda, bolsillo, calor, camino, cruza, efectos, junta, panel as p, parecidos, sitio, tablero, temas, tuya
from app.dibujo import mayus

RUTA = "/herramientas"
GRUPOS = [("La inflación", (camino, tuya)), ("Las tasas", (junta,)), ("El dólar y Estados Unidos", (efectos,)), ("El panorama", (calor, parecidos, cruza)), ("Tu bolsillo", (bolsillo,)), ("Al día", (agenda, tablero))]
TODAS = [m for _, g in GRUPOS for m in g]
CACHE = "public, max-age=0, s-maxage=600, stale-while-revalidate=86400"


# ---------------------------------------------------------------- la portada
def portada(panel):
    def fila(m):
        x = temas.intenta(m.resumen, panel)
        hoy = f'<p class="hoy-dice">{escape(x["titulo"])}</p><div class="hoy-cifra"><b>{escape(x["cifra"])}</b><small>{escape(x["nombre"])}</small></div>' if x else ""
        return f'<li><div><h3><a href="{m.RUTA}">{escape(m.NOMBRE)}</a></h3><small>{escape(m.PREGUNTA)}</small></div>{hoy}</li>'
    grupos = "".join(f'<section class="recuadro caja"><h2>{escape(n)}</h2><ul>{"".join(map(fila, g))}</ul></section>' for n, g in GRUPOS)
    n = mayus(temas.cuantos(len(TODAS)))
    return sitio.marco(RUTA, f"{n} preguntas sobre la economía, contestadas con el dato de hoy", f"{n} herramientas para leer la economía mexicana y tomar decisiones, con supuestos que puedes mover para ver qué cambia.", panel=panel, hojas=["temas", "herramientas"], cuerpo=f'''<h1>{n} preguntas sobre la economía, contestadas con el dato de hoy</h1>
<p class="entrada">Todas se pueden mover, pues basta con cambiar un supuesto, un número o una serie para que la respuesta también cambie.</p>
<div class="caja-de-herramientas">{grupos}</div>
<p class="cierre">Ninguna es una recomendación, sino una cuenta con sus supuestos a la vista, que se explican en <a href="{sitio.REPO}/blob/main/docs/herramientas.md">cómo se hace cada una</a>. Los pronósticos, que llevan fecha y calificación, están aparte, en <a href="/pronosticos">Pronósticos</a>.</p>''')


RUTAS = {RUTA: portada} | {m.RUTA: m.pagina for m in TODAS}


# ---------------------------------------------------------------- la API
api = APIRouter(prefix="/api", tags=["Herramientas"])


def _contesta(respuesta, funcion, *x, **k):
    try:
        r = funcion(*x, **k)
    except KeyError as e:
        raise HTTPException(404, e.args[0])
    except ValueError as e:
        raise HTTPException(422, str(e))
    respuesta.headers["Cache-Control"] = "no-store" if p.vencido() else CACHE
    return r


@api.get("/camino", summary="A dónde llega la inflación anual si los precios suben a un ritmo dado, y lo que espera Banxico")
def api_camino(respuesta: Response, ritmo: float = 3, producto: str | None = None, cambio: float = 0):
    return _contesta(respuesta, camino.consulta, ritmo, producto, cambio)


@api.get("/tu-inflacion", summary="Inflación de los hogares por nivel de ingreso y por rubro de gasto")
def api_tuya(respuesta: Response, periodo: str | None = None):
    return _contesta(respuesta, tuya.consulta, periodo)


@api.get("/junta", summary="La tasa que pide una regla de Taylor y la de Banxico, desde 2008")
def api_junta(respuesta: Response, inflacion: str = "general", neutral: float | None = None, peso_inflacion: float = .5, peso_actividad: float = .5):
    return _contesta(respuesta, junta.consulta, p.panel(), inflacion, neutral, peso_inflacion, peso_actividad)


@api.get("/que-pasa-si", summary="Cuánto cambiarían la inflación, la tasa de Banxico y el PIB si se mueven el dólar o Estados Unidos, con su margen")
def api_efectos(respuesta: Response, dolar: float = 10, eua: float = 0):
    return _contesta(respuesta, efectos.consulta, dolar, eua)


@api.get("/cruza", summary="Correlación entre dos series, con hasta doce meses de adelanto o rezago")
def api_cruza(respuesta: Response, a: str, b: str, como: str = "usual", adelanto: int = 0, sin_pandemia: bool = False):
    return _contesta(respuesta, cruza.consulta, p.panel(), a, b, como, adelanto, sin_pandemia)


@api.get("/parecidos", summary="Los cinco meses más parecidos a hoy y qué pasó en el año que siguió")
def api_parecidos(respuesta: Response, variables: str | None = None):
    return _contesta(respuesta, parecidos.consulta, p.panel(), variables)


@api.get("/calor", summary="Cada indicador frente a sus diez años, mes por mes")
def api_calor(respuesta: Response):
    return _contesta(respuesta, calor.consulta, p.panel())


@api.get("/pesos", summary="Cuánto dinero de una fecha equivale a cuánto de otra, con el INPC desde 2000")
def api_pesos(respuesta: Response, monto: float = 1000, desde: str | None = None, hasta: str | None = None):
    return _contesta(respuesta, bolsillo.consulta, monto, desde, hasta)


@api.get("/agenda", summary="Los próximos datos, con lo último, lo que se espera y lo que sería una sorpresa")
def api_agenda(respuesta: Response):
    return _contesta(respuesta, agenda.consulta, p.panel())


otras = APIRouter(include_in_schema=False)


@otras.get("/agenda.ics")
def calendario_que_se_suscribe():
    return Response(agenda.ics(p.panel()), media_type="text/calendar; charset=utf-8", headers={"Cache-Control": CACHE})


@otras.get("/avisos.xml")
def avisos_del_tablero(peticion: Request):
    return Response(tablero.rss(p.panel(), dict(peticion.query_params)), media_type="application/rss+xml", headers={"Cache-Control": CACHE})


# ---------------------------------------------------------------- el conector
def registra(mcp):
    """Las funciones que un modelo puede llamar. Las que solo sirven con la pantalla enfrente, como el mapa de calor y el tablero, no van."""

    @mcp.tool()
    def camino_de_la_inflacion(ritmo: float = 3, producto: str | None = None, cambio: float = 0) -> dict:
        """A dónde llegaría la inflación anual, mes por mes, si los precios subieran a `ritmo` % anual con su estacionalidad de siempre. Con `producto` y `cambio` (%), además
        un golpe de una sola vez en ese precio. Trae lo que espera Banxico. Es una cuenta condicionada, no un pronóstico: dilo así."""
        return camino.consulta(ritmo, producto, cambio)

    @mcp.tool()
    def inflacion_por_ingreso(periodo: str | None = None) -> dict:
        """Inflación anual de los diez grupos de hogares, del que menos gana (1) al que más (10), y de cada rubro de gasto. Usa los pesos de la ENIGH 2024 y los precios del INPC:
        todos pagan el mismo cambio de precio y solo cambia en qué gastan."""
        return tuya.consulta(periodo)

    @mcp.tool()
    def regla_de_tasa(inflacion: str = "general", neutral: float | None = None, peso_inflacion: float = .5, peso_actividad: float = .5) -> dict:
        """La tasa de interés que pide una regla de Taylor con los datos de México, y la de Banxico, desde 2008. inflacion: general, subyacente o esperada.
        `con_otros_supuestos` dice cuánto cambia la respuesta: menciónalo siempre. No es un pronóstico ni una recomendación."""
        r = junta.consulta(p.panel(), inflacion, neutral, peso_inflacion, peso_actividad)
        return r | dict(historia=r["historia"][-36:])

    @mcp.tool()
    def que_pasa_si(dolar: float = 10, eua: float = 0) -> dict:
        """Cuánto cambiarían en un año la inflación general y subyacente, la tasa de Banxico y el PIB de México si el dólar sube `dolar` % y ahí se queda, o si Estados Unidos crece
        `eua` puntos de más. Son estimaciones propias con margen de 90 %. Di siempre el margen; si `se_distingue_de_cero` es falso, no hables de efecto. No es un pronóstico
        y los efectos del dólar y de Estados Unidos no se suman. `otras_maneras_a_12_meses` dice cuánto depende del método: menciónalo."""
        return efectos.consulta(dolar, eua)

    @mcp.tool()
    def cruza_series(a: str, b: str, como: str = "usual", adelanto: int = 0, sin_pandemia: bool = False) -> dict:
        """Correlación entre dos series mensuales (id del catálogo) y con cada adelanto de −12 a 12 meses. como: usual (los niveles, en cambio anual), nivel o cambio.
        Si `distinguible_del_azar` es falso, no hables de relación. Nunca la presentes como causa."""
        return cruza.consulta(p.panel(), a, b, como, adelanto, sin_pandemia)

    @mcp.tool()
    def meses_parecidos(variables: str | None = None) -> dict:
        """Los cinco meses desde 2001 más parecidos a hoy y qué pasó un año después. `variables`, separadas por comas: inflacion, subyacente, tasa, real, actividad, dolar,
        desocupacion, fed, eua, petroleo. `prueba` dice si esto ha servido para anticipar; dalo junto con la respuesta."""
        return parecidos.consulta(p.panel(), variables)

    @mcp.tool()
    def pesos_de_hoy(monto: float = 1000, desde: str | None = None, hasta: str | None = None) -> dict:
        """Convierte pesos de un mes (AAAA-MM, desde 2000-01) a pesos de otro con el INPC. Sin `hasta`, al último mes publicado."""
        return bolsillo.consulta(monto, desde, hasta)

    @mcp.tool()
    def agenda_de_datos() -> dict:
        """Los próximos datos y decisiones de tasa: fecha, último valor, lo que esperan los especialistas si hay encuesta y, si no, el rango en que suele quedar."""
        return agenda.consulta(p.panel())
