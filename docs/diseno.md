# Cómo se ve y cómo se escribe el sitio

Esta guía es para quien cambie una página. Lo que no esté aquí se decide pensando en quien lee desde un celular y tiene dos minutos.

## La idea: una página financiera de 1999

El sitio se ve como las páginas de mercados de fines de los noventa. No es un disfraz: aquellas páginas tenían que enseñar muchos datos en pantallas chicas y con conexiones lentas, y por eso resolvieron bien lo que aquí hace falta. Tablas apretadas con el último dato y su cambio, claves cortas para llegar directo, enlaces que se ven como enlaces y casi ningún adorno.

Se miraron las copias de 1999 y 2000 que guarda la Wayback Machine de [WSJ.com](https://web.archive.org/web/1999*/wsj.com), [Bloomberg.com](https://web.archive.org/web/1999*/bloomberg.com), [Yahoo Finance](https://web.archive.org/web/2000*/finance.yahoo.com), [CNNfn](https://web.archive.org/web/1999*/cnnfn.com), [CBS MarketWatch](https://web.archive.org/web/2000*/cbs.marketwatch.com) y [FT.com](https://web.archive.org/web/1999*/ft.com). No se copió ninguna: se tomó lo que tenían en común.

| De entonces | Aquí |
|---|---|
| La tabla de cotizaciones junto a la noticia | «Los datos de hoy», en la portada |
| La clave de cada acción | La clave de cada serie: `INFLQ`, `USDMXN`, `BANX`. Están en `CLAVES`, en `app/fichas.py` |
| El buscador de cotizaciones | «Clave, producto, estado o palabra», en todas las páginas |
| La cinta de precios | El teletipo, que se detiene al pasar encima o con su botón |
| Las listas de alzas y bajas | «Empujaron» y «Frenaron», los productos que movieron la inflación |
| La ficha de una acción | La ficha de cada serie: último dato, cambio, hace un año, máximo y mínimo |
| Los botones con relieve de Windows | `.boton` y `.seg` |

Lo que no se tomó: anuncios, texto que parpadea, imágenes en lugar de letras, columnas de ancho fijo que obligan a mover la página en un celular, y el rojo y el verde para lo que baja y lo que sube.

### Dos aspectos

- **Página**, claro: papel blanco, barras azul marino, encabezados azul acero, secciones en guinda y enlaces azules subrayados. Los títulos y el texto van en una letra tipo Times; las tablas y los rótulos, en una tipo Arial.
- **Terminal**, oscuro: ámbar sobre negro, menú numerado, títulos y cifras en letra de máquina.

El navegador elige según el tema claro u oscuro del equipo, y los botones de la franja de arriba lo cambian y lo recuerdan. Los dos salen de la misma página: solo cambian los valores del principio de `base.css`. Una hoja nueva usa esas variables y nunca un color o una letra por su nombre.

| Variable | Para qué |
|---|---|
| `--titulo`, `--texto`, `--rotulo`, `--cifras`, `--maquina` | La letra según su función. En Terminal, los títulos y las cifras pasan a letra de máquina. |
| `--tinta`, `--fuerte`, `--gris` | El texto, lo que resalta y lo secundario |
| `--trazo` | La línea principal de una gráfica |
| `--hoy` | El último dato, y nada más |
| `--barra`, `--marino`, `--rotulo-tinta`, `--enlace` | Los encabezados de tabla, el menú, el nombre de una sección y los enlaces |
| `--suave`, `--banda`, `--linea` | El renglón alterno, la franja de lo común y las líneas finas |

Solo hay dos pesos de letra, 400 y 700, y ninguna esquina redondeada. Las letras son Tinos, Arimo y Cousine, versiones abiertas de Times, Arial y Courier. Están en `web/letra/`, pesan unos 12 KB cada una y no se piden a otro servidor.

## Una página, por dentro

Cada página tiene su dirección y sale escrita del servidor. El texto, las cifras y las reglas se leen sin JavaScript; el navegador agrega el cursor de las gráficas y lo que se elige con un botón.

| Pieza | Dónde | Qué hace |
|---|---|---|
| `marco` | `app/sitio.py` | Franja de arriba, nombre, buscador, menú, submenú, teletipo, pie y lo que sale al compartir. |
| `teletipo`, `pagina` | `app/cotiza.py` | La cinta y el buscador, `/consulta`. Si solo hay una respuesta, lleva directo a ella. |
| `figura`, `grafica`, `leyenda` | `app/sitio.py` | Una gráfica con su título. `grafica` se recorre con el cursor y ya trae el dibujo del servidor. |
| `lamina` | `app/dibujo.py` | La gráfica grande. La línea se estira con la página y las letras no. |
| `linea`, `malla` | `app/dibujo.py` | Las pequeñas, de 250 píxeles, junto a un texto. |
| `regla`, `renglon`, `flecha` | `app/dibujo.py` | Un dato frente a sus últimos diez años, solo o en una lista, y su cambio. |
| `renglones`, `cotizacion`, `clave` | `app/renglones.py` | Una lista de series; la ficha de una sola, y la explicación de la regla. |
| `RUTAS` | `app/paginas.py` | Qué función escribe cada dirección. Una página nueva se agrega ahí y en `tests/pantallas.cjs`. |
| `base.css` | `web/css/` | Lo que comparten todas. Cada página agrega su propia hoja con `hojas=["temas"]`. |
| `grafica.js`, `graficas.js` | `web/js/` | La gráfica que se mueve. `graficas.js` cambia cada `<div data-grafica>` por la suya. |
| `marco.js` | `web/js/` | El aspecto, el botón que detiene la cinta y la tecla `/`, que lleva al buscador. |
| `liga` | `app/glosario.py` | El enlace de una palabra técnica a su definición, `/aprender#subyacente`. Si la palabra no existe, falla la prueba. |
| `elige.js` | `web/js/` | Lo que se elige va en la dirección. Un enlace o un `<form>` con `data-elige` cambia la página sin recargar; sin JavaScript, lleva a la misma dirección. |

Las piezas que ya tienen estilo son `.rotulo` (el nombre de una sección, con su línea), `.recuadro` (una caja con barra de título), `.barra`, `.renglon`, `.aviso`, `.boton`, `.seg` y las tablas. Antes de escribir una nueva, conviene ver si una de estas sirve.

## Reglas

1. **Una cosa manda.** Cada página abre con su hallazgo, en una frase con verbo, escrita con el dato de hoy. Lo demás va por orden de importancia y más chico.
2. **Una cifra nunca va sola.** Lleva su regla, o el dato anterior si no hay diez años. Dice periodo, fuente y si es original, desestacionalizada o calculada (`fichas.clase`).
3. **El verde es el último dato** y nada más: ni enlaces, ni botones, ni títulos. Con dos series, la segunda va en gris punteado. Con tres o cuatro, `--tercera` y `--cuarta`. Las letras nunca llevan el color de una línea.
4. **No hay semáforo.** ▲ y ▼ van en la tinta del texto. En una acción, subir es bueno; en la inflación o en la desocupación, no. La palabra de la regla describe el lugar del dato y no si es buena noticia.
5. **El eje va a la derecha**, junto al último dato, que lleva su etiqueta verde. Nunca hay dos ejes. Un pronóstico lleva la misma etiqueta, pero abierta.
6. **El título de una gráfica dice lo que se ve** y se escribe con una condición, para que siga siendo cierto cuando cambie el dato. Qué se mide, en qué unidad y de cuándo es va en `.medida`.
7. **Nada esencial detrás de un clic.** Un botón o un `details` sirve para el detalle, el método y la descarga.
8. **Un enlace se ve como enlace**: azul y subrayado. Una cifra que lleva a su origen o una palabra del glosario van en la tinta del texto con un subrayado de puntos, para que el párrafo no parezca una lista de enlaces.
9. **Primero el celular**, a 380 píxeles. Una página de tema no pasa de cuatro pantallas de 844. En la portada, los datos de hoy se ven sin bajar.
10. **Lo que interpretamos va en cursiva** (`<em>`) y se dice en la página. Un pronóstico lleva su banda y el círculo abierto.
11. **Lo que se mueve se puede detener.** El teletipo tiene su botón y no se mueve si el equipo pide menos movimiento.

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

`node tests/pantallas.cjs --fotos carpeta --solo /precios` abre la página a 380 y 1440 píxeles, en los dos aspectos, y falla si algo se desborda, tiene poco contraste, mide menos de 13 píxeles o muestra un hueco. Después hay que ver las fotos: la prueba no sabe si la página se entiende.
