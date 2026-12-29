# El dólar, Banxico y el PIB

Pronósticos de tres cosas que no son la inflación: el promedio mensual del dólar, la próxima decisión de Banxico y el crecimiento del PIB en el trimestre en curso. Las reglas generales son las de [`lab/README.md`](../README.md): lo que se sabía en cada fecha, una regla simple que hay que superar, la encuesta de Banxico como rival y el promedio de los modelos propios como pronóstico oficial.

## La especificación, fijada el 29 de diciembre de 2026

Se escribió antes de calcular el error de cualquier modelo propio. Lo único que se vio antes fue lo necesario para elegir los datos: qué series existen, desde cuándo y con cuánto retraso. Al revisar las del PIB quedó a la vista lo que decía la encuesta junto a la primera cifra de cada trimestre, así que del rival sí se conocía el desempeño aproximado; de los modelos propios, nada.

Un cambio se anota al final, con fecha y motivo.

### El dólar

**Qué se pronostica.** El promedio mensual del tipo de cambio FIX, en pesos por dólar: el del mes siguiente y el de 12 meses después.

**Cuándo.** Al terminar cada mes, con el último FIX de ese mes. La encuesta se publica en los primeros días del mes siguiente, y entonces se sella todo junto, sin usar los días que ya pasaron.

**El error** se mide en porcentaje, 100 por el logaritmo del dato entre el pronóstico. Un peso de error no es lo mismo con el dólar a 11 que a 20.

| Competidor | Qué hace |
|---|---|
| Sin cambio (la regla simple) | El último FIX conocido |
| Encuesta de Banxico | La mediana de lo que esperan los especialistas para ese mes |
| Paridad de tasas | El último FIX más la diferencia entre la tasa de Banxico y la de la Reserva Federal durante el plazo. Es lo que, más o menos, cobra el mercado por fijar hoy un dólar futuro |
| Poder de compra | El tipo de cambio real regresa poco a poco a su promedio: la mitad de la distancia en tres años. Los precios relativos se dejan como están |
| Promedio | El de los dos modelos propios, y es el pronóstico oficial |

- **La regla simple usa el último día y no el promedio del mes.** Con promedios mensuales, comparar contra el promedio anterior hace que casi cualquier modelo parezca bueno ([McCarthy y Snudden 2025, Banco de la Reserva de Australia](https://www.rba.gov.au/publications/rdp/2025/2025-09/full.html)).
- **Ningún modelo se estima.** Ca' Zorzi y Rubaszek ([2018, Banco Central Europeo](https://www.ecb.europa.eu/pub/pdf/scpwps/ecb.wp2151.en.pdf)) comparan varios con diez monedas: el que gana supone de antemano que la mitad del ajuste ocurre en tres años, porque el error de estimar esa velocidad se come la ganancia. De ahí sale el modelo de poder de compra. Ellos usan una ventana de 15 años para el promedio del tipo de cambio real; aquí es la misma, sin empezar antes de enero de 1996, un año después de que el peso empezó a flotar, y con al menos cinco años.
- **El promedio de un mes** queda a la mitad de ese mes: al mes siguiente se le cuenta medio mes de plazo, y a 12 meses, once y medio.
- **Los precios** son el INPC y el IPC de Estados Unidos hasta el mes anterior al que termina, que son los que ya se publicaron.
- **La banda a 12 meses** sale, como en la inflación, de los errores propios de los últimos diez años, en porcentaje. **La del mes siguiente** toma además en cuenta qué tan movido está el mercado: cada error pasado se divide entre la volatilidad que había entonces y se multiplica por la de hoy. La volatilidad es un promedio de los cambios diarios al cuadrado que pierde 6 % de su peso cada día, el ajuste de RiskMetrics ([J.P. Morgan 1996](https://www.msci.com/research-and-insights/paper/1996-riskmetrics-technical-document)).
- **Qué se espera encontrar.** Capistrán y López-Moctezuma ([Banco de México, 2008-11](https://ideas.repec.org/p/bdm/wpaper/2008-11.html)) ya encontraron que ni la encuesta ni otros modelos le ganan de forma clara a suponer que el dólar no cambia. Lo útil aquí es más la banda que el punto.

**Muestras.** Desde 2008, cuando la encuesta a 12 meses ya es continua; sin 2020 ni 2021; y desde 2020.

### La próxima decisión de Banxico

**Qué se pronostica.** Si en la próxima reunión la tasa objetivo baja, se queda igual o sube. No es un número sino tres probabilidades que suman 100 %.

**Cuándo.** En dos momentos. *Al terminar la reunión anterior*, con lo que se sabía ese día. Y *en la víspera*, cinco días antes de la decisión, cuando ya hay más datos y una encuesta nueva.

**La calificación** es la de probabilidades ordenadas (RPS, de Epstein): compara las probabilidades acumuladas con lo que pasó, así que decir «sube» cuando baja cuesta más que decir «se queda». Aquí va de 0, perfecto, a 1, lo peor. Boero, Smith y Wallis ([2011](https://warwick.ac.uk/fac/soc/economics/staff/gboero/bsw7_ijf_11.pdf)) la recomiendan para categorías con orden.

| Competidor | Qué hace |
|---|---|
| Lo de otras veces (la regla simple) | Con qué frecuencia Banxico bajó, esperó o subió después de una decisión como la última. A cada cuenta se le suma uno, para no dar nunca un cero |
| Encuesta de Banxico | Qué porcentaje de los especialistas espera la tasa abajo, igual o arriba de la actual al cierre del trimestre de la reunión. Solo en la víspera, y solo si la decisión anterior fue antes del día 15 del mes de la encuesta, porque las respuestas se reciben en la segunda mitad |
| Economía | Un logit ordenado con la última decisión, la inflación esperada a 12 meses, el cambio de la subyacente en tres meses, la tasa real esperada y lo que hizo la Reserva Federal desde la decisión anterior |
| Mercado | Un logit ordenado con la última decisión, los Cetes a 91 días menos los de 28 y los de 28 menos la tasa objetivo, en su última subasta |
| Bosque aleatorio | 500 árboles con las variables de los dos anteriores, un tercio al azar en cada división y al menos cinco decisiones por hoja, como el de inflación |
| Promedio | El de los tres modelos propios, y es el pronóstico oficial |

- **La historia** son las decisiones desde febrero de 2008, cuando la tasa a un día ya era el objetivo de Banxico. Cada modelo se vuelve a estimar en cada reunión con todas las anteriores. El primer pronóstico se hace cuando ya hay 40.
- **Los logit** se estiman con las variables estandarizadas y una previa normal de varianza uno en cada coeficiente. Con pocas decisiones y tres resultados, sin eso los coeficientes se disparan.
- **Por qué estas variables.** Van den Hauwe, Paap y Van Dijk ([2013](https://econpapers.repec.org/RePEc:eee:jmacro:v:37:y:2013:i:c:p:19-40)) prueban 33 para la Reserva Federal: las más útiles son la actividad, la curva de tasas y las encuestas. Aquí no entra la actividad porque se corrige después de publicarse. Para México, Téllez-León y Venegas-Martínez ([2015](https://journals.unam.mx/index.php/rie/article/view/50476)) usan un probit ordenado con los mismos tres resultados.
- **La encuesta** pregunta por el cierre del trimestre, y a veces en un trimestre caben dos reuniones: entonces habla de las dos juntas.
- **Reuniones fuera de calendario,** como las de marzo y abril de 2020: se califican como si su fecha se hubiera conocido antes. Es una ventaja para todos por igual.

**Muestras.** Desde la decisión 41; esas mismas sin 2020 ni 2021; desde 2020; y, para comparar con la encuesta, solo las decisiones en que ella compite.

### El PIB del trimestre en curso

**Qué se pronostica.** Cuánto cambia el PIB frente al trimestre anterior, con ajuste estacional, en la primera cifra que se publica. Desde 2015 esa cifra es la estimación oportuna de INEGI, un mes después de que termina el trimestre. Se califica con la primera cifra y no con la de hoy porque el PIB se corrige durante años.

**Cuándo.** En dos momentos. *Al empezar el trimestre*, con la encuesta de su primer mes: ya se conoce el PIB del trimestre anterior. *Al cerrar el trimestre*, con la encuesta de su último mes: ya hay un mes de industria y de comercio, y dos de la industria de Estados Unidos.

| Competidor | Qué hace |
|---|---|
| Lo normal (la regla simple) | El crecimiento promedio de los últimos diez años |
| Encuesta de Banxico | La mediana de lo que esperan los especialistas para ese trimestre, también con ajuste estacional |
| Inercia | El PIB contra sus trimestres anteriores, de cero a cuatro. El número lo escoge el BIC |
| Puente | El PIB contra la industria y el comercio al menudeo de México en el mismo trimestre |
| Estados Unidos | El PIB contra la producción industrial de Estados Unidos en el mismo trimestre |
| Promedio | El de los tres modelos propios, y es el pronóstico oficial |

- **Los datos son los de entonces.** Todas estas series se corrigen, así que cada pronóstico usa la edición de su mes que guarda la OCDE, y de ella solo lo que INEGI y la Reserva Federal ya habían publicado: la industria y el comercio de México hasta tres meses antes, y la industria de Estados Unidos hasta dos. Si falta una edición se usa la anterior.
- **Los meses que faltan** de un trimestre se completan con la inercia de cada serie: su cambio mensual contra los anteriores, de cero a seis, con BIC.
- **Ventana de diez años,** con al menos cinco. Un trimestre no entra en la estimación si alguno de sus datos está a más de seis rangos intercuartílicos de la mediana de su ventana. Es la misma vara con que el modelo de factores de inflación recorta valores extremos, y en la práctica deja fuera el cierre de 2020.
- **Por qué.** Gálvez-Soriano ([2020](https://ideas.repec.org/a/emx/esteco/v35y2020i2p213-265.html)) compara modelos para el PIB trimestral de México y ganan las ecuaciones puente, por encima de los de factores y de la encuesta de Banxico, en 12 trimestres. Caruso ([2018](https://ideas.repec.org/a/eee/ecmode/v69y2018icp160-168.html)) encuentra que los datos de Estados Unidos ayudan.
- **Lo que no está.** El IGAE, que casi determina el PIB, y la confianza del consumidor. No hay copias públicas de cómo se veían en cada fecha, y usarlos con sus cifras de hoy sería hacer trampa.
- **La banda** sale de los errores propios de los últimos 40 trimestres y pide al menos 20.

**Muestras.** Desde el segundo trimestre de 2014, cuando empieza la encuesta con ajuste estacional; sin 2020 ni 2021; y desde 2022.

### Lo que comparten

- **Qué cuenta como mejor.** La prueba de Diebold y Mariano con la corrección de Harvey, Leybourne y Newbold, igual que en la inflación: sobre el error al cuadrado en el dólar y el PIB, y sobre el RPS en las decisiones. Con p menor que 0.05 la diferencia es difícil de atribuir al azar.
- **La encuesta y los modelos no saben lo mismo.** Los especialistas contestan en la segunda mitad del mes y los modelos del dólar usan el último día. Eso favorece a los modelos. Para medir cuánto, se repite la regla simple del dólar con el FIX del día 20 y se reporta en su ficha; no compite.

## Cambios

| Fecha | Cambio |
|---|---|
| 2026-12-29 | Primera versión, antes de calcular errores |
| 2026-12-29 | Todavía sin calcular errores: la encuesta sobre la tasa cuenta si se contestó después de la decisión anterior. Antes se pedía que fuera de un mes posterior, y eso quitaba tres de cada cuatro sin razón |
