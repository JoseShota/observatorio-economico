# Qué dice cada título de Temas y con qué condición

El título de una página de tema, el de su gráfica y las oraciones que comparan son reglas: salen de los datos y cambian con ellos. Están en `app/temas.py`, `app/serie_html.py`, `app/estados_html.py`, `app/productos_html.py`, `app/sectores_html.py` y `app/mundo_html.py`, y cada una tiene su prueba con datos distintos en `tests/test_temas.py` y `tests/test_sectores.py`. La explicación que va debajo del título en Precios, Tasas, Producción y Empleo es la de la Carta; sus umbrales están en [carta.md](carta.md).

Las comparaciones se hacen con la cifra redondeada, como se lee en la página: 4.004 se lee 4.00 y no está arriba de 4 %.

| Título | Condición |
|---|---|
| Precios: arriba, dentro o abajo del rango | El rango de Banxico, de 2 a 4 %. Usa la quincena si es más nueva que el mes. |
| Tasas: subió, bajó o mantuvo | La última decisión de Banxico. |
| Tasas: el dólar | Su cambio frente al promedio de tres meses antes. Menos de 1 %, casi no cambia; de 1 a 3 %, sube o baja un poco; de 3 % en adelante, se encarece o se abarata. |
| Tasas: «lo menos desde…», «lo más desde…» | Solo si pasó más de un año desde la última vez que la diferencia entre las dos tasas fue igual o más extrema. |
| Producción: su nivel más alto | El último dato es el máximo de la serie; a menos de 0.5 %, «casi en su máximo»; más lejos, dice cuánto falta. |
| Empleo: informales | Más de 52 %, «más de la mitad»; de 48 a 52 %, «cerca de la mitad»; menos, cuántos de cada cien. |
| Sector externo: quién vende más a Estados Unidos | Compara a México, China y Canadá en la suma de doce meses. |
| Sector externo: las exportaciones, las reservas y las remesas | Las oraciones de la Carta que hablan de ellas, con [sus mismos umbrales](carta.md#umbrales-de-cada-parte). |
| Finanzas públicas: déficit o superávit | El signo de ingresos menos gasto en doce meses. «Mayor» o «menor» compara con el mismo mes de un año antes; si uno era déficit y el otro superávit, no compara. |
| Finanzas públicas: el gasto y los ingresos en diez años | El primer dato de la gráfica y el último. Si se leen igual, «sigue en». |
| PIB por sector: quién pone más | Si el PIB creció, el sector que más puntos sumó; si cayó, el que más restó. Si ese sector puso más que el PIB completo, «y otros sectores lo frenan». Los impuestos a los productos no cuentan como sector. |
| PIB por sector: cuántos crecieron | El cambio en un año con un decimal. Un sector que se lee 0.0 no cuenta como que creció ni como que cayó. |
| Temas: cuántos están fuera de lo común | Los indicadores principales más altos o más bajos que nueve de cada diez datos de diez años, y los que están fuera del rango de Banxico. |
| Una serie: su punto más alto o más bajo | Toda la serie, no solo diez años. |
| El mundo: el lugar de México | De mayor a menor entre los países con dato, en inflación y en tasa de interés. |
| Un estado: su lugar entre los 32 | La tasa con un decimal. Dos estados con la misma cifra comparten lugar. |
| Un producto: cuánto puso o restó | Su incidencia. Menos de 0.0005 puntos, «no movió la inflación». |

## Qué series no llevan regla

Además de las que casi siempre crecen (`CRECEN` en `app/fichas.py`), no la llevan las que tienen menos de ocho datos en diez años, como la pobreza: con tan pocos, «ocho de cada diez» no dice nada. En su lugar va la línea de esos diez años y lo que valía al principio; el renglón dice, como en los demás, de dónde viene.

En una lista, lo que comparten todos los renglones de un grupo, de cuándo son y qué miden, se dice una vez en su encabezado (`grupo`, en `app/renglones.py`). La palabra va en negritas solo si el dato está fuera de lo común.
