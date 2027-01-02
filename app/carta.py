"""La Carta: el resumen de dos minutos que se escribe solo con los datos del día.

Entran series y salen un titular, un resumen y siete partes: crecimiento, empleo, precios, el precio del dinero, el tipo de cambio, finanzas públicas
y qué vigilar. Siempre en ese orden, y cada parte con su encabezado. No la redacta un modelo: cada oración es una regla de este archivo, con su condición.
Hay tres tipos de oración:

    dato         lo que dice la fuente
    lectura      lo que interpretamos nosotros, con un umbral fijo
    pronostico   una cifra sellada del Laboratorio

Cada cifra lleva al lado de dónde sale, igual que en el boletín: `[4.68 %](mx_inflacion_q@2026-12-q1)`. Antes de publicar se vuelve a leer
con `valor`, por un camino distinto del que la escribió. Una oración con una cifra que no coincide no sale. Las reglas, sus umbrales y los
errores que evitan están explicados en docs/carta.md.

    python -m app.carta                # la de hoy, con la última copia de los datos
    python -m app.carta 2026-10-31     # reconstruye la de una fecha
"""
import datetime as dt, functools, json, re, sys

from app import boletin, canasta, decisiones, dibujo, fichas, indice, pronosticos as lab, raras, revisiones, transforma as t

N = "\u00a0"  # espacio que no se corta entre la cifra y el signo
PRIMERA = dt.date(2010, 1, 1)
MEXICO = dt.timezone(dt.timedelta(hours=-6))
USA = ("mx_inflacion", "mx_subyacente", "mx_inflacion_mes", "mx_esperada_mes", "mx_inflacion_q", "mx_subyacente_q", "mx_esperada_12m", "mx_tasa_objetivo",
       "us_tasa_fed", "dif_tasas", "usdmxn", "mx_igae", "mx_igae_indice", "mx_inversion", "mx_consumo", "mx_desempleo", "mx_informalidad",
       "mx_pib", "mx_imss", "mx_imss_puestos", "mx_balance", "mx_balance_primario", "mx_intereses", "mx_deuda", "mx_ingresos", "mx_gasto",
       "mx_exportaciones", "mx_importaciones", "mx_manufactura", "mx_immex", "mx_construccion", "mx_ied_nueva", "mx_subocupacion", "mx_credito", "mx_credito_empresas", "mx_credito_consumo", "mx_credito_vivienda",
       "mx_reservas", "mx_remesas_mes", "us_arancel_mexico", "us_arancel")  # las que necesita el texto; lo que casi no se ve (app/raras.py) las revisa todas
DEC = dict(mx_igae=1, mx_igae_indice=1, mx_inversion=1, mx_consumo=1, mx_desempleo=1, mx_informalidad=1, mx_pib=1, mx_imss=1, mx_balance=1, mx_balance_primario=1, mx_intereses=1, mx_deuda=1, mx_manufactura=1, mx_immex=1, mx_construccion=1,
           mx_ied_nueva=1, mx_subocupacion=1, mx_credito=1, mx_credito_empresas=1, mx_credito_consumo=1, mx_credito_vivienda=1, us_arancel_mexico=1, us_arancel=1)  # con los que publica cada fuente
IMPORTA = dict(precios=3, banxico=3, dolar=2, actividad=2, empleo=1.5)  # peso de cada tema en el titular; finanzas públicas no propone porque cambia despacio
PARTES = [("actividad", "Crecimiento"), ("empleo", "Empleo"), ("precios", "Precios"), ("banxico", "El precio del dinero"), ("dolar", "El tipo de cambio"), ("finanzas", "Finanzas públicas"), ("vigilar", "Qué vigilar")]
QUINCENALES = dict(mx_inflacion_q="inpc", mx_subyacente_q="subyacente")
SORPRESA, RARA = .13, .17  # de 120 sorpresas mensuales, de diciembre de 2016 a noviembre de 2026, solo la quinta y la décima parte las alcanzan
PLANA = .5  # si el PIB cambió menos que esto en un año, «casi no crece»
DOBLE, MUEVE, CREDITO, MESES = 2.2, .5, 1, 3  # las siete preguntas a otras series: docs/carta.md dice qué separa cada corte
VOTOS = {1: "Un integrante votó", 2: "Dos integrantes votaron"}


def hoy():
    return dt.datetime.now(MEXICO).date()


def fin(p):
    """Último día de un periodo."""
    if len(p) == 4:
        return dt.date(int(p), 12, 31)
    a, m = int(p[:4]), int(p[-1]) * 3 if "Q" in p else int(p[5:7])
    return dt.date(a, m, 15) if p.endswith("q1") else dt.date(a + m // 12, m % 12 + 1, 1) - dt.timedelta(1)


# ---------------------------------------------------------------- 1. lo que se sabía ese día
def conocidas(panel, corte, vivo):
    """Las series como estaban en `corte`. En vivo son las del panel, sin el mes que todavía no termina en los promedios.
    Hacia atrás se quita lo que aún no salía, con el plazo habitual de cada una, y se deshacen las correcciones que quedaron anotadas."""
    series, dudosa, cambios = {}, False, [] if vivo else [r for r in revisiones.lee() if r["capturado"] > corte.isoformat()]
    for s in panel["series"]:
        d, f = dict(map(tuple, s["datos"])), fichas.FICHAS[s["id"]]
        if f["tarda"] is None and (not vivo or f["resume"] == fichas.PROMEDIO):  # no se sabe cuándo salió cada dato
            continue
        if s["id"] in QUINCENALES:  # INEGI solo da en abierto la inflación quincenal desde 2024, y con huecos; lo que falta se calcula con sus índices
            d = dict(sorted((_quincenas(QUINCENALES[s["id"]], 24) | d).items()))
        for r in cambios:
            if r["serie"] == s["id"] and r["periodo"] in d:
                d.pop(r["periodo"]) if r["antes"] is None else d.update({r["periodo"]: r["antes"]})
        if f["resume"] == fichas.PROMEDIO or not vivo:
            d = {p: v for p, v in d.items() if fin(p) + dt.timedelta(max(f["tarda"], 0)) <= corte}
        if s["id"] == "us_tasa_fed" and not vivo and dict(map(tuple, s["datos"])).get(f"{corte:%Y-%m}") != list(d.values())[-1]:
            dudosa = True  # cambió en el mes de la fecha y la serie no dice qué día
        series[s["id"]] = {k: s[k] for k in ("id", "nombre", "fuente", "url", "unidad", "tema", "dec")} | dict(avisos=s["avisos"] if vivo else [], publicado=s.get("publicado") if vivo else None, datos=[[p, v] for p, v in d.items()])
    return series, dudosa


@functools.cache
def _quincenas(indice, n):
    """Cambio de un índice quincenal contra n quincenas antes, desde 2000, con los índices de INEGI que guarda lab.inflacion.datos."""
    x = json.loads((canasta.DATOS / "inpc_componentes.json").read_text())
    return {p: round(v, 4) for p, v in t.variacion(dict(zip(x["periodos"], x["indices"][indice])), n).items()}


def _saltos(P, resta):
    """Los cambios de un periodo al siguiente, sin signo y de menor a mayor."""
    return sorted(abs(resta(x, y)) for x, y in zip(P, P[1:]))


def _raro(cambio, saltos):
    """De cada cien cambios de diez años, cuántos fueron menores que este."""
    return 100 * sum(s < cambio for s in saltos) / len(saltos)


def _extra(cambio, saltos):
    """Puntos adicionales si el cambio se sale de lo conocido: hasta 90 cuando es siete veces el que solo superan cinco de cada cien."""
    grande = saltos[int(.95 * (len(saltos) - 1))]
    return 15 * min(6, max(0, cambio / grande - 1)) if grande else 0


class Dato:
    """Una serie en la fecha de la Carta, con lo que se calcula cada vez que llega un dato."""

    def __init__(self, s, corte):
        self.id, self.d, self.dec = s["id"], dict(map(tuple, s["datos"])), DEC.get(s["id"], 2)
        P = list(self.d)
        self.ok = len(P) > 13
        if not self.ok:
            return
        tarda, n = fichas.FICHAS[self.id]["tarda"] or 0, 240 if "q" in P[-1] else 40 if "Q" in P[-1] else 120
        self.p, self.a = P[-1], P[-2]
        self.v, self.antes = self.d[self.p], self.d[self.a]
        self.exacta = bool(s["publicado"])  # la fecha de publicación es la de la fuente y no un plazo habitual
        self.sale = dt.date.fromisoformat(s["publicado"]) if s["publicado"] else min(fin(self.p) + dt.timedelta(max(tarda, 0)), corte)
        self.cambio = round(round(self.v, self.dec) - round(self.antes, self.dec), self.dec)
        saltos = _saltos(P[-n - 1:], lambda x, y: self.d[y] - self.d[x])
        self.raro = _raro(abs(self.cambio), saltos)
        self.fuerza = self.raro + _extra(abs(self.cambio), saltos)
        self.tam = "igual" if not self.cambio else "poco" if self.raro < 40 else "mucho" if self.raro >= 90 else "normal"

    def cifra(self, texto, p=None, tr=""):
        return f"[{texto}]({self.id}@{p or self.p}{tr})"

    def n(self, p=None, u=f"{N}%"):
        return self.cifra(f"{self.d[p or self.p]:.{self.dec}f}{u}".replace("-", "−"), p)

    def verbo(self):
        """Para el titular, en presente y con el dato."""
        return ({"mucho": "salta a", "igual": "se mantiene en"}.get(self.tam, "sube a") if self.cambio >= 0 else "cae a" if self.tam == "mucho" else "baja a") + " " + self.n()

    def paso(self, cuando):
        """Para el texto, en pasado y con el dato anterior."""
        if not self.cambio:
            return f"se mantuvo en {self.n()} {cuando}"
        verbo = dict(poco="subió un poco,", normal="subió", mucho="saltó") if self.cambio > 0 else dict(poco="bajó un poco,", normal="bajó", mucho="cayó")
        return f"{verbo[self.tam]} de {self.n(self.a, '')} a {self.n()}{',' if self.tam == 'poco' else ''} {cuando}"

    def desde(self):
        """La última vez que estuvo igual o más arriba, si subió, o más abajo, si bajó. None si fue hace menos de un año o si nunca pasó."""
        P, sube = list(self.d), self.cambio > 0
        for i, q in enumerate(reversed(P[:-1]), 1):
            if self.d[q] >= self.v if sube else self.d[q] <= self.v:
                return q if i > (24 if "q" in q else 12) else None


# ---------------------------------------------------------------- 2. volver a leer cada cifra
def _efecto(cual):
    from app import efectos  # usa el marco de la página, que no hace falta para escribir
    x = efectos.por(efectos.al_mes(efectos.guardado()["dolar"]["indices"]["general"], efectos.ANO), 10)
    return x["centro"] if cual == "centro" else x["banda"][cual == "arriba"]


def valor(ancla, e):
    """El número que respalda a una cifra. Entiende las anclas del boletín y las propias de la Carta."""
    match ancla.split():
        case ["menos", *x]:
            return -valor(" ".join(x), e)
        case ["cien", *x]:
            return 100 * valor(" ".join(x), e)
        case ["resta", *x]:
            a, menos = " ".join(x).split(" | ")
            return valor(a, e) - valor(menos, e)
        case ["rango", cual]:
            return fichas.BANXICO["rango"][cual == "a"]
        case ["neutral", cual]:
            return decisiones.neutral(e["corte"])[cual]
        case ["esperado", x]:
            return next(c["esperado"] for c in e["consenso"] if f"{c['serie']}@{c['periodo']}" == x)
        case ["decision", fecha, "tasa"]:
            return next(d["tasa"] for d in e["decisiones"] if d["fecha"] == fecha)
        case ["decision", fecha, "disenso", i]:
            return next(d["votos"]["contra"][int(i)]["tasa"] for d in e["decisiones"] if d["fecha"] == fecha)
        case ["fuera", x]:  # periodos seguidos arriba del rango
            id, p = x.split("@")
            d, n = dict(e["datos"]["series"][id]["datos"]), 0
            while p in d and round(d[p], 2) > fichas.BANXICO["rango"][1]:
                p, n = t.corre(p, 1), n + 1
            return n
        case ["producto", clave, p, campo]:
            return next(x[campo] for x in canasta.consulta(p, "periodo")["productos"] if x["clave"] == clave)
        case ["precios", p]:
            return canasta.consulta(p, "periodo")["inflacion"]
        case ["no_subyacente", p]:  # producto por producto; quien la escribe usa los componentes
            L = [x for x in canasta.consulta(p)["productos"] if x["componente"] in canasta.NO_SUBYACENTE]
            return 100 * sum(x["incidencia"] for x in L) / sum(x["peso"] for x in L)
        case ["millones", x]:
            return valor(x, e) / 1000
        case ["sectores", q, que, *id]:  # con lo que produjo cada uno, sin pasar por la cuenta que lo escribió
            X, L = e["sectores"], [f for f in e["sectores"]["filas"] if f["grupo"]]
            hoy_, antes = X["periodos"].index(q), X["periodos"].index(t.corre(q, 4))
            if que == "puntos":
                d = next(f["datos"] for f in L if f["id"] == id[0])
                return (d[hoy_] - d[antes]) / X["total"][antes] * 100
            return len(L) if que == "todos" else sum(round((f["datos"][hoy_] / f["datos"][antes] - 1) * 100, 1) * (1 if que == "crecen" else -1) > 0 for f in L)
        case ["cobertura", p]:  # meses de importaciones, sumando uno por uno los doce
            d, q, total = dict(e["datos"]["series"]["mx_importaciones"]["datos"]), p, 0
            for _ in range(12):
                total, q = total + d[q], t.corre(q, 1)
            return 12 * dict(e["datos"]["series"]["mx_reservas"]["datos"])[p] / total
        case ["remesas_reales", p]:  # con el cambio de cada una de sus tres partes
            razon = lambda d: d[p] / d[t.corre(p, 12)]
            S = e["datos"]["series"]
            return (razon(dict(S["mx_remesas_mes"]["datos"])) * razon(dict(S["usdmxn"]["datos"])) / razon(indice.meses()) - 1) * 100
        case ["record", cual, x]:  # la última vez que estuvo igual o más lejos, o el año en que empieza la serie
            id, p = x.split("@")
            s, signo = e["datos"]["series"][id], 1 if cual == "alto" else -1
            y = {q: signo * round(v, raras.decimales(s)) for q, v in raras.mide(id, dict(s["datos"])).items()}
            distinta = max(q for q in y if y[q] != y[p])
            lejos = max((q for q in y if q <= distinta and y[q] >= y[p]), default=None)
            if p != max(y) or lejos and dibujo.pos(p) - dibujo.pos(lejos) < 9.99:
                raise ValueError(f"{id} no está en su extremo de diez años")
            return lejos or min(y)[:4]
        case ["efecto", "dolar", cual]:  # lo que llega a la inflación general, en un año, por cada 10 % de dólar
            return _efecto(cual)
        case ["pronostico", p, *banda]:
            x = e["pronostico"]
            if x["periodo"] != p:
                raise KeyError(ancla)
            return x["bandas"]["80"][int(banda[0])] if banda else x["valor"]
    return boletin.valor(ancla, e)


def describe(ancla, e):
    """De dónde sale una cifra, en palabras."""
    match ancla.split():
        case ["menos", *x]:
            return describe(" ".join(x), e)
        case ["cien", *x]:
            return "Cien dólares. " + describe(" ".join(x), e)
        case ["resta", *x]:
            a, menos = " ".join(x).split(" | ")
            return f"Resta: {describe(a, e)}, menos {describe(menos, e)}"
        case ["rango", _]:
            return "Meta de inflación de Banxico, 3 % con un punto hacia cada lado"
        case ["neutral", _]:
            return f"Rango de la tasa real neutral ({decisiones.neutral(e['corte'])['fuente']})"
        case ["esperado", x]:
            c = next(c for c in e["consenso"] if f"{c['serie']}@{c['periodo']}" == x)
            return f"Lo que se esperaba para {t.periodo(c['periodo'])} ({c['fuente']})"
        case ["decision", fecha, *x]:
            return f"Anuncio de política monetaria del {t.periodo(fecha)}{', voto en contra' if x[0] == 'disenso' else ''} (Banco de México)"
        case ["fuera", x]:
            return f"Cuenta de periodos seguidos arriba del rango: {boletin.describe(x, e)}"
        case ["producto", clave, p, campo]:
            que = dict(variacion="cambio de precio", incidencia="puntos que aportó a la inflación")[campo]
            return f"{canasta.catalogo()[clave]['producto']}, {que}, {t.periodo(p)} (cálculo propio con índices y ponderadores del INPC, INEGI)"
        case ["precios", p]:
            return f"Cambio de los precios en el periodo, {t.periodo(p)} (INEGI)"
        case ["no_subyacente", p]:
            return f"Inflación no subyacente anual, {t.periodo(p)} (cálculo propio con índices y ponderadores del INPC, INEGI)"
        case ["millones", x]:
            return f"{describe(x, e)}, en millones"
        case ["sectores", q, que, *id]:
            texto = {"crecen": "Cuántos sectores crecieron en un año", "caen": "Cuántos sectores cayeron en un año", "todos": "Sectores del PIB"}.get(que) or f"Puntos del PIB, {next(f['nombre'] for f in e['sectores']['filas'] if f['id'] == id[0])}"
            return f"{texto}, {t.periodo(q)} (cálculo propio con cifras originales de INEGI)"
        case ["cobertura", p]:
            return f"Reservas internacionales entre el promedio de doce meses de importaciones, {t.periodo(p)} (cálculo propio con datos de {e['datos']['series']['mx_reservas']['fuente']} y {e['datos']['series']['mx_importaciones']['fuente']})"
        case ["remesas_reales", p]:
            return f"Remesas en pesos, sin inflación, cambio contra un año antes, {t.periodo(p)} (cálculo propio con datos de Banco de México e INEGI)"
        case ["record", cual, x]:
            id, p = x.split("@")
            return f"Última vez que estuvo igual o más {'arriba' if cual == 'alto' else 'abajo'} antes de {t.periodo(p)}, o el año en que empieza: {e['datos']['series'][id]['nombre']} ({e['datos']['series'][id]['fuente']})"
        case ["efecto", "dolar", cual]:
            return f"Lo que un cambio de 10 % en el dólar mueve a la inflación general en un año{'' if cual == 'centro' else ', margen de 90 %'} (estimación propia, explicada en {revisiones.SITIO.removeprefix('https://')}/que-pasa-si)"
        case ["pronostico", p, *_]:
            return f"Pronóstico sellado del Laboratorio para {t.periodo(p)}, guardado el {t.periodo(e['pronostico']['sellado'][:10])}"
    return boletin.describe(ancla, e)


def fallas(texto, e):
    """Lo que impide publicar una oración."""
    lista = []
    for escrito, ancla in boletin.ANCLA.findall(texto):
        try:
            v = valor(ancla, e)
            if not (t.periodo(v) in (escrito, f"{escrito} de {v[:4]}") if isinstance(v, str) else boletin.coincide(escrito.replace(N, " "), v)):
                lista.append(f"dice '{escrito}' y {ancla} da {v}")
        except (KeyError, ValueError, StopIteration, TypeError, IndexError, ZeroDivisionError) as x:
            lista.append(f"'{escrito}' ({ancla}): {type(x).__name__}: {x}")
    if re.search(r"\d", boletin.FECHA.sub("", boletin.ANCLA.sub("", texto))):
        lista.append(f"número sin ancla en '{texto}'")
    return lista


# ---------------------------------------------------------------- 3. las reglas
def _lista(xs):
    return xs[0] if len(xs) == 1 else f"{', '.join(xs[:-1])} y {xs[-1]}"


def fraccion(x):
    """Una parte del total, en palabras."""
    for tope, texto in [(.29, "algo más de la cuarta parte"), (.36, "cerca de la tercera parte"), (.42, "más de la tercera parte"), (.48, "casi la mitad"), (.52, "la mitad"), (.62, "más de la mitad"),
                        (.70, "cerca de dos terceras partes"), (.80, "cerca de tres cuartas partes"), (.95, "la mayor parte")]:
        if x < tope:
            return texto
    return "casi toda"


def _dentro(v):
    a, b = fichas.BANXICO["rango"]
    return "abajo" if round(v, 2) < a else "arriba" if round(v, 2) > b else "dentro"


class Borrador:
    """Junta las oraciones de cada parte y los titulares posibles."""

    def __init__(self, corte):
        self.corte, self.partes, self.titulares, self.encabezados, self.ya, self.resumen = corte, {k: [] for k, _ in PARTES}, [], {}, {}, []

    def pon(self, parte, tipo, texto):
        """Una oración esencial: qué pasó o lo que sostiene el encabezado."""
        self.partes[parte].append(dict(tipo=tipo, texto=texto))

    def detalla(self, parte, tipo, texto):
        """Una oración del detalle: se lee después de las esenciales y en el celular sale al abrir la parte. Tiene que entenderse sola."""
        self.partes[parte].append(dict(tipo=tipo, texto=texto, detalle=True))

    def agrega(self, parte, tipo, texto, tema=None):
        """Una oración de las siete preguntas a otras series: también es detalle y va en su propio párrafo. `tema` es la página de tema que la lleva, además de la de su parte."""
        self.partes[parte].append(dict(tipo=tipo, texto=texto, detalle=True, aparte=True) | (dict(tema=tema) if tema else {}))

    def encabeza(self, parte, tipo, texto, ya=()):
        """Lo que encabeza una parte. `ya` es cómo empiezan las oraciones que la portada no repite, porque lo dicen esta o la figura de al lado."""
        self.encabezados[parte], self.ya[parte] = dict(tipo=tipo, texto=texto), (texto, *ya)

    def titula(self, parte, puntos, texto, sale):
        """Una noticia pierde fuerza cada día y a los treinta ya no encabeza."""
        edad = (self.corte - sale).days
        if edad <= 30:
            self.titulares.append((IMPORTA[parte] * puntos * (1 - edad / 32), parte, texto))

    def en(self, p):
        """Un periodo o un día en palabras, sin el año si está a menos de siete meses."""
        p = p if isinstance(p, str) else p.isoformat()
        dia = dt.date.fromisoformat(p) if len(p) == 10 and "q" not in p else fin(p)
        return re.sub(r" de \d{4}$", "", t.periodo(p)) if abs((self.corte - dia).days) < 210 else t.periodo(p)


def no_subyacente(p):
    """La inflación anual no subyacente, con los componentes de la canasta. None si ese periodo no tiene cuentas (docs/carta.md)."""
    try:
        r = canasta.consulta(p)
    except KeyError:
        return None
    L = [x for x in r["componentes"] if not x["subyacente"]]
    return None if r["nota"] else 100 * sum(x["incidencia"] for x in L) / sum(x["peso"] for x in L)


def _precios(b, D, e):
    quinc = "mx_inflacion_q" in D and D["mx_subyacente_q"].ok and ("mx_inflacion" not in D or D["mx_inflacion_q"].sale > D["mx_inflacion"].sale)
    i, s = (D["mx_inflacion_q"], D["mx_subyacente_q"]) if quinc else (D["mx_inflacion"], D["mx_subyacente"])
    b.pon("precios", "dato", f"La inflación anual {i.paso(f'en {'la ' if quinc else ''}{b.en(i.p)}')}.")
    ra, rv = _dentro(i.antes), _dentro(i.v)
    esperado = any((c["serie"], c["periodo"]) == (i.id, i.p) for c in e["consenso"])
    if esperado:
        x = valor(f"esperado {i.id}@{i.p}", e)
        b.detalla("precios", "dato", f"Se esperaba una inflación anual de [{x:.2f}{N}%](esperado {i.id}@{i.p}).")
        if abs(i.v - x) >= SORPRESA:
            b.detalla("precios", "lectura", f"La sorpresa es grande y {'al alza' if i.v > x else 'a la baja'}.")
    rango = f"de [2](rango de) a [4{N}%](rango a)"
    if ra != rv:
        b.pon("precios", "dato", f"Con ello {'vuelve al' if rv == 'dentro' else 'sale del'} rango que se fijó Banxico, {rango}.")
    elif rv == "arriba" and (n := valor(f"fuera {i.id}@{i.p}", e)) > 2:
        b.pon("precios", "dato", f"Lleva [{n}](fuera {i.id}@{i.p}) {'quincenas' if quinc else 'meses'} arriba del rango que se fijó Banxico, {rango}.")

    # el cambio del periodo, contra lo esperado y contra su historia
    m, x = D["mx_inflacion_mes"], D["mx_esperada_mes"]
    q_id, d = ("inpc_quincena", e["quincenas"]) if quinc else (m.id, m.d)
    v = round(d[i.p], 2) if i.p in d else None
    if v is not None:
        cifra = lambda id, y: f"[{abs(round(y, 2)):.2f}{N}%]({'' if y >= 0 else 'menos '}{id}@{i.p})"
        texto, cada = f"En {'la quincena' if quinc else 'el mes'} los precios {'subieron' if v >= 0 else 'bajaron'} {cifra(q_id, d[i.p])}", 24 if quinc else 12
        ultima = next((q for q in reversed([q for q in d if q < i.p]) if (d[q] >= d[i.p] if v > 0 else d[q] <= d[i.p])), None)
        if v and ultima and t.corre(i.p, 2 * cada) >= ultima:
            texto += f", lo más desde la [{t.periodo(ultima)}]({'mayor' if v > 0 else 'menor'}_desde {q_id}@{i.p})" if quinc else f", lo más desde [{t.periodo(ultima)}]({'mayor' if v > 0 else 'menor'}_desde {q_id}@{i.p})"
        elif v and not ultima and len(d) > 10 * cada:
            texto += f", lo más en toda la serie, que empieza en {min(d)[:4]}"
        if not quinc and i.p in x.d:
            y = round(x.d[i.p], 2)
            texto += ", lo mismo que esperaban los especialistas que encuesta Banxico" if y == v else \
                f"; los especialistas que encuesta Banxico esperaban {'una baja de ' if y < 0 else 'un alza de ' if v < 0 else ''}{cifra(x.id, x.d[i.p])}"
        b.detalla("precios", "dato", texto + ".")

    sorpresa = round(v - round(x.d[i.p], 2), 2) if v is not None and not quinc and i.p in x.d else 0
    if abs(sorpresa) >= SORPRESA:
        b.detalla("precios", "lectura", f"La sorpresa es grande y {'al alza' if sorpresa > 0 else 'a la baja'}, pues solo uno de cada {'cinco' if abs(sorpresa) < RARA else 'diez'} datos se aleja tanto.")

    # qué producto pesó más: solo hay cuentas con la canasta de agosto de 2024 en adelante
    causa = None
    if v and i.p >= canasta.EMPALME["mensual"]:
        try:
            r = canasta.consulta(i.p, "periodo")
        except KeyError:  # el dato general ya salió y los productos todavía no
            r = None
        if r and not r["nota"] and abs(r["inflacion"]) > .1:
            sube = r["inflacion"] > 0
            top = max(r["productos"], key=lambda q: q["incidencia"] * (1 if sube else -1))
            parte, nombre = top["incidencia"] / r["inflacion"], canasta.textos()[top["clave"]]
            varios = nombre.startswith(("los ", "las ")) or " y " in nombre
            if parte >= .25:
                causa = (nombre, varios, parte) if sube == (i.cambio > 0) else None
                cuando, paso = "en la quincena" if quinc else "en el mes", "subieron" if sube else "bajaron"
                cambio = f"[{abs(top['variacion']):.0f}{N}%]({'' if sube else 'menos '}producto {top['clave']} {i.p} variacion)"
                b.pon("precios", "dato", f"{nombre[0].upper()}{nombre[1:]}, que {'se encarec' if sube else 'se abarat'}{('ieron' if varios else 'ió') if sube else ('aron' if varios else 'ó')} {cambio}, "
                      + (f"{'explican' if varios else 'explica'} {fraccion(parte)} de lo que {paso} los precios {cuando}." if parte <= 1 else f"{'pesaron' if varios else 'pesó'} {cuando} más que todo lo demás junto, pues sin {'ese producto' if not varios else 'esos productos'} los precios habrían {'bajado' if sube else 'subido'}."))

    # ¿es general?
    b.pon("precios", "dato", f"La subyacente, que quita los productos más volátiles, {f'pasó de {s.n(s.a, '')} a {s.n()}' if s.cambio else f'siguió en {s.n()}'}.")
    if (hoy_ := no_subyacente(i.p)) is not None:
        ayer, cifra = no_subyacente(i.a), lambda v, p, u=f"{N}%": f"[{v:.2f}{u}](no_subyacente {p})".replace("[-", "[−")
        igual = ayer is not None and round(ayer, 2) == round(hoy_, 2)
        b.pon("precios", "dato", f"La no subyacente, es decir, frutas, verduras, carnes, energía y tarifas, {f'está en {cifra(hoy_, i.p)}' if ayer is None else f'siguió en {cifra(hoy_, i.p)}' if igual else f'pasó de {cifra(ayer, i.a, '')} a {cifra(hoy_, i.p)}'}.")
    que = "El alza" if i.cambio > 0 else "El alivio"
    if i.tam in ("normal", "mucho"):
        dice = f"{que} es general, pues también {'sube' if i.cambio > 0 else 'baja'} la subyacente" if i.cambio * s.cambio > 0 and abs(s.cambio) >= .5 * abs(i.cambio) else f"{que} viene sobre todo de productos volátiles y todavía no es general"
        b.pon("precios", "lectura", dice + ".")
        b.encabeza("precios", "lectura", dice, ("Con ello ", "Lleva "))
    else:
        b.encabeza("precios", "dato", {"dentro": "La inflación está dentro del rango de Banxico", "arriba": f"La inflación {'sigue' if ra == rv else 'está'} arriba del rango de Banxico", "abajo": "La inflación está abajo del rango de Banxico"}[rv], ("Con ello ",))
    if s.v - i.v > .5:
        b.pon("precios", "lectura", "La subyacente es más alta que la general, así que la presión es mayor de lo que parece.")

    if ra != rv:
        if rv == "arriba" and causa and causa[2] >= .4 and " y " not in causa[0]:
            titular = f"{causa[0][0].upper()}{causa[0][1:]} {'sacan' if causa[1] else 'saca'} a la inflación del rango de Banxico"
        else:
            titular = f"La inflación {'vuelve al' if rv == 'dentro' else 'sale del'} rango de Banxico"
        b.titula("precios", i.fuerza + 70, titular, i.sale)
    elif abs(sorpresa) >= SORPRESA and i.tam in ("igual", "poco"):
        b.titula("precios", 75, f"Los precios suben {'más' if sorpresa > 0 else 'menos'} de lo esperado en {b.en(i.p)}" if v > 0 else f"Los precios bajan {'menos' if sorpresa > 0 else 'más'} de lo esperado en {b.en(i.p)}", i.sale)
    elif i.cambio:
        q = i.desde()
        cola = f", la más {'alta' if i.cambio > 0 else 'baja'} desde {'la ' if quinc else ''}[{t.periodo(q)}]({'mayor' if i.cambio > 0 else 'menor'}_desde {i.id}@{i.p})" if q else ""
        b.titula("precios", i.fuerza + (20 if cola else 0), f"La inflación {i.verbo()}{cola}", i.sale)
    else:
        b.titula("precios", 5, f"La inflación {i.verbo()}", i.sale)
    return i, s


def _banxico(b, D, e, i):
    u, g, x = D["us_tasa_fed"], D["dif_tasas"], D["mx_esperada_12m"]
    d = e["decisiones"][-1]
    que = "mantuvo la tasa en" if not d["cambio"] else f"{'subió' if d['cambio'] > 0 else 'bajó'} la tasa a"
    tasa = f"[{d['tasa']:.2f}{N}%](decision {d['fecha']} tasa)"
    b.pon("banxico", "dato", f"La Junta de Gobierno {que} {tasa} el {b.en(d['fecha'])}.")
    cuando = dt.date.fromisoformat(d["fecha"])
    v = d["votos"]
    if v and v["unanimidad"]:
        b.detalla("banxico", "dato", "La decisión fue unánime.")
    elif v and len({c["tasa"] for c in v["contra"]}) == 1 and (n := sum(len(c["nombres"]) for c in v["contra"])) in VOTOS:
        otra, previa = v["contra"][0]["tasa"], d["tasa"] - d["cambio"] / 100
        cuanto = round(otra - previa, 2)
        solo = "" if cuanto * d["cambio"] <= 0 else "solo " if abs(cuanto) < abs(d["cambio"]) / 100 else "más, "
        b.detalla("banxico", "dato", f"{VOTOS[n]} por {f'subir la tasa {solo}a' if cuanto > 0 else f'bajar la tasa {solo}a' if cuanto < 0 else 'dejar la tasa en'} [{otra:.2f}{N}%](decision {d['fecha']} disenso 0).")
    if i and i.exacta and 0 < (i.sale - cuando).days <= 14:
        b.detalla("banxico", "dato", f"La decisión se tomó antes de conocer el último dato de inflación, que salió el {b.en(i.sale)}.")
    if not e["fed_dudosa"]:
        if u.cambio:
            b.detalla("banxico", "dato", f"La Reserva Federal {'subió' if u.cambio > 0 else 'bajó'} la suya a {u.n()} en {b.en(u.p)}.")
        dif = round(d["tasa"] - u.v, 2)
        q = g.desde() if g.cambio and round(g.v, 2) == dif else None
        b.detalla("banxico", "dato", f"{'La diferencia entre las dos' if u.cambio else 'La diferencia con la tasa de la Reserva Federal'} es de [{dif:g} {'punto' if dif == 1 else 'puntos'}](resta decision {d['fecha']} tasa | {u.id}@{u.p})"
              + (f", la {'mayor' if g.cambio > 0 else 'menor'} desde [{b.en(q)}]({'mayor' if g.cambio > 0 else 'menor'}_desde {g.id}@{g.p})." if q else "."))
    neutral = decisiones.neutral(e["corte"])
    if x.ok and (corte := dt.date.fromisoformat(e["corte"])) and (corte - fin(x.p)).days <= 45:
        real = round(d["tasa"] - x.v, 2)
        b.pon("banxico", "dato", f"Descontada la inflación esperada a un año, la tasa real es de [{real:.2f}{N}%](resta decision {d['fecha']} tasa | {x.id}@{x.p})".replace("[-", "[−")
              + (f"; para Banxico, la neutral va de [{neutral['de']}](neutral de) a [{neutral['a']}{N}%](neutral a)." if neutral else "."))
        if neutral:
            donde = "por encima" if real > neutral["a"] else "por debajo" if real < neutral["de"] else "dentro"
            hace = {"por encima": "frena a la economía", "por debajo": "empuja a la economía", "dentro": "ni frena ni empuja a la economía con claridad"}[donde]
            b.pon("banxico", "lectura", f"Queda {donde} de ese rango, así que {hace}.")
            b.encabeza("banxico", "lectura", f"La tasa {hace}", ("Queda ",))
    if "banxico" not in b.encabezados:
        b.encabeza("banxico", "dato", f"Banxico {'dejó igual' if not d['cambio'] else 'subió' if d['cambio'] > 0 else 'bajó'} su tasa en su última decisión")
    if d["cambio"]:
        b.titula("banxico", 55 + abs(d["cambio"]), f"Banxico {'sube' if d['cambio'] > 0 else 'baja'} su tasa a {tasa}", cuando)
    else:
        b.titula("banxico", 45, f"Banxico deja su tasa en {tasa}", cuando)


def _traspaso(b):
    """Cuánto de eso ha llegado a los precios. Solo en las Cartas posteriores a la estimación y mientras su margen no incluya el cero."""
    from app import efectos
    if b.corte.isoformat() >= efectos.guardado()["hecho"] and _efecto("abajo") > .05:
        b.detalla("dolar", "lectura", f"Desde 2007, cuando el dólar se encarece un diez por ciento, la inflación suma en promedio [{_efecto('centro'):.1f} puntos](efecto dolar centro) en un año, con un margen de [{_efecto('abajo'):.1f}](efecto dolar abajo) a [{_efecto('arriba'):.1f}](efecto dolar arriba).")


def _dolar(b, D, e):
    f = D["usdmxn"]
    dia = e["datos"]["diarios"].get("usdmxn")
    ref = t.corre(f.p, 3)
    if ref not in f.d:
        return
    if dia:
        v, donde, k = dia["valor"], f"el {b.en(dia['fecha'])}", f"usdmxn@{dia['fecha']}"
    else:
        v, donde, k = f.v, f"en promedio en {b.en(f.p)}", f"usdmxn@{f.p}"
    ch = (v / f.d[ref] - 1) * 100
    if round(abs(ch), 1):
        b.pon("dolar", "dato", f"El dólar costó [{v:.2f} pesos]({k}) {donde}, [{abs(ch):.1f}{N}%]({'' if ch > 0 else 'menos '}{k} contra usdmxn@{ref}) {'más' if ch > 0 else 'menos'} que el promedio de {b.en(ref)}.")
    else:
        b.pon("dolar", "dato", f"El dólar costó [{v:.2f} pesos]({k}) {donde}, casi lo mismo que el promedio de {b.en(ref)}.")
    if abs(ch) >= 3:
        b.pon("dolar", "dato", f"Así, comprar cien dólares pasó de costar [{f.d[ref] * 100:,.0f}](cien usdmxn@{ref}) a [{v * 100:,.0f} pesos](cien {k}).")
        dice = "Un dólar más caro encarece lo importado, aunque con meses de retraso" if ch > 0 else "Un dólar más barato alivia el precio de lo importado, pero rinde menos a quien recibe remesas"
        b.pon("dolar", "lectura", dice + ".")
        b.encabeza("dolar", "lectura", dice)
        _traspaso(b)
    else:
        b.encabeza("dolar", "lectura", "El dólar se ha movido poco en tres meses")
    P = list(f.d)
    mes, meses = (f.v / f.antes - 1) * 100, _saltos(P[-121:], lambda x, y: (f.d[y] / f.d[x] - 1) * 100)
    raro = _raro(abs(mes), meses)
    if raro >= 90:
        b.titula("dolar", raro + _extra(abs(mes), meses), f"El dólar {'sube' if mes > 0 else 'baja'} [{abs(mes):.1f}{N}%]({'' if mes > 0 else 'menos '}usdmxn@{f.p} contra usdmxn@{f.a}) en un mes", f.sale)


def _actividad(b, D, e):
    y, z, k = D["mx_igae"], D["mx_igae_indice"], D.get("mx_inversion")
    abs_ = lambda s, v, p: s.cifra(f"{abs(v):.1f}{N}%", p) if v >= 0 else f"[{abs(v):.1f}{N}%](menos {s.id}@{p})"
    paso = lambda v, cifra: f"{'creció' if v > 0 else 'cayó'} {cifra}" if round(v, 1) else "no cambió"
    pib = D.get("mx_pib")
    pib = pib if pib and pib.ok else None
    if pib:
        b.pon("actividad", "dato", f"En el {b.en(pib.p)}, el PIB {paso(pib.v, abs_(pib, pib.v, pib.p))} en un año.")
        if e["sectores"]:
            _sectores(b, e["sectores"], pib)
    va = lambda v: "cae" if v <= -PLANA else "crece" if v >= PLANA else "casi no crece"
    ahora = va(pib.v if pib else y.v)
    contrario = pib and {ahora, va(y.v)} == {"crece", "cae"}  # el mes dice lo contrario que el trimestre
    pon = b.detalla if pib and not contrario else b.pon  # con el PIB, el mes es detalle, salvo que lo contradiga
    ch = (z.v / z.antes - 1) * 100
    mes = f"[{abs(ch):.1f}{N}%]({'' if ch > 0 else 'menos '}{z.id}@{z.p}/variacion)"
    pon("actividad", "dato", f"En {b.en(y.p)}, la actividad económica {paso(y.v, abs_(y, y.v, y.p))} en un año y " + (f"{mes} en el mes." if round(ch, 1) and round(y.v, 1) and (ch > 0) == (y.v > 0) else f"{paso(ch, mes)} en el mes."))
    top = max(z.d, key=z.d.get)
    if top == z.p:
        pon("actividad", "dato", "Es su nivel más alto.")
    elif round(1 - z.v / z.d[top], 3) == 0:
        pon("actividad", "dato", f"Está casi en su máximo, el de [{b.en(top)}](maximo {z.id}).")
    else:
        pon("actividad", "dato", f"Está [{(1 - z.v / z.d[top]) * 100:.1f}{N}%](menos {z.id}@{z.p} contra {z.id}@{top}) debajo de su máximo, el de [{b.en(top)}](maximo {z.id}).")
    base = t.corre(y.p, 12)
    if y.d.get(base, 0) < -.5 and y.v > 2:
        pon("actividad", "lectura", f"Se compara con un mes débil, pues un año antes había caído {abs_(y, y.d[base], base)}, así que el avance se ve mayor de lo que es.")
    if k and k.ok and abs(k.v) >= 5:
        b.detalla("actividad", "dato", f"La inversión {'creció' if k.v > 0 else 'cayó'} {abs_(k, k.v, k.p)} anual en {b.en(k.p)}.")
    lejos = round((1 - z.v / z.d[top]) * 100, 1)
    if contrario:  # se dicen los dos
        b.encabeza("actividad", "dato", f"El PIB {'creció' if ahora == 'crece' else 'cayó'} en el {b.en(pib.p)}, pero la actividad {'cayó' if ahora == 'crece' else 'creció'} en {b.en(y.p)}")
    elif ahora == "cae":
        b.encabeza("actividad", "dato", "La economía produce menos que hace un año")
    elif not lejos:
        b.encabeza("actividad", "dato", f"La economía {ahora} y está {'en su nivel más alto' if top == z.p else 'casi en su nivel más alto'}")
    else:
        b.encabeza("actividad", "dato", f"La economía {ahora} y está [{lejos:.1f}{N}%](menos {z.id}@{z.p} contra {z.id}@{top}) debajo de su nivel más alto", ("Está ",))
    if (y.v < 0) != (y.antes < 0) and abs(y.v) >= .3:
        b.titula("actividad", max(100, y.fuerza), f"La economía {'vuelve a crecer' if y.v > 0 else 'deja de crecer'}: {'cae' if y.v < 0 else 'avanza'} {abs_(y, y.v, y.p)} anual en {b.en(y.p)}", y.sale)
    elif y.d.get(base, 0) < -5 and y.v > 5:  # el salto anual es del año pasado: manda el mes, y solo si fue grande
        P = list(z.d)
        meses = _saltos(P[-121:], lambda x, w: (z.d[w] / z.d[x] - 1) * 100)
        if (raro := _raro(abs(ch), meses)) >= 80:
            b.titula("actividad", raro, f"La economía {'avanza' if ch > 0 else 'retrocede'} [{abs(ch):.1f}{N}%]({'' if ch > 0 else 'menos '}{z.id}@{z.p}/variacion) en {b.en(z.p)} frente al mes anterior", y.sale)
    elif y.raro >= 95 and y.v * ch < 0 and abs(ch) >= .3:  # el año dice una cosa y el mes la contraria: manda el mes
        b.titula("actividad", y.fuerza + 20, f"La economía {'rebota' if ch > 0 else 'retrocede'} en {b.en(z.p)}, pero sigue {abs_(y, y.v, y.p)} {'debajo' if y.v < 0 else 'arriba'} de hace un año", y.sale)
    elif y.raro >= 95:
        b.titula("actividad", y.fuerza + 20, f"La economía {'crece' if y.v > 0 else 'cae'} {abs_(y, y.v, y.p)} anual en {b.en(y.p)}", y.sale)


def _sectores(b, X, pib):
    """Cuántos sectores empujan y cuál pesa más. Las cuentas son las de /sectores."""
    from app import sectores_html  # usa las páginas, y las páginas usan este módulo
    try:
        R = sectores_html.cuenta(X, pib.p)
    except (KeyError, ValueError):  # ese trimestre todavía no tiene sectores
        return
    sube, L = pib.v >= 0, [f for f in R["sectores"] if f["grupo"]]
    n, f = sum(round(x["cambio"], 1) * (1 if sube else -1) > 0 for x in L), L[0 if sube else -1]
    if n < 2 or f["puntos"] * (1 if sube else -1) <= 0:
        return
    b.pon("actividad", "dato", f"{'Crecieron' if sube else 'Cayeron'} [{n}](sectores {pib.p} {'crecen' if sube else 'caen'}) de [{len(L)}](sectores {pib.p} todos) sectores, y ninguno le {'sumó' if sube else 'restó'} tanto al PIB como {f['texto']}, "
          f"con [{sectores_html.puntos(f['puntos'])} puntos]({'' if sube else 'menos '}sectores {pib.p} puntos {f['id']}).")


def _empleo(b, D, e):
    w, inf = D["mx_desempleo"], D.get("mx_informalidad")
    b.pon("empleo", "dato", f"La desocupación {w.paso(f'en {b.en(w.p)}')}.")
    ultimos = [v for v in list(w.d.values())[-120:]]
    if len(ultimos) >= 60 and sum(v <= w.v for v in ultimos) / len(ultimos) <= .3:
        b.detalla("empleo", "lectura", "En México la desocupación casi siempre es baja, así que conviene verla con la informalidad.")
    if inf and inf.d:
        p = list(inf.d)[-1]
        b.pon("empleo", "dato", f"En el {b.en(p)}, [{inf.d[p]:.0f}](mx_informalidad@{p}) de cada cien personas ocupadas eran informales.")
    imss, puestos = D.get("mx_imss"), D.get("mx_imss_puestos")
    if imss and imss.d and puestos and (p := list(imss.d)[-1]) in puestos.d:
        v = round(imss.d[p], 1)
        b.detalla("empleo", "dato", f"En {b.en(p)} había [{puestos.d[p] / 1000:.1f} millones](millones mx_imss_puestos@{p}) de puestos en el IMSS, "
              + (f"[{abs(v):.1f}{N}%]({'' if v > 0 else 'menos '}mx_imss@{p}) {'más' if v > 0 else 'menos'} que un año antes." if v else "los mismos que un año antes."))
    if len(ultimos) >= 60:
        como = {"bajo": "es baja", "inusualmente bajo": "es muy baja", "alto": "es alta", "inusualmente alto": "es muy alta", "normal": "está en lo normal"}[dibujo.lugar(ultimos, w.v)]
        parte = inf and inf.d and list(inf.d.values())[-1]
        b.encabeza("empleo", "lectura", f"La desocupación {como}" + (f" y {fraccion(parte / 100)} de los ocupados son informales" if parte and parte >= 42 else ""))
    V = list(w.d.values())  # una encuesta brinca de un mes a otro: se juzga el promedio de tres meses contra el de los tres anteriores
    tres = [sum(V[j - 3:j]) / 3 for j in range(3, len(V) + 1)][-124:]
    saltos = [abs(x - y) for x, y in zip(tres[3:], tres)]
    if len(saltos) > 24 and (raro := 100 * sum(x < saltos[-1] for x in saltos) / len(saltos)) >= 95:
        b.titula("empleo", raro + 20, f"La desocupación {'sube' if tres[-1] > tres[-4] else 'baja'}: {w.n()} en {b.en(w.p)}", w.sale)


def _finanzas(b, D, e):
    """Cambian despacio: no proponen titular."""
    s = D.get("mx_balance")
    if not s or not s.ok:
        return
    fijo = lambda k, p, u=f"{N}%": f"[{abs(D[k].d[p]):.1f}{u}]({'' if D[k].d[p] >= 0 else 'menos '}{k}@{p})"
    v, hace = round(s.v, 1) + 0.0, s.d.get(t.corre(s.p, 12))
    hace = None if hace is None else round(hace, 1) + 0.0
    nombre = "déficit" if v < 0 else "superávit"
    if not v:
        b.pon("finanzas", "dato", f"En los doce meses que terminaron en {b.en(s.p)}, el sector público gastó lo mismo que recibió.")
        b.encabeza("finanzas", "dato", "El sector público gasta lo mismo que recibe")
    else:
        b.pon("finanzas", "dato", f"En los doce meses que terminaron en {b.en(s.p)}, el {nombre} del sector público fue de {fijo('mx_balance', s.p)} del PIB.")
        b.encabeza("finanzas", "dato", f"El {nombre} del sector público " + ("cambió de signo en un año" if hace is not None and hace * v < 0 else f"es {'igual' if hace == v else 'mayor' if abs(v) > abs(hace) else 'menor'} que hace un año" if hace is not None else "se mide como parte del PIB"))
    primario, interes, deuda = (D.get(k) for k in ("mx_balance_primario", "mx_intereses", "mx_deuda"))
    if interes and s.p in interes.d:
        sin = ""
        if v and primario and s.p in primario.d:
            x = round(primario.d[s.p], 1)
            sin = ", y sin ellos " + (f"habría un {'déficit' if x < 0 else 'superávit'} de {fijo('mx_balance_primario', s.p)}" if x else "el sector público habría gastado lo mismo que recibió")
        b.detalla("finanzas", "dato", f"Los intereses de la deuda costaron {fijo('mx_intereses', s.p)} del PIB{sin}.")
    if deuda and s.p in deuda.d:
        b.pon("finanzas", "dato", f"La deuda neta equivale a {fijo('mx_deuda', s.p)} del PIB.")


# ---- siete preguntas que se contestan con otras series: siempre en el detalle, sin encabezado ni titular
def _lugar3(d):
    """La palabra de la regla para el promedio de los últimos tres meses, entre los de diez años."""
    v = list(t.suma_movil(d, 3).values())[-120:]
    return dibujo.lugar(v, v[-1])


def _paso(id, v, p, tr="", varias=False, dec=1):
    """Creció o cayó, con su cifra."""
    if not round(v, dec):
        return "no cambiaron" if varias else "no cambió"
    return f"{('crecieron' if varias else 'creció') if v > 0 else 'cayeron' if varias else 'cayó'} [{abs(v):.{dec}f}{N}%]({'' if v > 0 else 'menos '}{id}@{p}{tr})"


def _sin_repetir(cada):
    """«creció 6.8 %», «7.5 %», «cayó 0.5 %»: el verbo se dice solo cuando cambia. Lleva la coma de cuando no está."""
    return [", ".join(["", x.split(" ", 1)[1]]) if antes and x.split(" ")[0] == antes.split(" ")[0] != "no" else f" {x}" for antes, x in zip([None] + cada, cada)]


def _hay(D, *ids):
    """Las series que pide una pregunta, o None si alguna no tiene historia ese día."""
    L = [D.get(i) for i in ids]
    return L if all(x and x.ok for x in L) else None


def _exportaciones(b, D, e):
    """¿El auge de las exportaciones llega a las fábricas?"""
    L = _hay(D, "mx_exportaciones", "mx_importaciones", "mx_manufactura")
    if not L:
        return
    X, M, f = L
    x, m = t.variacion(X.d, 12), t.variacion(M.d, 12)
    donde, sube = _lugar3(x), x[X.p] > 0
    if donde != f"inusualmente {'alto' if sube else 'bajo'}" or X.p not in m:
        return
    suben, tambien = _sin_repetir([_paso(X.id, x[X.p], X.p, "/variacion_anual", True), _paso(M.id, m[X.p], X.p, "/variacion_anual", True)])
    b.agrega("actividad", "dato", f"En {b.en(X.p)}, las exportaciones{suben} en un año y las importaciones{tambien}, en dólares.", "externo")
    k = D.get("mx_immex")
    b.agrega("actividad", "dato", f"La producción de las fábricas {_paso(f.id, f.v, f.p)} en {b.en(f.p)}" + (f" y el empleo de la industria exportadora {_paso(k.id, k.v, k.p)}{'' if k.p == f.p else f' en {b.en(k.p)}'}" if k and k.ok else "") + ".", "externo")
    b.agrega("actividad", "lectura", f"{'Ese auge' if sube else 'Esa caída'} de las exportaciones {'también' if _lugar3(f.d).endswith('alto' if sube else 'bajo') else 'no'} se ve en lo que producen las fábricas.", "externo")


def _arancel(b, D, e):
    """¿Cuánto cobra Estados Unidos por lo que México le vende?"""
    L = _hay(D, "us_arancel_mexico", "us_arancel")
    if not L or L[0].p != L[1].p or t.corre(L[0].p, 12) not in L[0].d:
        return
    m, todos = L
    b.agrega("actividad", "dato", f"Por cada cien dólares que compró en México en {b.en(m.p)}, Estados Unidos cobró {m.n(u='')} de arancel, contra {m.n(t.corre(m.p, 12), '')} un año antes. A todos los países juntos les cobró {todos.n(u='')}.", "externo")


def _construccion(b, D, e):
    """¿Quién está construyendo?"""
    k, n = D.get("mx_construccion"), D.get("mx_ied_nueva")
    if not k or not k.ok or _lugar3(k.d) != f"inusualmente {'alto' if k.v > 0 else 'bajo'}":
        return
    b.agrega("actividad", "dato", f"La construcción {_paso(k.id, k.v, k.p)} en un año en {b.en(k.p)}.")
    antes = n and n.ok and n.d.get(t.corre(n.p, 4))
    if k.v > 0 and antes and min(n.v, antes) > 0:
        b.agrega("actividad", "dato", f"La inversión extranjera nueva sumó {n.cifra(f'{n.v:.1f}')} mil millones de dólares en los cuatro trimestres que terminaron en el {b.en(n.p)}, contra {n.cifra(f'{antes:.1f}', t.corre(n.p, 4))} un año antes.", "externo")
        if dibujo.lugar([v for _, v in dibujo.ventana(list(n.d.items()))], n.v).endswith("bajo"):
            b.agrega("actividad", "lectura", "El impulso de la construcción no parece venir de dinero nuevo de fuera.")


def _subocupacion(b, D, e):
    """¿Queda gente por emplear?"""
    s, w = D.get("mx_subocupacion"), D.get("mx_desempleo")
    antes = s and s.ok and s.d.get(t.corre(s.p, 4))
    if not antes:
        return
    u = [w.d.get(f"{s.p[:4]}-{3 * int(s.p[-1]) - i:02d}") if w else None for i in range(3)]
    veces = s.v * (1 - sum(u) / 300) / (sum(u) / 3) if all(u) else 0  # una es parte de los ocupados y la otra, de los que trabajan o buscan trabajo
    b.agrega("empleo", "dato", f"En el {b.en(s.p)}, {s.n()} de quienes trabajan necesitaban y podían trabajar más horas, contra {s.n(t.corre(s.p, 4))} un año antes" + ("; son más del doble que los desocupados." if veces >= DOBLE else "."))


def _credito(b, D, e):
    """¿Cómo responde el crédito a la tasa?"""
    L, r = _hay(D, "mx_credito", "mx_credito_empresas", "mx_credito_consumo", "mx_credito_vivienda"), D.get("mx_tasa_objetivo")
    if not L or len({x.p for x in L}) > 1:
        return
    c, *partes = L
    hace = t.corre(c.p, 12)
    if hace not in c.d:
        return
    b.agrega("banxico", "dato", f"Descontada la inflación, el crédito de los bancos {_paso(c.id, c.v, c.p)} en el año que terminó en {b.en(c.p)}; un año antes {_paso(c.id, c.d[hace], hace).replace('creció', 'crecía').replace('cayó', 'caía').replace('cambió', 'cambiaba')}.")
    b.agrega("banxico", "dato", "Por destino, el crédito a empresas{}; el de consumo{}, y el de vivienda{}.".format(*_sin_repetir([_paso(x.id, x.v, x.p) for x in partes])))
    if r and c.p in r.d and hace in r.d and abs(tasa := round(r.d[c.p] - r.d[hace], 2)) >= MUEVE:
        mas = round(c.v, 1) - round(c.d[hace], 1)
        b.agrega("banxico", "lectura", f"Con la tasa de Banxico [{abs(tasa):g} {'punto' if abs(tasa) == 1 else 'puntos'}](resta {r.id}@{c.p if tasa > 0 else hace} | {r.id}@{hace if tasa > 0 else c.p}) {'más alta' if tasa > 0 else 'más baja'} que un año antes, el crédito crece "
                  + ("casi igual." if abs(mas) < CREDITO else "más." if mas > 0 else "menos."))


def _reservas(b, D, e):
    """¿Alcanza el colchón externo?"""
    L = _hay(D, "mx_reservas", "mx_importaciones")
    if not L:
        return
    R, M = L
    doce = t.suma_movil(M.d, 12)
    p = max((q for q in R.d if q in doce), default=None)
    hace = p and t.corre(p, 12)
    if not p or hace not in doce or hace not in R.d:
        return
    v, antes, crece = 12 * R.d[p] / doce[p], 12 * R.d[hace] / doce[hace], (R.d[p] / R.d[hace] - 1) * 100
    menos = round(v, 1) < round(antes, 1)
    b.agrega("dolar", "dato", f"Las reservas internacionales pagan [{v:.1f} meses](cobertura {p}) de importaciones en {b.en(p)}, contra [{antes:.1f}](cobertura {hace}) un año antes" + (f", aunque en dólares {_paso(R.id, crece, p, '/variacion_anual', True)}" if menos and round(crece, 1) > 0 else "") + ".", "externo")
    b.agrega("dolar", "lectura", f"Las reservas alcanzan para {'más' if v >= MESES else 'menos'} de los tres meses de importaciones que suelen usarse como mínimo.", "externo")


def _remesas(b, D, e):
    """¿Cuánto compran aquí las remesas?"""
    L = _hay(D, "mx_remesas_mes", "usdmxn")
    if not L:
        return
    R, f = L
    I = indice.meses()
    usd, real = t.variacion(R.d, 12), t.variacion({p: v * f.d[p] / I[p] for p, v in R.d.items() if p in f.d and p in I}, 12)
    p = R.p
    if p not in real:
        return
    u, v = round(usd[p], 1), round(real[p], 1)
    en_pesos = f"[{abs(v):.1f}{N}%]({'' if v > 0 else 'menos '}remesas_reales {p})"
    b.agrega("dolar", "dato", f"Las remesas {_paso(R.id, usd[p], p, '/variacion_anual', True)} en dólares en un año en {b.en(p)}; en pesos y sin inflación, {f'{'crecieron' if v > 0 else 'cayeron'} {en_pesos}' if v else 'no cambiaron'}.", "externo")
    if u * v < 0:
        b.agrega("dolar", "lectura", f"Llegan {'más' if u > 0 else 'menos'} dólares de remesas que hace un año, pero aquí compran {'menos' if u > 0 else 'más'}.", "externo")


def _resumen(b, D, e):
    """La economía completa en dos oraciones, para quien llega por primera vez."""
    pib, w, d, f = D.get("mx_pib"), D.get("mx_desempleo"), e["decisiones"][-1], D.get("usdmxn")
    i = max((D[k] for k in ("mx_inflacion_q", "mx_inflacion") if k in D and D[k].ok), key=lambda x: x.sale)
    pon = lambda texto: b.resumen.append(dict(tipo="dato", texto=texto))
    crece = pib and pib.ok and f"El PIB del {b.en(pib.p)} " + (f"{'creció' if pib.v > 0 else 'cayó'} [{abs(pib.v):.1f}{N}%]({'' if pib.v > 0 else 'menos '}mx_pib@{pib.p}) en un año" if round(pib.v, 1) else "fue igual al de un año antes")
    if crece and w and w.ok:
        pon(f"{crece}, con una desocupación de {w.n()}.")
    elif crece:
        pon(crece + ".")
    dia = f and e["datos"]["diarios"].get("usdmxn")
    dolar = f", y el dólar cuesta [{dia['valor']:.2f} pesos](usdmxn@{dia['fecha']})" if dia else f", y el dólar costó en promedio [{f.v:.2f} pesos](usdmxn@{f.p}) en {b.en(f.p)}" if f and f.ok else ""
    pon(f"La inflación está {_dentro(i.v).replace('arriba', 'arriba del').replace('abajo', 'abajo del').replace('dentro', 'dentro del')} rango de Banxico, que {'dejó su tasa en' if not d['cambio'] else 'subió su tasa a' if d['cambio'] > 0 else 'bajó su tasa a'} [{d['tasa']:.2f}{N}%](decision {d['fecha']} tasa){dolar}.")


def _vigilar(b, D, e, i, s):
    for x in e["calendario"][:2]:
        # el mes manda: si sale junto con la quincena, basta nombrar una
        nombres = [n for n in x["nombres"] if not (n == "Inflación quincenal" and "Inflación del mes" in x["nombres"])]
        b.pon("vigilar", "dato", f"El {b.en(x['fecha'])} {'sale' if len(nombres) == 1 else 'salen'} {_lista([_nombre(n) for n in nombres])}.")
    juntas = sorted({x["nombre"]: x["fecha"] for x in reversed(e["proximas"]) if x["nombre"].startswith("Decisión")}.items(), key=lambda x: x[1])
    if juntas:
        quien = {"Decisión de Banxico": "Banxico", "Decisión de la Reserva Federal": "la Reserva Federal"}
        primero, *otro = [(quien[n], b.en(f)) for n, f in juntas]
        b.pon("vigilar", "dato", f"{primero[0][0].upper()}{primero[0][1:]} decide su tasa el {primero[1]}" + "".join(f" y {q}, el {f}" for q, f in otro) + ".")
    p = e["pronostico"]
    if p:
        b.pon("vigilar", "pronostico", f"Para {b.en(p['periodo'])}, nuestro pronóstico es que los precios suban [{p['valor']:.2f}{N}%](pronostico {p['periodo']}) en el mes; con una probabilidad de ocho en diez, "
              f"entre [{p['bandas']['80'][0]:.2f}](pronostico {p['periodo']} 0) y [{p['bandas']['80'][1]:.2f}{N}%](pronostico {p['periodo']} 1).")
    dice = None
    if i and i.cambio > 0 and i.tam in ("normal", "mucho") and s.cambio < .5 * i.cambio:
        dice = f"Si la subyacente {'sigue subiendo' if s.cambio > 0 else 'también sube'}, el alza será más general"
    elif i and i.cambio < 0 and _dentro(i.v) == "arriba":
        dice = f"Falta ver si la inflación baja del [4{N}%](rango a)"
    if dice:
        b.pon("vigilar", "lectura", dice + ".")
        b.encabeza("vigilar", "lectura", dice)
    elif e["calendario"]:
        x = e["calendario"][0]
        b.encabeza("vigilar", "dato", f"El siguiente dato es {_nombre('Inflación del mes' if 'Inflación del mes' in x['nombres'] else x['nombres'][0])}, el {b.en(x['fecha'])}")


def _nombre(n):
    """Un nombre del calendario dentro de una oración, con su artículo."""
    return {"Inflación quincenal": "la inflación de la quincena", "Inflación del mes": "la inflación del mes", "Actividad económica (IGAE)": "la actividad económica", "PIB, estimación oportuna": "la primera estimación del PIB",
            "PIB trimestral": "el PIB del trimestre", "Oferta y demanda": "la oferta y la demanda del trimestre", "Actividad industrial": "la actividad industrial", "Empleo (ENOE)": "el empleo", "Confianza del consumidor": "la confianza del consumidor", "Inversión fija": "la inversión",
            "Consumo privado": "el consumo", "Ventas al menudeo": "las ventas al menudeo", "Empleo IMMEX": "el empleo en la industria exportadora", "Minuta de Banxico": "la minuta de Banxico",
            "Decisión de Banxico": "la decisión de Banxico", "Decisión de la Reserva Federal": "la decisión de la Reserva Federal"}.get(n, n)


def _pregunta(b, tema, D, e, i):
    """Lo que la Carta no contesta. La fecha es el día en que se podrá comprobar una respuesta."""
    salidas = lambda n: next((x["fecha"] for x in e["calendario"] if n in x["nombres"]), None)
    junta = next((x["fecha"] for x in e["proximas"] if x["nombre"] == "Decisión de Banxico"), None)
    if tema == "precios":
        f = min((x for x in (salidas("Inflación quincenal"), salidas("Inflación del mes")) if x), default=None)
        return dict(texto=f"¿La próxima lectura de la inflación anual será mayor o menor que {i.n()}? ¿Qué tendría que pasar para que fuera al revés?", fecha=f)
    if tema == "banxico":
        return dict(texto=f"¿Qué hará Banxico en su siguiente decisión, y qué dato lo haría cambiar de idea?", fecha=junta)
    if tema == "dolar":
        return dict(texto="¿El dólar se movió por algo de México o por algo de fuera? ¿Con qué dato lo comprobarías?", fecha=None)
    if tema == "actividad":
        return dict(texto=f"¿El dato de {b.en(D['mx_igae'].p)} es el inicio de una tendencia o un mes suelto? ¿Qué otra serie lo confirma?", fecha=salidas("Actividad económica (IGAE)"))
    return dict(texto="¿El cambio en la desocupación es una buena o una mala noticia? Piensa en quién dejó de buscar trabajo.", fecha=salidas("Empleo (ENOE)"))


# ---------------------------------------------------------------- 4. armar la de un día
def _pronostico(panel, corte, D, e):
    """El pronóstico sellado del mes que sigue por publicarse, si ya conocía la última quincena. Uno anterior a ese dato confundiría."""
    ultimo, q = D["mx_inflacion"].p, e["datos"]["series"].get("mx_inflacion_q")
    for o in lab.consulta(panel)["objetivos"]:
        for x in o["sellados"] if o["serie"] == "mx_inflacion_mes" else []:
            p = x["pronosticos"][0]
            if x["periodo"] == t.corre(ultimo, -1) and p["rival"] == lab.OFICIAL and x["sellado"][:10] <= corte.isoformat() and q and (x["datos_hasta"] or "") >= q["datos"][-1][0]:
                return dict(periodo=x["periodo"], valor=p["valor"], bandas=p["bandas"], sellado=x["sellado"])


def arma(panel, corte=None):
    """La Carta de un día. Sin `corte`, la de hoy con los datos en vivo."""
    vivo, corte = corte is None, corte or hoy()
    if not PRIMERA <= corte <= hoy():
        raise KeyError(f"Hay Cartas del {t.periodo(PRIMERA.isoformat())} al día de hoy.")
    dia, (series, dudosa) = corte.isoformat(), conocidas(panel, corte, vivo)
    quincenas = {p: v for p, v in _quincenas("inpc", 1).items() if fin(p) + dt.timedelta(8) <= corte}
    e = dict(corte=dia, fed_dudosa=dudosa, sectores=panel.get("sectores"), documentos={}, consenso=panel["notas"]["consenso"], quincenas=quincenas,
             datos=dict(diarios=panel["diarios"] if vivo else {}, series=series | dict(inpc_quincena=dict(id="inpc_quincena", nombre="Cambio de los precios en la quincena", fuente="INEGI", url=canasta.URL, datos=[list(x) for x in quincenas.items()]))),
             decisiones=[x for x in decisiones.historia(panel.get("decisiones")) if x["fecha"] <= dia],
             calendario=[x for x in panel["calendario"] or [] if x["fecha"] > dia and not all(n.startswith("Minuta") or n.startswith("Decisión") for n in x["nombres"])] if vivo else [],
             proximas=[x for x in decisiones.guardado()["proximas"] if x["fecha"] > dia] if vivo else [])
    D = {k: x for k, s in series.items() for x in [Dato(s, corte)] if x.ok or x.d}
    e["pronostico"] = _pronostico(panel, corte, D, e) if vivo and "mx_inflacion" in D else None
    b, omitidas = Borrador(corte), []

    def intenta(regla, *x):
        """Si a una parte le falta su serie, esa parte se queda corta y las demás salen."""
        try:
            return regla(b, D, e, *x)
        except (AttributeError, IndexError, KeyError, StopIteration, TypeError, ValueError, ZeroDivisionError) as error:
            omitidas.append(f"{regla.__name__}: {type(error).__name__}: {error}")
    i, s = intenta(_precios) or (None, None)
    intenta(_banxico, i)
    for regla in (_dolar, _actividad, _empleo, _finanzas, _resumen, _exportaciones, _arancel, _construccion, _subocupacion, _credito, _reservas, _remesas):
        intenta(regla)
    intenta(_vigilar, i, s)

    def sirve(texto):
        mal = fallas(texto, e)
        omitidas.extend(mal)
        return not mal
    partes = []
    for k, n in PARTES:
        c = b.encabezados.get(k)
        c = c if c and sirve(c["texto"]) else None
        partes.append(dict(id=k, titulo=n, encabezado=c, frases=[x | dict(ya=True) if c and x["texto"].startswith(b.ya[k]) else x for x in sorted(b.partes[k], key=lambda x: "detalle" in x) if sirve(x["texto"])]))
    puntos, tema, titular = next((x for x in sorted(b.titulares, reverse=True) if sirve(x[2])), (0, "banxico", "Sin cambios grandes en los datos de este mes"))
    pregunta = _pregunta(b, tema, D, e, i)
    e["pregunta"] = lambda de: _pregunta(b, de, D, e, i)  # la de cualquier parte, para el cuaderno
    novedades = sorted(((x.sale.isoformat(), "la actividad económica" if k == "mx_igae" else fichas.FICHAS[k]["texto"]) for k, x in D.items() if x.ok and k in ("mx_inflacion_q", "mx_inflacion", "mx_pib", "mx_igae", "mx_inversion", "mx_consumo", "mx_desempleo")
                        and 0 <= (corte - x.sale).days <= 7), reverse=True)
    ya = set(re.findall(r"(?:mayor|menor)_desde (\w+)@", " ".join([titular] + [f["texto"] for p in partes for f in p["frases"]])))  # lo que la Carta ya dice desde cuándo no se veía
    try:
        raro = raras.busca(series.values(), b.en, ya)
        raro["series"] = [f for f in raro["series"] if sirve(f["texto"])]
    except (AttributeError, IndexError, KeyError, TypeError, ValueError, ZeroDivisionError) as error:
        omitidas.append(f"raras: {type(error).__name__}: {error}")
        raro = dict(comparadas=0, comun=list(raras.COMUN), series=[])
    return dict(fecha=dia, vivo=vivo, tema=tema, puntos=round(puntos, 1), titular=titular, resumen=[x for x in b.resumen if sirve(x["texto"])], partes=[p for p in partes if p["frases"]], raras=raro, pregunta=pregunta if not fallas(pregunta["texto"], e) else None,
                novedades=[dict(fecha=f, que=q) for f, q in novedades], quincena=bool(i) and i.id == "mx_inflacion_q", omitidas=omitidas, _e=e)


def llano(texto):
    return boletin.ANCLA.sub(r"\1", texto)


def consulta(panel, corte=None):
    """La Carta para programas: el texto, y cada cifra con su valor y su origen."""
    c = arma(panel, corte)
    e = c.pop("_e")
    textos = [c["titular"]] + [f["texto"] for f in c["resumen"]] + [f["texto"] for p in c["partes"] for f in [p["encabezado"]] * bool(p["encabezado"]) + p["frases"]] + [f["texto"] for f in c["raras"]["series"]]
    limpia = lambda f: f and {k: llano(v) if k == "texto" else v for k, v in f.items() if k not in ("ya", "tema", "aparte")}
    return c | dict(titular=llano(c["titular"]), pregunta=c["pregunta"] and c["pregunta"] | dict(texto=llano(c["pregunta"]["texto"])),
                    resumen=[limpia(f) for f in c["resumen"]], partes=[p | dict(encabezado=limpia(p["encabezado"]), frases=[limpia(f) for f in p["frases"]]) for p in c["partes"]],
                    raras=c["raras"] | dict(series=[limpia(f) for f in c["raras"]["series"]]),
                    cifras=[dict(escrito=a.replace(N, " "), valor=v if isinstance(v := valor(k, e), str) else round(v, 4), origen=describe(k, e)) for x in textos for a, k in boletin.ANCLA.findall(x)],
                    nota="La escriben reglas, no un modelo de lenguaje. Las frases de tipo dato vienen de la fuente; las de tipo lectura son nuestra interpretación."
                         + ("" if c["vivo"] else " Reconstruida: los plazos de publicación son aproximados y las cifras pueden traer correcciones posteriores."))


def main():
    c = arma(json.loads(revisiones.SEMILLA.read_text()), dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else None)
    print(f"{t.periodo(c['fecha'])}\n\n{llano(c['titular'])}\n\n{' '.join(llano(f['texto']) for f in c['resumen'])}\n")
    for p in c["partes"]:
        print(f"{p['titulo'].upper()}: {llano(p['encabezado']['texto']) if p['encabezado'] else ''}\n" + " ".join(llano(f["texto"]) for f in p["frases"]) + "\n")
    if c["raras"]["series"]:
        print(f"LO QUE CASI NO SE VE: {raras.titulo(len(c['raras']['series']))}\n" + "\n".join(llano(f["texto"]) for f in c["raras"]["series"]) + "\n")
    if c["pregunta"]:
        print("Pregunta:", llano(c["pregunta"]["texto"]), c["pregunta"]["fecha"] or "")
    if c["omitidas"]:
        sys.exit("Oraciones que no salieron:\n  " + "\n  ".join(c["omitidas"]))


if __name__ == "__main__":
    main()
