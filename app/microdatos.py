"""Indicadores calculados con los microdatos que publica INEGI (ENOE y ENIGH). No requiere clave.

Los microdatos de un periodo no cambian, así que el resultado se guarda en datos/microdatos.json
y solo se descargan los periodos nuevos: python -m app.microdatos
"""
import csv, datetime as dt, io, json, tempfile, time, zipfile
from pathlib import Path

import httpx

from app.avisos import entrega

BASE = "https://www.inegi.org.mx/contenidos/programas"
SALIDA = Path(__file__).parent.parent / "datos" / "microdatos.json"
HOY = time.gmtime()
ENOE = [(a, q) for a in range(2023, HOY.tm_year + 1) for q in (1, 2, 3, 4) if (a, q * 3) < (HOY.tm_year, HOY.tm_mon)]  # trimestres ya terminados
ENIGH = list(range(2016, HOY.tm_year, 2))
TARDA = 120  # días después de que termina un trimestre en que la ENOE ya debería estar


def _baja(url):
    tmp = tempfile.TemporaryFile()
    with httpx.stream("GET", url, timeout=300, follow_redirects=True) as r:
        r.raise_for_status()
        for b in r.iter_bytes(1 << 20):
            tmp.write(b)
    return zipfile.ZipFile(tmp)


def _filas(z, contiene, columnas):
    """Una columna que cambió de nombre entre levantamientos se pide con todos sus nombres: ("cve_ent", "ent")."""
    nombre = next(n for n in z.namelist() if contiene in n.lower() and n.lower().endswith(".csv"))
    with z.open(nombre) as fh:
        lector = csv.reader(io.TextIOWrapper(fh, "latin-1"))
        cab = [c.strip().lower().lstrip("ï»¿").strip('"') for c in next(lector)]
        ix = [cab.index(c if isinstance(c, str) else next(n for n in c if n in cab)) for c in columnas]
        for r in lector:
            yield [r[i].strip() for i in ix]


def enoe(anio, trim):
    """Población de 15 años y más, con los criterios de INEGI para la tabla SDEM. Nacional y por entidad federativa."""
    z = _baja(f"{BASE}/enoe/15ymas/microdatos/enoe_{anio}_trim{trim}_csv.zip")
    return tasas_enoe(_filas(z, "sdemt", ["r_def", "c_res", "eda", "clase1", "clase2", "emp_ppal", "sub_o", "fac_tri", ("cve_ent", "ent"), ("est_d_tri", "est_d"), "upm"]))


CUENTAS = ("pob", "pea", "ocu", "des", "inf", "sub")


def error(unidades, parte, todo):
    """El error estándar de una tasa, en puntos, con el método de INEGI (linealización y conglomerado último): cuánto varía entre las unidades primarias de un mismo estrato.
    `unidades` es {(estrato, unidad): cuentas}. Un estrato con una sola unidad no dice cuánto varía: se junta con el que sigue o, si es el último, con el de antes."""
    Y, X = (sum(x[k] for x in unidades.values()) for k in (parte, todo))
    estratos = {}
    for (h, _), x in unidades.items():
        estratos.setdefault(h, []).append((x[parte] - Y / X * x[todo]) / X)
    orden = sorted(estratos, key=lambda h: (h[0], int(h[1])))
    for n, h in enumerate(orden):
        vecinos = [k for k in orden[n + 1:n + 2] + orden[:n][::-1][:1] if k[0] == h[0] and k in estratos]
        if len(estratos[h]) == 1 and vecinos:
            estratos[vecinos[0]] += estratos.pop(h)
    return sum(len(z) / (len(z) - 1) * sum((v - sum(z) / len(z)) ** 2 for v in z) for z in estratos.values() if len(z) > 1) ** .5 * 100


def tasas_enoe(filas):
    ent, unidades, personas = {}, {}, {}
    for r_def, c_res, eda, c1, c2, emp, so, fac, e, estrato, upm in filas:
        e, w = e.zfill(2), int(fac or 0)
        u = unidades.setdefault(((e, estrato), upm), dict.fromkeys(CUENTAS, 0))  # también la unidad donde nadie cumple: cuenta como cero
        if int(r_def or 9) != 0 or c_res not in ("1", "3"):
            continue
        personas[e] = personas.get(e, 0) + w
        if not eda or not 15 <= int(eda) <= 98:
            continue
        x = ent.setdefault(e, dict.fromkeys(CUENTAS, 0))
        x["pob"] += w
        if c1 == "1":
            x["pea"] += w
        if c2 == "1":
            x["ocu"] += w; x["inf"] += w * (emp == "1"); x["sub"] += w * (so == "1")
        elif c2 == "2":
            x["des"] += w
        for k, suma in (("pea", c1 == "1"), ("ocu", c2 == "1"), ("des", c2 == "2"), ("inf", c2 == "1" and emp == "1")):
            u[k] += w * suma
    t = {k: sum(x[k] for x in ent.values()) for k in CUENTAS}
    ee = lambda e: {f"ee_{n}": round(error({k: u for k, u in unidades.items() if e in (None, k[0][0])}, parte, todo), 4) for n, parte, todo in (("desocupacion", "des", "pea"), ("informalidad", "inf", "ocu"))}
    return dict(desocupacion=t["des"] / t["pea"] * 100, informalidad=t["inf"] / t["ocu"] * 100, subocupacion=t["sub"] / t["ocu"] * 100,
                participacion=t["pea"] / t["pob"] * 100, ocupados=t["ocu"] / 1e6, personas=sum(personas.values()), **ee(None),
                estados={e: dict(desocupacion=round(x["des"] / x["pea"] * 100, 4), informalidad=round(x["inf"] / x["ocu"] * 100, 4), personas=personas[e], **ee(e))
                         for e, x in sorted(ent.items())})


def enigh(anio):
    """Ingreso corriente trimestral por hogar, deciles de hogares y Gini."""
    z = _baja(f"{BASE}/enigh/nc/{anio}/microdatos/enigh{anio}_ns_concentradohogar_csv.zip")
    h = sorted((float(i), int(f)) for i, f in _filas(z, "concentradohogar", ["ing_cor", "factor"]))
    N, Y = sum(f for _, f in h), sum(i * f for i, f in h)
    dec, acum, k = [0.0] * 10, 0, 0
    for i, f in h:  # un hogar en la frontera se reparte entre los dos deciles
        while f:
            toma = min(f, max(1, round(N * (k + 1) / 10) - acum)) if k < 9 else f
            dec[k] += i * toma; acum += toma; f -= toma
            if k < 9 and acum >= round(N * (k + 1) / 10):
                k += 1
    # Gini sobre hogares ordenados por ingreso
    s = area = 0.0
    for i, f in h:
        s2 = s + i * f; area += f * (s + s2) / 2; s = s2
    prom = [d / (N / 10) for d in dec]
    return dict(promedio=Y / N, deciles=prom, razon=prom[9] / prom[0], gini=(1 - 2 * area / (N * Y)) * 100, hogares=N / 1e6,
                gini_deciles=(1 - sum((sum(dec[:j]) + sum(dec[:j + 1])) / Y / 10 for j in range(10))) * 100)


# Los rubros de gasto de la ENIGH que se pueden juntar con productos del INPC; app/tuya.py dice con cuáles. `estim_alqu` es la renta que pagaría quien vive en casa propia.
RUBROS = ("cereales carnes pescado leche huevo aceites tuberculo verduras frutas azucar cafe especias otros_alim bebidas ali_fuera tabaco vestido calzado alquiler estim_alqu pred_cons agua "
          "energia cuidados utensilios enseres salud publico foraneo adqui_vehi refaccion combus comunica educacion esparci paq_turist cuida_pers acces_pers otros_gas").split()


def gasto(anio):
    """En qué gasta cada decil de hogares: pesos al mes por hogar en cada rubro. Los deciles son los mismos de `enigh`, por ingreso corriente."""
    z = _baja(f"{BASE}/enigh/nc/{anio}/microdatos/enigh{anio}_ns_concentradohogar_csv.zip")
    return gasto_por_decil(_filas(z, "concentradohogar", ["ing_cor", "factor", *RUBROS]))


def gasto_por_decil(filas):
    h = sorted((float(x[0]), int(x[1]), [float(v or 0) for v in x[2:]]) for x in filas)
    N, d, acum = sum(f for _, f, _ in h), [[0.0] * len(RUBROS) for _ in range(10)], 0
    for _, f, v in h:
        while f:  # un hogar en la frontera se reparte entre los dos deciles
            k = min(9, int(acum * 10 / N))
            toma = f if k == 9 else min(f, max(1, round(N * (k + 1) / 10) - acum))
            for i, x in enumerate(v):
                d[k][i] += x * toma
            acum += toma
            f -= toma
    return {r: [round(d[k][i] / (N / 10) / 3, 2) for k in range(10)] for i, r in enumerate(RUBROS)}  # la encuesta da el trimestre


def main():
    avisos, r = [], json.loads(SALIDA.read_text()) if SALIDA.exists() else dict(enoe={}, enigh={})
    r.setdefault("gasto", {})
    for grupo, claves, calcula in (("enigh", [(a,) for a in ENIGH], enigh), ("gasto", [(ENIGH[-1],)], gasto), ("enoe", ENOE, enoe)):
        for c in claves:
            k = str(c[0]) if len(c) == 1 else f"{c[0]}-Q{c[1]}"
            if k in r[grupo]:
                continue
            try:
                r[grupo][k] = calcula(*c)
                print(grupo, k, {a: (round(b, 2) if isinstance(b, float) else [round(x) for x in b]) for a, b in r[grupo][k].items() if a != "estados"}, flush=True)
            except (httpx.HTTPError, zipfile.BadZipFile):
                print(grupo, k, "todavía no se publica", flush=True)
                continue
            except Exception as e:  # cambió una columna o el nombre del archivo: se conserva lo guardado y los demás siguen
                avisos.append(f"microdatos, {grupo} {k}: {type(e).__name__}: {e}")
                continue
            r[grupo] = dict(sorted(r[grupo].items()))
            SALIDA.write_text(json.dumps(r, indent=1))
    ultimo = max(r["enoe"])
    if (dt.date.today() - dt.date(int(ultimo[:4]), int(ultimo[-1]) * 3, 28)).days > 90 + TARDA:
        avisos.append(f"microdatos, enoe: el último trimestre es {ultimo}")
    print(*avisos, sep="\n")
    entrega(avisos)


if __name__ == "__main__":
    main()
