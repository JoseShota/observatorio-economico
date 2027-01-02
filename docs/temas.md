# Qué dice cada título de Temas y con qué condición

El título de una página de tema, el de su gráfica y las oraciones que comparan son reglas: salen de los datos y cambian con ellos. Están en `app/temas.py`, `app/serie_html.py`, `app/estados_html.py`, `app/productos_html.py`, `app/sectores_html.py`, `app/demanda_html.py`, `app/curva_html.py` y `app/mundo_html.py`, y cada una tiene su prueba con datos distintos en `tests/test_temas.py`, `tests/test_sectores.py` y `tests/test_faltan.py`. La explicación que va debajo del título en Precios, Tasas, Producción y Empleo es la de la Carta; sus umbrales están en [carta.md](carta.md).

Las comparaciones se hacen con la cifra redondeada, como se lee en la página: 4.004 se lee 4.00 y no está arriba de 4 %.

| Título | Condición |
|---|---|
| Precios: arriba, dentro o abajo del rango | El rango de Banxico, de 2 a 4 %. Usa la quincena si es más nueva que el mes. |
| Tasas: subió, bajó o mantuvo | La última decisión de Banxico. |
| Tasas: el dólar | Su cambio frente al promedio de tres meses antes. Menos de 1 %, casi no cambia; de 1 a 3 %, sube o baja un poco; de 3 % en adelante, se encarece o se abarata. |
| Tasas: «lo menos desde…», «lo más desde…» | Solo si pasó más de un año desde la última vez que la diferencia entre las dos tasas fue igual o más extrema. |
| Tasas: qué espera el mercado | Lo que paga prestar un año al gobierno (Cetes a 364 días, la última subasta) menos la tasa de Banxico. Abajo de cero, «espera que baje»; medio punto o más arriba, «no espera que baje»; en medio, «una distancia común». [Por qué esos cortes](#la-curva-de-tasas). |
| Tasas: los plazos largos | La tasa a diez años menos la de tres meses, hoy y un año antes. Si es negativa dice que es raro. |
| Producción: su nivel más alto | El último dato es el máximo de la serie; a menos de 0.5 %, «casi en su máximo»; más lejos, dice cuánto falta. |
| Empleo: informales | Más de 52 %, «más de la mitad»; de 48 a 52 %, «cerca de la mitad»; menos, cuántos de cada cien. |
| Sector externo: quién vende más a Estados Unidos | Compara a México, China y Canadá en la suma de doce meses. |
| Sector externo: las exportaciones, las reservas y las remesas | Las oraciones de la Carta que hablan de ellas, con [sus mismos umbrales](carta.md#umbrales-de-cada-parte). |
| Finanzas públicas: déficit o superávit | El signo de ingresos menos gasto en doce meses. «Mayor» o «menor» compara con el mismo mes de un año antes; si uno era déficit y el otro superávit, no compara. |
| Finanzas públicas: el gasto y los ingresos en diez años | El primer dato de la gráfica y el último. Si se leen igual, «sigue en». |
| PIB por sector: quién pone más | Si el PIB creció, el sector que más puntos sumó; si cayó, el que más restó. Si ese sector puso más que el PIB completo, «y otros sectores lo frenan». Los impuestos a los productos no cuentan como sector. |
| Producción: quién compra lo que se produce | Si el PIB creció, quien más puntos sumó; si cayó, quien más restó. Si puso más que el PIB completo, «y lo demás lo frena» o «lo sostiene». Los inventarios y la diferencia estadística salen en la lista, pero no en el título. |
| PIB por sector: cuántos crecieron | El cambio en un año con un decimal. Un sector que se lee 0.0 no cuenta como que creció ni como que cayó. |
| Temas: cuántos están fuera de lo común | Los indicadores principales más altos o más bajos que nueve de cada diez datos de diez años, y los que están fuera del rango de Banxico. |
| Una serie: su punto más alto o más bajo | Toda la serie, no solo diez años. |
| El mundo: el lugar de México | De mayor a menor entre los países con dato, en inflación y en tasa de interés. |
| Un estado: su lugar entre los 32 | La cifra como se lee. Dos estados con la misma comparten lugar. |
| Un estado: «no se distingue» | En la informalidad y la desocupación, que la diferencia quepa en el margen de error con 95 % de confianza. [Cómo se calcula](#el-margen-de-error-de-cada-estado). En las remesas y el crédito no hay margen de muestra, y cuenta lo que se lee. |
| Un estado: las remesas frente al país | 1.5 veces o más, «N veces lo del país». Si la diferencia es de 5 % o menos, «casi lo mismo». En medio, el porcentaje de más o de menos. |
| El mapa de los estados | Cuántos están arriba del país, cuántos abajo y cuántos no se distinguen. Los colores son esos tres y nada más: no hay tonos intermedios, porque un tono sugiere una precisión que la encuesta no tiene. |
| Un producto: cuánto puso o restó | Su incidencia. Menos de 0.0005 puntos, «no movió la inflación». |

## El margen de error de cada estado

La ENOE pregunta en una muestra de viviendas, así que otra muestra habría dado una tasa algo distinta. El margen dice cuánto. Se calcula en `app/microdatos.py` con el diseño de la encuesta (estratos y unidades primarias de muestreo) y el método de INEGI.

- El margen que se escribe es de 90 % de confianza, 1.645 errores estándar hacia cada lado, como en los boletines de INEGI.
- Para decir que dos tasas son distintas se pide 95 %: que la diferencia sea mayor a 1.96 veces su propio error, la raíz de la suma de los dos errores al cuadrado. Es la prueba que usa INEGI.
- Se comprobó con los tabulados de INEGI del tercer trimestre de 2026: los 66 errores son iguales o difieren en una centésima de punto, y de 62 cambios en un año el resultado de la prueba es el mismo en 61. El que falta es la informalidad de Baja California, que queda apenas del otro lado del límite.
- Comparar un estado con el país trata a las dos tasas como si fueran de muestras distintas. El estado es parte del país, así que la prueba es un poco más estricta de lo necesario con los estados grandes.

Las remesas salen de lo que reportan las empresas que las pagan y el crédito, de lo que reportan los bancos. No tienen error de muestra, y la página lo dice; sí tienen correcciones, sobre todo en los tres últimos trimestres.

## La curva de tasas

Cada plazo lleva su última subasta. Los Cetes se subastan cada semana y los bonos más largos, cada uno o dos meses; por eso una subasta cuenta hasta dos meses y después ese plazo no sale. Banxico fecha cada subasta el día en que se paga, que es unos días después de hacerse.

Prestar por más tiempo suele pagar más, así que unas décimas arriba de la tasa de Banxico no dicen nada. Para saber cuánto sí dice algo se contó qué siguió, mes por mes, de enero de 2008 a diciembre de 2025:

| Cetes a un año menos tasa de Banxico | Qué siguió |
|---|---|
| Abajo de cero | Pasó en 41 meses, y en 34 la tasa era menor un año después. |
| De 0 a 0.49 puntos | Pasó en 122 meses, y en 59 la tasa era menor un año después. |
| 0.50 puntos o más | Pasó en 53 meses, y en 5 la tasa era menor un año después. |

Una prueba vuelve a contarlos. Son pocos ciclos, los meses seguidos se parecen entre sí y el corte se eligió viendo esta misma historia, de modo que describe lo que pasó y no es un pronóstico. Los pronósticos de la tasa están en [`lab/`](../lab/README.md).

La inflación implícita es la resta de dos tasas a diez años, la del bono común y la del Udibono. Banxico la llama compensación por inflación y riesgo inflacionario, porque además de la inflación que se espera lleva lo que cobran los inversionistas por la duda.

## Quién compra lo que se produce

Los puntos son el cambio de cada parte en un año entre el PIB de un año antes, con cifras originales a precios de 2018. Suman el cambio del PIB en todos los trimestres desde 2001 y coinciden con el cuadro de contribuciones de INEGI. Las exportaciones y las importaciones van juntas porque muchas piezas se importan para armar algo que se exporta: por separado ponen y quitan once puntos, que se cancelan casi por completo.

## Qué series no llevan regla

Además de las que casi siempre crecen (`CRECEN` en `app/fichas.py`), no la llevan las que tienen menos de ocho datos en diez años, como la pobreza: con tan pocos, «ocho de cada diez» no dice nada. En su lugar va la línea de esos diez años y lo que valía al principio; el renglón dice, como en los demás, de dónde viene.

En una lista, lo que comparten todos los renglones de un grupo, de cuándo son y qué miden, se dice una vez en su encabezado (`grupo`, en `app/renglones.py`). La palabra va en negritas solo si el dato está fuera de lo común.
