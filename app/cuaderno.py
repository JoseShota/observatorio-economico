"""El cuaderno: lo que se pone enfrente de quien va a escribir una lectura.

Da el dato, siete preguntas y con qué comprobar cada respuesta. No sugiere la conclusión: antes de escribir solo enseña hechos, y lo que interpretan las
reglas de la Carta aparece hasta el final, en `contrasta`. Cuatro preguntas se contestan primero a ojo y el sitio dice si coinciden con el dato; los
umbrales son los de la regla (docs/diseno.md) y los de Aprender. El método está en docs/cuaderno.md.
"""
import datetime as dt
from types import SimpleNamespace

from app import apuestas, aprender, carta, decisiones, dibujo, fichas, lecturas, pronosticos, renglones as r, serie_html, sitio, temas, transforma as t, variables
from app.dibujo import mayus, num

N = r.N
PARTES = {"mx_inflacion": "precios", "mx_inflacion_q": "precios", "mx_tasa_objetivo": "banxico", "usdmxn": "dolar", "mx_igae": "actividad", "mx_desempleo": "empleo"}
PIEZAS = {z["serie"]: k for k, z in aprender.PIEZAS.items()} | {"mx_inflacion_q": "inflacion"}
LUGARES = ["inusualmente bajo", "bajo", "normal", "alto", "inusualmente alto"]
NIVEL, CAMBIO = "un nivel", "un cambio"
SUBE, BAJA, PLANO = "sube", "baja", "sin rumbo claro"
NINGUNO = "ninguno de los dos"
# id: (pregunta, en qué fijarse, opciones para contestar a ojo)
PREGUNTAS = dict(
    encaja=("¿Dónde encaja?", "Qué lo mueve y a quién mueve.", []),
    historia=("¿Es alto o es bajo?", "Frente a sus últimos diez años.", LUGARES),
    cambio=("¿Es el nivel o es el cambio?", "Y contra qué se está comparando.", [NIVEL, CAMBIO]),
    rumbo=("¿Hacia dónde va?", "El promedio de los últimos tres meses contra el de los tres anteriores.", [BAJA, PLANO, SUBE]),
    real=("¿Es nominal o real?", "Si ya se le quitó el alza de los precios.", ["nominal", "real", NINGUNO]),
    sorpresa=("¿Sorprendió?", "Frente a lo que se esperaba y frente a lo que esperabas tú.", []),
    banxico=("¿Qué implica para Banxico?", "Si le da motivos para mover su tasa, o para no moverla.", []))
LIMITES = dict(lectura=1200, cambio=400, texto=600, libre=240)  # letras


# ---------------------------------------------------------------- qué dato se lee
def opciones(panel):
    """Las series que se pueden leer, por tema. Las anuales no entran: su siguiente dato tarda demasiado."""
    S = r.series(panel)
    return [(x.nombre, [(i, r.corto(S[i])) for i in S if S[i]["tema"] == k and S[i]["frec"] != "A" and len(S[i]["datos"]) >= 24]) for k, x in temas.DE.items() if any(S[i]["tema"] == k and S[i]["frec"] != "A" for i in S)]


def del_dia(c):
    """La serie que encabeza la Carta de hoy."""
    return next((i for i, parte in PARTES.items() if parte == c["tema"] and i in c["_e"]["datos"]["series"] and i != ("mx_inflacion" if c["quincena"] else "mx_inflacion_q")), "mx_inflacion")


class Hoja:
    """Un dato con lo que hace falta para leerlo. Todo aquí es un hecho o una cuenta con el dato."""

    def __init__(self, panel, id=None, c=None):
        self.panel, self.c = panel, c or carta.arma(panel)
        S = self.S = r.series(panel)
        self.id = id if id in S and S[id]["frec"] != "A" and len(S[id]["datos"]) >= 24 else del_dia(self.c)
        self.s, self.a, self.f = S[self.id], r.ahora(S[self.id], panel), fichas.FICHAS[self.id]
        self.dec, self.parte = r.dec(self.s), PARTES.get(self.id)
        self.v, self.p = round(self.a["v"], self.dec), self.a["p"]
        self.ciclo = dict(Q=24, M=12, T=4)[self.s["frec"]]
        self.d = dict(map(tuple, self.a["datos"]))
        self.ref = t.corre(self.p[:7] if self.a["hoy"] is not None else self.p, self.ciclo)  # el mismo periodo, un año antes
        self.fecha = self.c["fecha"]

    def n(self, v):
        return r.cifra(v, self.s)

    @property
    def pieza(self):
        """La pieza del mapa de Aprender a la que corresponde, si está."""
        k = PIEZAS.get(self.id)
        return k and aprender.Dato(k, self.s | dict(datos=self.a["datos"]), dict(fecha=self.p, valor=self.a["v"]) if self.a["hoy"] is not None else None)

    @property
    def _pron(self):
        return "lo" if aprender.PIEZAS[PIEZAS[self.id]]["texto"].startswith("el ") else "la"

    def titulo(self):
        return aprender.titulo(self.pieza).replace("Cinco preguntas para entender ", "¿Qué concluyes de ") + "?" if self.pieza else f"{r.corto(self.s)}: {self.n(self.v)}. ¿Qué concluyes?"

    def pregunta(self):
        """La de la Carta si es uno de sus temas; si no, una que sirve para cualquiera. dict(texto, fecha)."""
        if self.parte:
            try:
                x = self.c["_e"]["pregunta"](self.parte)
                return x | dict(texto=carta.llano(x["texto"]))
            except (AttributeError, KeyError, TypeError):
                pass
        return dict(texto="¿Este dato cambia tu idea de la economía? ¿Qué tendría que pasar para que pensaras lo contrario?", fecha=serie_html.siguiente(self.id, self.panel))

    def hechos(self):
        """Lo que pasó, según la Carta: solo sus oraciones de dato. Las que interpretan se guardan para el final."""
        return next(([carta.llano(f["texto"]) for f in p["frases"] if f["tipo"] == "dato"] for p in self.c["partes"] if p["id"] == self.parte), [])

    def cuadro(self):
        """El dato contra lo que se compara: [(qué, cuándo, cifra)]."""
        w = r.ventana(self.a["datos"])
        alto, bajo = max(w, key=lambda o: o[1]), min(w, key=lambda o: o[1])
        hace = self.d.get(self.ref)
        return [("Último dato", r.periodo(self.p), self.n(self.v)), ("El anterior" if self.a["hoy"] is None else "Promedio del mes anterior", r.periodo(self.a["antes"][0]), self.n(self.a["antes"][1]))] \
            + ([("Un año antes", r.periodo(self.ref), self.n(hace))] if hace is not None else []) \
            + [("Lo más alto en diez años", r.periodo(alto[0]), self.n(alto[1])), ("Lo más bajo", r.periodo(bajo[0]), self.n(bajo[1]))]

    # ---- con qué comprobar cada respuesta: (lo que dice el dato, o None si no hay una sola respuesta; texto; dibujo)
    def encaja(self):
        x = PIEZAS.get(self.id)
        texto = [self.s["mide"]]
        if x:
            nombra = lambda ks: carta._lista([aprender.PIEZAS[k]["texto"] for k in ks])
            de, a = [i for i, j, _ in aprender.FLECHAS if j == x], [j for i, j, _ in aprender.FLECHAS if i == x]
            texto += ([f"Qué {self._pron} mueve, según el mapa de Aprender: {nombra(de)}."] if de else []) + ([f"A quién mueve: {nombra(a)}."] if a else [])
        return None, " ".join(texto), ""

    def historia(self):
        w = [v for _, v in r.ventana(self.a["datos"])]
        if r.sin_regla(self.s, self.a["datos"]):
            return None, "Casi siempre crece, o tiene poca historia, así que conviene compararlo con el de hace un año y no con su nivel de siempre.", ""
        menos = round(100 * sum(x < self.a["v"] for x in w) / len(w))
        cuanto = "Es lo más bajo de los últimos diez años." if not menos else "Está por encima de todos los datos de diez años." if menos == 100 else f"Está por encima de {menos} de cada cien datos de los últimos diez años."
        return dibujo.lugar(w, self.a["v"]), cuanto, dibujo.regla(self.a["datos"], self.a["hoy"], self.f["rango"], self.dec)[0]

    def cambio(self):
        es = CAMBIO if "anual" in self.s["unidad"] or "mensual" in self.s["unidad"] or "cambio en" in self.s["unidad"] else NIVEL
        texto, hace = [], self.d.get(self.ref)
        if es == CAMBIO:
            texto.append(f"Mide el {'cambio en un año' if 'anual' in self.s['unidad'] else 'cambio en un mes'}.")
        else:
            texto.append("Dice en cuánto está, pero no cuánto se movió.")
        if hace is not None and "anual" in self.s["unidad"]:
            texto.append(f"Hace un año el mismo cambio era de {self.n(hace)}. Juntos, los dos años dan {self.n(((1 + hace / 100) * (1 + self.a['v'] / 100) - 1) * 100)}.")
        elif hace is not None and es == NIVEL:
            texto.append(f"Hace un año estaba en {self.n(hace)}.")
        return es, " ".join(texto), ""

    def rumbo(self):
        x = aprender._tendencia(SimpleNamespace(datos=self.a["datos"], k=dict(Q=6, M=3, T=1)[self.s["frec"]], ciclo=self.ciclo, dec=self.dec))
        if not x:
            return None, "Hay poca historia para decir hacia dónde va.", ""
        m1, m0, va = x
        cual = ("El último trimestre dio", "el anterior") if self.s["frec"] == "T" else ("Los últimos tres meses promedian", "los tres anteriores")
        return (SUBE if va > 0 else BAJA if va else PLANO), f"{cual[0]} {self.n(m1)}, y {cual[1]}, {self.n(m0)}." + (" De cada diez cambios así en su historia, al menos seis fueron mayores." if not va and m1 != m0 else ""), ""

    def real(self):
        if self.f["real"]:
            return self.f["real"], fichas.clase(self.id), ""
        porque = "Mide los precios mismos, por lo que no hay un alza de precios que quitarle." if self.s["tema"] == "precios" else "No se mide en dinero."
        return NINGUNO, f"{porque} {fichas.clase(self.id)}".strip(), ""

    def sorpresa(self):
        e = next((x for x in self.panel["notas"]["consenso"] if (x["serie"], x["periodo"]) == (self.id, self.p)), None)
        if e:
            return None, f"Se esperaba {self.n(e['esperado'])} y fue {self.n(self.v)}. {e['fuente']}.", ""
        m, x = self.S.get("mx_inflacion_mes"), self.S.get("mx_esperada_mes")
        if self.id in ("mx_inflacion", "mx_inflacion_mes") and m and x and self.p in (esperado := dict(map(tuple, x["datos"]))):
            return None, f"En {t.periodo(self.p)} los precios cambiaron {r.cifra(dict(map(tuple, m['datos']))[self.p], m)}; los especialistas que encuesta Banxico esperaban {r.cifra(esperado[self.p], x)}.", ""
        return None, "No tenemos una encuesta de lo que se esperaba para este dato, así que compáralo con lo que esperabas tú.", ""

    def banxico(self):
        H = decisiones.historia(self.panel.get("decisiones"))
        i = self.S.get("mx_inflacion_q") if self.c["quincena"] else self.S.get("mx_inflacion")
        junta = next((x["fecha"] for x in decisiones.guardado()["proximas"] if x["nombre"] == "Decisión de Banxico" and x["fecha"] > self.fecha), None)
        return None, " ".join(x for x in (f"La tasa está en {num(H[-1]['tasa'])}{N}%.", i and f"La inflación, en {r.cifra(i['datos'][-1][1], i)}; Banxico busca 3{N}%, con un punto de margen hacia cada lado.",
                                         junta and f"Su siguiente decisión es el {t.periodo(junta)}.") if x), ""

    def comprueba(self, k):
        return getattr(self, k)()

    def preguntas(self):
        """Las que tocan a este dato: a la tasa de Banxico no se le pregunta qué implica para Banxico."""
        return {k: v for k, v in PREGUNTAS.items() if not (k == "banxico" and self.id == apuestas.JUNTA)}

    def lamina(self):
        """Diez años del dato, sin decir si es alto o bajo."""
        d, hoy = self.a["datos"], self.a["hoy"]
        op = dict(alto=300, rangos=True, anios=10)
        if self.f["rango"]:
            op |= dict(banda=self.f["rango"], nombre="Rango de Banxico")
        elif min(v for _, v in d) < 0:
            op["refs"] = [dict(v=0, t="")]
        if hoy is not None:
            op["marca"] = dict(p=self.p, v=hoy)
        medida = f"{serie_html.MEDIDA.get(self.s['unidad'], mayus(self.s['unidad']))}{', promedio de cada mes y último día' if hoy is not None else ''}."
        return sitio.figura(self.s["nombre"], medida, sitio.grafica([self.s | dict(datos=d, dec=self.dec)], f"{self.s['nombre']}: {self.n(self.v)} en {t.periodo(self.p)}.", **op), f"{fichas.clase(self.id)} {self.s['fuente']}.", 3)


# ---------------------------------------------------------------- de lo que manda la página al archivo
def compone(b, panel, hoy=None):
    """(campos para `lecturas.arma`, hoja, errores). `b` es lo que manda la página: dato, respuestas {id: {ojo, texto}}, lectura, cambio, apuesta y probabilidad.
    Lo que dice el dato se vuelve a calcular aquí: de la página solo se toma lo que escribió la persona."""
    hoy, errores = hoy or carta.hoy(), []
    h = Hoja(panel, b.get("dato"))
    q = h.pregunta()
    campos = dict(dato=f"{r.corto(h.s)}: {h.n(h.v)}, {t.periodo(h.p)}. {h.s['fuente']}.", pregunta=q["texto"], lectura=lecturas.limpia(b.get("lectura") or ""), cambio=lecturas.limpia(b.get("cambio") or ""), respuestas=[])
    for k, (titulo, _, ops) in h.preguntas().items():
        x = (b.get("respuestas") or {}).get(k) or {}
        ojo, texto = x.get("ojo") if x.get("ojo") in ops else None, lecturas.limpia(x.get("texto") or "")[:LIMITES["texto"]]
        era = h.comprueba(k)[0] if ojo else None
        if texto or ojo and era:
            campos["respuestas"].append(dict(pregunta=titulo, ojo=ojo if era else None, era=era, texto=texto))
    palabras = len(campos["lectura"].split())
    if not palabras:
        errores.append("Falta tu lectura, que es lo único obligatorio.")
    elif palabras > lecturas.PALABRAS or len(campos["lectura"]) > LIMITES["lectura"]:
        errores.append(f"Tu lectura tiene {palabras} palabras y el límite es {lecturas.PALABRAS}.")
    if len(campos["cambio"]) > LIMITES["cambio"]:
        errores.append("Lo que te haría cambiar de opinión es muy largo.")
    a, prob = b.get("apuesta") or {}, b.get("probabilidad")
    if a:
        if not isinstance(prob, int) or isinstance(prob, bool) or not 0 <= prob <= 100:
            errores.append("A tu apuesta le falta una probabilidad de 0 a 100 %.")
        elif a.get("libre") is not None:
            texto = " ".join(lecturas.limpia(a["libre"]).split())
            if not texto or len(texto) > LIMITES["libre"]:
                errores.append("Escribe tu apuesta en una oración corta.")
            else:
                campos |= dict(apuesta=texto, probabilidad=prob)
                try:
                    dia = dt.date.fromisoformat(a.get("comprueba") or "")
                    if dia <= hoy:
                        raise ValueError
                    campos["comprueba"] = dia.isoformat()
                except ValueError:
                    errores.append("Dale a tu apuesta una fecha para comprobarla, de mañana en adelante.")
        else:
            try:
                x = una(a, panel, hoy)
                campos |= dict(apuesta=x["texto"], regla=x["regla"], probabilidad=prob, habitual=x["habitual"] and x["habitual"]["de_cien"], comprueba=x["sale"])
            except ValueError as e:
                errores.append(str(e))
    return campos, h, errores


def una(a, panel, hoy=None):
    """Una apuesta revisada: su oración, cuándo se sabrá y qué tan seguido pasa algo así."""
    S, regla = r.series(panel), None
    try:
        regla = apuestas.lee(f"{a['serie']}@{a['periodo']} {a['signo']} {float(a['umbral']):.6f}")
    except (KeyError, TypeError, ValueError):
        raise ValueError("A tu apuesta le falta un dato: qué serie, cuándo y qué cifra.")
    if regla["serie"] not in S:
        raise ValueError("Hoy no hay datos de esa serie.")
    if regla["signo"] == "=" and regla["serie"] != apuestas.JUNTA:
        raise ValueError("Solo la tasa de Banxico se puede apostar a que quede igual, pues las demás casi nunca repiten la cifra exacta.")
    sale = dict(apuestas.plazos(regla["serie"], panel, hoy)).get(regla["periodo"])
    if not sale:
        raise ValueError("Ese plazo ya pasó o está muy lejos.")
    s = S[regla["serie"]]
    regla["umbral"] = round(regla["umbral"], r.dec(s))
    return dict(regla=regla, texto=apuestas.texto(regla, s, sale.isoformat()), sale=sale.isoformat(), habitual=apuestas.habitual(regla, panel))


def contrasta(campos, h):
    """Lo que se enseña cuando ya se escribió: [(quién, qué dice)]. Primero lo que interpretan las reglas y luego lo que se puede comparar con la apuesta."""
    lista = []
    frases = [carta.llano(f["texto"]) for p in h.c["partes"] if p["id"] == h.parte for f in p["frases"] if f["tipo"] == "lectura"]
    if frases:
        lista.append(("Lo que interpretan las reglas de la Carta", " ".join(frases)))
    a = campos.get("regla")
    if a:
        for o in pronosticos.consulta(h.panel)["objetivos"]:
            x = next((x for x in o["sellados"] if o["serie"] == a["serie"] and x["periodo"] == a["periodo"]), None)
            y = x and next((y for y in x["pronosticos"] if y["rival"] == pronosticos.OFICIAL), None)
            if y:
                s, (lo, hi) = h.S[a["serie"]], y["bandas"]["80"]
                lista.append(("El pronóstico del Laboratorio", f"{r.cifra(y['valor'], s)}, y ocho de cada diez veces entre {num(lo, r.dec(s))} y {r.cifra(hi, s)}. Se selló el {t.periodo(x['sellado'][:10])}."))
        if a["serie"] == "mx_inflacion_mes" and (x := h.S.get("mx_esperada_mes")) and a["periodo"] in (d := dict(map(tuple, x["datos"]))):
            lista.append(("La encuesta de Banxico", f"Los especialistas esperan {r.cifra(d[a['periodo']], x)} para ese mes."))
        if a["serie"] == apuestas.JUNTA and (g := variables.actual(variables.consulta("decision")["objetivos"][0])) and g["periodo"][:7] == a["periodo"] and g["observado"] is None:
            q = {k: f"{x}{N}%" for k, x in variables.cien(variables.de(g)["valor"]).items()}
            lista.append(("Los modelos del observatorio", f"Le dan {q['baja']} a que Banxico baje la tasa en esa decisión, {q['igual']} a que no cambie y {q['alza']} a que suba."
                          + (f" Se selló el {t.periodo(g['sellado'][:10])}." if "sellado" in g else " Todavía no está sellado.")))
        if a["serie"] == apuestas.JUNTA and (x := dict(map(tuple, (h.panel.get("expectativas") or {}).get("tasa") or []))):
            y = f"{a['periodo'][:4]}-Q{(int(a['periodo'][5:7]) + 2) // 3}"
            if y in x:
                lista.append(("La encuesta de Banxico", f"Los especialistas ven la tasa en {num(x[y])}{N}% al cierre del {t.periodo(y)}."))
        if campos.get("habitual") is not None:
            lista.append(("Lo que suele pasar", f"Con cambios como los de los últimos diez años, tu apuesta se cumpliría en cerca de {campos['habitual']} de cada cien casos. Tú dijiste {campos['probabilidad']}."))
    return lista
