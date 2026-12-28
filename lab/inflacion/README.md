# Modelos propios de inflación

Pronostican la inflación del mes en curso y la anual a 12 meses. Las reglas con que se juzgan están en [`lab/README.md`](../README.md).

## La especificación, fijada el 28 de diciembre de 2026

Se escribió antes de calcular un solo error. Un cambio se anota al final, con fecha y motivo.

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
| Promedio | Promedio simple de los modelos propios. Es el pronóstico oficial |

La ecuación es la misma a propósito: así la diferencia entre los dos dice cuánto ayuda desagregar.

**Qué sabe cada uno.** Antes de la primera quincena, los índices hasta la segunda quincena del mes anterior. Con la encuesta ya publicada, también la primera quincena del mes. Diciembre es la excepción: la encuesta de ese mes sale antes que la primera quincena, así que el modelo tampoco la usa.

**Por qué así.**

- Capistrán, Constandse y Ramos-Francia ([Banco de México, documento 2009-05](https://ideas.repec.org/p/bdm/wpaper/2009-05.html)) comparan cuatro modelos estacionales con 16 índices del INPC. Para la inflación general gana el de constantes estacionales con rezagos, y sumar componentes ayuda. De su modelo ganador se quita la tendencia lineal: prolongarla 12 meses haría subir la inflación sin límite después de un episodio como el de 2021 y 2022.
- La ventana empieza en 2001 porque Chiquiar, Noriega y Ramos-Francia ([documento 2007-01](https://ideas.repec.org/p/bdm/wpaper/2007-01.html)) fechan entre diciembre de 2000 y abril de 2001 el paso a una inflación que regresa a su media, y la ecuación supone eso.
- Diez años es el mismo tramo con que el laboratorio mide sus bandas. Deja que la media y la estacionalidad cambien despacio.
- Se trabaja por quincena y no por mes porque la segunda quincena del mes anterior ya trae parte de la inflación del mes que empieza.

## Fichas

Los errores son la raíz del error cuadrático medio, en puntos porcentuales, sobre 263 meses de enero de 2005 a noviembre de 2026. La tabla completa y al día está en [`pronosticos/README.md`](../../pronosticos/README.md).

| Error | Regla simple | Encuesta de Banxico | Estacional | Por componentes | Promedio |
|---|---:|---:|---:|---:|---:|
| Mes en curso, antes de la primera quincena | 0.271 | no existe aún | 0.236 | 0.232 | 0.231 |
| Mes en curso, con la encuesta ya publicada | 0.271 | 0.097 | 0.096 | 0.094 | 0.093 |
| A 12 meses, con la encuesta ya publicada | 1.658 | 1.461 | 1.388 | 1.378 | 1.380 |

En el mes en curso, los modelos le ganan a la regla simple y es difícil atribuirlo al azar. Con la encuesta empatan. A 12 meses ninguna diferencia se distingue del azar.

### Estacional

- **Para qué sirve.** Un primer pronóstico del mes en curso cuando todavía no sale la primera quincena, y una vara para los demás modelos: si uno más complejo no le gana, sobra.
- **Datos.** Solo el INPC quincenal de INEGI.
- **Cuándo no usarlo.** Cuando se anuncia algo que no está en el pasado, como un cambio de impuestos o de tarifas. Su peor error es de enero de 2017, cuando subió la gasolina: esperaba 1.3 puntos menos.

### Por componentes

- **Para qué sirve.** Lo mismo, y además deja ver de dónde viene la inflación esperada. Desagregar ayuda poco: el error baja 2 % en el mes en curso.
- **Datos.** Los índices quincenales de los nueve subcomponentes y el peso de cada uno en la canasta vigente.
- **Cuándo no usarlo.** En los meses que siguen a un cambio de canasta conviene revisarlo: usa los pesos nuevos con una historia hecha con los anteriores.

### Promedio

- **Para qué sirve.** Es el pronóstico oficial del observatorio. Promediar protege de escoger el modelo equivocado.
- **Datos.** Los de los otros dos. Si a uno le falta un dato, ese mes no hay promedio.
- **Cuándo no usarlo.** Cuando los dos fallan por lo mismo, promediar no corrige nada, y estos dos comparten ecuación.

### Lo que comparten los tres

- **A 12 meses regresan a lo normal de los últimos diez años**, que hoy es 4.9 % anual porque incluye 2021 y 2022. No saben nada de la tasa de Banxico, de su meta de 3 % ni de la actividad económica. Por eso hoy dan cerca de un punto más que la encuesta.
- **No ven venir un episodio como el de 2022.** Un año antes esperaban 4.5 puntos menos de inflación para agosto de 2022. La encuesta se quedó corta por 5.1.
- **Diciembre es su mes más difícil** en el momento de la encuesta, porque ahí no usan la primera quincena: 0.21 y 0.23, contra 0.18 de la encuesta.
- **La banda de 80 % se queda corta desde 2020**: ha contenido entre 67 y 75 de cada cien datos.

## Los pesos de cada canasta

INEGI ha cambiado los pesos cuatro veces desde 2002, con empalmes en diciembre de 2010, marzo de 2013, julio de 2018 y julio de 2024. No los publica todos con la misma precisión, así que se despejaron del propio INPC: son los que hacen que los nueve subcomponentes lo sumen en cada quincena. Si un día dejan de sumar, `python -m lab.inflacion.datos` conserva la última copia y avisa, y los modelos dejan de sellar hasta que se agreguen los pesos nuevos en `PESOS` (`datos.py`).

## Cambios

| Fecha | Cambio |
|---|---|
| 2026-12-28 | Primera versión |
