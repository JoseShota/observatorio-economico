# Cuánto pega cada cosa

Cuatro estimaciones que alimentan los escenarios de la página: cuánto llega del dólar a los precios, cuánto pesa Estados Unidos, cómo reacciona Banxico y cuánto frena la incertidumbre a la inversión. Dicen qué ha pasado en promedio cuando algo se mueve. No son pronósticos y no se sellan.

```bash
python -m lab.efectos.datos      # baja los insumos y los guarda en datos/efectos_insumos.json
python -m lab.efectos            # estima y escribe datos/efectos.json (alrededor de un minuto)
```

## Reglas, fijadas el 2 de enero de 2027 antes de estimar nada

1. **Primero se reproduce a Banxico.** El modelo del dólar se estima con su misma especificación y sus dos muestras, y se compara con la tabla que publicó. Si no sale lo mismo, la página usa las cifras de Banxico y dice que las nuestras no coincidieron.
2. **Cuenta como lo mismo** si se cumplen las dos cosas: a 12 meses, la inflación general y la subyacente quedan a 0.02 o menos de la cifra de Banxico en las dos muestras; y en los meses 1 a 48, las seis curvas quedan dentro del intervalo de Banxico al menos nueve de cada diez veces.
3. **Una especificación por pregunta**, la que está abajo. Las variantes se escriben aquí también y sirven para saber si la respuesta depende de una decisión nuestra, no para escoger la más bonita. Si una variante dice algo distinto, la página lo cuenta.
4. **Margen de error de 90 %** en todas. Un efecto cuyo margen incluye el cero se describe como «no se distingue de cero».
5. **Lo que ya estaba publicado se usa para comparar**, con su enlace, aunque no coincida.
6. Un cambio a estas reglas se anota al final, con fecha y motivo.

## 1. Del dólar a los precios

**De dónde sale.** [Recuadro 5 del Informe Trimestral Abril–Junio 2024](https://www.banxico.org.mx/publicaciones-y-prensa/informes-trimestrales/recuadros/%7B6A8AD7AA-8778-B81A-7E5E-9567DE49D126%7D.pdf) de Banxico, modelo de coeficientes fijos. La [tabla](https://www.banxico.org.mx/TablasWeb/informes-trimestrales/abril-junio-2024/CFC5CE39-4D94-457B-9214-37537ECA3FA4.html) de su Gráfica 1 está copiada en `datos/banxico_traspaso.json`.

**El modelo.** Un vector autorregresivo mensual, sin constante, como está escrita la ecuación de Banxico. Cuatro variables se explican entre sí con sus propios rezagos: la holgura de la economía (el indicador CP11 de Banxico), los Cetes a 28 días, el tipo de cambio y un índice de precios. Cuatro vienen de fuera y entran con su valor del mes: producción industrial, inflación y tasa de fondos federales de Estados Unidos, y el índice del Banco Mundial de materias primas sin energéticos. Todo va en variación anual, menos la holgura y las tasas. Se estima una vez por cada índice de precios: general, subyacente y no subyacente.

**Rezagos.** Los que escoja el criterio de Schwarz entre 1 y 12, todos comparados con los mismos meses.

**El choque.** Impulso-respuesta generalizado de Pesaran y Shin (1998) a un movimiento del tipo de cambio. No depende del orden de las variables.

**La elasticidad.** El cambio del nivel de precios a los τ meses entre el cambio del nivel del tipo de cambio a los τ meses. La respuesta sale en variación anual, así que el nivel se arma sumando la respuesta del mes, la de doce meses antes, la de veinticuatro y así. Banxico no escribe este paso. Hay otra lectura posible, dividir las sumas corridas de las dos respuestas, que equivale a comparar el promedio de los últimos doce niveles. Se calculan las dos. Se usa la primera, y solo si la segunda reproduce mejor la tabla de Banxico se usa la segunda, para todo. Fue la segunda.

**Muestras.** Enero de 2007 a diciembre de 2019 y a mayo de 2024, como Banxico. La nuestra, de enero de 2007 al último mes de holgura publicado, que hoy es agosto de 2026. Como los primeros meses se gastan en rezagos, la estimación empieza unos meses después.

**La holgura.** Banxico corrige el CP11 cada trimestre y publica solo los últimos años. La edición de Julio–Septiembre 2021 es la última que empieza en 2007. Para diciembre de 2019 se usa esa sola. Para las otras dos muestras, se usa la edición más reciente de su periodo (Abril–Junio 2024 y Julio–Septiembre 2026), que empieza en 2018, y los meses anteriores salen de la edición de 2021 llevada a su escala con una regresión sobre los meses que comparten. Ese empalme es nuestro. Un cambio de escala no altera el resultado del modelo; lo que puede alterarlo es que las dos ediciones no cuenten la misma historia, y por eso se reporta su correlación.

**Margen de error.** Mil muestras remuestreando los residuos, con las variables de fuera fijas y los mismos rezagos. Se reportan los percentiles 5 y 95.

**Variantes.** La muestra hasta 2019; con constante; la muestra completa sin los meses de marzo de 2020 a febrero de 2021 entre los que se ajustan; y un método distinto, proyecciones locales (Jordà, 2005): el cambio de los precios en 12 meses contra el cambio del dólar en esos mismos meses, con el movimiento del dólar del primer mes como instrumento, y como controles dos rezagos del cambio mensual de precios, dólar y holgura, y las cuatro variables de fuera.

## 2. Cuánto pesa Estados Unidos

**El modelo.** Proyección local trimestral con instrumento. El crecimiento acumulado del PIB de México entre el trimestre anterior al movimiento y un año después se explica con el crecimiento acumulado del PIB de Estados Unidos en esos mismos trimestres. El instrumento es lo que creció Estados Unidos en el primer trimestre, y los controles, dos rezagos del crecimiento de cada país. El coeficiente se lee así: por cada punto que Estados Unidos crece de más en un año, cuántos puntos de más crece México.

**Datos.** PIB desestacionalizado de los dos países, en logaritmos, desde 1996.

**La pandemia.** Los dos países cayeron a la vez por la misma causa, y eso no mide cuánto pesa uno en el otro. Se quitan las observaciones cuya ventana toca del primer trimestre de 2020 al segundo de 2021.

**Margen de error.** Errores de Newey y West con tantos rezagos como trimestres tiene la ventana.

**Variantes.** Todos los trimestres, con la pandemia; desde 2008; y la versión mensual con el IGAE y la producción industrial de Estados Unidos, a 12 meses, con tres rezagos y sin las ventanas que tocan de marzo de 2020 a junio de 2021.

**Contra lo publicado.** En el [Recuadro 5 de Julio–Septiembre 2022](https://www.banxico.org.mx/publicaciones-y-prensa/informes-trimestrales/recuadros/%7B633F188C-B018-1648-E098-FE58677D8BEE%7D.pdf), un choque de demanda en Estados Unidos sube su brecha del producto 0.18 puntos a los 12 meses y la de México, 0.24. Es decir, 1.3 puntos por cada punto.

**Con qué tener cuidado.** El coeficiente recoge todo lo que mueve a los dos países a la vez, como el petróleo o una crisis financiera. Dice qué acompaña a Estados Unidos, no solo lo que causa.

## 3. Cómo reacciona Banxico

**El modelo.** Una regla trimestral con suavizamiento: la tasa objetivo al cierre del trimestre se explica con la del trimestre anterior, la inflación subyacente anual promedio del trimestre, la holgura CP11 promedio y la tasa de la Reserva Federal al cierre. Mínimos cuadrados, del primer trimestre de 2008, cuando empieza la tasa objetivo, al último trimestre con los tres meses de holgura.

**Lo que se reporta.** La respuesta a un año y la de largo plazo por cada punto de inflación subyacente y por cada punto de la Reserva Federal. La de un año es el coeficiente por la suma de las potencias de la persistencia durante cuatro trimestres.

**Margen de error.** Newey y West con cuatro rezagos y cinco mil sorteos de los coeficientes; percentiles 5 y 95.

**Variantes.** Con la inflación esperada a 12 meses de la encuesta en lugar de la subyacente; hasta 2019.

**Contra lo publicado.** En el mismo recuadro de 2022, ante un choque de demanda en Estados Unidos la tasa de ese país sube 0.17 puntos a los 12 meses y la de México, 0.12. Ante un choque solo de la Reserva Federal, la de México no se mueve de forma distinguible de cero.

**Con qué tener cuidado.** Describe lo que Banxico ha hecho en promedio. Las tasas se mueven despacio, y con tan pocos ciclos la regla puede confundir coincidencias con reacciones.

## 4. Cuánto frena la incertidumbre a la inversión

**De dónde sale.** [Recuadro 2 del Informe Trimestral Octubre–Diciembre 2019](https://www.banxico.org.mx/publicaciones-y-prensa/informes-trimestrales/recuadros/%7B63899F93-619D-0F97-7652-6833AF464F5C%7D.pdf) de Banxico. Su índice de incertidumbre no está publicado como dato, así que esto no lo reproduce: usa su diseño con otra medida.

**La medida.** El porcentaje de respuestas de los especialistas que consulta Banxico que señalan a la incertidumbre política interna (SR15059) o a la incertidumbre sobre la situación económica interna (SR15060) como el principal obstáculo para crecer en los próximos seis meses. Es mensual desde 1999.

**El modelo.** Vector autorregresivo mensual, en este orden: tasa de fondos federales, incertidumbre, tipo de cambio, IGAE, inversión fija bruta y Cetes a 28 días. Las tasas y la incertidumbre van en nivel y lo demás en variación anual. Rezagos por Schwarz entre 1 y 12. El choque se identifica con ese orden (Cholesky), como en Banxico. Falta un control que Banxico sí tiene, la inversión pública, porque no hay una serie mensual ajustada que se pueda consultar.

**Muestra.** De julio de 2000 al último mes de inversión. Los meses de marzo de 2020 a febrero de 2022 no se ajustan, porque la variación anual de la inversión solo refleja el cierre y la reapertura.

**Lo que se reporta.** El efecto sobre la variación anual de la inversión a los 12 meses de un aumento de 10 puntos en la medida, y el mes en que pega más. Mil muestras remuestreando residuos; percentiles 5 y 95.

**Variantes.** Hasta octubre de 2019, como Banxico; con la incertidumbre cambiaria (SR15058) sumada; y con el porcentaje que dice que es mal momento para invertir (SR15034) en lugar de la medida.

**Contra lo publicado.** Banxico encontró que un aumento de una desviación estándar resta crecimiento a la inversión, sobre todo a los doce meses, y que el efecto dura unos 26.

## Los escenarios

Cada pregunta mueve su propia cuenta. Los efectos no se suman entre sí, porque cada estimación ya trae parte de las otras: cuando Estados Unidos se frena, el dólar suele subir. La única cadena es del dólar a la inflación subyacente y de ahí a la reacción acostumbrada de Banxico.

Un escenario fuera de lo que se ha visto en la muestra se marca: la página dice el movimiento más grande que hay en los datos.

## Cambios

| Fecha | Cambio |
|---|---|
| 2027-01-02 | Primera versión, antes de estimar. |
| 2027-01-02 | **El modelo del dólar va sin constante.** La primera versión de estas reglas la ponía, y con ella solo se reproducía la inflación subyacente: la general y la no subyacente salían al doble que en Banxico. La ecuación que Banxico escribe no tiene constante. Estimada tal como está escrita, las seis curvas coinciden y la prueba se cumple. Se decidió viendo únicamente la tabla de Banxico, antes de estimar la muestra hasta 2026 y las otras tres preguntas. La versión con constante se agrega como variante, porque es lo habitual y la respuesta cambia. |
| 2027-01-02 | La elasticidad se calcula con las sumas corridas, la segunda lectura, que es la que reproduce la tabla de Banxico. |
| 2027-01-02 | La muestra de la incertidumbre empieza en julio de 2000 y no en enero: es cuando empiezan los datos diarios de la Reserva Federal de Nueva York. |
| 2027-01-02 | El BLS no levantó los precios de octubre de 2025, por el cierre del gobierno de Estados Unidos. Ese mes no se ajusta en el modelo del dólar, y nadie lo rellena. |
