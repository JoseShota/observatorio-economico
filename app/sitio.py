"""El marco de todas las páginas: la franja de arriba, el nombre con el buscador, las secciones, el tablero de salidas de la portada, el pie con autor y método, y lo que sale al compartir el enlace.

Cada página tiene su dirección y sale escrita del servidor: título, texto, cifras y reglas se leen sin JavaScript. El navegador solo agrega las gráficas
que se recorren con el cursor y lo que se elige con un botón. Una página se arma así:

    marco(ruta="/precios", titulo="…", descripcion="…", cuerpo="…", hojas=["temas"], guion="graficas")

`guion` es un módulo de web/js/. "graficas" dibuja los <div data-grafica> que traiga el cuerpo; ver `grafica`.
"""
import datetime as dt, hashlib, json, re
from html import escape

from app import compartir, cotiza, dibujo, marca, revisiones, suscribe

SITIO, NOMBRE, LEMA = revisiones.SITIO, marca.NOMBRE, marca.LEMA
REPO = "https://github.com/JoseShota/observatorio-economico"
MENU = [("/", "Hoy"), ("/temas", "Temas"), ("/pronosticos", "Pronósticos"), ("/boletin", "Boletín"), ("/herramientas", "Herramientas"), ("/cuaderno", "Cuaderno"), ("/aprender", "Aprender"), ("/datos", "Datos")]
TEMAS = [("/precios", "Precios"), ("/productos", "Por producto"), ("/tasas", "Tasas y peso"), ("/produccion", "Producción"), ("/sectores", "Por sector"), ("/empleo", "Empleo"), ("/estados", "Por estado"),
         ("/exterior", "Sector externo"), ("/finanzas", "Finanzas públicas"), ("/bienestar", "Bienestar"), ("/mundo", "El mundo")]
HERRAMIENTAS = [("/camino", "Camino de la inflación"), ("/tu-inflacion", "Tu inflación"), ("/junta", "La Junta"), ("/que-pasa-si", "Qué pasa si"), ("/cruza", "Cruzar series"), ("/parecidos", "Meses parecidos"), ("/calor", "Mapa de calor"),
                ("/bolsillo", "Calculadoras"), ("/agenda", "Agenda"), ("/tablero", "Mi tablero")]
PRONOSTICOS = [("/pronosticos", "Inflación"), ("/pronosticos/dolar", "Dólar"), ("/pronosticos/banxico", "Banxico"), ("/pronosticos/pib", "PIB"), ("/pronosticos/igae", "Actividad")]
SUBMENUS = {"/temas": TEMAS, "/pronosticos": PRONOSTICOS, "/herramientas": HERRAMIENTAS}  # la sección que se enciende y sus páginas
# Las direcciones de antes del rediseño, que vivían después del signo #. Siguen funcionando.
ANTES = dict(hoy="/", leer="/aprender", laboratorio="/pronosticos", monetaria="/tasas", externo="/exterior", boletin="/boletin", datos="/datos",
             **{r[1:]: r for r, _ in TEMAS if r not in ("/tasas", "/exterior")})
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
    `rangos` agrega los botones de 5 años, 10 años y Todo. El nombre de cada línea (`corto`, o el de la serie) va junto a ella, y en una leyenda arriba solo si no cabe.
    Las demás opciones son las de `dibujo.lamina`."""
    s = [{k: x[k] for k in ("id", "nombre", "unidad", "dec", "frec", "datos")} | ({"corto": corto[i]} if i < len(corto) else {}) for i, x in enumerate(series)]
    nombres = [x.get("corto") or x["nombre"] for x in s] if len(s) > 1 else []
    lamina = dibujo.lamina(series, anios=anios, alto=alto, dice=dice, nombres=nombres, **opciones)
    return (f'<div class="g" data-grafica>{leyenda(nombres, "de-linea" in lamina) if nombres else ""}{_botones(anios) if rangos else ""}{lamina}'
            f'<script type="application/json">{json_seguro(dict(series=s, alto=alto, anios=anios, **opciones))}</script></div>')


def titulos(que, *cifras):
    """El encabezado de una lista de barras: qué es cada renglón y, sobre cada columna, qué es su cifra."""
    return f'<li class="titulos-de" aria-hidden="true"><span>{que}</span><span class="riel"></span>' + "".join(f"<{e}>{x}</{e}>" for e, x in zip(("b", "small"), cifras)) + "</li>"


def _botones(anios):
    return '<div class="seg" role="group" aria-label="Años a mostrar">' + "".join(f'<button data-anios="{v}" aria-pressed="{str(v == anios).lower()}">{n}</button>' for v, n in ((5, "5 años"), (10, "10 años"), (99, "Todo"))) + "</div>"


def leyenda(nombres, sobra=False):
    """Qué línea es cuál. Sobra si cada nombre cupo junto a su línea, y queda escondida por si al cambiar de años ya no caben."""
    return f'<div class="leyenda"{" hidden" if sobra else ""}>' + "".join(f'<span><svg viewBox="0 0 22 8" aria-hidden="true"><path class="t{i}" fill="none" d="M0 4H22"/></svg>{escape(n)}</span>' for i, n in enumerate(nombres)) + "</div>"


def figura(titulo, medida, dibujo_, pie="", nivel=2):
    """Una gráfica con su título. El título dice el hallazgo; `medida`, qué se mide, en qué unidad y de cuándo es; `pie`, la fuente y si el dato es original o ajustado."""
    return f'<figure class="lamina"><h{nivel}>{escape(titulo)}</h{nivel}><p class="medida">{escape(medida)}</p>{dibujo_}' + (f"<figcaption>{escape(pie)}</figcaption>" if pie else "") + "</figure>"


def _menu(ruta):
    """Las secciones y, si la página es de una que tiene submenú, sus páginas."""
    de = next((x for x, l in SUBMENUS.items() if ruta in dict(l) or ruta.startswith(x)), None) or ("/temas" if ruta.startswith("/serie/") else None)
    actual = de or ("/" if ruta.startswith("/carta") else "/" + ruta.split("/")[1])
    pon = lambda l, a: "".join(f'<a href="{r}"{" aria-current=" + chr(34) + "page" + chr(34) if r == a else ""}>{n}</a>' for r, n in l)
    return (f'<nav class="menu" aria-label="Secciones">{pon(MENU, actual)}</nav>', f'<nav class="submenu" aria-label="{dict(MENU).get(de, "")}"><div>{pon(SUBMENUS[de], ruta)}</div></nav>' if de and SUBMENUS[de] else "")


def _alta(panel):
    """La franja de arriba: cuándo se revisaron los datos y cuál sigue."""
    if not panel:
        return '<div class="franja-alta"><div></div></div>'
    d, sigue = dt.datetime.fromisoformat(panel["estado"]["actualizado"]).astimezone(MEXICO), cotiza.sigue(panel)
    return (f'<div class="franja-alta"><div><span data-al>Datos al {dibujo.corto(d.date().isoformat())}, {d:%H:%M}<span class="mas-ancho">, hora del centro de México</span></span>'
            + (f'<span class="mas-ancho">Siguiente dato: <a href="/agenda">{escape(sigue)}</a></span>' if sigue else "") + "</div></div>")


def _pie(panel):
    cuando = f'<p data-al>Datos revisados el {revisado(panel)}, hora del centro de México.</p>' if panel else ""
    por_correo = '<a href="/boletin#suscribe">Boletín por correo</a>, ' if suscribe.responsable() else ""
    return f'''<footer><div>{cotiza.formulario("consulta-pie")}
<div><p><b>{NOMBRE}</b><br>{LEMA}</p><p>Laboratorio desarrollado por José Bustamante, economista mexicano. <a href="https://github.com/JoseShota">Su perfil</a>.</p></div>
<div><p><a href="/acerca">Quién lo hace y cómo se comprueba</a></p><p><a href="/cuaderno">El cuaderno: lecturas y apuestas</a></p><p><a href="{REPO}">El código en GitHub</a></p><p><a href="/consulta">Todas las claves</a></p><p><a href="/privacidad">Privacidad</a></p><p><a href="/autor">Entrada del autor</a></p></div>
<div>{cuando}<p>{por_correo}<a href="/boletin.xml">RSS del boletín</a>, <a href="/docs">API</a> y <a href="/datos">fuentes</a>.</p></div>
</div></footer>'''


def marco(ruta, titulo, descripcion, cuerpo, panel=None, hojas=(), guion=None, imagen=None, tipo="website", indexa=True, cabeza="", clase="", datos="", consulta="", tablero=None):
    """Una página completa. `titulo`, `descripcion` y `ruta` son texto; `cuerpo` y `cabeza`, HTML ya escapado. `datos` son atributos para <main>.
    `imagen` es la que sale al compartir; sin ella, la de su dirección, con la cifra del día (ver app/compartir.py). `consulta` es lo elegido que cambia el título, como
    ?producto=huevo: así, al compartirla, la dirección lleva a lo mismo. `tablero` pone el de salidas y dice qué series no
    repite; solo lo lleva la portada, porque en las demás páginas sus cifras ya están abajo y lo que se mueve distrae de leer."""
    menu, submenu = _menu(ruta)
    t, d, enlace = escape(titulo), escape(descripcion), SITIO + ruta.rstrip("/") + escape(consulta)
    viejas = f"<script>(m=>{{const r=m[location.hash.slice(1)];if(r&&r!==location.pathname)location.replace(r)}})({json_seguro(ANTES)})</script>\n" if ruta == "/" else ""
    contenido = f'{submenu}{cotiza.salidas(panel, tablero) if panel and tablero is not None else ""}<main id="main"{" " + datos if datos else ""}>\n{cuerpo}\n</main>'
    # Con esto la página sabe de cuándo es y si la nueva dice algo distinto, sin contar la hora de la consulta (ver web/js/marco.js).
    huella = hashlib.md5(re.sub(r"<(\w+) data-al[^>]*>.*?</\1>", "", contenido).encode()).hexdigest()[:12]
    de_cuando = f' data-hecha="{panel["estado"]["actualizado"]}" data-huella="{huella}"' if panel else ""
    return f'''<!DOCTYPE html>
<html lang="es-MX"{de_cuando}>
<head>
<meta charset="utf-8">
{viejas}<title>{t if ruta == "/" and titulo == NOMBRE else f"{t} | {NOMBRE}"}</title>
<meta name="description" content="{d}">
<meta name="viewport" content="width=device-width, initial-scale=1">
{"" if indexa else '<meta name="robots" content="noindex">' + chr(10)}<link rel="canonical" href="{enlace or SITIO}">
<meta property="og:type" content="{tipo}"><meta property="og:locale" content="es_MX"><meta property="og:site_name" content="{NOMBRE}">
<meta property="og:title" content="{t}"><meta property="og:description" content="{d}"><meta property="og:url" content="{enlace}"><meta property="og:image" content="{SITIO}{escape(imagen or compartir.enlace(ruta, panel))}"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/img/marca.svg" type="image/svg+xml"><link rel="icon" href="/img/marca.png" type="image/png" sizes="192x192"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="alternate" type="application/rss+xml" title="Boletín de {NOMBRE}" href="/boletin.xml">
<meta name="theme-color" content="#1f3557">
<link rel="preload" href="/letra/OldStandard-Bold.woff2" as="font" type="font/woff2" crossorigin><link rel="preload" href="/letra/Gelasio-Regular.woff2" as="font" type="font/woff2" crossorigin><link rel="preload" href="/letra/LibreFranklin-Regular.woff2" as="font" type="font/woff2" crossorigin>
{"".join(f'<link rel="stylesheet" href="/css/{h}.css">' + chr(10) for h in ("base", *hojas))}{cabeza}</head>
<body{f' class="{clase}"' if clase else ""}>
<a class="salta" href="#main">Ir al contenido</a>
<header>{_alta(panel)}<div class="cabeza"><a class="nombre" href="/">{marca.svg()}<span>{NOMBRE}<small>{LEMA}</small></span></a>{cotiza.formulario("consulta", panel)}</div>{menu}</header>
{contenido}
{_pie(panel)}
<script type="module" src="/js/marco.js"></script>
{f'<script type="module" src="/js/{guion}.js"></script>' + chr(10) if guion else ""}</body>
</html>
'''


def perdida(ruta):
    """Una dirección que no existe."""
    return marco(ruta, "No encontré esa página", "Esa dirección no existe.", '<h1>No encontré esa página</h1><p class="entrada">La dirección cambió o tiene un error. Puedes empezar por <a href="/">lo de hoy</a>, '
                 'ver <a href="/temas">todos los temas</a> o buscar una serie en <a href="/datos">Datos</a>.</p>', indexa=False)
