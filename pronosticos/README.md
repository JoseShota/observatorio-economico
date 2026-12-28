# Calificaciones

Este archivo lo escribe `python -m lab.califica`; no se edita a mano. Las reglas están en [lab/README.md](../lab/README.md) y los modelos propios, en [lab/inflacion/README.md](../lab/inflacion/README.md).

Datos hasta 2026-11. Fuentes: INPC de INEGI y encuesta de expectativas de Banco de México; los pronósticos propios y los errores son cálculo propio, en puntos porcentuales.

- **RECM**: raíz del error cuadrático medio. Castiga más los errores grandes. Menos es mejor.
- **EAM**: error absoluto medio, el tamaño típico del error.
- **Sesgo**: positivo si la inflación salió, en promedio, más alta que lo pronosticado.
- **Cobertura**: de cada cien datos, cuántos cayeron dentro de la banda de 80 %. Lo ideal es 80.
- **Frente a**: cuánto cambia la RECM respecto de ese rival. Con signo menos, se equivoca menos. Va en negritas si es difícil atribuir la diferencia al azar (p menor que 0.05).

## Inflación del mes en curso

### Antes de la primera quincena

| Muestra | Competidor | Meses | RECM | EAM | Sesgo | Cobertura | Frente a la regla simple |
|---|---|---:|---:|---:|---:|---:|---:|
| Desde 2005 | Promedio del mismo mes en los cinco años previos | 263 | 0.271 | 0.206 | -0.009 | 79 de 100 (203 meses) | — |
| Desde 2005 | Estacional | 263 | 0.236 | 0.177 | +0.001 | 78 de 100 (215 meses) | **−13 % (p < 0.001)** |
| Desde 2005 | Por componentes | 263 | 0.232 | 0.172 | -0.001 | 80 de 100 (215 meses) | **−15 % (p < 0.001)** |
| Desde 2005 | Promedio de los modelos propios | 263 | 0.231 | 0.172 | +0.000 | 79 de 100 (215 meses) | **−15 % (p < 0.001)** |
| Desde 2005, sin 2020 ni 2021 | Promedio del mismo mes en los cinco años previos | 239 | 0.257 | 0.195 | -0.019 | 82 de 100 (179 meses) | — |
| Desde 2005, sin 2020 ni 2021 | Estacional | 239 | 0.220 | 0.165 | -0.003 | 80 de 100 (191 meses) | **−14 % (p < 0.001)** |
| Desde 2005, sin 2020 ni 2021 | Por componentes | 239 | 0.211 | 0.158 | -0.005 | 83 de 100 (191 meses) | **−18 % (p < 0.001)** |
| Desde 2005, sin 2020 ni 2021 | Promedio de los modelos propios | 239 | 0.213 | 0.159 | -0.004 | 82 de 100 (191 meses) | **−17 % (p < 0.001)** |
| Desde 2020 | Promedio del mismo mes en los cinco años previos | 83 | 0.323 | 0.265 | +0.005 | 70 de 100 | — |
| Desde 2020 | Estacional | 83 | 0.271 | 0.222 | +0.027 | 67 de 100 | **−16 % (p = 0.02)** |
| Desde 2020 | Por componentes | 83 | 0.276 | 0.223 | +0.024 | 72 de 100 | **−14 % (p = 0.04)** |
| Desde 2020 | Promedio de los modelos propios | 83 | 0.272 | 0.221 | +0.025 | 70 de 100 | **−16 % (p = 0.02)** |

### Con la encuesta ya publicada

| Muestra | Competidor | Meses | RECM | EAM | Sesgo | Cobertura | Frente a la regla simple | Frente a la encuesta |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Desde 2005 | Encuesta de Banxico, mediana | 263 | 0.097 | 0.072 | -0.003 | 81 de 100 | **−64 % (p < 0.001)** | — |
| Desde 2005 | Promedio del mismo mes en los cinco años previos | 263 | 0.271 | 0.206 | -0.009 | 79 de 100 (203 meses) | — | — |
| Desde 2005 | Estacional | 263 | 0.096 | 0.064 | +0.004 | 80 de 100 (215 meses) | **−65 % (p < 0.001)** | −2 % (p = 0.83) |
| Desde 2005 | Por componentes | 263 | 0.094 | 0.061 | +0.000 | 77 de 100 (215 meses) | **−65 % (p < 0.001)** | −3 % (p = 0.71) |
| Desde 2005 | Promedio de los modelos propios | 263 | 0.093 | 0.061 | +0.002 | 78 de 100 (215 meses) | **−66 % (p < 0.001)** | −4 % (p = 0.64) |
| Desde 2005, sin 2020 ni 2021 | Encuesta de Banxico, mediana | 239 | 0.090 | 0.067 | -0.006 | 84 de 100 | **−65 % (p < 0.001)** | — |
| Desde 2005, sin 2020 ni 2021 | Promedio del mismo mes en los cinco años previos | 239 | 0.257 | 0.195 | -0.019 | 82 de 100 (179 meses) | — | — |
| Desde 2005, sin 2020 ni 2021 | Estacional | 239 | 0.084 | 0.059 | +0.004 | 82 de 100 (191 meses) | **−67 % (p < 0.001)** | −7 % (p = 0.40) |
| Desde 2005, sin 2020 ni 2021 | Por componentes | 239 | 0.082 | 0.056 | +0.001 | 79 de 100 (191 meses) | **−68 % (p < 0.001)** | −9 % (p = 0.27) |
| Desde 2005, sin 2020 ni 2021 | Promedio de los modelos propios | 239 | 0.081 | 0.056 | +0.002 | 80 de 100 (191 meses) | **−68 % (p < 0.001)** | −10 % (p = 0.23) |
| Desde 2020 | Encuesta de Banxico, mediana | 83 | 0.114 | 0.089 | +0.001 | 75 de 100 | **−65 % (p < 0.001)** | — |
| Desde 2020 | Promedio del mismo mes en los cinco años previos | 83 | 0.323 | 0.265 | +0.005 | 70 de 100 | — | — |
| Desde 2020 | Estacional | 83 | 0.125 | 0.080 | +0.007 | 75 de 100 | **−61 % (p < 0.001)** | +9 % (p = 0.45) |
| Desde 2020 | Por componentes | 83 | 0.122 | 0.075 | -0.003 | 75 de 100 | **−62 % (p < 0.001)** | +7 % (p = 0.64) |
| Desde 2020 | Promedio de los modelos propios | 83 | 0.123 | 0.076 | +0.002 | 75 de 100 | **−62 % (p < 0.001)** | +7 % (p = 0.58) |

### Sellados antes del dato

- Antes de la primera quincena: ninguno todavía.
- Con la encuesta ya publicada: 5, a la espera del dato.

## Inflación anual a 12 meses

### Antes de la primera quincena

| Muestra | Competidor | Meses | RECM | EAM | Sesgo | Cobertura | Frente a la regla simple |
|---|---|---:|---:|---:|---:|---:|---:|
| Desde 2005 | Sin cambio: la última inflación anual conocida | 263 | 1.658 | 1.299 | -0.042 | 77 de 100 (238 meses) | — |
| Desde 2005 | Estacional | 263 | 1.400 | 1.047 | +0.057 | 72 de 100 (191 meses) | −16 % (p = 0.18) |
| Desde 2005 | Por componentes | 263 | 1.392 | 1.073 | -0.038 | 74 de 100 (191 meses) | −16 % (p = 0.15) |
| Desde 2005 | Promedio de los modelos propios | 263 | 1.393 | 1.056 | +0.009 | 73 de 100 (191 meses) | −16 % (p = 0.16) |
| Desde 2005, sin 2020 ni 2021 | Sin cambio: la última inflación anual conocida | 239 | 1.626 | 1.270 | -0.142 | 79 de 100 (214 meses) | — |
| Desde 2005, sin 2020 ni 2021 | Estacional | 239 | 1.377 | 1.026 | +0.002 | 74 de 100 (167 meses) | −15 % (p = 0.25) |
| Desde 2005, sin 2020 ni 2021 | Por componentes | 239 | 1.373 | 1.054 | -0.092 | 76 de 100 (167 meses) | −16 % (p = 0.23) |
| Desde 2005, sin 2020 ni 2021 | Promedio de los modelos propios | 239 | 1.372 | 1.036 | -0.045 | 75 de 100 (167 meses) | −16 % (p = 0.24) |
| Desde 2020 | Sin cambio: la última inflación anual conocida | 83 | 2.019 | 1.579 | +0.007 | 65 de 100 | — |
| Desde 2020 | Estacional | 83 | 1.909 | 1.398 | +0.626 | 69 de 100 | −5 % (p = 0.81) |
| Desde 2020 | Por componentes | 83 | 1.843 | 1.364 | +0.539 | 69 de 100 | −9 % (p = 0.68) |
| Desde 2020 | Promedio de los modelos propios | 83 | 1.874 | 1.376 | +0.582 | 69 de 100 | −7 % (p = 0.74) |

### Con la encuesta ya publicada

| Muestra | Competidor | Meses | RECM | EAM | Sesgo | Cobertura | Frente a la regla simple | Frente a la encuesta |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Desde 2005 | Encuesta de Banxico, mediana | 263 | 1.461 | 1.005 | +0.501 | 75 de 100 (239 meses) | −12 % (p = 0.40) | — |
| Desde 2005 | Sin cambio: la última inflación anual conocida | 263 | 1.658 | 1.299 | -0.042 | 77 de 100 (238 meses) | — | — |
| Desde 2005 | Estacional | 263 | 1.388 | 1.037 | +0.057 | 72 de 100 (191 meses) | −16 % (p = 0.16) | −5 % (p = 0.50) |
| Desde 2005 | Por componentes | 263 | 1.378 | 1.059 | -0.030 | 73 de 100 (191 meses) | −17 % (p = 0.12) | −6 % (p = 0.54) |
| Desde 2005 | Promedio de los modelos propios | 263 | 1.380 | 1.044 | +0.013 | 71 de 100 (191 meses) | −17 % (p = 0.14) | −6 % (p = 0.51) |
| Desde 2005, sin 2020 ni 2021 | Encuesta de Banxico, mediana | 239 | 1.428 | 0.968 | +0.469 | 78 de 100 (215 meses) | −12 % (p = 0.45) | — |
| Desde 2005, sin 2020 ni 2021 | Sin cambio: la última inflación anual conocida | 239 | 1.626 | 1.270 | -0.142 | 79 de 100 (214 meses) | — | — |
| Desde 2005, sin 2020 ni 2021 | Estacional | 239 | 1.364 | 1.016 | +0.001 | 74 de 100 (167 meses) | −16 % (p = 0.23) | −4 % (p = 0.57) |
| Desde 2005, sin 2020 ni 2021 | Por componentes | 239 | 1.356 | 1.039 | -0.085 | 75 de 100 (167 meses) | −17 % (p = 0.19) | −5 % (p = 0.60) |
| Desde 2005, sin 2020 ni 2021 | Promedio de los modelos propios | 239 | 1.357 | 1.024 | -0.042 | 73 de 100 (167 meses) | −17 % (p = 0.20) | −5 % (p = 0.57) |
| Desde 2020 | Encuesta de Banxico, mediana | 83 | 2.039 | 1.342 | +0.986 | 67 de 100 | +1 % (p = 0.97) | — |
| Desde 2020 | Sin cambio: la última inflación anual conocida | 83 | 2.019 | 1.579 | +0.007 | 65 de 100 | — | — |
| Desde 2020 | Estacional | 83 | 1.893 | 1.382 | +0.620 | 69 de 100 | −6 % (p = 0.78) | −7 % (p = 0.51) |
| Desde 2020 | Por componentes | 83 | 1.825 | 1.344 | +0.546 | 70 de 100 | −10 % (p = 0.64) | −10 % (p = 0.42) |
| Desde 2020 | Promedio de los modelos propios | 83 | 1.857 | 1.359 | +0.583 | 69 de 100 | −8 % (p = 0.71) | −9 % (p = 0.46) |

### Sellados antes del dato

- Antes de la primera quincena: ninguno todavía.
- Con la encuesta ya publicada: 5, a la espera del dato.
