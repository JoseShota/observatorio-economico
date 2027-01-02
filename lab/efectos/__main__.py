"""Estima todo y escribe datos/efectos.json, que es lo que lee la página. Las reglas están en README.md.

    python -m lab.efectos

Lo que sale depende solo de datos/efectos_insumos.json y de semillas fijas: con los mismos insumos, sale lo mismo.
"""
import datetime as dt, json

import numpy as np

from app import transforma as t

from . import datos, dolar, inversion, junta, vecino

CERCA, DENTRO = .02, .9  # las dos condiciones para decir que sale lo mismo que a Banxico


def _r(x, dec=4):
    """Redondea todo lo que haya dentro."""
    if isinstance(x, dict):
        return {k: _r(v, dec) for k, v in x.items()}
    if isinstance(x, (list, tuple, np.ndarray)):
        return [_r(v, dec) for v in x]
    return round(float(x), dec) if isinstance(x, (float, np.floating)) else x


def _curva(x):
    return dict(rezagos=x["rezagos"], meses=x["meses"], centro=x["centro"], **({} if x["banda"] is None else dict(banda=x["banda"])))


def _al_ano(x):
    return dict(centro=x["centro"][12], banda=[b[12] for b in x["banda"]])


def parecido(centro, tabla):
    """Qué tan cerca queda una curva de la de Banxico: diferencia a 12 meses y qué parte de los meses 1 a 48 cae dentro de su intervalo, que viene con dos decimales."""
    b = np.array(tabla)
    return dict(diferencia=float(centro[12] - b[12, 1]), dentro=float(np.mean((centro[1:] >= b[1:, 0] - .005) & (centro[1:] <= b[1:, 2] + .005))))


def replica(d, banxico):
    r = {hasta: {i: dolar.traspaso(d, i, hasta, edicion, sorteos=0) for i in dolar.INDICES} for hasta, edicion in dolar.MUESTRAS.items()}
    como = {m: {i: parecido(x["centro"], banxico[m][i]) for i, x in v.items()} for m, v in r.items()}
    cumple = all(abs(v[i]["diferencia"]) <= CERCA for v in como.values() for i in ("general", "subyacente")) and all(x["dentro"] >= DENTRO for v in como.values() for x in v.values())
    return dict(cumple=cumple, muestras={m: {i: _curva(x) | como[m][i] for i, x in v.items()} for m, v in r.items()})


def rango(d, serie, n, desde, sin=()):
    """El cambio más chico y el más grande que hay en la muestra, en % contra `n` periodos antes, con su fecha."""
    x = {p: v for p, v in t.variacion(d[serie], n).items() if p >= desde and not (sin and sin[0] <= p <= sin[1])}
    return [[p, x[p]] for p in (min(x, key=x.get), max(x, key=x.get))]


def del_dolar(d, banxico):
    hasta, ultima = max(d["holgura"][dolar.ULTIMA]), dolar.ULTIMA
    indices = {i: dolar.traspaso(d, i, hasta, ultima) for i in dolar.INDICES}
    variantes = {}
    for i in ("general", "subyacente"):
        b, error, n, fuerza = dolar.otra_manera(d, i, hasta, ultima)
        variantes[i] = dict(hasta_2019=_al_ano(dolar.traspaso(d, i, "2019-12", None)), sin_cierre=_al_ano(dolar.traspaso(d, i, hasta, ultima, sin_cierre=True)),
                            constante=_al_ano(dolar.traspaso(d, i, hasta, ultima, constante=True)), otra_manera=dict(centro=b, banda=[b - 1.645 * error, b + 1.645 * error], n=n, fuerza=fuerza))
    return dict(desde="2007-01", hasta=hasta, empalme=indices["general"]["empalme"], indices={i: _curva(x) for i, x in indices.items()}, variantes=variantes, replica=replica(d, banxico), rango=rango(d, "dolar", 12, "2007-01"))


def todo(d, banxico):
    return dict(hecho=dt.date.today().isoformat(), dolar=del_dolar(d, banxico), eua=vecino.todo(d) | dict(rango=rango(d, "pib_eua", 4, "1996-Q4", vecino.PANDEMIA)), banxico=junta.todo(d), inversion=inversion.todo(d))


def main():
    d, banxico = (json.loads(r.read_text()) for r in (datos.SALIDA, datos.TRASPASO))
    r = _r(todo(d, banxico))
    (datos.SALIDA.parent / "efectos.json").write_text(json.dumps(r, ensure_ascii=False, separators=(",", ":")).replace('"eua":{"central"', '\n"eua":{"central"').replace('"banxico":{"central"', '\n"banxico":{"central"').replace('"inversion":{"central"', '\n"inversion":{"central"') + "\n")
    x = r["dolar"]
    print("sale lo mismo que a Banxico" if x["replica"]["cumple"] else "NO sale lo mismo que a Banxico")
    for i, c in x["indices"].items():
        print(f"dólar a {i}, 12 meses: {c['centro'][12]:.3f} ({c['banda'][0][12]:.3f} a {c['banda'][1][12]:.3f})")
    print(f"Estados Unidos: {r['eua']['central']['centro']:.2f}; Banxico por punto de subyacente: {r['banxico']['central']['inflacion']['un_ano']['centro']:.2f}; inversión a 12 meses por 10 puntos de incertidumbre: {r['inversion']['central']['centro'][12]:.2f}")


if __name__ == "__main__":
    main()
