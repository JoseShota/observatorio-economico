# El dólar, Banxico, el PIB y el IGAE

Este archivo lo escribe `python -m lab.variables.motor`; no se edita a mano. Las reglas y la ficha de cada modelo están en [lab/variables/README.md](../lab/variables/README.md).

- **RECM**: raíz del error cuadrático medio, en % para el dólar y en puntos para el PIB y el IGAE. Menos es mejor.
- **RPS**: la calificación de las probabilidades, de 0 a 1. Menos es mejor.
- **Sesgo**: positivo si el dato salió, en promedio, más alto que lo pronosticado.
- **Cobertura**: de cada cien datos, cuántos cayeron en la banda de 80 %. Lo ideal es 80.
- **Frente a**: cuánto cambia el error respecto de ese rival. Va en negritas si es difícil atribuir la diferencia al azar (p menor que 0.05).

Cálculo propio con datos de Banco de México, INEGI, la Reserva Federal y la OCDE.

## El dólar del mes siguiente

### Al terminar el mes, con la encuesta publicada

| Muestra | Competidor | Casos | RECM | Sesgo | Cobertura | Frente a la regla simple | Frente a la encuesta |
|---|---|---:|---:|---:|---:|---:|---:|
| Desde 2008 | Promedio de los modelos propios | 227 | 2.361 | -0.034 | 80 de 100 | 0 % (p = 0.62) | **−25 % (p < 0.001)** |
| Desde 2008 | Encuesta de Banxico, mediana | 227 | 3.130 | -0.027 | 79 de 100 | **+32 % (p < 0.001)** | — |
| Desde 2008 | Sin cambio: el último FIX | 227 | 2.364 | +0.017 | 78 de 100 | — | — |
| Desde 2008 | Paridad de tasas | 227 | 2.371 | -0.167 | 80 de 100 | 0 % (p = 0.61) | **−24 % (p < 0.001)** |
| Desde 2008 | Poder de compra | 227 | 2.361 | +0.100 | 80 de 100 | 0 % (p = 0.76) | **−25 % (p < 0.001)** |
| Desde 2008, sin 2020 ni 2021 | Promedio de los modelos propios | 203 | 2.259 | -0.026 | 78 de 100 | 0 % (p = 0.81) | **−24 % (p < 0.001)** |
| Desde 2008, sin 2020 ni 2021 | Encuesta de Banxico, mediana | 203 | 2.976 | +0.010 | 78 de 100 | **+32 % (p < 0.001)** | — |
| Desde 2008, sin 2020 ni 2021 | Sin cambio: el último FIX | 203 | 2.260 | +0.031 | 77 de 100 | — | — |
| Desde 2008, sin 2020 ni 2021 | Paridad de tasas | 203 | 2.268 | -0.153 | 79 de 100 | 0 % (p = 0.60) | **−24 % (p < 0.001)** |
| Desde 2008, sin 2020 ni 2021 | Poder de compra | 203 | 2.258 | +0.101 | 78 de 100 | 0 % (p = 0.85) | **−24 % (p < 0.001)** |
| Desde 2020 | Promedio de los modelos propios | 83 | 2.262 | -0.205 | 84 de 100 | 0 % (p = 0.85) | **−30 % (p = 0.003)** |
| Desde 2020 | Encuesta de Banxico, mediana | 83 | 3.231 | -0.913 | 77 de 100 | **+43 % (p = 0.003)** | — |
| Desde 2020 | Sin cambio: el último FIX | 83 | 2.264 | -0.141 | 84 de 100 | — | — |
| Desde 2020 | Paridad de tasas | 83 | 2.279 | -0.329 | 86 de 100 | +1 % (p = 0.50) | **−29 % (p = 0.005)** |
| Desde 2020 | Poder de compra | 83 | 2.254 | -0.080 | 86 de 100 | 0 % (p = 0.57) | **−30 % (p = 0.002)** |

### Sellados antes del dato

- Al terminar el mes, con la encuesta publicada: ninguno todavía.

## El dólar a 12 meses

### Al terminar el mes, con la encuesta publicada

| Muestra | Competidor | Casos | RECM | Sesgo | Cobertura | Frente a la regla simple | Frente a la encuesta |
|---|---|---:|---:|---:|---:|---:|---:|
| Desde 2008 | Promedio de los modelos propios | 226 | 10.785 | +0.970 | 73 de 100 | −3 % (p = 0.29) | −6 % (p = 0.34) |
| Desde 2008 | Encuesta de Banxico, mediana | 226 | 11.478 | +1.273 | 73 de 100 | +3 % (p = 0.73) | — |
| Desde 2008 | Sin cambio: el último FIX | 226 | 11.167 | +2.237 | 73 de 100 | — | — |
| Desde 2008 | Paridad de tasas | 226 | 11.394 | -1.966 | 72 de 100 | +2 % (p = 0.78) | −1 % (p = 0.93) |
| Desde 2008 | Poder de compra | 226 | 11.146 | +4.015 | 74 de 100 | 0 % (p = 0.97) | −3 % (p = 0.69) |
| Desde 2008, sin 2020 ni 2021 | Promedio de los modelos propios | 202 | 10.787 | +0.875 | 72 de 100 | −3 % (p = 0.39) | −7 % (p = 0.28) |
| Desde 2008, sin 2020 ni 2021 | Encuesta de Banxico, mediana | 202 | 11.638 | +1.389 | 70 de 100 | +4 % (p = 0.61) | — |
| Desde 2008, sin 2020 ni 2021 | Sin cambio: el último FIX | 202 | 11.140 | +2.242 | 73 de 100 | — | — |
| Desde 2008, sin 2020 ni 2021 | Paridad de tasas | 202 | 11.403 | -1.883 | 73 de 100 | +2 % (p = 0.77) | −2 % (p = 0.83) |
| Desde 2008, sin 2020 ni 2021 | Poder de compra | 202 | 11.028 | +3.728 | 73 de 100 | −1 % (p = 0.85) | −5 % (p = 0.48) |
| Desde 2020 | Promedio de los modelos propios | 83 | 10.760 | -2.807 | 80 de 100 | 0 % (p = 0.94) | −6 % (p = 0.56) |
| Desde 2020 | Encuesta de Banxico, mediana | 83 | 11.491 | -5.271 | 78 de 100 | +6 % (p = 0.71) | — |
| Desde 2020 | Sin cambio: el último FIX | 83 | 10.812 | -1.380 | 80 de 100 | — | — |
| Desde 2020 | Paridad de tasas | 83 | 12.282 | -6.066 | 66 de 100 | +14 % (p = 0.33) | +7 % (p = 0.18) |
| Desde 2020 | Poder de compra | 83 | 10.224 | +0.577 | 93 de 100 | −5 % (p = 0.43) | −11 % (p = 0.58) |

### Sellados antes del dato

- Al terminar el mes, con la encuesta publicada: ninguno todavía.

## La próxima decisión de Banxico

### Al terminar la reunión anterior

| Muestra | Competidor | Casos | RPS | Acertó lo más probable | Frente a la regla simple | Frente a la encuesta |
|---|---|---:|---:|---:|---:|---:|
| Todas las decisiones | Promedio de los modelos propios | 122 | 0.109 | 87 de 122 | **−7 % (p = 0.01)** | — |
| Todas las decisiones | Lo que siguió otras veces | 122 | 0.117 | 87 de 122 | — | — |
| Todas las decisiones | Economía | 122 | 0.115 | 83 de 122 | −2 % (p = 0.45) | — |
| Todas las decisiones | Mercado | 122 | 0.110 | 86 de 122 | −7 % (p = 0.13) | — |
| Todas las decisiones | Bosque aleatorio | 122 | 0.120 | 87 de 122 | +2 % (p = 0.55) | — |
| Sin 2020 ni 2021 | Promedio de los modelos propios | 105 | 0.109 | 75 de 105 | **−6 % (p = 0.02)** | — |
| Sin 2020 ni 2021 | Lo que siguió otras veces | 105 | 0.116 | 74 de 105 | — | — |
| Sin 2020 ni 2021 | Economía | 105 | 0.117 | 70 de 105 | 0 % (p = 0.96) | — |
| Sin 2020 ni 2021 | Mercado | 105 | 0.108 | 75 de 105 | −7 % (p = 0.05) | — |
| Sin 2020 ni 2021 | Bosque aleatorio | 105 | 0.121 | 74 de 105 | +4 % (p = 0.34) | — |
| Desde 2020 | Promedio de los modelos propios | 57 | 0.097 | 43 de 57 | **−12 % (p = 0.02)** | — |
| Desde 2020 | Lo que siguió otras veces | 57 | 0.111 | 44 de 57 | — | — |
| Desde 2020 | Economía | 57 | 0.100 | 44 de 57 | −9 % (p = 0.08) | — |
| Desde 2020 | Mercado | 57 | 0.101 | 41 de 57 | −9 % (p = 0.33) | — |
| Desde 2020 | Bosque aleatorio | 57 | 0.107 | 43 de 57 | −3 % (p = 0.69) | — |

### En la víspera

| Muestra | Competidor | Casos | RPS | Acertó lo más probable | Frente a la regla simple | Frente a la encuesta |
|---|---|---:|---:|---:|---:|---:|
| Todas las decisiones | Promedio de los modelos propios | 122 | 0.082 | 99 de 122 | **−30 % (p < 0.001)** | — |
| Todas las decisiones | Lo que siguió otras veces | 122 | 0.117 | 87 de 122 | — | — |
| Todas las decisiones | Economía | 122 | 0.109 | 88 de 122 | −7 % (p = 0.12) | — |
| Todas las decisiones | Mercado | 122 | 0.074 | 99 de 122 | **−37 % (p < 0.001)** | — |
| Todas las decisiones | Bosque aleatorio | 122 | 0.091 | 95 de 122 | **−23 % (p < 0.001)** | — |
| Sin 2020 ni 2021 | Promedio de los modelos propios | 105 | 0.084 | 84 de 105 | **−28 % (p < 0.001)** | — |
| Sin 2020 ni 2021 | Lo que siguió otras veces | 105 | 0.116 | 74 de 105 | — | — |
| Sin 2020 ni 2021 | Economía | 105 | 0.110 | 75 de 105 | −5 % (p = 0.22) | — |
| Sin 2020 ni 2021 | Mercado | 105 | 0.076 | 84 de 105 | **−34 % (p < 0.001)** | — |
| Sin 2020 ni 2021 | Bosque aleatorio | 105 | 0.094 | 80 de 105 | **−19 % (p = 0.004)** | — |
| Desde 2020 | Promedio de los modelos propios | 57 | 0.075 | 48 de 57 | **−32 % (p < 0.001)** | — |
| Desde 2020 | Lo que siguió otras veces | 57 | 0.111 | 44 de 57 | — | — |
| Desde 2020 | Economía | 57 | 0.099 | 44 de 57 | −10 % (p = 0.25) | — |
| Desde 2020 | Mercado | 57 | 0.077 | 47 de 57 | **−31 % (p = 0.02)** | — |
| Desde 2020 | Bosque aleatorio | 57 | 0.079 | 47 de 57 | **−29 % (p = 0.001)** | — |
| Solo cuando también opinó la encuesta | Promedio de los modelos propios | 75 | 0.084 | 60 de 75 | **−32 % (p < 0.001)** | +36 % (p = 0.12) |
| Solo cuando también opinó la encuesta | Encuesta de Banxico | 75 | 0.062 | 60 de 75 | **−50 % (p < 0.001)** | — |
| Solo cuando también opinó la encuesta | Lo que siguió otras veces | 75 | 0.125 | 54 de 75 | — | — |
| Solo cuando también opinó la encuesta | Economía | 75 | 0.106 | 54 de 75 | **−15 % (p = 0.02)** | **+71 % (p = 0.007)** |
| Solo cuando también opinó la encuesta | Mercado | 75 | 0.079 | 59 de 75 | **−37 % (p < 0.001)** | +27 % (p = 0.26) |
| Solo cuando también opinó la encuesta | Bosque aleatorio | 75 | 0.095 | 57 de 75 | **−24 % (p = 0.001)** | **+52 % (p = 0.03)** |

### Sellados antes del dato

- Al terminar la reunión anterior: 5, a la espera del dato.
- En la víspera: ninguno todavía.

## El PIB del trimestre en curso

### Al empezar el trimestre

| Muestra | Competidor | Casos | RECM | Sesgo | Cobertura | Frente a la regla simple | Frente a la encuesta |
|---|---|---:|---:|---:|---:|---:|---:|
| Desde 2014 | Promedio de los modelos propios | 50 | 3.175 | -0.100 | 76 de 100 | +1 % (p = 0.69) | +132 % (p = 0.17) |
| Desde 2014 | Encuesta de Banxico, mediana | 50 | 1.370 | -0.029 | 70 de 100 | −56 % (p = 0.18) | — |
| Desde 2014 | Lo normal: el promedio de diez años | 50 | 3.132 | -0.066 | 76 de 100 | — | — |
| Desde 2014 | Inercia | 50 | 3.625 | +0.017 | 80 de 100 | +16 % (p = 0.33) | +165 % (p = 0.16) |
| Desde 2014 | Puente | 50 | 3.088 | -0.101 | 80 de 100 | −1 % (p = 0.15) | +125 % (p = 0.19) |
| Desde 2014 | Estados Unidos | 50 | 2.873 | -0.216 | 76 de 100 | −8 % (p = 0.18) | +110 % (p = 0.19) |
| Desde 2014, sin 2020 ni 2021 | Promedio de los modelos propios | 42 | 0.584 | -0.040 | 83 de 100 | −1 % (p = 0.82) | −1 % (p = 0.92) |
| Desde 2014, sin 2020 ni 2021 | Encuesta de Banxico, mediana | 42 | 0.588 | +0.025 | 82 de 100 | 0 % (p = 0.99) | — |
| Desde 2014, sin 2020 ni 2021 | Lo normal: el promedio de diez años | 42 | 0.588 | +0.024 | 83 de 100 | — | — |
| Desde 2014, sin 2020 ni 2021 | Inercia | 42 | 0.582 | -0.003 | 88 de 100 | −1 % (p = 0.60) | −1 % (p = 0.90) |
| Desde 2014, sin 2020 ni 2021 | Puente | 42 | 0.571 | +0.014 | 88 de 100 | −3 % (p = 0.29) | −3 % (p = 0.69) |
| Desde 2014, sin 2020 ni 2021 | Estados Unidos | 42 | 0.640 | -0.130 | 83 de 100 | +9 % (p = 0.12) | +9 % (p = 0.21) |
| Desde 2022 | Promedio de los modelos propios | 19 | 0.711 | +0.135 | 74 de 100 | −1 % | −4 % |
| Desde 2022 | Encuesta de Banxico, mediana | 19 | 0.744 | +0.253 | 79 de 100 | +4 % | — |
| Desde 2022 | Lo normal: el promedio de diez años | 19 | 0.715 | +0.188 | 63 de 100 | — | — |
| Desde 2022 | Inercia | 19 | 0.698 | +0.158 | 74 de 100 | −2 % | −6 % |
| Desde 2022 | Puente | 19 | 0.705 | +0.162 | 74 de 100 | −1 % | −5 % |
| Desde 2022 | Estados Unidos | 19 | 0.749 | +0.083 | 79 de 100 | +5 % | +1 % |

### Al cerrar el trimestre

| Muestra | Competidor | Casos | RECM | Sesgo | Cobertura | Frente a la regla simple | Frente a la encuesta |
|---|---|---:|---:|---:|---:|---:|---:|
| Desde 2014 | Promedio de los modelos propios | 50 | 2.325 | -0.074 | 84 de 100 | −26 % (p = 0.21) | +150 % (p = 0.16) |
| Desde 2014 | Encuesta de Banxico, mediana | 50 | 0.928 | +0.056 | 60 de 100 | −70 % (p = 0.18) | — |
| Desde 2014 | Lo normal: el promedio de diez años | 50 | 3.130 | -0.065 | 76 de 100 | — | — |
| Desde 2014 | Inercia | 50 | 3.543 | +0.011 | 82 de 100 | +13 % (p = 0.40) | +282 % (p = 0.15) |
| Desde 2014 | Puente | 50 | 1.206 | -0.014 | 82 de 100 | −61 % (p = 0.17) | +30 % (p = 0.28) |
| Desde 2014 | Estados Unidos | 50 | 2.349 | -0.218 | 84 de 100 | −25 % (p = 0.19) | +153 % (p = 0.17) |
| Desde 2014, sin 2020 ni 2021 | Promedio de los modelos propios | 42 | 0.486 | -0.030 | 93 de 100 | **−17 % (p = 0.007)** | −9 % (p = 0.36) |
| Desde 2014, sin 2020 ni 2021 | Encuesta de Banxico, mediana | 42 | 0.533 | +0.083 | 68 de 100 | −9 % (p = 0.20) | — |
| Desde 2014, sin 2020 ni 2021 | Lo normal: el promedio de diez años | 42 | 0.589 | +0.026 | 83 de 100 | — | — |
| Desde 2014, sin 2020 ni 2021 | Inercia | 42 | 0.603 | -0.020 | 88 de 100 | +2 % (p = 0.38) | +13 % (p = 0.17) |
| Desde 2014, sin 2020 ni 2021 | Puente | 42 | 0.444 | +0.070 | 90 de 100 | **−25 % (p = 0.01)** | −17 % (p = 0.13) |
| Desde 2014, sin 2020 ni 2021 | Estados Unidos | 42 | 0.595 | -0.141 | 93 de 100 | +1 % (p = 0.91) | +12 % (p = 0.39) |
| Desde 2022 | Promedio de los modelos propios | 19 | 0.604 | +0.084 | 84 de 100 | −16 % | −13 % |
| Desde 2022 | Encuesta de Banxico, mediana | 19 | 0.696 | +0.256 | 63 de 100 | −3 % | — |
| Desde 2022 | Lo normal: el promedio de diez años | 19 | 0.718 | +0.191 | 63 de 100 | — | — |
| Desde 2022 | Inercia | 19 | 0.729 | +0.128 | 74 de 100 | +2 % | +5 % |
| Desde 2022 | Puente | 19 | 0.536 | +0.144 | 79 de 100 | −25 % | −23 % |
| Desde 2022 | Estados Unidos | 19 | 0.720 | -0.022 | 89 de 100 | 0 % | +3 % |

### Sellados antes del dato

- Al empezar el trimestre: ninguno todavía.
- Al cerrar el trimestre: 6, a la espera del dato.

## El IGAE del mes, antes de que salga

### Un mes antes

| Muestra | Competidor | Casos | RECM | Sesgo | Cobertura | Frente a la regla simple | Frente a INEGI |
|---|---|---:|---:|---:|---:|---:|---:|
| Desde 2019 | Promedio de los modelos propios | 94 | 2.278 | -0.080 | 90 de 100 | +3 % (p = 0.61) | — |
| Desde 2019 | Lo normal: el cambio mediano de diez años | 94 | 2.212 | -0.106 | 89 de 100 | — | — |
| Desde 2019 | Puente | 94 | 2.429 | -0.042 | 90 de 100 | +10 % (p = 0.23) | — |
| Desde 2019 | Factor común | 94 | 2.070 | -0.082 | 90 de 100 | −6 % (p = 0.18) | — |
| Desde 2019 | Todos los datos | 94 | 2.391 | -0.116 | 91 de 100 | +8 % (p = 0.36) | — |
| Desde 2019, sin 2020 ni 2021 | Promedio de los modelos propios | 70 | 0.499 | -0.032 | 90 de 100 | **−6 % (p = 0.004)** | — |
| Desde 2019, sin 2020 ni 2021 | Lo normal: el cambio mediano de diez años | 70 | 0.533 | -0.066 | 90 de 100 | — | — |
| Desde 2019, sin 2020 ni 2021 | Puente | 70 | 0.529 | -0.009 | 88 de 100 | −1 % (p = 0.75) | — |
| Desde 2019, sin 2020 ni 2021 | Factor común | 70 | 0.493 | -0.035 | 91 de 100 | −7 % (p = 0.05) | — |
| Desde 2019, sin 2020 ni 2021 | Todos los datos | 70 | 0.501 | -0.051 | 90 de 100 | **−6 % (p = 0.01)** | — |
| Desde 2022 | Promedio de los modelos propios | 58 | 0.530 | -0.011 | 90 de 100 | **−6 % (p = 0.005)** | −6 % (p = 0.16) |
| Desde 2022 | Indicador oportuno de INEGI | 58 | 0.564 | +0.038 | 79 de 100 | 0 % (p = 0.94) | — |
| Desde 2022 | Lo normal: el cambio mediano de diez años | 58 | 0.566 | -0.043 | 90 de 100 | — | — |
| Desde 2022 | Puente | 58 | 0.561 | +0.015 | 88 de 100 | −1 % (p = 0.71) | 0 % (p = 0.90) |
| Desde 2022 | Factor común | 58 | 0.525 | -0.021 | 91 de 100 | −7 % (p = 0.07) | −7 % (p = 0.19) |
| Desde 2022 | Todos los datos | 58 | 0.530 | -0.026 | 90 de 100 | **−6 % (p = 0.006)** | −6 % (p = 0.19) |
| Solo cuando también lo estimó INEGI | Promedio de los modelos propios | 66 | 0.570 | -0.048 | 91 de 100 | **−6 % (p = 0.010)** | −4 % (p = 0.24) |
| Solo cuando también lo estimó INEGI | Indicador oportuno de INEGI | 66 | 0.596 | -0.015 | 79 de 100 | −2 % (p = 0.73) | — |
| Solo cuando también lo estimó INEGI | Lo normal: el cambio mediano de diez años | 66 | 0.605 | -0.075 | 89 de 100 | — | — |
| Solo cuando también lo estimó INEGI | Puente | 66 | 0.593 | -0.020 | 89 de 100 | −2 % (p = 0.39) | −1 % (p = 0.88) |
| Solo cuando también lo estimó INEGI | Factor común | 66 | 0.567 | -0.057 | 91 de 100 | −6 % (p = 0.08) | −5 % (p = 0.27) |
| Solo cuando también lo estimó INEGI | Todos los datos | 66 | 0.575 | -0.068 | 91 de 100 | **−5 % (p = 0.04)** | −4 % (p = 0.42) |

### En la víspera

| Muestra | Competidor | Casos | RECM | Sesgo | Cobertura | Frente a la regla simple | Frente a INEGI |
|---|---|---:|---:|---:|---:|---:|---:|
| Desde 2019 | Promedio de los modelos propios | 94 | 1.193 | -0.115 | 87 de 100 | −46 % (p = 0.15) | — |
| Desde 2019 | Lo normal: el cambio mediano de diez años | 94 | 2.212 | -0.106 | 89 de 100 | — | — |
| Desde 2019 | Puente | 94 | 0.826 | -0.059 | 87 de 100 | −63 % (p = 0.16) | — |
| Desde 2019 | Factor común | 94 | 1.794 | -0.178 | 90 de 100 | −19 % (p = 0.08) | — |
| Desde 2019 | Todos los datos | 94 | 1.123 | -0.107 | 94 de 100 | −49 % (p = 0.21) | — |
| Desde 2019, sin 2020 ni 2021 | Promedio de los modelos propios | 70 | 0.356 | -0.019 | 88 de 100 | **−33 % (p < 0.001)** | — |
| Desde 2019, sin 2020 ni 2021 | Lo normal: el cambio mediano de diez años | 70 | 0.533 | -0.066 | 90 de 100 | — | — |
| Desde 2019, sin 2020 ni 2021 | Puente | 70 | 0.397 | +0.002 | 90 de 100 | **−25 % (p = 0.002)** | — |
| Desde 2019, sin 2020 ni 2021 | Factor común | 70 | 0.405 | -0.015 | 90 de 100 | **−24 % (p = 0.001)** | — |
| Desde 2019, sin 2020 ni 2021 | Todos los datos | 70 | 0.349 | -0.043 | 97 de 100 | **−34 % (p < 0.001)** | — |
| Desde 2022 | Promedio de los modelos propios | 58 | 0.365 | +0.010 | 88 de 100 | **−35 % (p < 0.001)** | −3 % (p = 0.74) |
| Desde 2022 | Indicador oportuno de INEGI | 58 | 0.375 | -0.000 | 91 de 100 | **−34 % (p < 0.001)** | — |
| Desde 2022 | Lo normal: el cambio mediano de diez años | 58 | 0.566 | -0.043 | 90 de 100 | — | — |
| Desde 2022 | Puente | 58 | 0.400 | +0.029 | 90 de 100 | **−29 % (p < 0.001)** | +7 % (p = 0.47) |
| Desde 2022 | Factor común | 58 | 0.423 | +0.010 | 90 de 100 | **−25 % (p = 0.001)** | +13 % (p = 0.18) |
| Desde 2022 | Todos los datos | 58 | 0.341 | -0.009 | 97 de 100 | **−40 % (p < 0.001)** | −9 % (p = 0.23) |
| Solo cuando también lo estimó INEGI | Promedio de los modelos propios | 67 | 0.404 | -0.031 | 88 de 100 | **−33 % (p < 0.001)** | −13 % (p = 0.05) |
| Solo cuando también lo estimó INEGI | Indicador oportuno de INEGI | 67 | 0.467 | -0.092 | 91 de 100 | **−23 % (p = 0.003)** | — |
| Solo cuando también lo estimó INEGI | Lo normal: el cambio mediano de diez años | 67 | 0.602 | -0.080 | 90 de 100 | — | — |
| Solo cuando también lo estimó INEGI | Puente | 67 | 0.440 | -0.010 | 88 de 100 | **−27 % (p < 0.001)** | −6 % (p = 0.42) |
| Solo cuando también lo estimó INEGI | Factor común | 67 | 0.446 | -0.029 | 91 de 100 | **−26 % (p < 0.001)** | −4 % (p = 0.59) |
| Solo cuando también lo estimó INEGI | Todos los datos | 67 | 0.392 | -0.054 | 96 de 100 | **−35 % (p < 0.001)** | **−16 % (p = 0.01)** |

### Sellados antes del dato

- Un mes antes: ninguno todavía.
- En la víspera: ninguno todavía.
