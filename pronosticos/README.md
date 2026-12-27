# Calificaciones

Este archivo lo escribe `python -m lab.califica`; no se edita a mano. Las reglas están en [lab/README.md](../lab/README.md).

Datos hasta 2026-11. Fuentes: INPC de INEGI y encuesta de expectativas de Banco de México; los errores son cálculo propio, en puntos porcentuales.

- **RECM**: raíz del error cuadrático medio. Castiga más los errores grandes. Menos es mejor.
- **EAM**: error absoluto medio, el tamaño típico del error.
- **Sesgo**: positivo si la inflación salió, en promedio, más alta que lo pronosticado.
- **Cobertura**: de cada cien datos, cuántos cayeron dentro de la banda de 80 %. Lo ideal es 80.

## Inflación del mes en curso

| Muestra | Competidor | Meses | RECM | EAM | Sesgo | Cobertura |
|---|---|---:|---:|---:|---:|---:|
| Desde 2005 | Encuesta de Banxico, mediana | 263 | 0.097 | 0.072 | -0.003 | 81 de 100 |
| Desde 2005 | Promedio del mismo mes en los cinco años previos | 263 | 0.271 | 0.206 | -0.009 | 79 de 100 (203 meses) |
| Desde 2005, sin 2020 ni 2021 | Encuesta de Banxico, mediana | 239 | 0.090 | 0.067 | -0.006 | 84 de 100 |
| Desde 2005, sin 2020 ni 2021 | Promedio del mismo mes en los cinco años previos | 239 | 0.257 | 0.195 | -0.019 | 82 de 100 (179 meses) |
| Desde 2020 | Encuesta de Banxico, mediana | 83 | 0.114 | 0.089 | +0.001 | 75 de 100 |
| Desde 2020 | Promedio del mismo mes en los cinco años previos | 83 | 0.323 | 0.265 | +0.005 | 70 de 100 |

- Desde 2005: se equivoca menos «Encuesta de Banxico, mediana», y es difícil atribuirlo al azar (p < 0.001).
- Desde 2005, sin 2020 ni 2021: se equivoca menos «Encuesta de Banxico, mediana», y es difícil atribuirlo al azar (p < 0.001).
- Desde 2020: se equivoca menos «Encuesta de Banxico, mediana», y es difícil atribuirlo al azar (p < 0.001).

Sellados antes del dato: 0. Todavía ninguno tiene su dato.

## Inflación anual a 12 meses

| Muestra | Competidor | Meses | RECM | EAM | Sesgo | Cobertura |
|---|---|---:|---:|---:|---:|---:|
| Desde 2005 | Encuesta de Banxico, mediana | 263 | 1.461 | 1.005 | +0.501 | 75 de 100 (239 meses) |
| Desde 2005 | Sin cambio: la última inflación anual conocida | 263 | 1.658 | 1.299 | -0.042 | 77 de 100 (238 meses) |
| Desde 2005, sin 2020 ni 2021 | Encuesta de Banxico, mediana | 239 | 1.428 | 0.968 | +0.469 | 78 de 100 (215 meses) |
| Desde 2005, sin 2020 ni 2021 | Sin cambio: la última inflación anual conocida | 239 | 1.626 | 1.270 | -0.142 | 79 de 100 (214 meses) |
| Desde 2020 | Encuesta de Banxico, mediana | 83 | 2.039 | 1.342 | +0.986 | 67 de 100 |
| Desde 2020 | Sin cambio: la última inflación anual conocida | 83 | 2.019 | 1.579 | +0.007 | 65 de 100 |

- Desde 2005: el menor error es de «Encuesta de Banxico, mediana», pero la diferencia puede ser azar (p = 0.40).
- Desde 2005, sin 2020 ni 2021: el menor error es de «Encuesta de Banxico, mediana», pero la diferencia puede ser azar (p = 0.45).
- Desde 2020: el menor error es de «Sin cambio», pero la diferencia puede ser azar (p = 0.97).

Sellados antes del dato: 0. Todavía ninguno tiene su dato.
