"""Las páginas del cuaderno.

    /cuaderno               lo que ha escrito el autor, sus apuestas y qué tan seguido acierta
    /cuaderno/escribir      el dato de hoy, las preguntas y dónde contestar; ?dato=usdmxn cambia de dato
    /cuaderno/AAAA-MM-DD    una lectura, con el resultado de su apuesta

Cualquiera puede usar la página de escribir: lo que escribe se queda en su navegador. Publicar en el sitio, solo el autor. Lo que se mueve está en
web/js/cuaderno.js.
"""
import datetime as dt, re
from html import escape

from app import apuestas, carta, compartir, cuaderno as c, lecturas, renglones as r, sitio, transforma as t
from app.dibujo import mayus, num

N = c.N
DIAS = "Lunes Martes Miércoles Jueves Viernes Sábado Domingo".split()
ESTADOS = dict(abierta="Abierta", cumplida="Se cumplió", fallida="No se cumplió", tarde="No cuenta")
POCAS = 10  # con menos apuestas calificadas, el puntaje dice más de la suerte que del juicio


# ---------------------------------------------------------------- una lectura, para donde haga falta
def primera(texto):
    """La primera oración."""
    return re.split(r"(?<=[.?!])\s", texto.strip(), maxsplit=1)[0]


def _pega(texto):
    """Escapado y con el signo pegado a su cifra: en el archivo va un espacio común."""
    return escape(re.sub(r"(?<=\d) %", N + "%", texto))


def estado(x, y):
    """Cómo va la apuesta, en una oración. `y` es lo que da `lecturas.resultado`."""
    dijo, dia = f"{x['probabilidad']}{N}%" if "probabilidad" in x else "", x.get("comprueba")
    if y["estado"] == "tarde":
        return "No cuenta, porque el dato ya se conocía cuando se guardó."
    if y["estado"] == "abierta":
        if dia and dia < carta.hoy().isoformat() and "regla" not in x:
            return f"{f'Probabilidad: {dijo}. ' if dijo else ''}Ya se puede comprobar desde el {t.periodo(dia)}."
        return " ".join(z for z in (f"Probabilidad: {dijo}." if dijo else "", f"Se comprueba el {t.periodo(dia)}." if dia else "") if z)
    return f"{ESTADOS[y['estado']]}{f': fue {y['cifra']}' if y['cifra'] else ''}.{f' Le había dado {dijo} de probabilidad.' if dijo else ''}"


def tarjeta(x, panel):
    """La lectura y su apuesta, sin encabezado."""
    parrafos = "".join(f"<p>{_pega(p)}</p>" for p in x["lectura"].split("\n\n"))
    cambio = f'<p class="cambiaria"><b>Qué me haría cambiar de opinión.</b> {_pega(x["cambio"])}</p>' if x.get("cambio") else ""
    y = lecturas.resultado(x, panel)
    apuesta = f'<p class="apuesta"><b>Apuesta.</b> {_pega(x["apuesta"])} {escape(estado(x, y))}</p>' if y else ""
    aprendi = f'<p class="aprendi"><b>Qué aprendí.</b> {_pega(x["aprendi"])}</p>' if x.get("aprendi") else ""
    return parrafos + cambio + apuesta + aprendi


# ---------------------------------------------------------------- escribir
def _pregunta(h, k, titulo, ayuda, opciones):
    era, texto, dibujo = h.comprueba(k)
    ojo = (f'<div class="seg ojo" role="group" aria-label="{escape(titulo)} A ojo">' + "".join(f'<button type="button" data-ojo="{escape(o)}" aria-pressed="false">{mayus(o)}</button>' for o in opciones) + '</div><p class="veredicto" aria-live="polite"></p>') if era else ""
    return (f'<li class="guia" data-id="{k}"{f' data-era="{escape(era)}"' if era else ""}><h3 id="p-{k}">{escape(titulo)}</h3><p class="ayuda">{escape(ayuda)}</p>{ojo}'
            f'<textarea class="papel" aria-labelledby="p-{k}" rows="2" maxlength="{c.LIMITES["texto"]}"></textarea>'
            f'<details><summary>Comprobar con el dato</summary><p>{escape(texto)}</p>{dibujo}</details></li>')


def _elige_dato(h):
    grupos = "".join(f'<optgroup label="{escape(g)}">' + "".join(f'<option value="{i}"{" selected" if i == h.id else ""}>{escape(n)}</option>' for i, n in ids) + "</optgroup>" for g, ids in c.opciones(h.panel))
    return (f'<form class="controles otro-dato" action="/cuaderno/escribir"><label class="elige">Otro dato <select name="dato">{grupos}</select></label>'
            '<noscript><button class="boton">Ver</button></noscript></form>')


def _series_para_apostar(h):
    """Lo que necesita la página para armar una apuesta: el último valor de cada serie y sus plazos."""
    lista = {}
    for id, (nombre, _) in apuestas.SERIES.items():
        plazos = apuestas.plazos(id, h.panel) if id in h.S else []
        if plazos:
            s = h.S[id]
            lista[id] = dict(nombre=mayus(nombre), unidad=apuestas.unidad(id).strip(), dec=r.dec(s), valor=round(r.ahora(s, h.panel)["v"], r.dec(s)), iguala=id == apuestas.JUNTA,
                             plazos=[dict(p=p, texto=mayus(apuestas.cuando(dict(serie=id, periodo=p), d.isoformat()).removeprefix("en la ").removeprefix("en el ").removeprefix("en ")), dia=t.periodo(d.isoformat())) for p, d in plazos])
    return lista


def _apuesta(h):
    datos = _series_para_apostar(h)
    grupos = "".join(f'<optgroup label="{escape(g)}">' + "".join(f'<option value="{i}">{escape(datos[i]["nombre"])}</option>' for i in ids if i in datos) + "</optgroup>" for g, ids in apuestas.GRUPOS if any(i in datos for i in ids))
    return f'''<section class="paso recuadro" id="apuesta"><h2>Tu apuesta</h2>
<p class="ayuda">Es opcional. Escribe algo que un dato pueda desmentir y, cuando salga, se calificará solo.</p>
<label class="campo">Sobre qué <select name="serie"><option value="">Sin apuesta</option>{grupos}<option value="libre">Otra cosa, con mis palabras</option></select></label>
<div class="con-serie" hidden><label class="campo">Cuándo <select name="periodo"></select></label>
<div class="campo"><span id="signo">Será</span><div class="seg" role="group" aria-labelledby="signo"><button type="button" data-signo="&gt;" aria-pressed="true">Mayor que</button><button type="button" data-signo="&lt;" aria-pressed="false">Menor que</button><button type="button" data-signo="=" aria-pressed="false" hidden>Igual a</button></div></div>
<label class="campo">Cifra <span class="con-unidad"><input name="umbral" type="number" inputmode="decimal" step="any"> <span class="unidad"></span></span></label></div>
<div class="con-libre" hidden><label class="campo">Qué va a pasar <input name="libre" type="text" maxlength="{c.LIMITES["libre"]}"></label><label class="campo">Se comprueba el <input name="comprueba" type="date" min="{(dt.date.fromisoformat(h.fecha) + dt.timedelta(1)).isoformat()}"></label></div>
<div class="con-apuesta" hidden><p class="oracion" aria-live="polite"></p>
<label class="campo prob">Qué tan probable lo ves <span><input name="probabilidad" type="range" min="1" max="99" value="50"><output>50 %</output></span><span class="cabos"><small>Casi imposible</small><small>Volado</small><small>Casi seguro</small></span></label>
<details class="habitual"><summary>Qué tan seguido pasa algo así</summary><p></p></details></div>
<script type="application/json" id="apostables">{sitio.json_seguro(datos)}</script></section>'''


def _por_cerrar(panel):
    """Las lecturas publicadas cuya apuesta ya se resolvió y a las que les falta decir qué se aprendió. Solo se le enseña al autor."""
    filas = []
    for x in lecturas.todas():
        y = lecturas.resultado(x, panel)
        libre = y and "regla" not in x and y["estado"] == "abierta" and x.get("comprueba", "9999") <= carta.hoy().isoformat()
        if y and "aprendi" not in x and (y["estado"] in ("cumplida", "fallida") or libre):
            pregunta = '<div class="seg" role="group" aria-label="¿Se cumplió?"><button type="button" data-cumplio="1" aria-pressed="false">Se cumplió</button><button type="button" data-cumplio="0" aria-pressed="false">No se cumplió</button></div>' if libre else ""
            filas.append(f'<form class="cierre" data-fecha="{x["fecha"]}"><h3><a href="/cuaderno/{x["fecha"]}">{t.periodo(x["fecha"])}</a></h3><p>{_pega(x["apuesta"])} {escape(estado(x, y))}</p>{pregunta}'
                         f'<label class="campo">Qué aprendiste <textarea class="papel" rows="2" maxlength="{c.LIMITES["texto"]}" required></textarea></label><button class="boton">Guardar lo que aprendí</button><p class="aviso" role="status" hidden></p></form>')
    return f'<section class="recuadro por-cerrar solo-autor" hidden><h2>Apuestas que ya se saben</h2>{"".join(filas)}</section>' if filas else ""


def escribir(panel, elige=None):
    h = c.Hoja(panel, (elige or {}).get("dato"))
    q, hechos = h.pregunta(), h.hechos()
    dia = dt.date.fromisoformat(h.fecha)
    cuadro = "".join(f"<tr><th scope='row'>{a}<small>{mayus(b)}</small></th><td>{x}</td></tr>" for a, b, x in h.cuadro())
    guias = "".join(_pregunta(h, k, *v) for k, v in h.preguntas().items())
    cuerpo = f'''<p class="fecha">{DIAS[dia.weekday()]} {t.periodo(h.fecha)}. <a href="/cuaderno">El cuaderno</a></p>
<h1>{escape(h.titulo())}</h1>
<p class="entrada">Mira el dato, contesta y escribe tu conclusión. Lo que interpretan las reglas de la Carta sale hasta el final, pues verlo antes te daría la idea ya hecha.</p>
{_elige_dato(h)}{_por_cerrar(panel)}
<noscript><p class="aviso">Para escribir aquí hace falta JavaScript, aunque el dato, las preguntas y sus respuestas se leen sin él.</p></noscript>
<div class="mesa"><aside class="vista recuadro" aria-label="El dato"><h2>El dato</h2>{h.lamina()}
<table class="ficha"><tbody>{cuadro}</tbody></table>
{f'<div class="hechos"><h3>Lo que pasó</h3><p>{escape(" ".join(hechos))}</p></div>' if hechos else ""}</aside>
<form class="hoja" id="hoja" data-fecha="{h.fecha}" data-dato="{h.id}" data-nombre="{escape(r.corto(h.s))}" data-cifra="{escape(h.n(h.v))}" autocomplete="off">
<p class="cinta-dato"><b>{escape(h.n(h.v))}</b> {escape(r.corto(h.s))}. Antes, {escape(h.n(h.a["antes"][1]))}.</p>
<section class="paso"><h2 class="rotulo">Siete preguntas para leerlo</h2><p class="ayuda">Contesta las que te sirvan. Donde hay opciones, elige a ojo con la gráfica, ya que cuenta la primera respuesta.</p><ol class="guias">{guias}</ol></section>
<section class="paso"><h2 class="rotulo" id="t-lectura">Tu lectura</h2><p class="incita">{escape(q["texto"])}{f" Se sabrá el {t.periodo(q['fecha'])}." if q["fecha"] else ""}</p>
<textarea class="papel" name="lectura" aria-labelledby="t-lectura" rows="6" maxlength="{c.LIMITES["lectura"]}"></textarea><p class="ayuda cuenta-palabras"><output>0</output> de {lecturas.PALABRAS} palabras</p>
<label class="campo ancho">Qué te haría cambiar de opinión <textarea class="papel" name="cambio" rows="2" maxlength="{c.LIMITES["cambio"]}"></textarea></label></section>
{_apuesta(h)}
<section class="paso fin"><button class="boton principal">Terminar y comparar</button><p class="ayuda guardado" role="status"></p><div class="errores aviso" role="alert" hidden></div></section>
</form></div>
<section id="final" tabindex="-1" hidden></section>
<section id="mias" hidden><h2 class="rotulo">En este dispositivo</h2><p class="ayuda">Solo tú las ves, y se borran si limpias los datos del navegador.</p><div class="lista"></div></section>'''
    if len(h.preguntas()) != 7:
        cuerpo = cuerpo.replace("Siete preguntas para leerlo", "Seis preguntas para leerlo")
    return sitio.marco("/cuaderno/escribir", h.titulo(), "Un dato de la economía mexicana, siete preguntas para leerlo y un lugar para escribir tu conclusión antes de ver la de otros.", cuerpo, panel, hojas=["cuaderno"],
                       guion="cuaderno", **(dict(consulta=f"?dato={h.id}", imagen=compartir.enlace(f"/cuaderno/escribir/{h.id}", panel)) if (elige or {}).get("dato") == h.id else {}))


def final(campos, h, texto):
    """Lo que se ve al terminar: cómo queda y con qué compararlo."""
    contra = "".join(f"<div><dt>{escape(a)}</dt><dd>{escape(b)}</dd></div>" for a, b in c.contrasta(campos, h))
    x = lecturas.lee(texto, h.fecha)
    return (f'<h2>Así queda</h2><div class="propia">{tarjeta(x, h.panel)}</div>'
            + (f'<section class="recuadro contra"><h2>Ahora compara</h2><p class="ayuda">Es otra lectura del mismo dato y no la respuesta correcta.</p><dl class="contraste">{contra}</dl></section>' if contra else ""))


# ---------------------------------------------------------------- lo publicado
def titular(panel):
    """El título del cuaderno, con lo que lleva escrito."""
    todas = lecturas.todas()
    return _titular(todas, [lecturas.resultado(x, panel) for x in todas], lecturas.marcador(todas, panel))


def titulo_de(x):
    """El de una lectura: su primera oración, si cabe."""
    return primera(x["lectura"]) if len(primera(x["lectura"])) <= 90 else f"Lectura del {t.periodo(x['fecha'])}"


def _titular(todas, resultados, m):
    if not todas:
        return "Un cuaderno para aprender a leer la economía"
    if m:
        return (f"{m['cumplidas']} de {m['total']} apuestas se {'cumplió' if m['cumplidas'] == 1 else 'cumplieron'}" if m["cumplidas"] else f"Ninguna de las {m['total']} apuestas se ha cumplido") if m["total"] > 1 else f"La primera apuesta {'se cumplió' if m['cumplidas'] else 'no se cumplió'}"
    dias = sorted(x["comprueba"] for x, y in zip(todas, resultados) if y and y["estado"] == "abierta" and x.get("comprueba", "") >= carta.hoy().isoformat())
    if dias:
        return f"{'Una apuesta abierta, que se sabrá' if len(dias) == 1 else f'{len(dias)} apuestas abiertas, y la primera se sabrá'} el {t.periodo(dias[0])}"
    return "Una lectura de la economía" if len(todas) == 1 else f"{len(todas)} lecturas de la economía"


def _marcador(m, ojo):
    if not m:
        return ""
    k = m["contra"]
    texto = [f"Puntaje: {num(m['puntaje'])}. Es el error al cuadrado de cada probabilidad, donde 0 es perfecto y 0.25 es lo que saca quien siempre dice 50{N}%."]
    if k:
        mejor = round(k["puntaje"], 2) - round(k["rival"], 2)
        texto.append(f"Decir siempre lo que suele pasar habría dado {num(k['rival'])}{f' en las {k['total']} donde hay historia para saberlo' if k['total'] != m['total'] else ''}: "
                     + (f"{'le gana' if mejor < 0 else 'pierde contra esa regla'}{f', con {num(k['puntaje'])}' if k['total'] != m['total'] else ''}." if mejor else "empata."))
    if m["total"] < POCAS:
        texto.append(f"Con menos de {POCAS} apuestas calificadas, esto dice más de la suerte que del juicio.")
    grupos = "".join(f"<tr><td>De {g['de']} a {g['a'] - 1 if g['a'] < 100 else 100}{N}%</td><td>{g['cumplidas']} de {g['total']}</td></tr>" for g in m["grupos"])
    aciertos = "".join(f"<tr><td>{escape(q)}</td><td>{a} de {n}</td></tr>" for q, (a, n) in ojo.items())
    return (f'<section class="recuadro marcador"><h2>Qué tan bien calibra</h2><table><thead><tr><th>Cuando dijo</th><th>Se cumplió</th></tr></thead><tbody>{grupos}</tbody></table>'
            + (f'<table><thead><tr><th>A ojo, antes de ver el dato</th><th>Acertó</th></tr></thead><tbody>{aciertos}</tbody></table>' if aciertos else "") + f'<p class="ayuda">{" ".join(texto)}</p></section>')


def _fila(x, y):
    return (f'<li><h3><a href="/cuaderno/{x["fecha"]}">{escape(primera(x["lectura"]))}</a></h3><p class="ayuda">{mayus(t.periodo(x["fecha"]))}{f". {escape(x["dato"].split(": ")[0])}" if x.get("dato") else ""}.</p>'
            + (f'<p>{_pega(x["apuesta"])} <strong>{escape(estado(x, y))}</strong></p>' if y else "") + "</li>")


def pagina(panel):
    todas = lecturas.todas()
    resultados, m = [lecturas.resultado(x, panel) for x in todas], lecturas.marcador(todas, panel)
    lista = f'<section><h2 class="rotulo">Las lecturas</h2><ol class="lecturas">{"".join(_fila(x, y) for x, y in zip(todas, resultados))}</ol></section>' if todas else ""
    titulo = _titular(todas, resultados, m)
    return sitio.marco("/cuaderno", titulo, "Lecturas de la economía mexicana escritas a mano, con apuestas que se califican solas cuando sale el dato.", f'''<div{' class="portadilla"' if m else ""}><div><p class="fecha">El cuaderno de José Bustamante</p>
<h1>{titulo}</h1>
<p class="entrada">La Carta la escriben reglas; el cuaderno lo escribe una persona, que dice qué concluye de un dato, qué la haría cambiar de opinión y qué cree que sigue, con una probabilidad.{"" if todas else " Todavía no hay lecturas publicadas."}</p>
<p class="acciones"><a class="boton principal" href="/cuaderno/escribir">Escribir la de hoy</a></p></div>
{_marcador(m, lecturas.a_ojo(todas))}</div>{lista}
<section class="prosa"><h2 class="rotulo">Cómo funciona</h2><p>Primero van el dato y siete preguntas para leerlo, y después la conclusión, en {lecturas.PALABRAS} palabras. Al terminar aparece lo que interpretan las reglas de la Carta, para que puedas comparar.</p>
<p>Una apuesta dice qué pasará con un dato que todavía no sale y, cuando sale, el sitio la califica con la primera cifra publicada. Cada lectura queda en <a href="{sitio.REPO}/tree/main/lecturas">un archivo público</a> con su fecha, por lo que una apuesta no se cambia ni se borra sin que se note.</p>
<p>Cualquiera puede hacer el ejercicio. Lo que escribas se guarda solo en tu navegador, pues el sitio lo usa para armar el texto y no se queda con nada. <a href="{sitio.REPO}/blob/main/docs/cuaderno.md">El método y sus límites</a></p></section>''', panel, hojas=["cuaderno"])


def una(fecha, panel):
    """La página de una lectura, o None si no existe."""
    x = next((x for x in lecturas.todas() if x["fecha"] == fecha), None)
    if not x:
        return None
    titulo = titulo_de(x)
    respuestas = "".join(f'<div><dt>{escape(q["pregunta"])}</dt><dd>{f"<span class={chr(34)}ayuda{chr(34)}>A ojo: {escape(q["ojo"])}. Con el dato: {escape(q["era"])}.</span> " if q["ojo"] else ""}{escape(q["texto"])}</dd></div>' for q in x.get("respuestas", []))
    return sitio.marco(f"/cuaderno/{fecha}", titulo, x["lectura"][:200], f'''<p class="fecha">{mayus(t.periodo(fecha))}. <a href="/cuaderno">El cuaderno de José Bustamante</a></p>
<h1>{escape(titulo)}</h1>
<p class="aviso">Es la opinión de una persona y no un dato del observatorio.{f" Leyó: {_pega(x['dato'])}" if x.get("dato") else ""}</p>
{f'<p class="incita">{_pega(x["pregunta"])}</p>' if x.get("pregunta") else ""}<div class="propia">{tarjeta(x, panel)}</div>
{f'<section><h2 class="rotulo">Cómo llegó ahí</h2><dl class="contraste">{respuestas}</dl></section>' if respuestas else ""}
<p class="acciones"><a href="/carta/{fecha}">La Carta de ese día</a> <a href="{sitio.REPO}/commits/main/{lecturas.archivo(fecha)}">El archivo y su historial</a></p>''', panel, hojas=["cuaderno"], tipo="article")
