# El dólar, Banxico, el PIB y el IGAE

Pronósticos de cuatro cosas que no son la inflación: el promedio mensual del dólar, la próxima decisión de Banxico, el crecimiento del PIB en el trimestre en curso y el del IGAE antes de que se publique. Las reglas generales son las de [`lab/README.md`](../README.md): lo que se sabía en cada fecha, una regla simple que hay que superar, la encuesta de Banxico como rival y el promedio de los modelos propios como pronóstico oficial.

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
- **Lo que no está.** El IGAE, que casi determina el PIB, y la confianza del consumidor. No se encontraron copias públicas de cómo se veían en cada fecha, y usarlos con sus cifras de hoy sería hacer trampa. Las del IGAE aparecieron después, en los boletines de INEGI, y se usan en su propio pronóstico; los modelos del PIB no cambiaron.
- **La banda** sale de los errores propios de los últimos 40 trimestres y pide al menos 20.

**Muestras.** Desde el segundo trimestre de 2014, cuando empieza la encuesta con ajuste estacional; sin 2020 ni 2021; y desde 2022.

### Lo que comparten

- **Qué cuenta como mejor.** La prueba de Diebold y Mariano con la corrección de Harvey, Leybourne y Newbold, igual que en la inflación: sobre el error al cuadrado en el dólar y el PIB, y sobre el RPS en las decisiones. Con p menor que 0.05 la diferencia es difícil de atribuir al azar.
- **La encuesta y los modelos no saben lo mismo.** Los especialistas contestan en la segunda mitad del mes y los modelos del dólar usan el último día. Eso favorece a los modelos. Para medir cuánto, se repite la regla simple del dólar con el FIX del día 20 y se reporta en su ficha; no compite.

## La actividad antes de que salga: la especificación, fijada el 2 de enero de 2027

El IGAE sale casi dos meses después del mes que mide. Aquí se pronostica esa primera cifra, se dice qué dato movió el pronóstico y se califica contra una regla simple y contra el indicador que INEGI publica con el mismo propósito, el IOAE.

Esto se escribió antes de calcular el error de cualquier modelo propio y antes de mirar qué tanto se parece cada dato al IGAE. Lo que se vio antes fue lo necesario para elegir los datos: qué boletines existen, desde cuándo, qué día salió cada uno y cómo están redactados. Del rival sí se conocía el error que INEGI reporta en su [nota sobre estos métodos](https://intranet.inegi.org.mx/docs/notas/2026/coloquio/Métodos_de_nowcasting_en_el_INEGI.pdf).

**Por qué ahora sí.** La especificación de diciembre dejó fuera al IGAE porque no había encontrado copias públicas de cómo se veía en cada fecha. Las hay: INEGI conserva el boletín con que publicó cada mes desde enero de 2014, y ahí está la primera cifra.

**Qué se pronostica.** Cuánto cambia el IGAE frente al mes anterior, con ajuste estacional, en la primera cifra que publica INEGI. Se usa el cambio mensual y no el anual porque el anual arrastra lo que pasó hace un año, que ya se conoce: un pronóstico del cambio anual puede acertar solo por el efecto base. La página también dice a cuánto equivale en un año.

**Cuándo.** En dos momentos. *Un mes antes*, el primer día del segundo mes que sigue al que se mide: ya salieron el IGAE del mes anterior, las exportaciones y la industria de Estados Unidos. Y *en la víspera*, un día antes de la publicación: ya salió la industria de México y, a veces, el comercio y los servicios.

**Los datos.** Todos en cambio mensual, con ajuste estacional y en su primera cifra:

| Dato | De dónde | Cuándo sale |
|---|---|---|
| IGAE del mes anterior | Boletín de INEGI | Alrededor del día 23 del mes siguiente |
| Industria de Estados Unidos | La primera edición de la OCDE que trae el mes, con datos de la Reserva Federal | A mediados del mes siguiente |
| Exportaciones totales, en dólares | Boletín de INEGI, cifras oportunas | A fines del mes siguiente |
| Actividad industrial | Boletín de INEGI | Alrededor del día 11 del segundo mes |
| Comercio al por mayor y al por menor | Boletín de INEGI | Alrededor del día 20 del segundo mes |
| Servicios privados no financieros | Boletín de INEGI | El mismo día que el comercio |

- **Solo cuenta lo que ya había salido.** El comercio y los servicios salieron el mismo día que el IGAE o después en una tercera parte de los meses. En esos no se usan, aunque hoy se conozcan. La fecha es la que trae impresa cada boletín.
- **Por qué la primera cifra también para estimar.** Koenig, Dolmas y Piger ([2003](https://ideas.repec.org/a/tpr/restat/v85y2003i3p618-628.html)) muestran que las ecuaciones se deben estimar con lo que se publicó en cada fecha y no con la serie ya corregida, porque lo que se quiere traducir es la primera cifra de un dato en la primera cifra de otro.

| Competidor | Qué hace |
|---|---|
| Lo normal (la regla simple) | El cambio mensual mediano de los últimos diez años. Es la mediana y no el promedio porque un solo mes, abril de 2020, mueve el promedio más que varios años de crecimiento |
| Indicador oportuno de INEGI | Su estimación más nueva para ese mes, entre las que ya había publicado. El cambio mensual lo publica desde junio de 2021 |
| Puente | El IGAE contra la industria, el comercio y los servicios que ya salieron. Mientras no sale la industria, la completa otra ecuación con las exportaciones, la industria de Estados Unidos y la industria del mes anterior |
| Factor común | Lo que tienen en común los datos del mes que ya salieron: su primer componente principal. El IGAE se estima contra él. Es la idea del IOAE y de Corona, González-Farías y López-Pérez ([2021](https://arxiv.org/abs/2101.10383)) |
| Todos los datos | Una regresión con todos los datos que ya salieron, más el IGAE y la industria del mes anterior, que encoge los coeficientes hacia cero (ridge) |
| Promedio | El de los tres modelos propios, y es el pronóstico oficial |

- **Ventana de diez años,** con al menos cinco. Los boletines empiezan en enero de 2014, así que el primer mes que se puede pronosticar es enero de 2019.
- **Los meses extremos no estiman.** La misma vara que en el PIB: un mes no entra en una ecuación si alguno de sus datos está a más de seis rangos intercuartílicos de la mediana de su ventana.
- **Cuánto se encogen los coeficientes** lo decide, en cada mes, el error de dejar fuera un dato a la vez dentro de la ventana, entre siete castigos fijos: 1, 3, 10, 30, 100, 300 y 1000, con las variables estandarizadas.
- **La banda** sale de los errores propios de los últimos 60 meses y pide al menos 24.

**Qué dato lo movió.** El pronóstico oficial se vuelve a calcular cada vez que sale un dato, con el mismo método, y lo que cambia se le atribuye a ese dato. El punto de partida es la regla simple y el orden, el de publicación: IGAE e industria del mes anterior, industria de Estados Unidos, exportaciones, industria, y comercio con servicios. La suma de los cambios es exactamente la diferencia entre la regla simple y el pronóstico. Es la idea de separar las noticias de Bańbura y Modugno ([2014](https://ideas.repec.org/p/ecb/ecbwps/20101189.html)), pero recalculando en lugar de despejar. Con todo el historial se reporta cuánto mueve cada dato en promedio y cuánto baja el error después de cada uno, también si no baja.

**Muestras.** Desde enero de 2019; esos mismos meses sin 2020 ni 2021; desde 2022; y, para comparar con INEGI, solo los meses en que publicó su estimación mensual.

**Qué se espera encontrar.** La industria es casi un tercio del IGAE, así que en la víspera debería ganarse con claridad a la regla simple. Un mes antes, poco. Ganarle a INEGI sería una sorpresa: su modelo usa muchos más datos.

## Fichas

La tabla completa y al día está en [`pronosticos/variables.md`](../../pronosticos/variables.md); estas cifras son del 29 de diciembre de 2026 y, las del IGAE, del 2 de enero de 2027. Todo es historial reconstruido: qué habría dicho cada modelo con lo que se sabía entonces. Lo sellado se cuenta aparte.

### El dólar

La raíz del error cuadrático medio, en porcentaje, desde enero de 2008.

| Error | Sin cambio | Encuesta de Banxico | Paridad de tasas | Poder de compra | Promedio | Banda de 80 % |
|---|---:|---:|---:|---:|---:|---:|
| Mes siguiente (227 meses) | 2.364 | 3.130 | 2.371 | 2.361 | 2.361 | contuvo 80 de 100 |
| A 12 meses (226 meses) | 11.167 | 11.478 | 11.394 | 11.146 | 10.785 | contuvo 73 de 100 |

- **Nadie le gana a suponer que el dólar no cambia.** Es lo que se esperaba. A 12 meses el promedio se equivoca 3 % menos, y esa diferencia puede ser azar.
- **La ventaja sobre la encuesta en el mes siguiente es casi toda de fecha.** El promedio se equivoca 25 % menos, pero sabe el último FIX del mes y los especialistas contestan antes. Con el FIX del día 20, la regla simple tiene un error de 3.080, casi el de la encuesta. A 12 meses la fecha pesa poco: 11.350 con el FIX del día 20.
- **La banda es lo útil.** A un mes ha contenido lo que promete. A 12 meses se queda corta, y casi tres de cada cuatro veces que falló fue porque el dólar subió más: conviene leer su orilla de arriba con más cuidado que la de abajo.

**Paridad de tasas**

- **Para qué sirve.** Es, más o menos, el precio al que hoy se puede cerrar un dólar futuro. Sirve de vara a quien compara una cotización.
- **Datos.** El FIX, la tasa objetivo de Banxico y la tasa efectiva de fondos federales de la Reserva Federal.
- **Cuándo no usarla.** Como apuesta de hacia dónde va el peso. Con tasas más altas en México siempre dice que el peso se va a depreciar, y desde 2020 el dólar ha estado en promedio 6 % abajo de lo que decía.

**Poder de compra**

- **Para qué sirve.** Recordar si el peso está caro o barato frente a sus últimos 15 años.
- **Datos.** El FIX, el INPC y el IPC de Estados Unidos.
- **Cuándo no usarlo.** A un mes: es casi idéntico a no mover nada. Y cuando cambió algo de fondo en la economía, porque da por hecho que el promedio de antes sigue siendo lo normal.

**Promedio**

- **Para qué sirve.** Es el pronóstico oficial. Los dos modelos suelen equivocarse hacia lados distintos a 12 meses, y por eso su promedio se equivoca menos que cualquiera de los dos.
- **Cuándo no usarlo.** En una crisis. En marzo de 2020 esperaba 19.78 pesos y el dólar promedió 22.38. Ningún modelo del dólar avisa de un salto así.

### La próxima decisión de Banxico

La calificación RPS, de 0 a 1, en 122 decisiones desde enero de 2012. Menos es mejor. En 60 se quedó igual, en 32 bajó y en 30 subió.

| Momento | Lo de otras veces | Economía | Mercado | Bosque aleatorio | Promedio | Acertó lo más probable |
|---|---:|---:|---:|---:|---:|---:|
| Al terminar la reunión anterior | 0.117 | 0.115 | 0.110 | 0.120 | 0.109 | 87 de 122 |
| En la víspera | 0.117 | 0.109 | 0.074 | 0.091 | 0.082 | 99 de 122 |

- **Con semanas de anticipación se sabe poco.** El promedio le gana a la regla simple por 7 %, pero lo más probable acierta las mismas 87 veces.
- **En la víspera se sabe bastante más**, sobre todo por los Cetes. El error baja 30 %.
- **La encuesta es mejor cuando opina.** En las 75 decisiones en que compite tiene 0.062, contra 0.084 del promedio. La diferencia puede ser azar (p = 0.12), pero va a su favor, y las dos aciertan 60.
- **Una probabilidad alta no es un hecho.** En la víspera, cuando el promedio le dio 80 % o más a un resultado, ese resultado ocurrió 49 de 58 veces.

**Economía**

- **Para qué sirve.** Ver qué haría un Banxico que reacciona a la inflación esperada, a la subyacente y a la Reserva Federal.
- **Datos.** Las decisiones de Banxico, la inflación subyacente, la inflación esperada a 12 meses y la tasa de la Reserva Federal.
- **Cuándo no usarlo.** Solo: no se distingue de la regla simple en ninguno de los dos momentos.

**Mercado**

- **Para qué sirve.** Leer lo que ya descuentan los Cetes. En la víspera es el mejor de los modelos.
- **Datos.** Las subastas de Cetes a 28 y 91 días y la tasa objetivo.
- **Cuándo no usarlo.** Semanas antes de la reunión, y cuando Banxico decide sorprender. El 5 de noviembre de 2026 le daba 1 % a una baja, y Banxico bajó.

**Bosque aleatorio**

- **Para qué sirve.** Encontrar combinaciones que un logit no ve. Agrega algo en la víspera.
- **Datos.** Los de los dos anteriores.
- **Cuándo no usarlo.** Justo al terminar una reunión: ahí es el peor de los cuatro. Tampoco explica por qué dice lo que dice.

**Promedio**

- **Para qué sirve.** Es el pronóstico oficial.
- **Cuándo no usarlo.** Al cambiar el rumbo. Sus peores errores son la primera alza de 2015, la de febrero de 2016 y la baja de septiembre de 2013: les daba entre 3 y 7 %.
- **Lo que quedó pendiente.** El modelo de mercado le gana al promedio en la víspera. No se cambia el pronóstico oficial por haberlo visto: elegir después de mirar la respuesta hace que cualquier modelo parezca bueno.

### El PIB del trimestre en curso

La raíz del error cuadrático medio, en puntos, contra la primera cifra publicada.

| Muestra y momento | Lo normal | Encuesta de Banxico | Inercia | Puente | Estados Unidos | Promedio |
|---|---:|---:|---:|---:|---:|---:|
| Sin 2020 ni 2021, al empezar el trimestre (42) | 0.588 | 0.588 | 0.582 | 0.571 | 0.640 | 0.584 |
| Sin 2020 ni 2021, al cerrar el trimestre (42) | 0.589 | 0.533 | 0.603 | 0.444 | 0.595 | 0.486 |
| Todo desde 2014, al cerrar el trimestre (50) | 3.130 | 0.928 | 3.543 | 1.206 | 2.349 | 2.325 |

- **Al empezar el trimestre nadie sabe nada.** Todos se equivocan casi lo mismo que quien repite el promedio de diez años.
- **Al cerrarlo sí.** El promedio se equivoca 17 % menos que la regla simple y es difícil atribuirlo al azar. Con la encuesta la diferencia, de 9 %, puede ser azar.
- **En la pandemia ganó la encuesta, y por mucho.** Los especialistas sabían que había un cierre; los modelos solo veían datos de dos o tres meses antes. Para el segundo trimestre de 2020, que cayó 17.3 %, la encuesta esperaba −13.2 % y el promedio −5.0 %.
- **La banda de 80 %**, sin 2020 ni 2021, ha contenido 93 de cada 100 datos: es más ancha de lo necesario.

**Inercia**

- **Para qué sirve.** De vara: es lo que dice el PIB de sí mismo. Sin 2020 ni 2021 no mejora a la regla simple.
- **Datos.** Solo el PIB.
- **Cuándo no usarla.** Después de un golpe grande. Para el tercer trimestre de 2020 esperaba otra caída, de 5.4 %, y el PIB creció 12.0 %.

**Puente**

- **Para qué sirve.** Es el que más ayuda al cerrar el trimestre, igual que en el trabajo de Gálvez-Soriano.
- **Datos.** La industria y el comercio al menudeo de México, en la edición de cada mes que guarda la OCDE.
- **Cuándo no usarlo.** Cuando el trimestre lo deciden los servicios o el campo, que no ve.

**Estados Unidos**

- **Para qué sirve.** Aporta un mes más de datos que las series mexicanas y avisó de parte de la caída de 2009.
- **Datos.** La producción industrial de Estados Unidos, también en la edición de cada mes.
- **Cuándo no usarlo.** Solo: no le gana a la regla simple.

**Promedio**

- **Para qué sirve.** Es el pronóstico oficial.
- **Cuándo no usarlo.** Cuando se sabe de un hecho que todavía no llega a los datos, como un cierre o un desastre. Ahí conviene más la encuesta.

### El IGAE del mes, antes de que salga

La raíz del error cuadrático medio, en puntos, contra la primera cifra publicada.

| Muestra y momento | Lo normal | INEGI | Puente | Factor común | Todos los datos | Promedio |
|---|---:|---:|---:|---:|---:|---:|
| Sin 2020 ni 2021, un mes antes (70) | 0.533 | — | 0.529 | 0.493 | 0.501 | 0.499 |
| Sin 2020 ni 2021, en la víspera (70) | 0.533 | — | 0.397 | 0.405 | 0.349 | 0.356 |
| Todo desde 2019, en la víspera (94) | 2.212 | — | 0.826 | 1.794 | 1.123 | 1.193 |
| Cuando también lo estimó INEGI, en la víspera (67) | 0.602 | 0.467 | 0.440 | 0.446 | 0.392 | 0.404 |

- **En la víspera se sabe bastante.** El promedio se equivoca 33 % menos que la regla simple, y es difícil atribuirlo al azar.
- **Un mes antes, muy poco.** La ventaja es de 6 %. Se distingue del azar, pero no alcanza para decidir nada con ella.
- **Con INEGI es casi un empate.** El promedio se equivoca 13 % menos en 67 meses, aunque puede ser azar (p = 0.05), y desde 2022 la diferencia es de 3 %. Además la comparación nos favorece: INEGI publica su estimación unos cuatro días antes, y en cuatro de cada cinco meses todavía no salían el comercio ni los servicios.
- **Con la pandemia, la ventaja es grande y no prueba nada.** El error baja 46 %, pero la mayor parte viene de unos cuantos meses y por eso la prueba no lo distingue del azar. Para abril de 2020, que cayó 17.3 %, el promedio esperaba −7.7 %.
- **La banda de 80 %**, sin 2020 ni 2021, ha contenido 88 de cada 100 datos: es algo más ancha de lo necesario.
- **Lo que quedó pendiente.** «Todos los datos» le gana al promedio en la víspera y sí se distingue de INEGI. No se cambia el pronóstico oficial por haberlo visto.

Cuánto enseña cada dato, en la víspera y sin 2020 ni 2021. El mes por mes está en [`pronosticos/igae_pasos.csv`](../../pronosticos/igae_pasos.csv).

| Después de conocer | Error | Cuánto mueve el pronóstico | Fue el que más movió |
|---|---:|---:|---:|
| Ningún dato del mes | 0.533 | — | — |
| El mes anterior | 0.525 | 0.06 puntos | 7 de 70 |
| La industria de Estados Unidos | 0.525 | 0.02 puntos | 1 de 70 |
| Las exportaciones | 0.499 | 0.06 puntos | 2 de 70 |
| La industria de México | 0.378 | 0.23 puntos | 44 de 70 |
| El comercio y los servicios | 0.356 | 0.18 puntos | 16 de 70 |

- **Hay que esperar a la industria.** Antes de ella el error casi no baja. Después, baja una cuarta parte de golpe.
- **El orden cuenta.** Lo que se atribuye a un dato depende de lo que ya se sabía cuando salió. Si el comercio saliera primero, se llevaría parte de lo que hoy se lleva la industria.

**Puente**

- **Para qué sirve.** Es el que mejor aguantó 2020, porque traduce la caída de la industria tal cual y no la modera.
- **Datos.** La industria, el comercio y los servicios de México. Mientras no sale la industria, la calcula con las exportaciones y la industria de Estados Unidos.
- **Cuándo no usarlo.** Un mes antes: ahí no mejora a la regla simple.

**Factor común**

- **Para qué sirve.** Da un pronóstico aunque falten datos, y un mes antes es el que menos se equivoca, si bien por poco.
- **Datos.** Exportaciones, industria de México y de Estados Unidos, comercio y servicios.
- **Cuándo no usarlo.** Solo, en la víspera: es el que más se equivoca de los tres.

**Todos los datos**

- **Para qué sirve.** Es el mejor en la víspera.
- **Datos.** Los del factor común, más el IGAE y la industria del mes anterior.
- **Cuándo no usarlo.** Con pocos meses de historia, o si cambia la relación entre los datos.

**Promedio**

- **Para qué sirve.** Es el pronóstico oficial.
- **Cuándo no usarlo.** Un mes antes, para decidir algo. Y en un cierre o un desastre que pega más en los servicios que en la industria.

### Contra qué se comprobó

- **La encuesta del dólar.** Capistrán y López-Moctezuma ([Banco de México, 2008-11](https://ideas.repec.org/p/bdm/wpaper/2008-11.html), cuadro 4) reportan un error de 0.169 pesos a un mes, de enero de 2002 a abril de 2008. En los mismos 76 meses aquí sale 0.171. No es idéntico porque ellos usan el promedio de los especialistas y este sitio la mediana.
- **El promedio mensual del FIX**, calculado con los datos diarios, coincide con el que publica Banxico.
- **El logit ordenado** llega al mismo máximo que un método de cálculo distinto, que no usa derivadas.
- **Las primeras cifras del IGAE.** Cada boletín se lee de dos maneras, en su cuadro y en su oración, y si no coinciden no se guarda. Además, el cambio de la industria es igual al de «Actividades secundarias» que trae el boletín del IGAE en los 142 meses que se pudieron comparar. Veinte fragmentos textuales están en `tests/boletines_igae.json`.
- **Ningún modelo ve el futuro.** Una prueba cambia todos los datos posteriores a un corte por valores absurdos y comprueba que el pronóstico no se mueve.

### Límites

- **Las ediciones de la OCDE.** Entre octubre de 2000 y septiembre de 2006 guardó el PIB de México sin ajuste estacional. Por eso las rondas empiezan en el cuarto trimestre de 2006 y todas las ediciones de antes quedan fuera.
- **Tres primeras cifras llegaron tarde a la OCDE.** Las del tercer trimestre de 2023, el segundo de 2025 y el cuarto de 2025 se tomaron de una edición uno o varios meses posterior, porque las anteriores no existen o no las traen. Pueden incluir ya una corrección.
- **El INPC, la subyacente y el IPC de Estados Unidos** se usan como están hoy. No llevan ajuste estacional, así que rara vez se corrigen.
- **La encuesta de una decisión** habla del cierre del trimestre. Cuando en él caben dos reuniones, sus probabilidades son de las dos juntas.
- **La primera cifra del IGAE se corrige.** En la mitad de los meses el cambio que hoy se ve difiere en más de 0.3 puntos del que se publicó primero, casi lo mismo que se equivoca el pronóstico en la víspera. Acertar la primera cifra no es saber cuánto creció la economía.
- **El IGAE de junio de 2023** se tomó del Centro de Estudios de las Finanzas Públicas de la Cámara de Diputados, porque INEGI ya no tiene ese boletín en su página.
- **Las fechas de la industria de Estados Unidos.** La OCDE guarda una edición por mes y no el día. Se cuenta como conocida desde el primer día del mes de su edición. No adelanta nada, pues la Reserva Federal publica ese dato a mediados del mes anterior. Desde 2027 se anota el día en que apareció.

## Cambios

| Fecha | Cambio |
|---|---|
| 2026-12-29 | Primera versión, antes de calcular errores |
| 2026-12-29 | Todavía sin calcular errores: la encuesta sobre la tasa cuenta si se contestó después de la decisión anterior. Antes se pedía que fuera de un mes posterior, y eso quitaba tres de cada cuatro sin razón |
| 2027-01-02 | Se agrega el IGAE, con su propia especificación, antes de calcular errores. La de diciembre decía que no había copias públicas de sus primeras cifras; están en los boletines de INEGI. Los modelos del PIB no cambian |
| 2027-01-02 | Todavía sin calcular errores: el historial del IGAE empieza en enero de 2019 y no en noviembre de 2018. INEGI no conserva el boletín con el dato de noviembre de 2013 y las ecuaciones usan el mes anterior, así que los cinco años se completan dos meses después |
