"""México y el mundo: ocho economías en cuatro indicadores, cada una con su periodo y su fuente, porque no publican al mismo tiempo."""
from html import escape

from app import dibujo, renglones as r, sitio, temas
from app.dibujo import num

N = "\u00a0"
INDICADORES = [("inflacion", "Inflación", "Cambio de los precios en un año, %", 1), ("tasa", "Tasa de interés", "La que fija cada banco central, %", 2),
               ("desempleo", "Desempleo", "Quienes buscan trabajo y no lo tienen, %", 1), ("industria", "Producción industrial", "Cambio en un año, %", 1)]


def puesto(filas, k):
    """El lugar de México de mayor a menor y entre cuántos países con dato. None si México no tiene."""
    v = {f["pais"]: round(f[k]["valor"], 2) for f in filas if f[k]}
    return (1 + sum(x > v["México"] for x in v.values()), len(v)) if "México" in v else None


def titulo(filas):
    (a, n), (b, m) = puesto(filas, "inflacion"), puesto(filas, "tasa")
    cual = lambda i, total: ("", "más baja") if i == total else (f"{temas.ORDINAL[i]}", "más alta")
    (x, alta), (y, otra) = cual(a, n), cual(b, m)
    if n != m:
        return f"México tiene la {x}inflación {alta} de {temas.cuantos(n)} economías"
    if alta == otra:
        return f"México tiene la {x}inflación y la {y}tasa de interés {alta}s de {temas.cuantos(n)} economías"
    return f"México tiene la {x}inflación {alta} y la {y}tasa de interés {otra} de {temas.cuantos(n)} economías"


def panel_de(filas, k, nombre, medida, dec):
    con = sorted((f for f in filas if f[k]), key=lambda f: -f[k]["valor"])
    lo, hi = min(0, *(f[k]["valor"] for f in con)), max(0, *(f[k]["valor"] for f in con))
    ancho = hi - lo or 1

    def fila(f):
        x = f[k]
        return (f'<li{" class=" + chr(34) + "mx" + chr(34) if f["pais"] == "México" else ""}><span>{escape(f["pais"])}</span>'
                f'<span class="riel"><i style="left:{(min(x["valor"], 0) - lo) / ancho * 100:.1f}%;width:{abs(x["valor"]) / ancho * 100:.1f}%"></i></span><b>{num(x["valor"], dec)}</b><small>{dibujo.corto(x["periodo"][:7])}, {escape(x["fuente"])}</small></li>')
    faltan = [f["pais"] for f in filas if not f[k]]
    return (f'<section><h2>{nombre}</h2><p class="medida">{medida}</p><ol class="lista de-paises">{"".join(map(fila, con))}</ol>'
            + (f'<p class="medida">Sin dato: {escape(", ".join(faltan))}.</p>' if faltan else "") + "</section>")


def relato(filas):
    """De cuánto a cuánto van la inflación y las tasas, y en qué país."""
    def va(k, dec):
        con = sorted((f for f in filas if f[k]), key=lambda f: f[k]["valor"])
        return f"de {num(con[0][k]['valor'], dec)}{N}% en {con[0]['pais']} a {num(con[-1][k]['valor'], dec)}{N}% en {con[-1]['pais']}"
    return f"La inflación va {va('inflacion', 1)}; las tasas, {va('tasa', 2)}."


def pagina(panel):
    filas, S = panel.get("comparacion") or [], r.series(panel)
    h1 = temas.intenta(titulo, filas) or "México frente a otras siete economías"
    paneles = "".join(temas.intenta(panel_de, filas, *x) or "" for x in INDICADORES)
    return sitio.marco("/mundo", h1, "México frente a otras siete economías: inflación, tasas, desempleo e industria.", panel=panel, hojas=["temas"], cuerpo=f'''<p class="fecha">Ocho economías, cada una con su último dato.</p>
<h1>{escape(h1)}</h1>
<div class="relato"><p>{escape(temas.intenta(relato, filas) or "")}</p></div>
<div class="cuatro">{paneles}</div>
<p class="cierre">Siempre se consulta primero al organismo de cada país, aunque Japón, Corea y China se leen de la OCDE y el BIS porque sus oficinas piden registro o no ofrecen una API abierta. En la tasa de Estados Unidos se muestra el tope del rango de la Fed.</p>
<section class="prosa"><h2>Por qué estos países</h2><p>De <b>Estados Unidos</b> dependen la demanda de exportaciones, el costo del dinero en dólares y buena parte de las remesas, mientras que <b>Canadá</b> comparte el tratado comercial.</p>
<p><b>China</b> compite con México en el mercado estadounidense, aunque también le vende insumos. Para comparar las tasas y el dinero que llega a América Latina, el referente natural es <b>Brasil</b>. La <b>zona euro</b>, <b>Japón</b> y <b>Corea</b> están porque invierten en plantas aquí.</p></section>
<div class="todas">{r.clave(False)}<section class="grupo"><h2>Dónde se nota</h2>{r.renglones([i for i in ("us_imp_mexico", "dif_tasas") if i in S], panel, dict(us_imp_mexico="México en las compras de Estados Unidos", dif_tasas="Lo que paga de más la tasa de México"))}</section></div>''')
