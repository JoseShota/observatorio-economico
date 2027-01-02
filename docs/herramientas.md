# Cómo se hace cada cuenta de Herramientas

Diez páginas que contestan una pregunta con el dato de hoy y dejan mover los supuestos. Son cuentas, no recomendaciones ni pronósticos: los pronósticos, con fecha y calificación, están en [Pronósticos](../lab/README.md).

En todas:

- El título sale de una regla, que está aquí, y cambia cuando cambian los datos. Cada una se prueba con datos distintos en `tests/test_herramientas.py`.
- Lo que se elige va en la dirección de la página, así que cualquier cuenta se puede guardar o compartir. Si la dirección trae algo que no se entiende, se usa el valor de siempre.
- No se guarda nada de quien la usa.

El mes del INPC es el promedio de sus dos quincenas y el trimestre, el de sus tres meses. Así lo hace INEGI: la inflación anual que sale de esos índices coincide con la publicada, en más de 280 meses, con una diferencia de una centésima o menos.

## El camino de la inflación, `/camino`

**Qué contesta.** A dónde llega la inflación anual si los precios suben al ritmo que elijas.

**La cuenta.** Va por quincenas. Cada una sube lo que ha subido en promedio en los últimos diez años, más un ajuste igual para todas que hace que las 24 juntas den el ritmo elegido. Por eso diciembre sube más que mayo. Un golpe a un producto entra una sola vez, en la primera quincena, y mueve al índice en su peso de hoy por su cambio.

**Lo que dice.**

| Título | Condición |
|---|---|
| Regresa al rango en tal mes | El primer mes desde el que todos los que siguen, hasta año y medio, quedan entre 2 y 4 %, con dos decimales. |
| Se sale del rango en tal mes | Hoy está dentro y ese es el primer mes que queda fuera. |
| Va arriba o abajo de Banxico | Cuenta los trimestres completos que siguen, cinco como máximo, con más de una décima de diferencia. |
| Qué mes ayuda y cuál estorba | Lo que sale de la cuenta menos lo que entra, en los doce meses completos que siguen. Menos de dos centésimas no cuenta. |
| Banxico casi siempre esperaba menos | Tres de cada cuatro pronósticos a un año, o más, quedaron abajo de lo observado. |

**Qué ritmo pide cada meta.** El que hace falta desde hoy para que la inflación de ese mes o trimestre dé la meta. «Ha pasado» cuenta en cuántos años, desde 2000, los precios subieron así de despacio o menos entre la misma quincena y el mismo mes.

**Los pronósticos de Banxico** salen del cuadro de cada anuncio desde agosto de 2021 y están en `datos/banxico_pronosticos.json`. Se comprueban con los trimestres ya observados que trae cada cuadro. Para calificar uno se usa el último anuncio de cada trimestre contra lo que pasó cuatro trimestres después.

## Tu inflación, `/tu-inflacion`

**Qué contesta.** Cuánto subió lo que tú compras, y cuánto subieron los precios para los hogares de cada nivel de ingreso.

**Lo tuyo.** Si hoy gastas 100 pesos en un rubro y sus precios subieron 10 % en un año, lo mismo te costaba 100 / 1.10. Tu inflación es la suma de hoy entre la de entonces.

**Por nivel de ingreso.** El peso de cada rubro en el INPC se reparte entre los diez grupos de hogares como se reparte ese gasto en la ENIGH 2024. Los diez juntos dan la inflación que publica INEGI. Un grupo tiene más inflación que otro cuando gasta más en lo que más subió.

Los 292 productos del INPC están cada uno en un solo rubro. El gasto de cada rubro coincide, al peso, con el del [boletín de la ENIGH 2024](https://www.inegi.org.mx/contenidos/saladeprensa/boletines/2025/enigh/ENIGH2024_RR.pdf).

**Con qué tener cuidado.** Supone que todos pagan el mismo cambio de precio. No sabe si alguien compra en otra tienda, otra marca u otra ciudad. Una diferencia menor a dos décimas entre los dos extremos se lee «casi igual».

## La Junta, `/junta`

**Qué contesta.** Qué tasa de interés pediría una regla sencilla y qué tasa tiene Banxico.

**La cuenta.** Es la regla de [Taylor (1993)](https://web.stanford.edu/~johntayl/Papers/Discretion.PDF):

> tasa = neutral + inflación + a × (inflación − 3) + b × brecha

- **Neutral:** la tasa real que ni frena ni empuja. Se empieza con el centro del rango que publica Banxico.
- **Brecha:** cuánto se aparta el IGAE desestacionalizado de su tendencia, con el filtro de Hodrick y Prescott y λ = 129,600, lo que corresponde a datos mensuales ([Ravn y Uhlig, 2002](https://doi.org/10.1162/003465302317411604)).
- **a y b:** 0.5 y 0.5 en la regla original. «Más peso a la actividad» usa b = 1.
- Si la cuenta da menos de cero, se queda en cero.

**Lo que dice.** Un cuarto de punto o menos es «casi la de Banxico», porque es el paso más chico que suele dar. El cuadro hace la cuenta con tres medidas de inflación y tres tasas neutrales; si seis o más de las nueve apuntan al mismo lado, el título lo dice, y si no, dice que depende de lo que supongas.

**Con qué tener cuidado.** La brecha se calcula con lo que se sabe hoy y se mueve al llegar más datos. La página dice cuánto: compara la que se calculaba en cada mes con la que se calcula ahora. La historia usa datos ya corregidos, que la Junta no tenía entonces.

## Qué pasa si, `/que-pasa-si`

**Qué contesta.** Cuánto cambiarían en un año la inflación, la tasa de Banxico y el PIB de México si se mueve el dólar o si Estados Unidos crece más o menos.

**De dónde sale.** De cuatro estimaciones propias, con sus reglas escritas antes de ver resultados, en [`lab/efectos/`](../lab/efectos/README.md). La página solo multiplica: el efecto de 1 % por lo que elijas. La del dólar repite la que publicó Banxico en 2024, con su modelo y sus muestras, y le agrega los meses que siguieron.

| Cuenta | De dónde sale |
|---|---|
| Inflación general y subyacente | Lo que ha llegado a los precios en doce meses por cada 1 % que cambia el dólar. |
| Tasa de Banxico | La subyacente de arriba por lo que Banxico suele mover su tasa, en un año, por cada punto de subyacente. Su margen junta los dos extremos. Es la única cadena. |
| PIB de México | Lo que ha crecido de más por cada punto que Estados Unidos crece de más en un año, sin los trimestres de la pandemia. |

Los efectos del dólar y de Estados Unidos no se suman. Cuando Estados Unidos se frena, el dólar suele subir, así que cada cuenta ya trae parte de la otra.

**Lo que dice.**

| Título | Condición |
|---|---|
| No se distingue | El margen de 90 % incluye el cero. |
| Casi no se movería | El cambio es cero con un decimal. |
| La mitad de lo que llega en dos años ya llegó a los tantos meses | El primer mes en que el efecto es la mitad del de 24 meses. |
| Con sus mismos datos, sale casi lo mismo que a Banxico | A 12 meses, la general y la subyacente quedan a 0.02 o menos de la cifra de Banxico en sus dos muestras, y las curvas caen dentro de su intervalo al menos nueve de cada diez veces. |
| Con otro método, el efecto no se distingue de cero | De las cuatro variantes, solo la de proyecciones locales incluye el cero en la general. |

**El punto de partida** es lo que se ha movido el dólar contra su promedio de hace tres meses, igual que en la Carta, y un punto menos de crecimiento en Estados Unidos. Si eliges un cambio del dólar mayor que cualquiera de la muestra, la página lo avisa.

**La incertidumbre no tiene deslizador**, porque su efecto sobre la inversión no se distingue de cero con la medida que está publicada. La página lo dice, junto con lo que encontró Banxico con otra.

**Con qué tener cuidado.** El margen dice qué tan bien se conoce el promedio, no todo lo que puede pasar. Y un promedio no distingue por qué se movió el dólar.

**Cuándo se actualiza.** A mano, cuando Banxico publica un informe trimestral: se agrega la dirección de su tabla de holgura en `HOLGURA` (`lab/efectos/datos.py`), se apunta `ULTIMA` a ella (`lab/efectos/dolar.py`) y se corren `python -m lab.efectos.datos` y `python -m lab.efectos`.

## Cruzar dos series, `/cruza`

**Qué contesta.** Si dos series se mueven juntas y cuál va antes.

**La cuenta.** Es la correlación de Pearson entre las dos, mes por mes. Los niveles, como el dólar o las exportaciones, se comparan por su cambio en un año; los por cientos, tal cual. Hacen falta ocho años de datos mensuales.

**Lo que dice.**

| Título | Condición |
|---|---|
| No hay una relación clara | Menos de 0.3, o menos de lo que hace falta para descartar el azar. |
| Suelen ir, pero no siempre | De 0.3 a 0.7. |
| Van de la mano, o en sentido contrario | 0.7 o más. |
| Se parecen más si una va antes | El mejor adelanto, hasta doce meses, gana por más de 0.03. |
| La relación cambió con los años | Las dos mitades difieren por más de 0.25, o cambian de signo. |

**El azar.** Un mes se parece al anterior, así que 300 meses informan menos que 300 datos sueltos. Se cuentan los datos útiles con la corrección de Bartlett, n / (1 + 2 Σ ρₓρᵧ), y con ellos la correlación que hace falta, 1.96 / √n. Es una aproximación. Buscar el mejor de 25 adelantos también ayuda al azar: esa cifra es una pista, no una prueba.

**Avisos.** La página avisa cuando una serie es parte de la otra y cuando las dos solo crecen, porque entonces se parecen sin que eso diga nada. Que se muevan juntas no dice cuál mueve a cuál.

## Los meses más parecidos a hoy, `/parecidos`

**Qué contesta.** Cuándo estuvo así la economía y qué pasó en el año que siguió.

**La cuenta.** Cada mes se describe con seis números: inflación, subyacente, tasa de Banxico, tasa real esperada, actividad y cambio del dólar en un año. Cada uno se mide en desviaciones de su historia, y la distancia entre dos meses es la raíz del promedio de las diferencias al cuadrado. Se toman los cinco más cercanos, separados por seis meses o más y con un año completo después. Se pueden elegir otras variables.

**Lo que dice.** «Hoy no se parece mucho a ningún otro mes» si el más cercano queda más lejos que en nueve de cada diez meses. Una variable «subió» si lo hizo en cuatro de cinco casos; tres de cinco puede ser azar.

**Si sirve para anticipar.** La búsqueda se repite en cada mes desde 2012, solo con lo que ya había pasado, y se compara su error a un año con el de suponer que nada cambia. Gana si falla al menos 5 % menos. Las variables y estas reglas se fijaron antes de ver el resultado, que con datos de diciembre de 2026 es modesto: gana por poco en inflación y actividad, y no gana en la tasa ni en el dólar.

## Mapa de calor, `/calor`

**Qué contesta.** Qué está fuera de lo normal y desde cuándo.

**La cuenta.** Es la regla de todo el sitio, aplicada a cada mes con los diez años que terminan en él. Arriba de nueve de cada diez datos es «inusualmente alto»; arriba de siete, «alto»; hacia abajo, igual. Hacen falta cinco años de datos. Los colores dicen alto o bajo, no bueno o malo.

**Lo que dice.** Lo normal es que dos de cada diez indicadores estén en un extremo. «Más de lo usual» son cinco puntos o más arriba de la mitad de los meses.

## Calculadoras, `/bolsillo`

- **Pesos de antes y de hoy.** La cantidad por el cambio del INPC entre los dos meses, desde enero de 2000. El precio de cada producto va desde 2015.
- **Tu aumento de sueldo.** El aumento entre el de los precios. Menos de medio punto es «casi lo mismo».
- **Tu renta.** Con el INPC, como en un contrato que se ajusta con la inflación. En la Ciudad de México el tope es la inflación del año anterior, según el artículo 2448 D del Código Civil.
- **Tu ahorro.** Interés simple, menos la retención de ISR, menos la inflación. La historia de Cetes reinvierte cada mes la tasa a 28 días y descuenta la inflación de esos doce meses.

La retención cambia cada año con la Ley de Ingresos. Está en `RETENCION`, en `app/bolsillo.py`, con su artículo y su enlace, y se actualiza a mano. Mientras no se agrega el año nuevo, la página usa el último y dice de cuál es.

## Agenda, `/agenda`

**Qué contesta.** Qué dato sale, cuánto era, qué se espera y qué sería una sorpresa.

Las fechas son las de INEGI, Banxico y la Reserva Federal. Lo que se espera es la mediana de la encuesta de Banxico, cuando pregunta por ese dato. En la inflación del mes, una sorpresa grande es de 0.13 puntos o más, la misma vara de [la Carta](carta.md). Para lo demás no hay encuesta: se dice lo común, que es cuánto ha cambiado de un dato al siguiente en ocho de cada diez veces, en diez años.

`/agenda.ics` es el mismo calendario para suscribirse.

## Mi tablero, `/tablero`

Las series que elijas, con un límite arriba y otro abajo. Igualar el límite no es cruzarlo. Todo va en la dirección: `/tablero?ver=usdmxn,mx_igae&mas.usdmxn=20&menos.mx_igae=0`. El navegador recuerda el último en su propia memoria; el sitio no guarda nada.

`/avisos.xml`, con lo mismo en la dirección, es un RSS con un aviso por cada límite cruzado en los últimos doce datos y otro por el último dato de cada serie. Cada aviso lleva una clave que no cambia, para que llegue una sola vez.

## Para agregar una herramienta

1. Un archivo en `app/` con `RUTA`, `NOMBRE`, `PREGUNTA`, `pagina(panel, elige)`, `resumen(panel)` y, si sirve en datos, `consulta(…)`. Los controles salen de `app/controles.py`.
2. Agrégala a `GRUPOS` en `app/herramientas.py`, a `HERRAMIENTAS` en `app/sitio.py`, a `PAGINAS` en `app/compartir.py` y a la lista de `tests/pantallas.cjs`.
3. Explica aquí la cuenta y los umbrales de su título, y agrega una prueba contra una cifra publicada.
