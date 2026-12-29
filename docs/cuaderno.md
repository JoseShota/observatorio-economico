# Cómo funciona el cuaderno

La Carta la escriben reglas. El cuaderno es para la otra parte: qué concluye una persona de un dato y qué cree que sigue. Está en [`/cuaderno`](https://observatorio-economico-nine.vercel.app/cuaderno) y se escribe en `/cuaderno/escribir`. Es un ejercicio para entrenar la intuición, así que el sitio da el dato, pregunta y califica, pero no sugiere la conclusión.

## El recorrido

| Paso | Qué pasa |
|---|---|
| 1. El dato | El que encabeza la Carta de hoy, con diez años de historia, el anterior y el de hace un año. Se puede cambiar por cualquier otra serie. |
| 2. Siete preguntas | Dónde encaja, si es alto o bajo, si es el nivel o el cambio, hacia dónde va, si es nominal o real, si sorprendió y qué implica para Banxico. Cada una se comprueba con el dato. |
| 3. La lectura | Hasta 80 palabras. Es lo único obligatorio. Aparte va qué haría cambiar de opinión. |
| 4. La apuesta | Opcional. Algo que un dato pueda desmentir, con su probabilidad. |
| 5. Comparar | Hasta aquí aparece lo que interpretan las reglas de la Carta y, si hay apuesta, el pronóstico del observatorio (de inflación o de la próxima decisión de Banxico), la encuesta de Banxico y lo que suele pasar. |

Antes del paso 5 la página solo enseña hechos: las oraciones de la Carta que son `dato`, nunca las que son `lectura`. Una prueba falla si se cuela una.

## A ojo, antes de ver el dato

Cuatro preguntas se contestan primero mirando la gráfica. Cuenta la primera respuesta: después no se cambia, y si se abre el dato antes de elegir, esa vez no cuenta.

| Pregunta | Con qué se compara |
|---|---|
| ¿Es alto o es bajo? | El lugar del dato entre los de diez años, con los cortes de la regla: 10, 30, 70 y 90 %. |
| ¿Es el nivel o es el cambio? | La unidad de la serie. Una variación anual o mensual es un cambio. |
| ¿Hacia dónde va? | El promedio de los últimos tres meses contra el de los tres anteriores; en una serie trimestral, el último trimestre contra el anterior. Si seis de cada diez cambios así en su historia fueron mayores, no hay rumbo claro. |
| ¿Es nominal o real? | La ficha de la serie, en `app/fichas.py`. |

## La apuesta

Se guarda como una regla que se califica sola:

```
mx_inflacion@2027-01 > 4.5      la inflación anual de enero de 2027 será mayor que 4.5 %
```

- **Se apuesta sobre lo que no se sabe.** Solo salen periodos sin publicar. Con un promedio mensual, como el dólar, el mes que ya empezó no cuenta, porque casi se conoce.
- **Se califica con la primera cifra que publicó la fuente**, aunque la corrija después, y con los decimales que se leen en la página. Si dice «mayor que 2.8» y sale 2.8, no se cumplió.
- **«Igual a» es solo para la tasa de Banxico.** Las demás casi nunca repiten la cifra exacta.
- **Una apuesta con palabras propias** la califica su autor cuando llega la fecha.

### Lo que suele pasar

Toda apuesta lleva un rival: qué tan seguido se habría cumplido si el dato cambiara como en los últimos diez años. Se toma cada tramo del mismo largo que falta para el dato, se suma su cambio al último dato y se cuenta en cuántos casos se cumple. Se le agrega un caso a favor y uno en contra, para que nunca diga 0 ni 100 de cada cien.

- Los precios y montos cambian en proporción; las tasas y variaciones, en puntos.
- La inflación mensual y las remesas se comparan solo con el mismo mes de otros años, porque cambian con la temporada.
- La inflación anual del mes parte de la primera quincena si ya salió.
- La tasa de Banxico usa sus decisiones, no sus meses.
- Con menos de ocho casos no se dice nada.

El número se guarda con la apuesta el día en que se escribe, así que no se ajusta después.

### El puntaje

Es el de Brier: el error al cuadrado de cada probabilidad. Decir 80 % y acertar da 0.04; decir 80 % y fallar, 0.64. Cero es perfecto y 0.25 es lo que saca quien siempre dice 50 %. Se compara con el de decir siempre lo que suele pasar, en las mismas apuestas. Quien no le gana a esa regla todavía no aporta juicio propio.

## Límites

- Con menos de diez apuestas calificadas, el puntaje dice más de la suerte que del juicio. La página lo avisa.
- Los tramos de «lo que suele pasar» se enciman, así que 120 casos valen menos que 120 observaciones independientes. Además supone que los próximos meses se parecen a los últimos diez años.
- Las respuestas a ojo se comparan con umbrales fijos. Un dato en el 69 % de su historia sale «normal» y uno en el 71 %, «alto».
- Quien escribe puede ver la Carta antes de abrir el cuaderno. La página no lo impide.

## Por qué así

- Un [estudio de cuatro años sobre pronósticos políticos](https://www.cambridge.org/core/product/123EB18425391D05FA6581FDBB3F309F/core-reader) encontró que un entrenamiento de menos de una hora mejoró el puntaje de Brier entre 6 y 12 %. De lo que se enseñaba, usar clases de comparación, es decir, qué tan seguido pasa algo así, fue lo único asociado con acertar más. De ahí sale «lo que suele pasar».
- Pedir que se considere lo contrario corrigió mejor los sesgos que pedir imparcialidad, según [Lord, Lepper y Preston (1984)](https://www.causeweb.org/cause/node/7638). De ahí sale «qué te haría cambiar de opinión».
- Revisar después qué se aprendió es una apuesta nuestra: en el primer estudio no se asoció con mejores resultados.

## Dónde queda lo que se escribe

Lo que escribe cualquier visitante se queda en su navegador. Al terminar, el servidor arma el texto y califica, pero no guarda nada.

Lo del autor se publica en [`lecturas/`](../lecturas/README.md), un archivo por día. `python -m app.lecturas` revisa en la historia de git que ninguna apuesta haya cambiado ni desaparecido, y que no se haya guardado después de su fecha. Corre con cada cambio.

Hay dos maneras de publicar:

1. **Sin configurar nada.** El botón abre GitHub con el archivo ya escrito; falta pulsar *Commit changes*.
2. **Con un botón, sin salir del sitio.** Necesita dos variables en Vercel. Sin las dos, el sitio usa la primera manera.

| Variable | Qué es |
|---|---|
| `CUADERNO_GITHUB` | Una [clave de GitHub](https://github.com/settings/personal-access-tokens/new?name=Cuaderno+del+observatorio&target_name=JoseShota&expires_in=366&contents=write) que solo alcanza este repositorio, con permiso de *Contents: Read and write*. |
| `CUADERNO_CLAVE` | Una clave inventada, de 16 letras o más. Es la que pide el sitio al publicar. |

Paso a paso, unos cinco minutos:

1. Abre [la clave de GitHub](https://github.com/settings/personal-access-tokens/new?name=Cuaderno+del+observatorio&target_name=JoseShota&expires_in=366&contents=write). En *Repository access* elige *Only select repositories* y marca `observatorio-economico`. Revisa que en *Permissions* diga *Contents: Read and write*, pulsa *Generate token* y cópiala. Dura un año.
2. En [Vercel](https://vercel.com/dashboard) abre el proyecto, *Settings*, *Environment Variables*. Agrega `CUADERNO_GITHUB` con esa clave y `CUADERNO_CLAVE` con la que inventes. Pulsa *Save*.
3. En *Deployments*, en el más reciente, abre el menú *⋯* y pulsa *Redeploy*.

La clave se escribe una vez por navegador y dura 180 días en una galleta firmada que el código de la página no puede leer. Cambiar `CUADERNO_CLAVE` cierra todas las sesiones. Desde el sitio solo se crean archivos nuevos en `lecturas/` y se agrega la lección a uno que ya existe: nunca se reemplaza una lectura.
