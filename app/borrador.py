"""La edición del boletín que espera el visto bueno del autor.

Cada mes llega como un pull request que solo agrega sus dos archivos, boletin/AAAA-MM.toml y .json. En /autor se lee como va a salir, se le cambian las
palabras que hagan falta y se aprueba. Aprobar es integrar ese pull request a main, y main se publica solo.

Lo que se aprueba es lo que se leyó: si el borrador cambió mientras tanto, no se publica. Cada cifra se vuelve a revisar contra su origen. docs/autor.md lo explica.
"""
import json, re, time, tomllib

from app import boletin, github, suscribe, transforma as t

TEMA = dict(titulo="Título", texto="Qué pasó") | dict(boletin.PREGUNTAS) | dict(sorpresa="La sorpresa", banxico="Para Banxico")
INTENTOS, ESPERA = 5, 2  # GitHub tarda unos segundos en revisar un borrador al que se le acaba de cambiar el texto


def textos(e):
    """Lo que el autor puede cambiar: [{ruta, grupo, nombre, texto}]. No están las tablas ni los títulos de las gráficas."""
    filas = [("valoracion", "Valoración", "En tus palabras", e["valoracion"]), ("titulo", "Al abrir", "Título", e["titulo"]), ("entrada", "Al abrir", "Entrada", e["entrada"])]
    filas += [(f"puntos.{i}", "Al abrir", f"Punto {i + 1}", x) for i, x in enumerate(e.get("puntos", []))]
    for i, h in enumerate(e["hechos"]):
        filas += [(f"hechos.{i}.{k}", f"Tema {i + 1}", nombre, h[k]) for k, nombre in TEMA.items()] + [(f"hechos.{i}.grafica.nota", f"Tema {i + 1}", "Nota de la gráfica", h["grafica"]["nota"])]
    filas += [("esperado.texto", "Lo que se espera", "Qué cambió en lo esperado", e["esperado"]["texto"]), ("esperado.nota", "Lo que se espera", "Nota del cuadro", e["esperado"]["nota"])]
    filas += [("concepto.titulo", "El concepto", "Título", e["concepto"]["titulo"]), ("concepto.texto", "El concepto", "Explicación", e["concepto"]["texto"])]
    filas += [(f"no_sabemos.{i}", "Al cerrar", f"Lo que no sabemos, {i + 1}", x) for i, x in enumerate(e.get("no_sabemos", []))]
    filas += [(f"vigilar.{i}.texto", "Al cerrar", f"Qué vigilar el {t.periodo(v['fecha'])}", v["texto"]) for i, v in enumerate(e["vigilar"])]
    return [dict(zip(("ruta", "grupo", "nombre", "texto"), f)) for f in filas]


def corrige(archivo, cambios):
    """El mismo archivo con otras palabras. `cambios` es {ruta: texto nuevo}, y solo se tocan los textos de `textos`."""
    hay = {x["ruta"]: x["texto"] for x in textos(tomllib.loads(archivo))}
    for ruta, nuevo in cambios.items():
        nuevo = re.sub(r"[\x00-\x1f\x7f]+", " ", nuevo).strip()
        if ruta not in hay or not nuevo:
            raise ValueError("Un texto no puede quedar vacío." if ruta in hay else f"Esta edición no tiene «{ruta}».")
        if nuevo == hay[ruta]:
            continue
        escrito = json.dumps(hay[ruta], ensure_ascii=False)  # un texto entre comillas se escribe igual en TOML que en JSON
        if archivo.count(escrito) != 1:
            raise ValueError(f"No encontré dónde cambiar «{boletin.llano(hay[ruta])[:60]}». Pídelo en el hilo del boletín.")
        archivo = archivo.replace(escrito, json.dumps(nuevo, ensure_ascii=False))
    return archivo


def edicion_de(archivos):
    """La edición que agrega un pull request, o None si toca cualquier otra cosa."""
    ids = {m[1] for a in archivos if (m := re.fullmatch(r"boletin/(\d{4}-\d\d)\.toml", a["filename"]))}
    return next((i for i in ids if len(archivos) == 2 and {(a["filename"], a["status"]) for a in archivos} == {(f"boletin/{i}.toml", "added"), (f"boletin/{i}.json", "added")}), None)


def pendiente():
    """El borrador más viejo que falta aprobar, o None. Solo cuenta el de una rama de este repositorio: en otra copia puede escribir cualquiera."""
    listos = []
    for pr in github.pide("GET", "pulls", params=dict(state="open", per_page=100)):
        if (pr["head"]["repo"] or {}).get("id") == pr["base"]["repo"]["id"] and pr["base"]["ref"] == github.RAMA:
            id = edicion_de(github.pide("GET", f"pulls/{pr['number']}/files", params=dict(per_page=3)))
            if id:
                listos.append((id, pr["number"], pr))
    if not listos:
        return None
    id, numero, pr = min(listos, key=lambda x: x[:2])
    version = pr["head"]["sha"]
    archivo, blob = github.lee(f"boletin/{id}.toml", version)
    return dict(edicion=id, numero=numero, rama=pr["head"]["ref"], version=version, enlace=pr["html_url"], archivo=archivo, blob=blob, datos=json.loads(github.lee(f"boletin/{id}.json", version)[0]))


def _con(b, cambios):
    """(el archivo con los cambios, la edición lista para dibujarse). ValueError si una cifra no coincide con su origen."""
    archivo = corrige(b["archivo"], cambios)
    e = tomllib.loads(archivo) | dict(datos=b["datos"])
    fallas = boletin.revisa(e)
    if fallas:
        raise ValueError("Así no se puede publicar: " + "; ".join(fallas) + ".")
    return archivo, e


def _mismo(edicion, version):
    b = pendiente()
    if not b or b["edicion"] != edicion:
        raise ValueError("Esa edición ya no está por aprobar. Vuelve a cargar la página.")
    if b["version"] != version:
        raise ValueError("El borrador cambió mientras lo leías. Vuelve a cargar la página para ver el nuevo.")
    return b


def muestra():
    """Lo que enseña /autor: la edición como va a salir y sus textos. None si no hay nada por aprobar."""
    b = pendiente()
    if not b:
        return None
    e = _con(b, {})[1]
    return dict(edicion=b["edicion"], nombre=t.periodo(b["edicion"]), version=b["version"], enlace=b["enlace"], html=boletin.cuerpo(e), textos=textos(e))


def prueba(edicion, version, cambios):
    """Cómo queda la edición con otras palabras. No guarda nada."""
    return boletin.cuerpo(_con(_mismo(edicion, version), cambios)[1])


def aprueba(edicion, version, cambios):
    """Guarda los cambios del autor en el borrador y lo integra a main. Devuelve el enlace al commit y el del correo, que queda como borrador (ver suscribe.prepara)."""
    b = _mismo(edicion, version)
    archivo, e = _con(b, cambios)
    nombre = f"Boletín de {t.periodo(edicion)}"
    if archivo != b["archivo"]:
        version = github.guarda(f"boletin/{edicion}.toml", archivo, f"{nombre}: correcciones del autor", b["rama"], b["blob"])["sha"]
    for falta in reversed(range(INTENTOS)):
        try:
            r = github.pide("PUT", f"pulls/{b['numero']}/merge", {k: "GitHub todavía no deja publicarlo. Tus cambios ya quedaron en el borrador: vuelve a cargar la página en un minuto y apruébalo otra vez." for k in (405, 409)},
                            sha=version, merge_method="squash", commit_title=f"{nombre} (#{b['numero']})", commit_message="Aprobado por su autor desde el sitio.")
            return dict(enlace=f"{github.REPOSITORIO}/commit/{r['sha']}", correo=suscribe.prepara(*boletin.para_correo(e)))
        except github.NoSePudo as x:
            if x.estado not in (405, 409) or not falta:
                raise
            time.sleep(ESPERA)
