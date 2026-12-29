# Cómo se ve y cómo se escribe el sitio

Esta guía es para quien cambie una página. Lo que no esté aquí se decide pensando en quien lee desde un celular y tiene dos minutos.

## La idea: un diario financiero de los noventa

El sitio junta el papel de un diario financiero con las páginas de mercados de 1999. No es un disfraz: aquellas páginas tenían que enseñar muchos datos en pantallas chicas y con conexiones lentas, y por eso resolvieron bien lo que aquí hace falta. Tablas apretadas con el último dato y su cambio, claves cortas para llegar directo, enlaces que se ven como enlaces y casi ningún adorno.

Se miraron las copias de 1999 y 2000 que guarda la Wayback Machine de [WSJ.com](https://web.archive.org/web/1999*/wsj.com), [Bloomberg.com](https://web.archive.org/web/1999*/bloomberg.com), [Yahoo Finance](https://web.archive.org/web/2000*/finance.yahoo.com), [CNNfn](https://web.archive.org/web/1999*/cnnfn.com), [CBS MarketWatch](https://web.archive.org/web/2000*/cbs.marketwatch.com) y [FT.com](https://web.archive.org/web/1999*/ft.com). No se copió ninguna: se tomó lo que tenían en común.

| De entonces | Aquí |
|---|---|
| La tabla de cotizaciones junto a la noticia | «La economía en cinco cifras», en la portada |
| La clave de cada acción | La clave de cada serie: `INFLQ`, `USDMXN`, `BANX`. Están en `CLAVES`, en `app/fichas.py` |
| El buscador de cotizaciones | «Clave, producto, estado o palabra», en todas las páginas |
| La cinta de precios | Un tablero de fichas que giran, como el de salidas de un aeropuerto. Se detiene al pasar encima o con su botón |
| Las listas de alzas y bajas | «Empujaron» y «Frenaron», los sectores que movieron el PIB y los productos que movieron la inflación |
| La ficha de una acción | La ficha de cada serie: último dato, cambio, hace un año, máximo y mínimo |
| Los botones con relieve de Windows | `.boton` y `.seg` |

Lo que no se tomó: anuncios, texto que parpadea, imágenes en lugar de letras, columnas de ancho fijo que obligan a mover la página en un celular, y el rojo y el verde para lo que baja y lo que sube.

### Un solo diseño, en beige

El color principal es el beige del papel. Los demás salen de los diarios financieros de la época y se usan poco:

- El [Financial Times](https://qz.com/462285/why-the-financial-times-is-pink) se imprime en papel de color desde 1893, para distinguirse en el puesto. Un fondo cálido se reconoce antes de leer una palabra.
- El [Wall Street Journal](https://poynter.org/?p=1547) usó en su rediseño de 2002 champán, vainilla, vino y su azul, con un beige claro detrás del resumen de noticias. De ahí salen las barras de las tablas, los nombres de sección y el azul del menú.
- Los primeros [impresos comerciales](https://www.ideabook.com/the_graceful_palette/) llevaban tinta oscura sobre papel crema. Por eso la tinta es un café casi negro y no negro puro.

Los valores están al principio de `base.css`. Una hoja nueva los pide por su variable y nunca por su nombre; las imágenes que salen al compartir repiten los mismos en `app/compartir.py`, y una prueba comprueba que no se separen.

| Variable | Para qué |
|---|---|
| `--titulo`, `--texto`, `--rotulo`, `--cifras`, `--maquina` | La letra según su función |
| `--fondo`, `--papel`, `--suave` | El beige de la página, el crema de recuadros y gráficas, y el renglón alterno |
| `--tinta`, `--fuerte`, `--gris` | El texto, lo que resalta y lo secundario |
| `--trazo` | La línea principal de una gráfica |
| `--hoy` | El último dato, y nada más |
| `--barra`, `--marino`, `--rotulo-tinta`, `--enlace` | Los encabezados de tabla, el menú, el nombre de una sección y los enlaces |
| `--banda`, `--linea`, `--filete` | La franja de lo común, las líneas finas y las que separan |

### La letra

| Función | Letra | Por qué |
|---|---|---|
| Títulos | Old Standard, negrita | Es una romana *Scotch*, la familia de los titulares del Journal en los noventa |
| Texto | Gelasio | Mide lo mismo que Georgia, la letra para pantalla de los noventa |
| Tablas, rótulos y botones | Libre Franklin | Viene de Franklin Gothic, la de los rótulos y las gráficas del Journal |
| Tablero, claves y buscador | Cousine | Una letra de máquina, donde todas miden lo mismo |

Son abiertas, están en `web/letra/` y no se piden a otro servidor. Solo hay dos pesos, 400 y 700, y ninguna esquina redondeada. En Libre Franklin las diez cifras se ajustaron para que midan lo mismo y las columnas queden derechas. Las flechas y los cuadros, que esas letras no traen, van en `Signos`.

### El tablero

Es la tira de los últimos datos. Se inspira en los tableros de fichas que [fabricaba Solari](https://en.wikipedia.org/wiki/Split-flap_display) para estaciones y aeropuertos. Cada renglón mide 27 fichas: nombre, cifra y cambio. En una computadora caben tres y en un celular, uno. Cada siete segundos pasan los siguientes, de izquierda a derecha.

`salidas`, en `app/cotiza.py`, escribe la lista completa con el largo exacto de cada renglón, y `web/js/marco.js` la convierte en fichas sueltas. Sin JavaScript, o si el equipo pide menos movimiento, queda la lista y se recorre con el dedo. Para agregar un dato basta ponerlo en `SALIDAS`, con un nombre de 13 letras como mucho.

### El logotipo

Un ojo dibujado con cuadros, como los íconos de las primeras computadoras. El iris es castaño con un anillo beige. Está en `app/marca.py`, una letra por cuadro; de ahí salen el del encabezado, el ícono de la pestaña y el de las imágenes al compartir.

## Una página, por dentro

Cada página tiene su dirección y sale escrita del servidor. El texto, las cifras y las reglas se leen sin JavaScript; el navegador agrega el cursor de las gráficas y lo que se elige con un botón.

| Pieza | Dónde | Qué hace |
|---|---|---|
| `marco` | `app/sitio.py` | Franja de arriba, nombre, buscador, menú, submenú, tablero, pie y lo que sale al compartir. |
| `salidas`, `pagina` | `app/cotiza.py` | El tablero de salidas y el buscador, `/consulta`. Si solo hay una respuesta, lleva directo a ella. |
| `figura`, `grafica`, `leyenda` | `app/sitio.py` | Una gráfica con su título. `grafica` se recorre con el cursor y ya trae el dibujo del servidor. |
| `lamina` | `app/dibujo.py` | La gráfica grande. La línea se estira con la página y las letras no. |
| `linea`, `malla` | `app/dibujo.py` | Las pequeñas, de 250 píxeles, junto a un texto. |
| `regla`, `renglon`, `flecha` | `app/dibujo.py` | Un dato frente a sus últimos diez años, solo o en una lista, y su cambio. |
| `renglones`, `cotizacion`, `clave` | `app/renglones.py` | Una lista de series; la ficha de una sola, y la explicación de la regla. |
| `RUTAS` | `app/paginas.py` | Qué función escribe cada dirección. Una página nueva se agrega ahí y en `tests/pantallas.cjs`. |
| `base.css` | `web/css/` | Lo que comparten todas. Cada página agrega su propia hoja con `hojas=["temas"]`. |
| `grafica.js`, `graficas.js` | `web/js/` | La gráfica que se mueve. `graficas.js` cambia cada `<div data-grafica>` por la suya. |
| `marco.js` | `web/js/` | El tablero que gira, su botón, la tecla `/`, que lleva al buscador, y el aviso de que hay una versión nueva. |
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
9. **Primero el celular**, a 380 píxeles. Una página de tema no pasa de cinco pantallas de 844. La portada, seis: las cinco cifras se ven sin bajar, cada tema dice lo esencial y un botón abre su detalle y sus figuras (`.mas`, en `web/css/hoy.css`). Lo que se esconde siempre se puede abrir.
10. **Lo que interpretamos va en cursiva** (`<em>`) y se dice en la página. Un pronóstico lleva su banda y el círculo abierto.
11. **Lo que se mueve se puede detener.** El tablero tiene su botón y no se mueve si el equipo pide menos movimiento.

## La regla

Es la pieza que hace reconocible al sitio. La línea junta los últimos diez años; la franja, ocho de cada diez datos; la marca negra es el dato anterior, y el punto verde, el último. El corchete es el rango de Banxico. El círculo abierto es un pronóstico que todavía no se confirma.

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

- Español de México y frases completas. Quien decide política pública y quien es economista leen el mismo texto; la primera vez que sale una palabra técnica se explica en la misma oración.
- Primero la afirmación y después el dato que la prueba o el contexto que la matiza.
- Las oraciones se unen por lo que las relaciona. La causa va con «pues» o «ya que»; la consecuencia, con «así que», «por lo que» o «con ello»; la reserva, con «aunque», «si bien» o «sin embargo». Los dos puntos se guardan para las listas, y el punto y coma, para dos hechos que se leen juntos.
- El largo cambia. Una oración corta sirve para rematar o para dar una sola cifra; cuatro cortas seguidas suenan a formulario. Como referencia, de 14 a 20 palabras en promedio y ninguna de más de 40.
- Dos textos vecinos no empiezan igual. Si varias series piden la misma advertencia, cada una la dice con lo suyo.
- Una aclaración va dentro de la oración, entre comas, y solo si alguien se equivocaría sin ella.
- «Los precios suben más despacio», en vez de «la inflación bajó». «La más alta desde…», en vez de «récord». «Subió de 3.80 a 4.68 %», en vez de «se disparó».
- La inflación lleva dos decimales; lo demás uno, salvo las tasas y el tipo de cambio. El signo va con espacio que no se corta: 4.68 %. Una diferencia entre tasas son puntos y no por ciento.
- Si conviven el valor de un día y el promedio del mes, cada uno dice cuál es.
- Sin tarjetas iguales para cosas distintas, sin tríos por reflejo, sin «no es esto, es aquello» y sin moraleja al final.
- El README y `/acerca` van en primera persona, porque los firma el autor. Un cambio ahí lo revisa él antes de publicarse.

## Antes de entregar

`node tests/pantallas.cjs --fotos carpeta --solo /precios` abre la página a 380 y 1440 píxeles y falla si algo se desborda, tiene poco contraste, mide menos de 13 píxeles o muestra un hueco. Después hay que ver las fotos: la prueba no sabe si la página se entiende.
