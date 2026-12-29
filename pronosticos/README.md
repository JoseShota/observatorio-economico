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
| Desde 2005 | Factores | 263 | 0.234 | 0.175 | +0.002 | 79 de 100 (215 meses) | **−14 % (p < 0.001)** |
| Desde 2005 | Promedio de los modelos propios | 263 | 0.232 | 0.173 | +0.001 | 79 de 100 (215 meses) | **−15 % (p < 0.001)** |
| Desde 2005, sin 2020 ni 2021 | Promedio del mismo mes en los cinco años previos | 239 | 0.257 | 0.195 | -0.019 | 82 de 100 (179 meses) | — |
| Desde 2005, sin 2020 ni 2021 | Estacional | 239 | 0.220 | 0.165 | -0.003 | 80 de 100 (191 meses) | **−14 % (p < 0.001)** |
| Desde 2005, sin 2020 ni 2021 | Por componentes | 239 | 0.211 | 0.158 | -0.005 | 83 de 100 (191 meses) | **−18 % (p < 0.001)** |
| Desde 2005, sin 2020 ni 2021 | Factores | 239 | 0.218 | 0.163 | -0.002 | 82 de 100 (191 meses) | **−15 % (p < 0.001)** |
| Desde 2005, sin 2020 ni 2021 | Promedio de los modelos propios | 239 | 0.214 | 0.160 | -0.003 | 81 de 100 (191 meses) | **−17 % (p < 0.001)** |
| Desde 2020 | Promedio del mismo mes en los cinco años previos | 83 | 0.323 | 0.265 | +0.005 | 70 de 100 | — |
| Desde 2020 | Estacional | 83 | 0.271 | 0.222 | +0.027 | 67 de 100 | **−16 % (p = 0.02)** |
| Desde 2020 | Por componentes | 83 | 0.276 | 0.223 | +0.024 | 72 de 100 | **−14 % (p = 0.04)** |
| Desde 2020 | Factores | 83 | 0.265 | 0.214 | +0.026 | 71 de 100 | **−18 % (p = 0.01)** |
| Desde 2020 | Promedio de los modelos propios | 83 | 0.269 | 0.218 | +0.026 | 69 de 100 | **−16 % (p = 0.02)** |

### Con la encuesta ya publicada

| Muestra | Competidor | Meses | RECM | EAM | Sesgo | Cobertura | Frente a la regla simple | Frente a la encuesta |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Desde 2005 | Encuesta de Banxico, mediana | 263 | 0.097 | 0.072 | -0.003 | 81 de 100 | **−64 % (p < 0.001)** | — |
| Desde 2005 | Promedio del mismo mes en los cinco años previos | 263 | 0.271 | 0.206 | -0.009 | 79 de 100 (203 meses) | — | — |
| Desde 2005 | Estacional | 263 | 0.096 | 0.064 | +0.004 | 80 de 100 (215 meses) | **−65 % (p < 0.001)** | −2 % (p = 0.83) |
| Desde 2005 | Por componentes | 263 | 0.094 | 0.061 | +0.000 | 77 de 100 (215 meses) | **−65 % (p < 0.001)** | −3 % (p = 0.71) |
| Desde 2005 | Factores | 263 | 0.095 | 0.064 | +0.005 | 80 de 100 (215 meses) | **−65 % (p < 0.001)** | −2 % (p = 0.76) |
| Desde 2005 | Promedio de los modelos propios | 263 | 0.094 | 0.062 | +0.003 | 79 de 100 (215 meses) | **−65 % (p < 0.001)** | −4 % (p = 0.64) |
| Desde 2005, sin 2020 ni 2021 | Encuesta de Banxico, mediana | 239 | 0.090 | 0.067 | -0.006 | 84 de 100 | **−65 % (p < 0.001)** | — |
| Desde 2005, sin 2020 ni 2021 | Promedio del mismo mes en los cinco años previos | 239 | 0.257 | 0.195 | -0.019 | 82 de 100 (179 meses) | — | — |
| Desde 2005, sin 2020 ni 2021 | Estacional | 239 | 0.084 | 0.059 | +0.004 | 82 de 100 (191 meses) | **−67 % (p < 0.001)** | −7 % (p = 0.40) |
| Desde 2005, sin 2020 ni 2021 | Por componentes | 239 | 0.082 | 0.056 | +0.001 | 79 de 100 (191 meses) | **−68 % (p < 0.001)** | −9 % (p = 0.27) |
| Desde 2005, sin 2020 ni 2021 | Factores | 239 | 0.083 | 0.059 | +0.005 | 82 de 100 (191 meses) | **−68 % (p < 0.001)** | −8 % (p = 0.28) |
| Desde 2005, sin 2020 ni 2021 | Promedio de los modelos propios | 239 | 0.081 | 0.057 | +0.003 | 81 de 100 (191 meses) | **−68 % (p < 0.001)** | −10 % (p = 0.22) |
| Desde 2020 | Encuesta de Banxico, mediana | 83 | 0.114 | 0.089 | +0.001 | 75 de 100 | **−65 % (p < 0.001)** | — |
| Desde 2020 | Promedio del mismo mes en los cinco años previos | 83 | 0.323 | 0.265 | +0.005 | 70 de 100 | — | — |
| Desde 2020 | Estacional | 83 | 0.125 | 0.080 | +0.007 | 75 de 100 | **−61 % (p < 0.001)** | +9 % (p = 0.45) |
| Desde 2020 | Por componentes | 83 | 0.122 | 0.075 | -0.003 | 75 de 100 | **−62 % (p < 0.001)** | +7 % (p = 0.64) |
| Desde 2020 | Factores | 83 | 0.123 | 0.080 | +0.011 | 75 de 100 | **−62 % (p < 0.001)** | +8 % (p = 0.53) |
| Desde 2020 | Promedio de los modelos propios | 83 | 0.122 | 0.077 | +0.005 | 75 de 100 | **−62 % (p < 0.001)** | +7 % (p = 0.58) |

### Sellados antes del dato

- Antes de la primera quincena: ninguno todavía.
- Con la encuesta ya publicada: 6, a la espera del dato.

## Inflación del mes siguiente

### Antes de la primera quincena

| Muestra | Competidor | Meses | RECM | EAM | Sesgo | Cobertura | Frente a la regla simple |
|---|---|---:|---:|---:|---:|---:|---:|
| Desde 2005 | Promedio del mismo mes en los cinco años previos | 263 | 0.271 | 0.206 | -0.009 | 79 de 100 (202 meses) | — |
| Desde 2005 | Estacional | 263 | 0.270 | 0.205 | +0.001 | 77 de 100 (213 meses) | −1 % (p = 0.75) |
| Desde 2005 | Por componentes | 263 | 0.261 | 0.199 | -0.006 | 77 de 100 (213 meses) | −4 % (p = 0.09) |
| Desde 2005 | Factores | 263 | 0.269 | 0.205 | +0.001 | 78 de 100 (213 meses) | −1 % (p = 0.76) |
| Desde 2005 | Promedio de los modelos propios | 263 | 0.265 | 0.202 | -0.001 | 78 de 100 (213 meses) | −2 % (p = 0.26) |
| Desde 2005, sin 2020 ni 2021 | Promedio del mismo mes en los cinco años previos | 239 | 0.257 | 0.195 | -0.019 | 81 de 100 (178 meses) | — |
| Desde 2005, sin 2020 ni 2021 | Estacional | 239 | 0.252 | 0.191 | -0.009 | 81 de 100 (189 meses) | −2 % (p = 0.49) |
| Desde 2005, sin 2020 ni 2021 | Por componentes | 239 | 0.243 | 0.185 | -0.016 | 81 de 100 (189 meses) | **−5 % (p = 0.04)** |
| Desde 2005, sin 2020 ni 2021 | Factores | 239 | 0.253 | 0.192 | -0.009 | 81 de 100 (189 meses) | −2 % (p = 0.60) |
| Desde 2005, sin 2020 ni 2021 | Promedio de los modelos propios | 239 | 0.247 | 0.188 | -0.011 | 83 de 100 (189 meses) | −4 % (p = 0.15) |
| Desde 2020 | Promedio del mismo mes en los cinco años previos | 83 | 0.323 | 0.265 | +0.005 | 70 de 100 | — |
| Desde 2020 | Estacional | 83 | 0.328 | 0.264 | +0.046 | 64 de 100 | +2 % (p = 0.63) |
| Desde 2020 | Por componentes | 83 | 0.317 | 0.256 | +0.036 | 67 de 100 | −2 % (p = 0.61) |
| Desde 2020 | Factores | 83 | 0.318 | 0.258 | +0.039 | 67 de 100 | −1 % (p = 0.72) |
| Desde 2020 | Promedio de los modelos propios | 83 | 0.319 | 0.258 | +0.040 | 67 de 100 | −1 % (p = 0.73) |

### Con la encuesta ya publicada

| Muestra | Competidor | Meses | RECM | EAM | Sesgo | Cobertura | Frente a la regla simple | Frente a la encuesta |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Desde 2005 | Encuesta de Banxico, mediana | 263 | 0.251 | 0.192 | +0.012 | 82 de 100 (260 meses) | **−8 % (p = 0.02)** | — |
| Desde 2005 | Promedio del mismo mes en los cinco años previos | 263 | 0.271 | 0.206 | -0.009 | 79 de 100 (202 meses) | — | — |
| Desde 2005 | Estacional | 263 | 0.264 | 0.200 | +0.001 | 79 de 100 (213 meses) | −3 % (p = 0.23) | +5 % (p = 0.05) |
| Desde 2005 | Por componentes | 263 | 0.255 | 0.192 | -0.004 | 77 de 100 (213 meses) | **−6 % (p = 0.006)** | +2 % (p = 0.57) |
| Desde 2005 | Factores | 263 | 0.265 | 0.200 | -0.002 | 78 de 100 (213 meses) | −2 % (p = 0.42) | **+6 % (p = 0.04)** |
| Desde 2005 | Promedio de los modelos propios | 263 | 0.259 | 0.195 | -0.002 | 79 de 100 (213 meses) | **−4 % (p = 0.04)** | +3 % (p = 0.19) |
| Desde 2005, sin 2020 ni 2021 | Encuesta de Banxico, mediana | 239 | 0.228 | 0.175 | -0.003 | 86 de 100 (236 meses) | **−11 % (p = 0.004)** | — |
| Desde 2005, sin 2020 ni 2021 | Promedio del mismo mes en los cinco años previos | 239 | 0.257 | 0.195 | -0.019 | 81 de 100 (178 meses) | — | — |
| Desde 2005, sin 2020 ni 2021 | Estacional | 239 | 0.247 | 0.187 | -0.009 | 83 de 100 (189 meses) | −4 % (p = 0.14) | **+8 % (p = 0.01)** |
| Desde 2005, sin 2020 ni 2021 | Por componentes | 239 | 0.236 | 0.179 | -0.014 | 81 de 100 (189 meses) | **−8 % (p = 0.002)** | +4 % (p = 0.25) |
| Desde 2005, sin 2020 ni 2021 | Factores | 239 | 0.248 | 0.187 | -0.010 | 80 de 100 (189 meses) | −3 % (p = 0.27) | **+9 % (p = 0.003)** |
| Desde 2005, sin 2020 ni 2021 | Promedio de los modelos propios | 239 | 0.241 | 0.182 | -0.011 | 82 de 100 (189 meses) | **−6 % (p = 0.02)** | **+6 % (p = 0.04)** |
| Desde 2020 | Encuesta de Banxico, mediana | 83 | 0.307 | 0.248 | +0.056 | 71 de 100 | −5 % (p = 0.37) | — |
| Desde 2020 | Promedio del mismo mes en los cinco años previos | 83 | 0.323 | 0.265 | +0.005 | 70 de 100 | — | — |
| Desde 2020 | Estacional | 83 | 0.318 | 0.254 | +0.043 | 69 de 100 | −1 % (p = 0.68) | +3 % (p = 0.44) |
| Desde 2020 | Por componentes | 83 | 0.307 | 0.247 | +0.036 | 67 de 100 | −5 % (p = 0.16) | 0 % (p = 0.97) |
| Desde 2020 | Factores | 83 | 0.309 | 0.247 | +0.034 | 72 de 100 | −4 % (p = 0.40) | +1 % (p = 0.88) |
| Desde 2020 | Promedio de los modelos propios | 83 | 0.309 | 0.248 | +0.038 | 70 de 100 | −4 % (p = 0.24) | 0 % (p = 0.92) |

### Sellados antes del dato

- Antes de la primera quincena: ninguno todavía.
- Con la encuesta ya publicada: 6, a la espera del dato.

## Inflación anual a 12 meses

### Antes de la primera quincena

| Muestra | Competidor | Meses | RECM | EAM | Sesgo | Cobertura | Frente a la regla simple |
|---|---|---:|---:|---:|---:|---:|---:|
| Desde 2005 | Sin cambio: la última inflación anual conocida | 263 | 1.658 | 1.299 | -0.042 | 77 de 100 (238 meses) | — |
| Desde 2005 | Estacional | 263 | 1.400 | 1.047 | +0.057 | 72 de 100 (191 meses) | −16 % (p = 0.18) |
| Desde 2005 | Por componentes | 263 | 1.392 | 1.073 | -0.038 | 74 de 100 (191 meses) | −16 % (p = 0.15) |
| Desde 2005 | Factores | 263 | 1.414 | 1.071 | +0.043 | 73 de 100 (191 meses) | −15 % (p = 0.17) |
| Desde 2005 | Bosque aleatorio | 263 | 1.303 | 1.012 | +0.187 | 77 de 100 (191 meses) | **−21 % (p = 0.01)** |
| Desde 2005 | VAR bayesiano | 263 | 1.822 | 1.352 | -0.133 | 74 de 100 (191 meses) | +10 % (p = 0.34) |
| Desde 2005 | Promedio de los modelos propios | 263 | 1.359 | 1.035 | +0.023 | 75 de 100 (191 meses) | −18 % (p = 0.06) |
| Desde 2005, sin 2020 ni 2021 | Sin cambio: la última inflación anual conocida | 239 | 1.626 | 1.270 | -0.142 | 79 de 100 (214 meses) | — |
| Desde 2005, sin 2020 ni 2021 | Estacional | 239 | 1.377 | 1.026 | +0.002 | 74 de 100 (167 meses) | −15 % (p = 0.25) |
| Desde 2005, sin 2020 ni 2021 | Por componentes | 239 | 1.373 | 1.054 | -0.092 | 76 de 100 (167 meses) | −16 % (p = 0.23) |
| Desde 2005, sin 2020 ni 2021 | Factores | 239 | 1.396 | 1.056 | -0.014 | 75 de 100 (167 meses) | −14 % (p = 0.25) |
| Desde 2005, sin 2020 ni 2021 | Bosque aleatorio | 239 | 1.282 | 0.981 | +0.198 | 79 de 100 (167 meses) | **−21 % (p = 0.02)** |
| Desde 2005, sin 2020 ni 2021 | VAR bayesiano | 239 | 1.766 | 1.303 | -0.236 | 78 de 100 (167 meses) | +9 % (p = 0.46) |
| Desde 2005, sin 2020 ni 2021 | Promedio de los modelos propios | 239 | 1.321 | 1.002 | -0.028 | 78 de 100 (167 meses) | −19 % (p = 0.09) |
| Desde 2020 | Sin cambio: la última inflación anual conocida | 83 | 2.019 | 1.579 | +0.007 | 65 de 100 | — |
| Desde 2020 | Estacional | 83 | 1.909 | 1.398 | +0.626 | 69 de 100 | −5 % (p = 0.81) |
| Desde 2020 | Por componentes | 83 | 1.843 | 1.364 | +0.539 | 69 de 100 | −9 % (p = 0.68) |
| Desde 2020 | Factores | 83 | 1.921 | 1.461 | +0.484 | 67 de 100 | −5 % (p = 0.81) |
| Desde 2020 | Bosque aleatorio | 83 | 1.540 | 1.197 | +0.708 | 71 de 100 | −24 % (p = 0.10) |
| Desde 2020 | VAR bayesiano | 83 | 2.598 | 2.090 | -0.408 | 59 de 100 | **+29 % (p = 0.02)** |
| Desde 2020 | Promedio de los modelos propios | 83 | 1.783 | 1.379 | +0.390 | 69 de 100 | −12 % (p = 0.52) |

### Con la encuesta ya publicada

| Muestra | Competidor | Meses | RECM | EAM | Sesgo | Cobertura | Frente a la regla simple | Frente a la encuesta |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Desde 2005 | Encuesta de Banxico, mediana | 263 | 1.461 | 1.005 | +0.501 | 75 de 100 (239 meses) | −12 % (p = 0.40) | — |
| Desde 2005 | Sin cambio: la última inflación anual conocida | 263 | 1.658 | 1.299 | -0.042 | 77 de 100 (238 meses) | — | — |
| Desde 2005 | Estacional | 263 | 1.388 | 1.037 | +0.057 | 72 de 100 (191 meses) | −16 % (p = 0.16) | −5 % (p = 0.50) |
| Desde 2005 | Por componentes | 263 | 1.378 | 1.059 | -0.030 | 73 de 100 (191 meses) | −17 % (p = 0.12) | −6 % (p = 0.54) |
| Desde 2005 | Factores | 263 | 1.408 | 1.072 | +0.035 | 72 de 100 (191 meses) | −15 % (p = 0.15) | −4 % (p = 0.65) |
| Desde 2005 | Bosque aleatorio | 263 | 1.300 | 1.002 | +0.191 | 76 de 100 (191 meses) | **−22 % (p = 0.01)** | −11 % (p = 0.47) |
| Desde 2005 | VAR bayesiano | 263 | 1.766 | 1.302 | -0.118 | 73 de 100 (191 meses) | +7 % (p = 0.49) | +21 % (p = 0.19) |
| Desde 2005 | Promedio de los modelos propios | 263 | 1.341 | 1.018 | +0.027 | 76 de 100 (191 meses) | **−19 % (p = 0.05)** | −8 % (p = 0.44) |
| Desde 2005, sin 2020 ni 2021 | Encuesta de Banxico, mediana | 239 | 1.428 | 0.968 | +0.469 | 78 de 100 (215 meses) | −12 % (p = 0.45) | — |
| Desde 2005, sin 2020 ni 2021 | Sin cambio: la última inflación anual conocida | 239 | 1.626 | 1.270 | -0.142 | 79 de 100 (214 meses) | — | — |
| Desde 2005, sin 2020 ni 2021 | Estacional | 239 | 1.364 | 1.016 | +0.001 | 74 de 100 (167 meses) | −16 % (p = 0.23) | −4 % (p = 0.57) |
| Desde 2005, sin 2020 ni 2021 | Por componentes | 239 | 1.356 | 1.039 | -0.085 | 75 de 100 (167 meses) | −17 % (p = 0.19) | −5 % (p = 0.60) |
| Desde 2005, sin 2020 ni 2021 | Factores | 239 | 1.385 | 1.056 | -0.023 | 74 de 100 (167 meses) | −15 % (p = 0.22) | −3 % (p = 0.73) |
| Desde 2005, sin 2020 ni 2021 | Bosque aleatorio | 239 | 1.277 | 0.970 | +0.202 | 78 de 100 (167 meses) | **−21 % (p = 0.02)** | −11 % (p = 0.50) |
| Desde 2005, sin 2020 ni 2021 | VAR bayesiano | 239 | 1.694 | 1.247 | -0.233 | 75 de 100 (167 meses) | +4 % (p = 0.69) | +19 % (p = 0.36) |
| Desde 2005, sin 2020 ni 2021 | Promedio de los modelos propios | 239 | 1.298 | 0.985 | -0.028 | 79 de 100 (167 meses) | −20 % (p = 0.07) | −9 % (p = 0.45) |
| Desde 2020 | Encuesta de Banxico, mediana | 83 | 2.039 | 1.342 | +0.986 | 67 de 100 | +1 % (p = 0.97) | — |
| Desde 2020 | Sin cambio: la última inflación anual conocida | 83 | 2.019 | 1.579 | +0.007 | 65 de 100 | — | — |
| Desde 2020 | Estacional | 83 | 1.893 | 1.382 | +0.620 | 69 de 100 | −6 % (p = 0.78) | −7 % (p = 0.51) |
| Desde 2020 | Por componentes | 83 | 1.825 | 1.344 | +0.546 | 70 de 100 | −10 % (p = 0.64) | −10 % (p = 0.42) |
| Desde 2020 | Factores | 83 | 1.902 | 1.450 | +0.494 | 67 de 100 | −6 % (p = 0.77) | −7 % (p = 0.59) |
| Desde 2020 | Bosque aleatorio | 83 | 1.572 | 1.223 | +0.739 | 71 de 100 | −22 % (p = 0.13) | −23 % (p = 0.38) |
| Desde 2020 | VAR bayesiano | 83 | 2.519 | 2.003 | -0.339 | 63 de 100 | **+25 % (p = 0.01)** | +24 % (p = 0.38) |
| Desde 2020 | Promedio de los modelos propios | 83 | 1.763 | 1.352 | +0.412 | 70 de 100 | −13 % (p = 0.48) | −14 % (p = 0.44) |

### Sellados antes del dato

- Antes de la primera quincena: ninguno todavía.
- Con la encuesta ya publicada: 8, a la espera del dato.
