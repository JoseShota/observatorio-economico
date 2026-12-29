"""El mapa de calor: dónde está cada indicador, mes por mes, frente a sus propios diez años.

Es la misma regla de todo el sitio (`dibujo.lugar`), aplicada a cada mes con los diez años que terminan en él: nadie en 2015 sabía lo que vendría después. Por
construcción, una serie sin tendencia pasa dos de cada diez meses en alguno de sus extremos; muchas a la vez es lo que llama la atención.

Aquí la inflación se compara con su historia, no con el rango de Banxico, para que todos los renglones digan lo mismo.
"""
import bisect
from html import escape

from app import controles, dibujo, fichas, renglones as r, sitio, temas, transforma as t
from app.dibujo import mayus, num

RUTA, NOMBRE, PREGUNTA = "/calor", "Mapa de calor", "¿Qué está fuera de lo normal y desde cuándo?"
N = r.N
GRUPOS = [("Precios", ("mx_inflacion", "mx_subyacente", "mx_inflacion_alimentos", "mx_esperada_12m")), ("Tasas y peso", ("mx_tasa_objetivo", "mx_tasa_real_ex", "dif_tasas", "mx_bono10", "usdmxn")),
          ("Producción", ("mx_igae", "mx_industria", "mx_manufactura", "mx_consumo", "mx_inversion", "mx_menudeo", "mx_confianza")), ("Empleo", ("mx_desempleo", "mx_immex", "mx_salario_real")),
          ("De fuera", ("us_inflacion", "us_tasa_fed", "us_bono10", "us_industria", "us_desempleo", "petroleo_wti"))]
NOMBRES = dict(mx_inflacion_alimentos="Alimentos", mx_esperada_12m="Esperada a un año", mx_tasa_objetivo="Tasa de Banxico", mx_tasa_real_ex="Tasa real esperada", dif_tasas="Diferencia con la Fed", mx_igae="Actividad económica", mx_consumo="Consumo",
               mx_inversion="Inversión", mx_desempleo="Desocupación", mx_immex="Empleo exportador", mx_salario_real="Salario real, fábricas", us_inflacion="Inflación, Estados Unidos", us_tasa_fed="Tasa de la Fed", us_bono10="Bono del Tesoro a 10 años",
               us_industria="Industria, Estados Unidos", us_desempleo="Desempleo, Estados Unidos", petroleo_wti="Petróleo", mx_bono10="Bono a 10 años", mx_inflacion="Inflación general", mx_subyacente="Inflación subyacente")
PALABRAS = ["inusualmente bajo", "bajo", "normal", "alto", "inusualmente alto"]
MINIMO = 60  # cinco años de meses, igual que la regla
ANIOS = {"5": "5 años", "10": "10 años", "20": "20 años"}


def clases(datos):
    """{mes: 0 a 4} para cada mes con cinco años o más detrás. La ventana es de diez años y termina en ese mes."""
    ventana, orden, C = [], [], {}
    for p, v in datos:
        ventana.append((p, v))
        bisect.insort(orden, v)
        while ventana[0][0] <= t.corre(p, 120):
            orden.pop(bisect.bisect_left(orden, ventana.pop(0)[1]))
        if len(orden) >= MINIMO:
            q = lambda f: orden[int(i)] + (orden[min(int(i) + 1, len(orden) - 1)] - orden[int(i)]) * (i - int(i)) if (i := (len(orden) - 1) * f) is not None else None
            C[p] = 4 if v > q(.9) else 0 if v < q(.1) else 3 if v > q(.7) else 1 if v < q(.3) else 2
    return C


def mapa(panel):
    """[(grupo, [dict(id, nombre, clases, ultimo, valor)])] de los indicadores mensuales que alcanzan."""
    S, L = r.series(panel), []
    for g, ids in GRUPOS:
        filas = []
        for i in ids:
            if i in S and S[i]["frec"] == "M":
                a = r.ahora(S[i], panel)  # el mes en curso, a medias, no se clasifica
                C = clases(a["datos"])
                if C:
                    filas.append(dict(id=i, nombre=NOMBRES.get(i) or r.corto(S[i]), clases=C, mes=max(C), valor=r.cifra(a["datos"][-1][1], S[i])))
        if filas:
            L.append((g, filas))
    return L


def extremos(M):
    """Los que hoy están en una orilla, con cuántos meses llevan ahí."""
    L = []
    for _, filas in M:
        for f in filas:
            c, n = f["clases"][f["mes"]], 0
            while f["clases"].get(t.corre(f["mes"], n)) == c:
                n += 1
            if c in (0, 4):
                L.append(f | dict(clase=c, llevan=n))
    return L


def cuantos_fuera(M):
    """Qué parte de los indicadores estaba en una orilla, cada mes con por lo menos tres de cada cuatro publicados."""
    F = [f["clases"] for _, filas in M for f in filas]
    meses = sorted({p for c in F for p in c})
    return [[p, round(sum(c[p] in (0, 4) for c in F if p in c) / hay * 100, 1)] for p in meses if (hay := sum(p in c for c in F)) >= .75 * len(F)]


# ---------------------------------------------------------------- lo que dice
def titulo(L, total):
    return f"{'Ninguno' if not L else 'Uno' if len(L) == 1 else mayus(temas.cuantos(len(L)))} de {total} indicadores {'está' if len(L) < 2 else 'están'} en un extremo de sus diez años"


def titulo_fuera(d):
    v, m = d[-1][1], dibujo.cuantil([x for _, x in d], .5)
    como = "más de lo usual" if v > m + 5 else "menos de lo usual" if v < m - 5 else "lo usual"
    return f"En {t.periodo(d[-1][0])}, {num(v, 0)}{N}% estaba en un extremo, {como}"


def _tiempo(n):
    return "este mes" if n == 1 else f"{n} meses seguidos" if n < 24 else f"{n // 12} años seguidos"


# ---------------------------------------------------------------- la página
def franja(clases_, meses):
    """Una tira con un color por mes, del más viejo al más nuevo. Los meses iguales van en un solo trazo."""
    trazos, i = {}, 0
    while i < len(meses):
        c, j = clases_.get(meses[i]), i
        while j < len(meses) and clases_.get(meses[j]) == c:
            j += 1
        if c is not None:
            trazos.setdefault(c, []).append(f"M{i} 0h{j - i}v1h-{j - i}z")
        i = j
    return f'<svg class="tira" viewBox="0 0 {len(meses)} 1" preserveAspectRatio="none" aria-hidden="true">{"".join(f"<path class={chr(34)}k{c}{chr(34)} d={chr(34)}{chr(32).join(x)}{chr(34)}/>" for c, x in sorted(trazos.items()))}</svg>'


def resumen(panel):
    M = mapa(panel)
    L, total = extremos(M), sum(len(f) for _, f in M)
    return dict(titulo=titulo(L, total), cifra=f"{len(L)} de {total}", nombre="Indicadores en un extremo de sus diez años", cuando="Con el último dato de cada uno", fuente="calculado aquí con fuentes oficiales")


def consulta(panel):
    M = mapa(panel)
    L = extremos(M)
    return dict(titulo=titulo(L, sum(len(f) for _, f in M)), indicadores=[dict(id=f["id"], nombre=f["nombre"], grupo=g, periodo=f["mes"], valor=f["valor"].replace(N, " "), lugar=PALABRAS[f["clases"][f["mes"]]], historia={p: PALABRAS[c] for p, c in f["clases"].items() if p > t.corre(f["mes"], 24)}) for g, filas in M for f in filas],
                en_un_extremo=[dict(periodo=p, por_ciento=v) for p, v in cuantos_fuera(M)], nota="Cada mes se compara con los diez años que terminan en él. Está en un extremo si queda arriba de nueve de cada diez datos, o abajo de nueve de cada diez.")


def pagina(panel, elige={}):
    k = controles.Controles(RUTA, elige)
    anios = k.opcion("anios", "5", ANIOS)
    M = mapa(panel)
    L, total = extremos(M), sum(len(f) for _, f in M)
    fin = max(f["mes"] for _, filas in M for f in filas)
    meses = [t.corre(fin, n) for n in reversed(range(int(anios) * 12))]
    h1, fuera = titulo(L, total), cuantos_fuera(M)
    dice = lambda c: ", ".join(f'<a href="/serie/{f["id"]}">{escape((mayus if not i else str)(fichas.FICHAS[f["id"]]["texto"]))}</a> ({_tiempo(f["llevan"])})' for i, f in enumerate(x for x in L if x["clase"] == c))
    altos, bajos = dice(4), dice(0)
    n_anios = [(i, p[:4]) for i, p in enumerate(meses) if p.endswith("-01")]
    paso = 1 if len(n_anios) <= 6 else 2 if len(n_anios) <= 12 else 4
    eje = '<div class="eje-tira" aria-hidden="true">' + "".join(f'<span style="left:{i / len(meses) * 100:.2f}%">{a}</span>' for j, (i, a) in enumerate(n_anios) if j % paso == 0 and i / len(meses) < .95) + "</div>"
    fila = lambda f: (f'<li><a href="/serie/{f["id"]}">{escape(f["nombre"])}</a><div class="calor" role="img" aria-label="{escape(PALABRAS[f["clases"][f["mes"]]])} en {t.periodo(f["mes"])}">{franja(f["clases"], meses)}</div>'
                      f'<b>{f["valor"]}</b><span>{PALABRAS[f["clases"][f["mes"]]]}</span></li>')
    grupos = "".join(f'<section class="grupo-calor"><h2 class="barra">{escape(g)}</h2><ul>{"".join(map(fila, filas))}</ul></section>' for g, filas in M)
    clave = '<p class="clave-calor">' + "".join(f'<span><i class="k{c}"></i>{p}</span>' for c, p in enumerate(PALABRAS)) + "</p>"
    linea = dict(id="fuera", nombre="Indicadores en un extremo", unidad="% de los indicadores", dec=0, frec="M", datos=fuera)
    return sitio.marco(RUTA, h1, f"{total} indicadores de la economía mexicana, mes por mes, contra sus propios diez años, para ver qué está muy alto, qué está muy bajo y desde cuándo.", panel=panel, hojas=["temas", "herramientas"], guion="elige", consulta=k.consulta(), cuerpo=f'''<p class="fecha"><a href="/herramientas">Herramientas</a>. {NOMBRE}. Con el último dato de cada uno.</p>
<h1 id="calor">{escape(h1)}</h1>
<div class="relato">{f"<p><b>Muy altos.</b> {altos}.</p>" if altos else ""}{f"<p><b>Muy bajos.</b> {bajos}.</p>" if bajos else ""}</div>
<div class="controles">{k.botones("anios", "Años a mostrar", ANIOS)}{clave}</div>
<div class="mapa">{eje}{grupos}</div>
<p class="ayuda">Cada color es un mes, que se compara con los diez años que terminan en él; así, el color dice cómo se veía entonces. Muy alto y muy bajo son los extremos, es decir, uno de cada diez datos de cada lado, y ninguno de los dos dice si la noticia es buena. Un espacio vacío es un mes sin dato. El dólar y lo demás que cambia a diario va con su último mes completo.</p>
{sitio.figura(titulo_fuera(fuera), "Indicadores en alguno de sus dos extremos, en % de los que ya tenían dato. La línea es 20, lo que saldría si nada fuera de lo común pasara.", sitio.grafica([linea], f"Hoy {num(fuera[-1][1], 0)} %.", alto=230, refs=[dict(v=20, t="")], notas=dibujo.extremos(fuera, 0, " %")[:1]), "Calculado aquí. Las series del dólar y de las tasas tienen tendencia, por lo que pasan más tiempo en un extremo.")}
<p class="cierre">Fuentes: las de cada serie, en su página. Para programas: <a href="/api/calor">/api/calor</a>. <a href="{sitio.REPO}/blob/main/docs/herramientas.md">Cómo se hace la cuenta</a>.</p>''')
