"""El marco de todas las páginas: encabezado con las secciones, pie con autor y método, y lo que sale al compartir el enlace.

Cada página tiene su dirección y sale escrita del servidor: título, texto, cifras y reglas se leen sin JavaScript. El navegador solo agrega las gráficas
que se recorren con el cursor y lo que se elige con un botón. Una página se arma así:

    marco(ruta="/precios", titulo="…", descripcion="…", cuerpo="…", hojas=["temas"], guion="graficas")

`guion` es un módulo de web/js/. "graficas" dibuja los <div data-grafica> que traiga el cuerpo; ver `grafica`.
"""
import datetime as dt, json
from html import escape

from app import compartir, dibujo, revisiones

SITIO, NOMBRE = revisiones.SITIO, "Observatorio económico de México"
REPO = "https://github.com/JoseShota/observatorio-economico"
LETRA = "https://fonts.googleapis.com/css2?family=Piazzolla:ital,opsz,wght@0,8..30,400..800;1,8..30,400..700&display=swap"
MENU = [("/", "Hoy"), ("/temas", "Temas"), ("/pronosticos", "Pronósticos"), ("/boletin", "Boletín"), ("/cuaderno", "Cuaderno"), ("/aprender", "Aprender"), ("/datos", "Datos")]
TEMAS = [("/precios", "Precios"), ("/productos", "Por producto"), ("/tasas", "Tasas y peso"), ("/produccion", "Producción"), ("/empleo", "Empleo"), ("/estados", "Por estado"),
         ("/exterior", "Sector externo"), ("/bienestar", "Bienestar"), ("/mundo", "México y el mundo")]
# Las direcciones de antes del rediseño, que vivían después del signo #. Siguen funcionando.
ANTES = dict(hoy="/", leer="/aprender", laboratorio="/pronosticos", monetaria="/tasas", externo="/exterior", boletin="/boletin", datos="/datos",
             **{r[1:]: r for r, _ in TEMAS if r not in ("/tasas", "/exterior")})
MARCA = '<svg class="marca" viewBox="0 0 48 20" aria-hidden="true"><path d="M0 10H47" stroke="currentColor" stroke-width="2"/><path d="M9 3.5H30V16.5H9Z" fill="currentColor"/><circle cx="33" cy="10" r="9.5" fill="var(--fondo)"/><circle cx="33" cy="10" r="7" fill="var(--hoy)"/></svg>'
MEXICO = dt.timezone(dt.timedelta(hours=-6))
MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()


def revisado(panel):
    """Cuándo se consultaron las fuentes, en la hora del centro de México."""
    d = dt.datetime.fromisoformat(panel["estado"]["actualizado"]).astimezone(MEXICO)
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}, {d:%H:%M}"


def json_seguro(x):
    """JSON que puede ir dentro de una página: un texto con </script> no la rompe."""
    return json.dumps(x, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def grafica(series, dice, corto=(), alto=300, anios=99, rangos=False, **opciones):
    """Una gráfica que se recorre con el cursor, el dedo o las flechas. Sale ya dibujada del servidor y web/js/graficas.js la cambia por la que se mueve.
    `series` son las del panel, de una a cuatro: la primera es la que importa. `dice` es lo que oye quien no la ve; `anios`, los que muestra al abrir (99 son todos);
    `rangos` agrega los botones de 5 años, 10 años y Todo. Las demás opciones son las de `dibujo.lamina`."""
    s = [{k: x[k] for k in ("id", "nombre", "unidad", "dec", "frec", "datos")} | ({"corto": corto[i]} if i < len(corto) else {}) for i, x in enumerate(series)]
    return (f'<div class="g" data-grafica>{leyenda(corto) if len(series) > 1 else ""}{_botones(anios) if rangos else ""}{dibujo.lamina(series, anios=anios, alto=alto, dice=dice, **opciones)}'
            f'<script type="application/json">{json_seguro(dict(series=s, alto=alto, anios=anios, **opciones))}</script></div>')


def _botones(anios):
    return '<div class="seg" role="group" aria-label="Años a mostrar">' + "".join(f'<button data-anios="{v}" aria-pressed="{str(v == anios).lower()}">{n}</button>' for v, n in ((5, "5 años"), (10, "10 años"), (99, "Todo"))) + "</div>"


def leyenda(nombres):
    return '<div class="leyenda">' + "".join(f'<span><svg viewBox="0 0 22 8" aria-hidden="true"><path class="t{i}" fill="none" d="M0 4H22"/></svg>{escape(n)}</span>' for i, n in enumerate(nombres)) + "</div>"


def figura(titulo, medida, dibujo_, pie="", nivel=2):
    """Una gráfica con su título. El título dice el hallazgo; `medida`, qué se mide, en qué unidad y de cuándo es; `pie`, la fuente y si el dato es original o ajustado."""
    return f'<figure class="lamina"><h{nivel}>{escape(titulo)}</h{nivel}><p class="medida">{escape(medida)}</p>{dibujo_}' + (f"<figcaption>{escape(pie)}</figcaption>" if pie else "") + "</figure>"


def _menu(ruta):
    en_temas = ruta in dict(TEMAS) or ruta.startswith(("/temas", "/serie/"))
    actual = "/temas" if en_temas else "/" if ruta.startswith("/carta") else "/" + ruta.split("/")[1]
    pon = lambda l, a: "".join(f'<a href="{r}"{" aria-current=" + chr(34) + "page" + chr(34) if r == a else ""}>{n}</a>' for r, n in l)
    return (f'<nav class="menu" aria-label="Secciones">{pon(MENU, actual)}</nav>', f'<nav class="submenu" aria-label="Temas"><div>{pon(TEMAS, ruta)}</div></nav>' if en_temas else "")


def _pie(panel):
    cuando = f'<p>Datos revisados el {revisado(panel)}, hora del centro de México.</p>' if panel else ""
    return f'''<footer><div>
<div><p><b>{NOMBRE}</b></p><p>Lo hace José Bustamante, economista por el CIDE. <a href="https://github.com/JoseShota">Su perfil</a>.</p></div>
<div><p><a href="/acerca">Quién lo hace y cómo se comprueba</a></p><p><a href="/cuaderno">El cuaderno: lecturas y apuestas</a></p><p><a href="{REPO}">El código en GitHub</a></p></div>
<div>{cuando}<p><a href="/boletin.xml">RSS del boletín</a>, <a href="/docs">API</a> y <a href="/datos">fuentes</a>.</p></div>
</div></footer>'''


def marco(ruta, titulo, descripcion, cuerpo, panel=None, hojas=(), guion=None, imagen=None, tipo="website", indexa=True, cabeza="", clase="", datos="", consulta=""):
    """Una página completa. `titulo`, `descripcion` y `ruta` son texto; `cuerpo` y `cabeza`, HTML ya escapado. `datos` son atributos para <main>.
    `imagen` es la que sale al compartir; sin ella, la de su dirección, con la cifra del día (ver app/compartir.py). `consulta` es lo elegido que cambia el título, como
    ?producto=huevo: así, al compartirla, la dirección lleva a lo mismo."""
    menu, submenu = _menu(ruta)
    t, d, enlace = escape(titulo), escape(descripcion), SITIO + ruta.rstrip("/") + escape(consulta)
    viejas = f"<script>(m=>{{const r=m[location.hash.slice(1)];if(r&&r!==location.pathname)location.replace(r)}})({json_seguro(ANTES)})</script>\n" if ruta == "/" else ""
    return f'''<!DOCTYPE html>
<html lang="es-MX">
<head>
<meta charset="utf-8">
{viejas}<title>{t if ruta == "/" and titulo == NOMBRE else f"{t} | {NOMBRE}"}</title>
<meta name="description" content="{d}">
<meta name="viewport" content="width=device-width, initial-scale=1">
{"" if indexa else '<meta name="robots" content="noindex">' + chr(10)}<link rel="canonical" href="{enlace or SITIO}">
<meta property="og:type" content="{tipo}"><meta property="og:locale" content="es_MX"><meta property="og:site_name" content="{NOMBRE}">
<meta property="og:title" content="{t}"><meta property="og:description" content="{d}"><meta property="og:url" content="{enlace}"><meta property="og:image" content="{SITIO}{escape(imagen or compartir.enlace(ruta, panel))}"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/img/marca.svg" type="image/svg+xml">
<link rel="alternate" type="application/rss+xml" title="Boletín del {NOMBRE}" href="/boletin.xml">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{escape(LETRA)}">
{"".join(f'<link rel="stylesheet" href="/css/{h}.css">' + chr(10) for h in ("base", *hojas))}{cabeza}</head>
<body{f' class="{clase}"' if clase else ""}>
<a class="salta" href="#main">Ir al contenido</a>
<header><div><a class="nombre" href="/">{MARCA}<span>{NOMBRE}</span></a>{menu}</div></header>
{submenu}<main id="main"{" " + datos if datos else ""}>
{cuerpo}
</main>
{_pie(panel)}
{f'<script type="module" src="/js/{guion}.js"></script>' + chr(10) if guion else ""}</body>
</html>
'''


def perdida(ruta):
    """Una dirección que no existe."""
    return marco(ruta, "No encontré esa página", "Esa dirección no existe.", '<h1>No encontré esa página</h1><p class="entrada">La dirección cambió o tiene un error. Puedes empezar por <a href="/">lo de hoy</a>, '
                 'ver <a href="/temas">todos los temas</a> o buscar una serie en <a href="/datos">Datos</a>.</p>', indexa=False)
