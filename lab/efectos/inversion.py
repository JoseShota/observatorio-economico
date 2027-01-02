"""Cuánto frena la incertidumbre a la inversión, con el diseño que usó Banxico en 2020 y una medida que sí está publicada."""
import numpy as np

from app import transforma as t

from . import modelos as m

HORIZONTE, PUNTOS = 36, 10  # el efecto se reporta para un aumento de 10 puntos en la medida
REAPERTURA = ("2020-03", "2022-02")
CENTRAL = ("incertidumbre_politica", "incertidumbre_economica")


def medida(d, partes=CENTRAL):
    return {p: sum(d[k][p] for k in partes) for p in d[partes[0]]}


def freno(d, partes=CENTRAL, hasta=None, sorteos=m.SORTEOS):
    ps = m.periodos("2000-07", hasta or max(d["inversion"]))
    anual = lambda k: m.columna(t.variacion(d[k], 12), ps)
    inc = m.columna(medida(d, partes), ps)
    Y = np.column_stack([m.columna(d["fondos"], ps), inc, anual("dolar"), anual("igae"), anual("inversion"), m.columna(d["cetes"], ps)])
    fuera = np.array([REAPERTURA[0] <= p <= REAPERTURA[1] for p in ps])
    p, n, centro, sorteados = m.var(Y, np.empty((len(Y), 0)), HORIZONTE, 1, fuera, orden=True, sorteos=sorteos)
    r = PUNTOS * centro[:, 4]
    peor = int(np.argmin(r))
    banda = m.banda(PUNTOS * sorteados[:, :, 4]) if len(sorteados) else ()
    return dict(rezagos=p, meses=n, desde=ps[0], hasta=ps[-1], centro=[float(v) for v in r], banda=[[float(v) for v in b] for b in banda], peor=peor, desviacion=float(np.nanstd(inc)), maximo=float(np.nanmax(inc)))


def todo(d):
    corta = lambda x: {k: v for k, v in x.items() if k not in ("centro", "banda")} | dict(al_ano=dict(centro=x["centro"][12], banda=[b[12] for b in x["banda"]]))
    return dict(central=freno(d), variantes=dict(
        hasta_2019=corta(freno(d, hasta="2019-10")), con_cambiaria=corta(freno(d, CENTRAL + ("incertidumbre_cambiaria",))), mal_momento=corta(freno(d, ("mal_momento",)))))
