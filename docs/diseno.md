# Cómo se ve y cómo se escribe el sitio

Esta guía es para quien cambie una página. Las decisiones vienen de la investigación del plan maestro y ya están aprobadas; lo que no esté aquí se decide pensando en quien lee desde un celular y tiene dos minutos.

## Una página, por dentro

Cada página tiene su dirección y sale escrita del servidor. El texto, las cifras y las reglas se leen sin JavaScript; el navegador agrega el cursor de las gráficas y lo que se elige con un botón.

| Pieza | Dónde | Qué hace |
|---|---|---|
| `marco` | `app/sitio.py` | Encabezado con seis secciones, submenú de Temas, pie con autor y método, y lo que sale al compartir. |
| `figura`, `grafica`, `leyenda` | `app/sitio.py` | Una gráfica con su título. `grafica` se recorre con el cursor y ya trae el dibujo del servidor. |
| `lamina` | `app/dibujo.py` | La gráfica grande. La línea se estira con la página y las letras no. |
| `linea`, `malla` | `app/dibujo.py` | Las pequeñas, de 250 píxeles, junto a un texto. |
| `regla`, `renglon` | `app/dibujo.py` | Un dato frente a sus últimos diez años, solo o en una lista. |
| `RUTAS` | `app/paginas.py` | Qué función escribe cada dirección. Una página nueva se agrega ahí y en `tests/pantallas.cjs`. |
| `base.css` | `web/css/` | Lo que comparten todas. Cada página agrega su propia hoja con `hojas=["temas"]`. |
| `grafica.js`, `graficas.js` | `web/js/` | La gráfica que se mueve. `graficas.js` cambia cada `<div data-grafica>` por la suya. |
| `renglones`, `clave` | `app/renglones.py` | Una lista de series, cada una con su cifra, su regla y el enlace a su página, y la explicación de la regla. |
| `elige.js` | `web/js/` | Lo que se elige va en la dirección. Un enlace o un `<form>` con `data-elige` cambia la página sin recargar; sin JavaScript, lleva a la misma dirección. |

`web/css/antes.css`, `web/js/app.js` y la tabla `ANTES` de `app/paginas.py` sostienen a las páginas que todavía no se rediseñan. Cada rediseño borra de ahí lo que deja de usar.

## Reglas

1. **Una cosa manda.** Cada página abre con su hallazgo, en una frase con verbo, escrita con el dato de hoy. Lo demás va por orden de importancia y más chico.
2. **Una cifra nunca va sola.** Lleva su regla, o el dato anterior si no hay diez años. Dice periodo, fuente y si es original, desestacionalizada o calculada (`fichas.clase`).
3. **El verde es el último dato** y nada más: ni enlaces, ni botones, ni títulos. Con dos series, la segunda va en gris punteado. Con tres o cuatro, ocre y azul. Las letras nunca llevan ocre ni azul.
4. **El título de una gráfica dice lo que se ve** y se escribe con una condición, para que siga siendo cierto cuando cambie el dato. Qué se mide, en qué unidad y de cuándo es va en `.medida`.
5. **Nada esencial detrás de un clic.** Un botón o un `details` sirve para el detalle, el método y la descarga.
6. **Primero el celular**, a 380 píxeles. Una página de tema no pasa de cuatro pantallas de 844.
7. **Lo que interpretamos va en cursiva** (`<em>`) y se dice en la página. Un pronóstico lleva su banda y el círculo abierto.
8. **No hay semáforo.** La palabra de la regla describe el lugar del dato y no si es buena noticia.

## La regla

Es la pieza que hace reconocible al sitio y también el logotipo. La línea junta los últimos diez años; la franja, ocho de cada diez datos; la marca negra es el dato anterior, y el punto verde, el último. El corchete es el rango de Banxico. El círculo abierto es un pronóstico que todavía no se confirma.

La palabra sale del lugar del dato entre los de esos diez años:

| Lugar | Palabra |
|---|---|
| Debajo del 10 % | inusualmente bajo |
| De 10 a 30 % | bajo |
| De 30 a 70 % | normal |
| De 70 a 90 % | alto |
| Arriba del 90 % | inusualmente alto |

Si la serie tiene un rango oficial, manda el rango: 4.68 % de inflación es común en diez años y aun así está arriba del rango de Banxico. No llevan regla las series con menos de cinco años ni las que casi siempre crecen en nivel (`nivel=True`), como las exportaciones en dólares.

## Texto

- Español de México, frases completas y cortas. Quien decide política pública y quien es economista leen el mismo texto; la primera vez que sale una palabra técnica se explica en la misma oración.
- «Los precios suben más despacio», no «la inflación bajó». «La más alta desde…», no «récord». «Subió de 3.80 a 4.68 %», no «se disparó».
- La inflación lleva dos decimales; lo demás uno, salvo las tasas y el tipo de cambio. El signo va con espacio que no se corta: 4.68 %. Una diferencia entre tasas son puntos, no por ciento.
- Si conviven el valor de un día y el promedio del mes, cada uno dice cuál es.
- Sin tarjetas iguales para cosas distintas, sin tríos por reflejo, sin «no es esto, es aquello» y sin moraleja al final.

## Antes de entregar

`node tests/pantallas.cjs --fotos carpeta --solo /precios` abre la página a 380 y 1440 píxeles, en claro y oscuro, y falla si algo se desborda, tiene poco contraste, mide menos de 13 píxeles o muestra un hueco. Después hay que ver las fotos: la prueba no sabe si la página se entiende.
