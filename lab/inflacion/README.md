# Modelos propios de inflación

Pronostican la inflación del mes en curso, la del siguiente y la anual a 12 meses. Las reglas con que se juzgan están en [`lab/README.md`](../README.md).

## La especificación, fijada el 28 de diciembre de 2026

Se escribió antes de calcular un solo error, en dos partes: primero el estacional y el de componentes, y después los otros tres. Un cambio se anota al final, con fecha y motivo.

### Estacional y por componentes

**La ecuación.** El cambio quincenal de un índice, en logaritmos y por cien, es lo normal de esa quincena del año más un arrastre de las quincenas recientes:

    g(t) = d(quincena del año) + f1·g(t−1) + … + fp·g(t−p) + error

- **24 constantes, una por quincena del año.** Recogen lo que se repite: el subsidio de verano a la luz, las colegiaturas de agosto y septiembre, las ofertas de noviembre.
- **De 0 a 6 rezagos.** El número lo escoge el criterio de Schwarz (BIC) en cada corte, sobre la misma muestra para todos los candidatos.
- **Ventana de diez años** (240 quincenas), que nunca empieza antes de enero de 2001 y exige al menos tres años. Se vuelve a estimar en cada corte, por mínimos cuadrados.
- **El pronóstico se encadena** quincena por quincena hasta 12 meses adelante. El índice de un mes es el promedio de sus dos quincenas, como lo calcula INEGI.

**Los modelos.**

| Modelo | Qué hace |
|---|---|
| Estacional | Aplica la ecuación al INPC completo |
| Por componentes | Aplica la misma ecuación a cada uno de los nueve subcomponentes del INPC y los suma con los pesos de la canasta vigente en el corte |

La ecuación es la misma a propósito: así la diferencia entre los dos dice cuánto ayuda desagregar.

**Por qué así.**

- Capistrán, Constandse y Ramos-Francia ([Banco de México, documento 2009-05](https://ideas.repec.org/p/bdm/wpaper/2009-05.html)) comparan cuatro modelos estacionales con 16 índices del INPC. Para la inflación general gana el de constantes estacionales con rezagos, y sumar componentes ayuda. De su modelo ganador se quita la tendencia lineal: prolongarla 12 meses haría subir la inflación sin límite después de un episodio como el de 2021 y 2022.
- La ventana empieza en 2001 porque Chiquiar, Noriega y Ramos-Francia ([documento 2007-01](https://ideas.repec.org/p/bdm/wpaper/2007-01.html)) fechan entre diciembre de 2000 y abril de 2001 el paso a una inflación que regresa a su media, y la ecuación supone eso.
- Diez años es el mismo tramo con que el laboratorio mide sus bandas. Deja que la media y la estacionalidad cambien despacio.
- Se trabaja por quincena y no por mes porque la segunda quincena del mes anterior ya trae parte de la inflación del mes que empieza.

### Factores, bosque aleatorio y VAR bayesiano

Los tres comparten con los anteriores la ventana de diez años que nunca empieza antes de enero de 2001, el mínimo de tres años de historia y la estimación nueva en cada corte. A los precios se les quita antes lo normal de cada época del año, medido en la misma ventana. Sus ajustes son los de los artículos en que se basan: no se escogieron probando cuál acertaba más.

**Factores.** Para el mes en curso, el siguiente y 12 meses.

- **Datos.** Las 70 clases de productos del INPC, por objeto del gasto, que tienen índice quincenal completo desde 2000: tortillas, pan, electricidad, alquiler. Su cambio quincenal se estandariza, y un valor a más de seis rangos intercuartílicos de la mediana se recorta a ese límite.
- **Los factores** son los primeros componentes principales de esas 70 series: lo que se mueve en común.
- **El pronóstico es directo.** Hay una regresión para cada quincena futura, de la 1 a la 26: el cambio del INPC contra sus últimos rezagos (de 0 a 6) y los factores de hoy (de 0 a 3). El BIC escoge cuántos en cada una.
- **Por qué.** Ibarra ([Banco de México, documento 2010-01](https://ideas.repec.org/p/bdm/wpaper/2010-01.html)) encuentra que un modelo de factores mejora el pronóstico de la inflación en México, y que casi toda la mejora viene de usar los precios desagregados. De ahí salen el máximo de tres factores, el recorte de valores extremos y el BIC. Aquí no se usan sus 54 series macroeconómicas: la mayoría se corrige después de publicarse y no hay cómo saber qué decían en cada fecha.

**Bosque aleatorio.** Solo a 12 meses.

- **Qué pronostica.** De una vez, el cambio de los precios entre el mes en curso y el mismo mes del año siguiente.
- **Con qué.** Los cuatro últimos cambios mensuales del INPC, de sus nueve subcomponentes, de cuatro factores como los de arriba y del tipo de cambio, y el nivel de la tasa objetivo en los cuatro últimos meses. Son 64 variables. Un mes son aquí las dos últimas quincenas conocidas, para aprovechar la primera quincena cuando ya salió.
- **Cómo.** 500 árboles; cada división escoge entre un tercio de las variables tomado al azar, con al menos cinco observaciones por hoja. Cada árbol usa una muestra por bloques de 12 quincenas seguidas. La semilla es fija, así que el resultado se puede repetir.
- **Por qué.** Medeiros, Vasconcelos, Veiga y Zilberman (2021; [versión del Banco Central de Chile](https://www.bcentral.cl/documents/33528/133326/DTBC_834.pdf)) comparan muchos métodos en Estados Unidos y gana el bosque aleatorio, sobre todo en la inflación acumulada. De ahí salen los ajustes. Ellos suman un bosque por mes; aquí es uno solo sobre el año completo. Boaretto y Medeiros ([2023](https://arxiv.org/pdf/2308.11173)) lo llevan a Brasil con precios desagregados. Una réplica posterior ([Naghi, O'Neill y Zaharieva 2024](https://ideas.repec.org/a/wly/japmet/v39y2024i7p1321-1331.html), de la que solo se pudo leer el resumen) lo encuentra decepcionante entre 2020 y 2022.

**VAR bayesiano.** Solo a 12 meses.

- **Con qué.** Cuatro series mensuales en niveles: el INPC y la inflación subyacente como índice, ambos en logaritmos y sin estacionalidad; el tipo de cambio, en logaritmos; y la tasa objetivo. Doce rezagos.
- **Cómo.** La previa de Minnesota, que parte de que cada serie sigue como va, más las de suma de coeficientes y observación inicial. Cuánto pesan lo deciden los datos, con la verosimilitud marginal. El pronóstico se encadena mes por mes con los coeficientes más probables.
- **El mes en curso** no se conoce completo cuando se pronostica. Con la encuesta ya publicada, su INPC se completa con el modelo por componentes, que ya trae la primera quincena, y el subyacente con la misma ecuación aplicada a su índice.
- **Por qué.** Giannone, Lenza y Primiceri (2015; [versión del Banco Central Europeo](https://www.ecb.europa.eu/pub/pdf/scpwps/ecbwp1494.pdf)). Las previas y sus hiperparámetros son los suyos. Es el único de los cinco que mira el tipo de cambio y la tasa de Banxico dentro de un mismo sistema.

### El promedio y lo que sabe cada modelo

**El promedio simple de los modelos propios es el pronóstico oficial**: de tres para el mes en curso y el siguiente, de cinco a 12 meses. Hasta el 28 de diciembre era de los dos primeros.

**Qué sabe cada uno.** Antes de la primera quincena, los índices hasta la segunda quincena del mes anterior, y el tipo de cambio y la tasa del mes anterior. Con la encuesta ya publicada, también la primera quincena del mes y el tipo de cambio y la tasa de ese mes, que ya terminó. Diciembre es la excepción: la encuesta sale antes que la primera quincena, así que ningún modelo usa nada de ese mes.

## Fichas

Los errores son la raíz del error cuadrático medio, en puntos porcentuales, sobre 263 meses de enero de 2005 a noviembre de 2026. La tabla completa y al día está en [`pronosticos/README.md`](../../pronosticos/README.md).

| Error | Regla simple | Encuesta de Banxico | Estacional | Por componentes | Factores | Bosque aleatorio | VAR bayesiano | Promedio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Mes en curso, antes de la primera quincena | 0.271 | no existe aún | 0.236 | 0.232 | 0.234 | — | — | 0.232 |
| Mes en curso, con la encuesta ya publicada | 0.271 | 0.097 | 0.096 | 0.094 | 0.095 | — | — | 0.094 |
| Mes siguiente, antes de la primera quincena | 0.271 | no existe aún | 0.270 | 0.261 | 0.269 | — | — | 0.265 |
| Mes siguiente, con la encuesta ya publicada | 0.271 | 0.251 | 0.264 | 0.255 | 0.265 | — | — | 0.259 |
| A 12 meses, antes de la primera quincena | 1.658 | no existe aún | 1.400 | 1.392 | 1.414 | 1.303 | 1.822 | 1.359 |
| A 12 meses, con la encuesta ya publicada | 1.658 | 1.461 | 1.388 | 1.378 | 1.408 | 1.300 | 1.766 | 1.341 |

- **Mes en curso.** Los modelos le ganan a la regla simple y es difícil atribuirlo al azar. Con la encuesta empatan.
- **Mes siguiente.** Es el plazo más difícil. La encuesta tiene el menor error, aunque la distancia con el promedio puede ser azar; sin contar 2020 ni 2021 ya es difícil que lo sea. El promedio le gana a la regla simple solo cuando ya se conoce la primera quincena, y por poco.
- **A 12 meses.** El bosque aleatorio le gana a la regla simple. El promedio también, pero apenas pasa la prueba con la encuesta ya publicada y no la pasa antes. Ningún modelo se distingue de la encuesta.

### Estacional

- **Para qué sirve.** Un primer pronóstico del mes en curso cuando todavía no sale la primera quincena, y una vara para los demás modelos: si uno más complejo no le gana, sobra.
- **Datos.** Solo el INPC quincenal de INEGI.
- **Cuándo no usarlo.** Cuando se anuncia algo que no está en el pasado, como un cambio de impuestos o de tarifas. Su peor error es de enero de 2017, cuando subió la gasolina: esperaba 1.3 puntos menos.

### Por componentes

- **Para qué sirve.** Lo mismo, y además deja ver de dónde viene la inflación esperada. Desagregar ayuda poco: el error baja 2 % en el mes en curso y 3 % en el siguiente.
- **Datos.** Los índices quincenales de los nueve subcomponentes y el peso de cada uno en la canasta vigente.
- **Cuándo no usarlo.** En los meses que siguen a un cambio de canasta conviene revisarlo: usa los pesos nuevos con una historia hecha con los anteriores.

### Factores

- **Para qué sirve.** Separar lo que se mueve en común de lo que es de un solo producto. Como pronóstico agrega muy poco: su error es casi el del estacional en todos los plazos. Ibarra encontraba más ganancia, con otras series, otra época y otra regla de comparación.
- **Datos.** Los índices quincenales de 70 clases de productos del INPC.
- **Cuándo no usarlo.** Cuando el alza viene de un solo producto. En enero de 2017 esperaba 1.35 puntos menos.

### Bosque aleatorio

- **Para qué sirve.** Es el que menos se equivoca a 12 meses. También en lo más difícil, los datos de 2020 a 2022: 2.1 puntos de error, contra 2.3 de la regla simple, 2.5 del estacional y 2.9 de la encuesta.
- **Datos.** Los del modelo por componentes, los factores, el tipo de cambio y la tasa objetivo de Banxico.
- **Cuándo no usarlo.** Cuando pasa algo que no ocurrió en los diez años anteriores: promedia casos conocidos, así que nunca pronostica una inflación mayor ni menor que las que ya vio. Desde 2020 se ha quedado corto 0.7 puntos en promedio. Y no explica por qué dice lo que dice.

### VAR bayesiano

- **Para qué sirve.** Ver juntos los precios, el tipo de cambio y la tasa de Banxico. Es el único que no regresa a lo normal de los últimos diez años: parte de que las cosas siguen como van, y por eso en diciembre de 2026 da casi lo mismo que la encuesta.
- **Datos.** INPC, inflación subyacente, tipo de cambio y tasa objetivo, cada mes.
- **Cuándo no usarlo.** Al salir de un episodio inflacionario. En septiembre de 2022 esperaba 10.9 % para un año después y la inflación fue de 4.45 %. Es el peor de los cinco a 12 meses, y desde 2020 pierde contra la regla simple. Se queda porque se escogió antes de ver resultados: quitarlo ahora sería elegir mirando la respuesta.

### Promedio

- **Para qué sirve.** Es el pronóstico oficial del observatorio. Promediar protege de escoger el modelo equivocado.
- **Datos.** Los de todos los demás. Si a uno le falta un dato, ese mes no hay promedio.
- **Cuándo no usarlo.** Cuando todos fallan por lo mismo, promediar no corrige nada. En el mes en curso y el siguiente los tres se apoyan sobre todo en lo normal de la época y en las quincenas recientes. A 12 meses hay más variedad, pero el bosque solo se equivoca menos. El VAR bayesiano ni le ayuda ni le estorba: sin él, el error del promedio sería casi el mismo.

### Lo que comparten

- **A 12 meses casi todos regresan a lo normal de los últimos diez años**, que hoy es 4.9 % anual porque incluye 2021 y 2022. Ninguno sabe de la meta de 3 % de Banxico ni de la actividad económica. Por eso el promedio da hoy cerca de un punto más que la encuesta.
- **Ninguno vio venir el episodio de 2022.** La inflación de agosto de ese año fue de 8.7 %. Un año antes, el estacional esperaba 4.1; el bosque, 5.0; el VAR bayesiano, 5.8, y la encuesta, 3.6.
- **Diciembre es su mes más difícil** en el momento de la encuesta, porque ahí no usan la primera quincena: entre 0.21 y 0.23, contra 0.18 de la encuesta.
- **La banda de 80 % se queda corta desde 2020**: la del promedio ha contenido entre 67 y 75 de cada cien datos, y la del VAR bayesiano, unos 60.

## Los pesos de cada canasta

INEGI ha cambiado los pesos cuatro veces desde 2002, con empalmes en diciembre de 2010, marzo de 2013, julio de 2018 y julio de 2024. No los publica todos con la misma precisión, así que se despejaron del propio INPC: son los que hacen que los nueve subcomponentes lo sumen en cada quincena. Si un día dejan de sumar, `python -m lab.inflacion.datos` conserva la última copia y avisa, y los modelos dejan de sellar hasta que se agreguen los pesos nuevos en `PESOS` (`datos.py`).

## Cambios

| Fecha | Cambio |
|---|---|
| 2026-12-28 | Primera versión: estacional, por componentes y su promedio |
| 2026-12-28 | Se fija la especificación de factores, bosque aleatorio y VAR bayesiano, y se agrega el mes siguiente, antes de calcular sus errores. Desde entonces el promedio los incluye |
