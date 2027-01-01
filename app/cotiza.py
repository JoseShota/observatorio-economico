"""Lo que tomamos de las pantallas de cotizaciones: el tablero de salidas, la clave corta de cada serie y el buscador.

En el buscador se escribe una clave (USDMXN), una palabra (salario), un producto (huevo), un estado (Oaxaca) o el número de una sección, como en una terminal.
Si solo hay una respuesta, /consulta lleva directo a ella; si hay varias, las enseña, y sin nada escrito salen todas las claves.
"""
import functools
from html import escape

from app import canasta, dibujo, fichas, glosario
from app.dibujo import corto, flecha, num

N = "\u00a0"
# Lo que pasa por el tablero de salidas, con el nombre que entiende quien no conoce la clave. Cada renglón mide 27 fichas: el nombre tiene 13 como mucho.
SALIDAS = [("mx_inflacion", "Inflación"), ("mx_subyacente", "Subyacente"), ("mx_tasa_objetivo", "Tasa Banxico"), ("usdmxn", "Dólar"), ("mx_cetes28", "Cetes 28 días"), ("mx_bono10", "Bono 10 años"),
           ("petroleo_wti", "Petróleo WTI"), ("mx_pib", "PIB"), ("mx_igae", "Actividad"), ("mx_industria", "Industria"), ("mx_consumo", "Consumo"), ("mx_inversion", "Inversión"), ("mx_desempleo", "Desocupación"),
           ("mx_informalidad", "Informalidad"), ("mx_imss", "Empleo IMSS"), ("mx_deuda", "Deuda pública"), ("mx_salario_real", "Salario real"), ("mx_confianza", "Confianza"), ("us_tasa_fed", "Tasa Fed"), ("us_inflacion", "Inflación EUA"), ("us_industria", "Industria EUA")]
FICHAS = 27


def clave(id):
    return fichas.CLAVES.get(id, id.upper())


def salidas(panel, sin=()):
    """El tablero de salidas: los últimos datos con su cambio frente al anterior. El de un día no se compara con el promedio de un mes: lleva su fecha. La inflación
    es la de la quincena solo si es más nueva que la del mes, igual que en la Carta. `sin` son las series que la página ya enseña arriba, para no repetirlas."""
    from app import renglones as r
    S, partes = r.series(panel), []
    for id, nombre in SALIDAS:
        if id in sin:
            continue
        q = S.get(id + "_q")
        if q and id in S and dibujo.pos(q["datos"][-1][0]) > dibujo.pos(S[id]["datos"][-1][0]):
            id += "_q"
        if id not in S:
            continue
        s, a = S[id], r.ahora(S[id], panel)
        valor, cola = r.cifra(a["v"], s), corto(a["p"])[:-5] if a["hoy"] is not None else flecha(a["v"], a["antes"][1], r.dec(s))
        hueco = " " * max(1, FICHAS - len(nombre) - len(valor) - 1 - max(6, len(cola)))
        partes.append(f'<li><a href="/serie/{id}" title="{r.mayus(r.periodo(a["p"]))}">{escape(nombre)}{hueco}<b>{valor}</b> {cola:>6}</a></li>')
    return (f'<div class="solari" role="region" aria-label="Últimos datos"><div><ul>{"".join(partes)}</ul><button type="button" aria-label="Detener el tablero" title="Detener el tablero">■</button></div></div>') if partes else ""


def formulario(id, panel=None):
    """El buscador. La lista de sugerencias trae las claves; funciona sin JavaScript."""
    opciones = "".join(f'<option value="{clave(s["id"])}">{escape(s["nombre"])}</option>' for s in panel["series"] if s["datos"]) if panel and id == "consulta" else ""
    return (f'<form class="consulta" action="/consulta" role="search"><label for="{id}">Clave, producto, estado o palabra</label><div><input id="{id}" name="q" list="claves" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="search">'
            f'<button class="boton">Consultar</button></div>{f"<datalist id={chr(34)}claves{chr(34)}>{opciones}</datalist>" if opciones else ""}</form>')


def sigue(panel):
    """El siguiente dato del calendario oficial, para la franja de arriba."""
    from app import carta
    x = next((x for x in panel.get("calendario") or [] if x["fecha"] > carta.hoy().isoformat()), None)
    if not x:
        return ""
    nombres = [n for n in x["nombres"] if not (n == "Inflación quincenal" and "Inflación del mes" in x["nombres"])]
    return f"{corto(x['fecha'])[:-5]}, {carta._nombre(nombres[0]).split(' ', 1)[1]}"


# ---------------------------------------------------------------- el buscador
@functools.cache
def _indice():
    """Todo lo que se puede encontrar fuera de las series: [(tipo, nombre, enlace, palabras)]."""
    from app import aprender, estados_html, productos_html, sitio
    # quien busca «dólar» quiere el dólar: los pronósticos de cada tema salen al buscar «pronóstico»
    suyas = [(r, f"Pronóstico: {n}", "pronóstico por tema") if s == "/pronosticos" else (r, n, n) for s, l in sitio.SUBMENUS.items() for r, n in l]
    paginas = [("Páginas", n, r, p) for r, (n, p) in ({r: (n, p) for r, n, p in suyas} | {r: (n, n) for r, n in sitio.MENU}).items()] + [("Páginas", "Quién lo hace y cómo se comprueba", "/acerca", "acerca autor método")]
    palabras = [("Palabras", p["termino"], f"/aprender#{k}", " ".join([p["termino"], k, *p["alias"]])) for k, p in glosario.PALABRAS.items()]
    productos = [("Productos de la canasta", f["producto"], f"/productos?producto={productos_html.llave(f['producto'])}#producto", f["producto"]) for k, f in canasta.catalogo().items()]
    return paginas, productos, palabras


def _estados(panel):
    from app import estados_html
    return [("Estados", x["nombre"], estados_html.direccion("informalidad", x["nombre"]), x["nombre"]) for x in (panel.get("estados") or {}).get("filas", []) if x["clave"] != "00"]


def _parecido(q, texto):
    """0 si es igual, 1 si una palabra empieza así, 2 si lo contiene y None si no."""
    x = canasta._llano(texto)
    return 0 if x == q else 1 if f" {x}".find(f" {q}") >= 0 else 2 if len(q) > 3 and q in x else None


def encuentra(q, panel):
    """(enlace directo o None, series que coinciden, lo demás). Una clave, un nombre completo o el número de una sección ganan solos."""
    from app import renglones as r, sitio
    q = canasta._llano(q)
    if not q:
        return None, [], []
    if q.isdigit() and 0 < int(q) <= len(sitio.MENU):
        return sitio.MENU[int(q) - 1][0], [], []
    S = r.series(panel)
    exacta = next((i for i in S if q in (clave(i).lower(), canasta._llano(i))), None)
    if exacta:
        return f"/serie/{exacta}", [], []
    series = sorted((p, n, i) for n, (i, s) in enumerate(S.items()) if (p := min((x for x in (_parecido(q, s["nombre"]), _parecido(q, r.corto(s)), _parecido(q, fichas.FICHAS[i]["texto"]), 1 if len(q) > 1 and clave(i).lower().startswith(q) else None) if x is not None), default=None)) is not None)
    paginas, productos, palabras = _indice()
    otras = sorted(((p, n, x) for n, x in enumerate([*paginas, *_estados(panel), *productos, *palabras]) if (p := _parecido(q, x[3])) is not None), key=lambda x: x[:2])
    iguales = [x for p, _, x in otras if p == 0]
    if len(iguales) == 1 and iguales[0][0] != "Palabras" or not series and len(otras) == 1:
        return (iguales or [otras[0][2]])[0][2], [], []
    if len(series) == 1 and all(x[0] == "Palabras" for _, _, x in otras):
        return f"/serie/{series[0][2]}", [], []
    return None, [i for _, _, i in series], [x for _, _, x in otras]


def pagina(q, panel):
    """Los resultados, o todas las claves si no se escribió nada."""
    from app import renglones as r, sitio, temas
    _, series, otras = encuentra(q, panel)
    S = r.series(panel)
    if not q.strip():
        filas = "".join(f'<tr><th colspan="5">{escape(x.nombre)}</th></tr>' + "".join(_fila(S[i], panel) for _, ids in x.grupos for i in ids if i in S) for x in temas.TEMAS)
        cuerpo = (f'<h1>Las claves de las {len(S)} series</h1><p class="entrada">Escríbelas en el buscador de arriba para ir directo a la serie. El buscador también entiende palabras, productos, estados y el número de una sección.</p>'
                  f'<section class="ancha"><table class="claves-todas"><thead><tr><th>Serie</th><th>Clave</th><th>Último</th><th>Cambio</th><th>Periodo</th></tr></thead><tbody>{filas}</tbody></table></section>')
        return sitio.marco("/consulta", "Las claves de todas las series", "La clave corta de cada serie, con su último dato.", cuerpo, panel=panel, hojas=["temas"], indexa=False)
    total = len(series) + len(otras)
    grupos = {}
    for tipo, nombre, enlace, _ in otras:
        grupos.setdefault(tipo, []).append(f'<li><a href="{escape(enlace)}">{escape(nombre)}</a></li>')
    listas = "".join(f'<section class="recuadro"><h2>{t}</h2><ul class="hallados">{"".join(l[:40])}</ul>{f"<p class={chr(34)}ayuda{chr(34)}>Y {len(l) - 40} más.</p>" if len(l) > 40 else ""}</section>' for t, l in grupos.items())
    titulo = f"No encontré «{escape(q)}»" if not total else f"{total} resultado{'s' * (total > 1)} para «{escape(q)}»"
    nada = '<p class="entrada">Prueba con una palabra más corta o mira <a href="/consulta">todas las claves</a>.</p>' if not total else ""
    lista = f'<section>{r.renglones(series, panel, clave=True)}</section>' if series else ""
    return sitio.marco("/consulta", f"Buscar «{q}»", "Resultados del buscador.", f"<h1>{titulo}</h1>{nada}{lista}{listas}", panel=panel, hojas=["temas"], indexa=False)


def _fila(s, panel):
    from app import renglones as r
    a, d = r.ahora(s, panel), r.dec(s)
    return (f'<tr><td><a href="/serie/{s["id"]}">{escape(r.corto(s))}</a></td><td class="clave-de">{clave(s["id"])}</td><td><b>{r.cifra(a["v"], s)}</b></td>'
            f'<td>{flecha(a["v"], a["antes"][1], d) if a["hoy"] is None else ""}</td><td>{r.periodo(a["p"])}</td></tr>')
