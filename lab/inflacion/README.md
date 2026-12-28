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

| Fecha | Cambio |
|---|---|
| 2026-12-28 | Primera versión |
