# Cómo se escribe la Carta

La Carta es el resumen de dos minutos del observatorio y es la portada. Está pensada para un economista que entra por primera vez y para quien regresa a diario. Se escribe sola con los datos del día y siempre tiene la misma estructura. No la redacta un modelo de lenguaje: cada oración es una regla de [`app/carta.py`](../app/carta.py), con una condición fija. Con los mismos datos sale siempre el mismo texto.

La conclusión no la escriben las reglas. La escribe el autor, a mano, en [el cuaderno](cuaderno.md).

## El camino de un dato

| Paso | Qué pasa | Dónde está |
|---|---|---|
| 1. Entra la serie | Se lee de la fuente oficial y se valida. | `app/panel.py` |
| 2. Se junta con su ficha | Cómo se llama en una oración, si está desestacionalizada, si es real o nominal, qué rango la juzga, cuánto tarda en publicarse. No cambia cuando llega un dato. | `app/fichas.py` |
| 3. Se calcula lo que cambió | El cambio, qué tan raro es y desde cuándo no se veía algo así. | `Dato`, en `app/carta.py` |
| 4. Se aplican las reglas | Cada parte tiene las suyas, escribe su encabezado y propone un titular. | `_actividad`, `_empleo`, `_precios`, `_banxico`, `_dolar`, `_finanzas`, `_vigilar`, `_resumen`, y las seis de «[Lo que dicen otras series](#lo-que-dicen-otras-series)» |
| 4b. Se revisan todas las series | Cuáles están en su punto más alto o más bajo de diez años. | `app/raras.py` |
| 5. Se vuelve a leer cada cifra | Una segunda función busca el número en su origen. Si no coincide, esa oración no sale. | `valor` y `fallas` |
| 6. Se dibuja | Es la portada, y se lee sin JavaScript. | `app/carta_html.py`, `app/portada.py` y `app/dibujo.py` |

Si una oración se quedó fuera, el trabajo diario abre un [aviso](autor.md#cuando-algo-falla) ese mismo día.

## La estructura

La portada contesta, en este orden, qué es esto, qué pasó, cómo está la economía, por qué, qué esperamos, qué sigue y qué más hay.

| Lugar | Qué lleva |
|---|---|
| Arriba de todo | Una línea que dice qué es el sitio, quién lo hace y cómo se comprueba. |
| El titular | La noticia más fuerte, sea del tema que sea, con la gráfica grande de ese tema y diez años de historia. |
| La economía en cinco cifras | Crecimiento, desocupación, inflación, tasa de Banxico y dólar. Cada una con su periodo, el dato anterior, su regla de diez años (los cortes están en [`docs/diseno.md`](diseno.md)) y contra qué se compara. |
| Siete partes | Crecimiento, Empleo, Precios, El precio del dinero, El tipo de cambio, Finanzas públicas y Qué vigilar. |
| Lo que casi no se ve | Las series que están en su punto más alto o más bajo de diez años, sean del tema que sean. |
| Qué esperamos | Nuestros pronósticos junto a la encuesta de Banxico, con el error de los dos. |
| Para pensar | Una pregunta que las reglas no contestan. |
| Qué más puedes hacer aquí | Cuatro puertas al resto del sitio, y al final de dónde sale cada cifra. |

**El orden de los temas** va de la economía real a lo financiero: primero si se produce más, luego quién trabaja, qué pasa con los precios, qué hace Banxico con la tasa y cómo queda el dólar. Las finanzas públicas van al final porque cambian despacio, y por lo mismo no proponen titular. El titular puede ser de cualquier tema; el orden de las cifras y de las partes no cambia, para que quien regresa sepa dónde buscar.

**Lo que se espera** de cada cifra sale del consenso guardado para ese dato. Si no hay, es lo que la encuesta de Banxico espera para el cierre del año; desde noviembre, para el del año siguiente. La desocupación lleva al lado la informalidad, porque sola engaña. En la Carta de otra fecha no se usa la encuesta, porque la guardada es la de hoy.

**Cada parte** abre con un encabezado que la resume, dice lo esencial, guarda el detalle detrás de un botón y lleva la figura que la explica. Lo esencial es qué pasó y lo que sostiene el encabezado; todo lo demás es detalle:

| Parte | Lo esencial | El detalle |
|---|---|---|
| Crecimiento | El PIB del último trimestre, cuántos sectores crecieron y cuál pesó más. | El dato del mes, la distancia al nivel más alto y la inversión. Las exportaciones y la construcción, si se salen de lo común. Si el mes contradice al trimestre, o si no hay PIB, el mes es esencial. |
| Empleo | La desocupación y cuántos ocupados son informales. | Los puestos del IMSS, quién necesita más horas y el aviso de que la desocupación casi siempre es baja. |
| Precios | La inflación, el producto que más pesó, la subyacente y la no subyacente. | Lo que se esperaba, la sorpresa y el cambio de la quincena o del mes. |
| El precio del dinero | La última decisión, la tasa real y el rango neutral. | La votación, qué no se sabía ese día, la Reserva Federal y el crédito. |
| El tipo de cambio | El precio, su cambio en tres meses y lo que cuestan cien dólares. | Su gráfica, las reservas y las remesas. |
| Finanzas públicas | El déficit y la deuda. | El déficit sin intereses, los intereses, los ingresos y el gasto. |

**Sale lo esencial**, y un botón abre el detalle de cada tema; su texto nombra lo que hay adentro ese día. En una pantalla grande los temas van en dos columnas, como en una primera plana, y el dibujo pequeño de cada uno está a la vista (`A_LA_VISTA`, en `app/carta_html.py`); en el celular también lo abre el botón. Hasta diciembre de 2026 la computadora enseñaba todo junto: 1,527 palabras y 206 cifras. Funciona sin JavaScript, y en un navegador que no conoce la regla que lo esconde (`:has`) sale todo abierto. Cuando la noticia del día es la inflación, la figura que dice de dónde salen sus puntos queda a la vista. Una oración del detalle tiene que entenderse sola, porque se lee aparte de las esenciales.

Las figuras:

| Parte | Figura |
|---|---|
| Crecimiento | Los sectores que más sumaron y los que más restaron al PIB del último trimestre, con la cuenta de `/sectores`. |
| Empleo | De cada cien ocupados, cuántos son informales. |
| Precios | Cuántos puntos de la inflación ponen la subyacente y la no subyacente, y los cuatro productos que más la empujaron y la frenaron. |
| El precio del dinero | La tasa sin la inflación que se espera, contra el rango neutral, y la tasa junto a la de la Reserva Federal. |
| El tipo de cambio | Los últimos dos años. |
| Finanzas públicas | Ingresos, gasto, déficit y deuda contra un año antes, y diez años de déficit. |

La portada no repite la oración que ya es encabezado ni la gráfica que ya salió en grande. El resumen de dos oraciones, con el PIB, la desocupación, la inflación, la tasa y el dólar, tampoco sale: es lo que dicen las cinco cifras. Se conserva en la API y al compartir, y sale en la portada solo si faltan ellas. El tablero que gira tampoco repite las cinco cifras.

En un día sin cambios grandes no hay gráfica grande. Si en la semana no salió nada, la página lo dice y da la fecha del siguiente dato. Si las fuentes llevan más de dos días sin contestar, avisa de cuándo son las cifras.

Hay tres tipos de oración y la página los distingue:

- **Dato:** lo que dice la fuente, o una cuenta directa con ella.
- **Lectura:** lo que interpretamos nosotros, con un umbral fijo de este documento.
- **Pronóstico:** una cifra sellada del Laboratorio, con su banda de 80 %.

## Qué tan grande es un cambio

El verbo depende de la historia de la serie, no de una impresión. Se compara el último cambio, sin signo, con todos los cambios de un periodo al siguiente de los últimos diez años:

| De cada cien cambios, cuántos fueron menores | Verbo |
|---|---|
| Menos de 40 | subió un poco, bajó un poco |
| De 40 a 89 | subió, bajó |
| 90 o más | saltó, cayó |

Si las dos cifras publicadas son iguales, «se mantuvo». El cambio se calcula con las cifras redondeadas, como lo haría quien lee.

## Umbrales de cada parte

**Crecimiento**
- El PIB va primero, con su trimestre, y se cuenta cuántos de los veinte sectores crecieron y cuál sumó más. Si el PIB cae, cuántos cayeron y cuál restó más. Es un cálculo propio con cifras originales de INEGI.
- El encabezado dice que la economía «crece» o «produce menos» si el PIB cambió medio punto o más en un año, y que «casi no crece» si cambió menos. Es un corte editorial.
- «Casi en su nivel más alto»: el nivel mensual de actividad está a menos de 0.05 % de su máximo. Si está más lejos, se dice cuánto.
- Si el último trimestre y el último mes van en sentidos contrarios, y los dos por medio punto o más, el encabezado dice los dos.
- Después va el dato mensual (IGAE): su cambio en un año, su cambio en el mes y la distancia al nivel más alto de la serie.
- Efecto base: se avisa si el mismo mes del año anterior había caído más de 0.5 % y ahora crece más de 2 %.
- La inversión se menciona si cambió 5 % o más en un año.
- Propone titular en tres casos: pasa de crecer a caer o al revés, su cambio está entre los cinco más grandes de cada cien, o el mes fue muy fuerte después de un año de caída.

**Empleo**
- El encabezado usa la palabra de la regla de diez años para la desocupación (muy baja, baja, en lo normal, alta o muy alta) y la parte de los ocupados que son informales, si es de 42 % o más.
- Se avisa que la desocupación «casi siempre es baja» cuando está entre las tres décimas partes más bajas de diez años, y se da la informalidad al lado.
- Los puestos del IMSS van con su cambio en un año. Son cifras originales.
- Para el titular se juzga el promedio de tres meses contra el de los tres anteriores, porque una encuesta brinca de un mes a otro. Tiene que estar entre los cinco cambios más grandes de cada cien.

**Precios**
- Manda el dato que salió al último: el de la quincena o el del mes.
- «Sorpresa grande»: 0.13 puntos o más de distancia con lo esperado. En el dato mensual se compara con la encuesta de Banxico. De las 120 sorpresas entre diciembre de 2016 y noviembre de 2026, una de cada cinco llegó a 0.13 y una de cada diez a 0.17.
- «Es general»: el cambio no fue pequeño y la subyacente se movió en el mismo sentido, al menos la mitad. Si no, se dice que viene de productos volátiles.
- «La presión es mayor de lo que parece»: la subyacente está más de medio punto arriba de la general.
- Se nombra al producto que más pesó solo si explica la cuarta parte del cambio de los precios o más, y si los precios se movieron más de 0.1 %.
- Las cuentas por producto existen desde la segunda quincena de agosto de 2024, cuando empezó la canasta actual.
- La no subyacente son frutas, verduras, carnes, pescado, huevo, energía y tarifas del gobierno. INEGI publica su cambio en el boletín, pero no en la serie que lee el sitio, así que se calcula con los 292 productos. Existe desde agosto de 2025, un año después de la canasta actual; antes no se dice nada.
- La figura de los puntos sale si la inflación es de 0.5 % o más y ninguna de las dos partes resta.
- El encabezado es si el alza o el alivio es general. Si el cambio fue pequeño, dónde está la inflación frente al rango de Banxico.

**El precio del dinero**
- La tasa, la votación y los votos en contra salen del comunicado de cada decisión.
- Si la inflación salió hasta 14 días después de la decisión, se avisa que Banxico no la conocía.
- La tasa real es la tasa objetivo menos la inflación que se espera a un año. Es un cálculo propio y se omite si la encuesta tiene más de 45 días.
- El encabezado es si la tasa frena o empuja. «Frena» o «empuja» sale de comparar esa tasa real con el rango que Banxico publica como neutral: de 1.8 a 3.6 % desde agosto de 2024. En fechas anteriores se usa el rango vigente entonces, y antes de mayo de 2018 no se dice nada.

**El tipo de cambio**
- Se compara con el promedio de tres meses atrás. La lectura sobre importaciones y remesas aparece, y es el encabezado, si el cambio es de 3 % o más. Con menos, el dólar «se ha movido poco».
- Con un cambio de 3 % o más, el detalle dice además cuánto suma a la inflación en un año un dólar diez por ciento más caro, con su margen de 90 %. Es la estimación de [Qué pasa si](herramientas.md#qué-pasa-si-que-pasa-si). Sale solo si la parte baja del margen pasa de 0.05 puntos y en las Cartas posteriores a la fecha en que se estimó.
- Solo puede ser titular si el cambio del mes está entre los diez más grandes de cada cien.

**Finanzas públicas**
- Todo va en doce meses y como parte del PIB; la deuda, al cierre del mes. Los intereses y lo que quedaría sin ellos van juntos en una oración.
- El encabezado compara el déficit con el de un año antes, redondeados a una décima: mayor, menor o igual.

**Lo que dicen otras series**

Son siete preguntas que se contestan con series que el sitio ya tenía y la Carta no usaba. Van siempre en el detalle, no cambian el encabezado de su parte y no proponen titular. «Fuera de lo común» es aquí lo mismo que en [Temas](temas.md): más alto, o más bajo, que nueve de cada diez datos de los últimos diez años.

| Pregunta | Qué se dice y cuándo | La lectura |
|---|---|---|
| ¿El auge de las exportaciones llega a las fábricas? | Su cambio en un año y el de las importaciones, en dólares, solo si el promedio de tres meses está fuera de lo común y el último mes va en el mismo sentido. Después, lo que producen las fábricas y el empleo de la industria exportadora. | «También se ve en lo que producen las fábricas» si el promedio de tres meses de las manufacturas está, para el mismo lado, más lejos que siete de cada diez datos. Si no, «no se ve». |
| ¿Cuánto cobra Estados Unidos por lo que México le vende? | Siempre: el arancel efectivo de México, hoy y un año antes, y el de todos los países. Es lo que se calculó de arancel entre todo lo que entró, pagara o no. | No hay. Que el de México sea menor que el de todos es una cuenta que se ve sola; cuánto pesa en las exportaciones no se sabe con estas cifras. |
| ¿Quién está construyendo? | El cambio de la construcción en un año, con la misma condición, y la inversión extranjera nueva de cuatro trimestres contra la de un año antes. | Si la construcción crece fuera de lo común y la inversión extranjera nueva está entre las tres décimas partes más bajas de diez años, «el impulso no parece venir de dinero nuevo de fuera». |
| ¿Queda gente por emplear? | Siempre: cuántos ocupados necesitan y pueden trabajar más horas, contra un año antes. | No hay. Se dice, como cuenta, si son más del doble que los desocupados: 2.2 veces o más, para que la diferencia entre una cifra original y una desestacionalizada no la cambie. |
| ¿Cómo responde el crédito a la tasa? | Siempre: el crédito de los bancos sin inflación, hoy y un año antes, y por destino. | Solo si la tasa cambió medio punto o más en ese año. El crédito crece más, o menos, si cambió un punto o más; si no, casi igual. Es una comparación y no una causa. De 2012 a 2026, cuando los dos se movieron así, tres de cada diez meses fue como se espera, con más crédito si la tasa baja y menos si sube. En los otros siete fue al revés, quizá porque Banxico suele subir la tasa cuando la economía va fuerte. |
| ¿Alcanza el colchón externo? | Siempre: cuántos meses de importaciones pagan las reservas, hoy y un año antes, con el promedio de doce meses. Si alcanzan para menos aunque hayan crecido, se dice. | Más, o menos, de los tres meses que suelen usarse como mínimo. Es la regla tradicional que describe el [Fondo Monetario Internacional](https://www.imf.org/en/news/articles/2015/09/28/04/53/sopol040711b), pensada sobre todo para países de bajos ingresos. |
| ¿Cuánto compran aquí las remesas? | Siempre: su cambio en un año en dólares, y en pesos sin inflación. | Solo si van en sentidos contrarios: llegan más dólares y compran menos, o al revés. |

Las series van con su último dato, que no siempre es del mismo mes, y cada oración dice de cuándo es. Las exportaciones van sin efectos de temporada, así que su cambio no es el de los titulares de prensa: en noviembre de 2026 fue de 40.2 % y el original, de 44.3 %.

**Lo que casi no se ve**
- Todos los días se revisan todas las series. Entra la que está en su punto más alto o más bajo de diez años, con los decimales con que se escribe. Los periodos seguidos con la misma cifra cuentan como uno, porque una tasa se queda meses en el mismo lugar.
- Las que casi siempre crecen (`CRECEN`) se juzgan por su cambio en un año.
- Hacen falta 40 datos en diez años, es decir, todos los trimestres: con menos, ser el más alto no es raro. Por eso no entran las anuales ni las que salen de la ENOE. Tampoco entran los salarios de la OCDE, por su salto sin explicar, ni una serie atrasada, ni el nivel de la actividad y el número de puestos del IMSS, porque su cambio en un año ya es otra serie.
- No se repite la que ya lo dice en otra parte de la Carta.
- Si nunca había estado así, dice «desde al menos 2000», o el año en que empieza aquí la serie: el organismo puede tener datos más viejos.
- Va primero la que lleva más tiempo sin estar así. Sale una por grupo de su tema, hasta cuatro; las demás se abren con un botón.
- **No es una alarma.** Muchas series tienen tendencia, así que siempre hay alguna en su máximo: de 2012 a 2026, la mitad de los meses tuvo entre cuatro y nueve. La página lo dice al lado.

**Qué vigilar**
- «El alza será más general si la subyacente sigue subiendo» aparece cuando la inflación subió y la subyacente se movió menos de la mitad.
- «Falta ver si baja del 4 %» aparece cuando la inflación bajó y sigue arriba del rango. Si no toca ninguna de las dos, el encabezado es la fecha del siguiente dato.
- La tabla lleva las cuatro próximas fechas que mueven decisiones, una por dato, con lo que se espera de cada uno (`VIGILA`, en `app/portada.py`). Las demás están en `/agenda`.

**Qué esperamos**
- El error es el promedio de los pronósticos rehechos con lo que se sabía en cada fecha, el nuestro y el de la encuesta en los mismos periodos. Se enseña también cuando la encuesta nos gana, como en el PIB.
- Si después de guardar el pronóstico de inflación salió una quincena que no conocía, se avisa debajo de la tabla.

## Cómo se elige el titular

Cada parte propone uno. Gana el de más puntos:

> puntos = importancia del tema × fuerza del cambio × (1 − días desde que salió ÷ 32)

- **Importancia:** precios 3, Banxico 3, dólar 2, actividad 2, empleo 1.5. Es una decisión editorial, no una estimación.
- **Fuerza:** qué tan raro es el cambio, de 0 a 100, y hasta 90 puntos más si se sale de lo conocido, como en abril de 2020. Una decisión de Banxico vale 45 si no movió la tasa y 55 más los puntos base si la movió.
- **Puntos extra:** 70 si la inflación entra o sale del rango de 2 a 4 %; 20 si es la más alta o la más baja en más de un año.
- **Edad:** una noticia pierde fuerza cada día y a los 30 ya no encabeza.

## Errores que las reglas evitan

| Error | Qué se hace |
|---|---|
| Leer el efecto base como si fuera noticia | Si el salto anual viene de la caída del año anterior, encabeza el cambio del mes. |
| Usar en una fecha pasada algo que no se sabía | Al reconstruir se aplica el plazo habitual de publicación y se deshacen las correcciones anotadas. |
| Comparar un mes incompleto | Los promedios mensuales solo cuentan cuando termina el mes. |
| Llamar noticia al azar de una encuesta | La desocupación se juzga con promedios de tres meses. |
| Presentar un pronóstico viejo | Se omite si se selló sin conocer la última quincena. |
| Creer que si se revisan muchas series, una en su máximo es noticia | Se dice cuántas son lo común, y ninguna propone titular. |
| Usar una serie con un comportamiento sin explicar | El salario nominal de la OCDE salta entre 15 y 24 % anual de julio de 2021 a junio de 2022. Hasta saber por qué, no entra. |

## Cartas de otras fechas

`/carta/2020-05-31` reconstruye la de ese día, desde 2010. Tiene tres límites:

- Los datos son los de hoy. INEGI corrige hacia atrás series como el IGAE, y el historial de correcciones de este sitio empieza el 26 de diciembre de 2026.
- La fecha de publicación es la habitual de cada serie, no la exacta.
- La serie de la tasa de la Reserva Federal es mensual. Si la tasa cambió en el mes de la fecha, esas oraciones se omiten.

La inflación quincenal en datos abiertos empieza en 2024 y tiene huecos. Lo que falta se calcula con los índices de INEGI. En las 56 quincenas donde hay las dos, coinciden a dos decimales.

## Cómo se comprueba

`tests/test_carta.py` arma una Carta por mes desde 2010 y falla si se omite una sola oración. También compara la no subyacente con el boletín de INEGI (7.76 % y 1.775 puntos en la primera quincena de diciembre de 2026), los sectores con el cuadro 2 del PIB, y la votación y las tasas con los comunicados. Y prueba que la Carta salga aunque falte una fuente. Al escribir las reglas se revisaron 611 fechas y 13,136 cifras, sin ninguna equivocada.

Que la cifra coincida no garantiza que la frase sea la mejor lectura. Para eso conviene leer Cartas de meses conocidos: [abril de 2020](https://www.ofertaymirada.com/carta/2020-06-30), [el pico de inflación de 2022](https://www.ofertaymirada.com/carta/2022-09-30) o [la caída del peso de junio de 2024](https://www.ofertaymirada.com/carta/2024-06-30).

## Cambiar una regla

1. Escribe la condición y el umbral aquí, con el motivo.
2. Cámbiala en `app/carta.py`.
3. Corre `python -m pytest tests/test_carta.py` y lee la Carta de varias fechas con `python -m app.carta 2022-09-30`.
