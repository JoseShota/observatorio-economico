# Cómo se escribe la Carta

La Carta es el resumen de dos minutos del observatorio. Se escribe sola con los datos del día y siempre tiene la misma estructura. No la redacta un modelo de lenguaje: cada oración es una regla de [`app/carta.py`](../app/carta.py), con una condición fija. Con los mismos datos sale siempre el mismo texto.

La conclusión no la escriben las reglas. La escribe el autor, a mano, en [`lecturas/`](../lecturas/README.md).

## El camino de un dato

| Paso | Qué pasa | Dónde está |
|---|---|---|
| 1. Entra la serie | Se lee de la fuente oficial y se valida. | `app/panel.py` |
| 2. Se junta con su ficha | Cómo se llama en una oración, si está desestacionalizada, si es real o nominal, qué rango la juzga, cuánto tarda en publicarse. No cambia cuando llega un dato. | `app/fichas.py` |
| 3. Se calcula lo que cambió | El cambio, qué tan raro es y desde cuándo no se veía algo así. | `Dato`, en `app/carta.py` |
| 4. Se aplican las reglas | Cada parte tiene las suyas y propone un titular. | `_precios`, `_banxico`, `_dolar`, `_actividad`, `_empleo`, `_vigilar` |
| 5. Se vuelve a leer cada cifra | Una segunda función busca el número en su origen. Si no coincide, esa oración no sale. | `valor` y `fallas` |
| 6. Se dibuja | Es la portada, y se lee sin JavaScript. | `app/carta_html.py` y `app/dibujo.py` |

El trabajo diario de GitHub avisa por correo si una oración se quedó fuera.

## La estructura

Un titular y seis partes, siempre en este orden: **Precios, Banxico, El dólar, Actividad, Empleo y Qué vigilar**. Al lado de cada parte va su cifra principal sobre la regla de diez años, con la palabra que dice si es alta o baja (los cortes están en [`docs/diseno.md`](diseno.md)), y una gráfica pequeña. Precios lleva también las listas de los cuatro productos que más empujaron y los cuatro que más frenaron la inflación de ese periodo, ordenados por los puntos que aportan, con el cambio de su precio (`canasta.consulta`). Arriba, junto al titular, «Los datos de hoy» son doce series con su último dato y su cambio frente al anterior. Al final van una pregunta para pensar y la lista de dónde sale cada cifra.

Si el titular sale de un dato, abajo de él va la gráfica grande de ese tema, con diez años de historia. En un día sin cambios grandes no hay gráfica grande. Si en la semana no salió nada, la página lo dice y da la fecha del siguiente dato. Si las fuentes llevan más de dos días sin contestar, avisa de cuándo son las cifras.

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

**Precios**
- Manda el dato que salió al último: el de la quincena o el del mes.
- «Sorpresa grande»: 0.13 puntos o más de distancia con lo esperado. En el dato mensual se compara con la encuesta de Banxico. De las 120 sorpresas entre diciembre de 2016 y noviembre de 2026, una de cada cinco llegó a 0.13 y una de cada diez a 0.17.
- «Es general»: el cambio no fue pequeño y la subyacente se movió en el mismo sentido, al menos la mitad. Si no, se dice que viene de productos volátiles.
- «La presión es mayor de lo que parece»: la subyacente está más de medio punto arriba de la general.
- Se nombra al producto que más pesó solo si explica la cuarta parte del cambio de los precios o más, y si los precios se movieron más de 0.1 %.
- Las cuentas por producto existen desde la segunda quincena de agosto de 2024, cuando empezó la canasta actual.

**Banxico**
- La tasa, la votación y los votos en contra salen del comunicado de cada decisión.
- Si la inflación salió hasta 14 días después de la decisión, se avisa que Banxico no la conocía.
- La tasa real es la tasa objetivo menos la inflación que se espera a un año. Es un cálculo propio y se omite si la encuesta tiene más de 45 días.
- «Frena» o «empuja» sale de comparar esa tasa real con el rango que Banxico publica como neutral: de 1.8 a 3.6 % desde agosto de 2024. En fechas anteriores se usa el rango vigente entonces, y antes de mayo de 2018 no se dice nada.

**El dólar**
- Se compara con el promedio de tres meses atrás. La lectura sobre importaciones y remesas aparece si el cambio es de 3 % o más.
- Solo puede ser titular si el cambio del mes está entre los diez más grandes de cada cien.

**Actividad**
- El cambio contra el año anterior y el del mes van juntos, con la distancia al nivel más alto de la serie.
- Efecto base: se avisa si el mismo mes del año anterior había caído más de 0.5 % y ahora crece más de 2 %.
- La inversión se menciona si cambió 5 % o más en un año.
- Propone titular en tres casos: pasa de crecer a caer o al revés, su cambio está entre los cinco más grandes de cada cien, o el mes fue muy fuerte después de un año de caída.

**Empleo**
- Se avisa que la desocupación «casi siempre es baja» cuando está entre las tres décimas partes más bajas de diez años, y se da la informalidad al lado.
- Para el titular se juzga el promedio de tres meses contra el de los tres anteriores, porque una encuesta brinca de un mes a otro. Tiene que estar entre los cinco cambios más grandes de cada cien.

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
| Usar una serie con un comportamiento sin explicar | El salario nominal de la OCDE salta entre 15 y 24 % anual de julio de 2021 a junio de 2022. Hasta saber por qué, no entra. |

## Cartas de otras fechas

`/carta/2020-05-31` reconstruye la de ese día, desde 2010. Tiene tres límites:

- Los datos son los de hoy. INEGI corrige hacia atrás series como el IGAE, y el historial de correcciones de este sitio empieza el 26 de diciembre de 2026.
- La fecha de publicación es la habitual de cada serie, no la exacta.
- La serie de la tasa de la Reserva Federal es mensual. Si la tasa cambió en el mes de la fecha, esas oraciones se omiten.

La inflación quincenal en datos abiertos empieza en 2024 y tiene huecos. Lo que falta se calcula con los índices de INEGI. En las 56 quincenas donde hay las dos, coinciden a dos decimales.

## Cómo se comprueba

`tests/test_carta.py` arma una Carta por mes desde 2010 y falla si se omite una sola oración. También compara la votación y las tasas con los comunicados, y prueba que la Carta salga aunque falte una fuente. Al escribir las reglas se revisaron 611 fechas y 13,136 cifras, sin ninguna equivocada.

Que la cifra coincida no garantiza que la frase sea la mejor lectura. Para eso conviene leer Cartas de meses conocidos: [abril de 2020](https://observatorio-economico-nine.vercel.app/carta/2020-06-30), [el pico de inflación de 2022](https://observatorio-economico-nine.vercel.app/carta/2022-09-30) o [la caída del peso de junio de 2024](https://observatorio-economico-nine.vercel.app/carta/2024-06-30).

## Cambiar una regla

1. Escribe la condición y el umbral aquí, con el motivo.
2. Cámbiala en `app/carta.py`.
3. Corre `python -m pytest tests/test_carta.py` y lee la Carta de varias fechas con `python -m app.carta 2022-09-30`.
