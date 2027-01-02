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
| La cinta de precios | Un tablero de fichas que giran, en la portada, como el de salidas de un aeropuerto. Se detiene al pasar encima o con su botón |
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
| `--fondo`, `--papel`, `--suave` | El beige de la página, el crema de recuadros y gráficas, y el fondo del submenú y de los avisos |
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

Hay una sola escala de tamaños, al principio de `base.css`. Una hoja nueva los pide por su variable, y una prueba falla si aparece un tamaño suelto.

| Variable | Computadora | Celular | Para qué |
|---|---|---|---|
| `--t-nota` | 14 | 14 | Lo secundario: periodo, fuente, ejes |
| `--t-dato` | 16 | 15 | Tablas, nombres, botones y encabezados de grupo |
| `--t-campo` | 16 | 16 | Donde se teclea. Con menos, el teléfono acerca la página |
| `--t-texto` | 18 | 17 | El texto y la cifra de un renglón |
| `--t-entrada` | 20 | 18 | El párrafo que abre |
| `--t-menor` | 22 | 20 | Títulos dentro de una sección y las cinco cifras |
| `--t-mayor` | 27 | 22 | Títulos de sección |
| `--t-grande` | 34 | 30 | La cifra de una ficha |
| `--t-portada` | 47 | 30 | El titular |

### El tablero

Es la tira de los últimos datos y sale solo en la portada. En las demás páginas repetía cifras que ya estaban abajo, y lo que se mueve junto a un texto distrae de leerlo; otra página lo lleva con `tablero=[]` en `marco`. Se inspira en los tableros de fichas que [fabricaba Solari](https://en.wikipedia.org/wiki/Split-flap_display) para estaciones y aeropuertos. Cada renglón mide 27 fichas: nombre, cifra y cambio. En una computadora caben tres y en un celular, uno. Cada siete segundos pasan los siguientes, de izquierda a derecha.

`salidas`, en `app/cotiza.py`, escribe la lista completa con el largo exacto de cada renglón, y `web/js/marco.js` la convierte en fichas sueltas. Sin JavaScript, o si el equipo pide menos movimiento, queda la lista y se recorre con el dedo. Para agregar un dato basta ponerlo en `SALIDAS`, con un nombre de 13 letras como mucho.

### El nombre y el logotipo

El sitio se llama Oferta y Mirada, un juego con «oferta y demanda». El nombre no dice por sí solo de qué trata, así que lleva siempre su subtítulo, «Observatorio de la economía mexicana», y el ojo. Los dos textos están en `app/marca.py` (`NOMBRE` y `LEMA`) y de ahí los toman el encabezado, el pie, la pestaña, las imágenes al compartir, el RSS, la API y el conector.

El logotipo es un ojo dibujado con cuadros, como los íconos de las primeras computadoras. El iris es castaño, oscuro en el aro y claro abajo, con un brillo; el párpado le deja una sombra y tiene su pliegue. Está en `app/marca.py`, una letra por cuadro; de ahí salen el del encabezado, el ícono de la pestaña y el de las imágenes al compartir. Google y los teléfonos no aceptan un ícono en SVG, así que `python -m app.marca` lo guarda también como imagen.

Mide 36 cuadros de ancho, que en una computadora son de 2 píxeles. En un celular el ojo mide 48, para que cada cuadro ocupe 4 puntos justos en una pantalla de tres por píxel. El ícono de la pestaña tiene solo 16 cuadros y por eso lleva su propio dibujo, más simple.

Parpadea al segundo de abrir una página, luego cada quince segundos y también al pasar el cursor por el nombre. Son cuatro dibujos, `PASOS`: abierto, a medio bajar, casi cerrado y cerrado. Baja en una décima de segundo y sube más despacio, como un párpado. Van en una tira que `parpadea`, en `base.css`, corre de uno en uno, y `marco.js` la vuelve a empezar cada quince segundos; sin JavaScript parpadea al entrar y con el cursor. Cerrado, las pestañas son cuadros sueltos en café: más largas, a este tamaño parecían patas. No se mueve si el equipo pide menos movimiento.

## Una página, por dentro

Cada página tiene su dirección y sale escrita del servidor. El texto, las cifras y las reglas se leen sin JavaScript; el navegador agrega el cursor de las gráficas y lo que se elige con un botón.

| Pieza | Dónde | Qué hace |
|---|---|---|
| `marco` | `app/sitio.py` | Franja de arriba, nombre, buscador, menú, submenú, el tablero en la portada, pie y lo que sale al compartir. |
| `salidas`, `pagina` | `app/cotiza.py` | El tablero de salidas y el buscador, `/consulta`. Si solo hay una respuesta, lleva directo a ella. |
| `figura`, `grafica`, `leyenda` | `app/sitio.py` | Una gráfica con su título. `grafica` se recorre con el cursor y ya trae el dibujo del servidor. |
| `lamina` | `app/dibujo.py` | La gráfica grande. La línea se estira con la página y las letras no. |
| `linea`, `malla` | `app/dibujo.py` | Las pequeñas, de 250 píxeles, junto a un texto. |
| `regla`, `renglon` | `app/dibujo.py` | Un dato frente a sus últimos diez años, solo o en una lista. |
| `antes`, `cambio`, `tendencia` | `app/dibujo.py` | De dónde viene una cifra, en un renglón; cuánto cambió y desde dónde, en una ficha; y la línea de diez años de lo que no lleva regla. |
| `nombra` | `app/dibujo.py` y `web/js/grafica.js` | Busca dónde escribir el nombre de cada línea sin tapar nada. Son la misma cuenta y una prueba las compara. |
| `titulos` | `app/sitio.py` | El encabezado de una lista de barras. |
| `grupo`, `renglones`, `cotizacion`, `clave` | `app/renglones.py` | Una lista de series con su encabezado, o sola; la ficha de una, y la explicación de la regla. |
| `RUTAS` | `app/paginas.py` | Qué función escribe cada dirección. Una página nueva se agrega ahí y en `tests/pantallas.cjs`. |
| `base.css` | `web/css/` | Lo que comparten todas. Cada página agrega su propia hoja con `hojas=["temas"]`. |
| `grafica.js`, `graficas.js` | `web/js/` | La gráfica que se mueve. `graficas.js` cambia cada `<div data-grafica>` por la suya. |
| `marco.js` | `web/js/` | El parpadeo del ojo cada quince segundos, el tablero que gira, su botón, la tecla `/`, que lleva al buscador, el aviso de que hay una versión nueva y la cuenta de visitas. |
| `liga` | `app/glosario.py` | El enlace de una palabra técnica a su definición, `/aprender#subyacente`. Si la palabra no existe, falla la prueba. |
| `elige.js` | `web/js/` | Lo que se elige va en la dirección. Un enlace o un `<form>` con `data-elige` cambia la página sin recargar; sin JavaScript, lleva a la misma dirección. |

Las piezas que ya tienen estilo son `.rotulo` (el nombre de una sección, con su línea), `.recuadro` (una caja con barra de título), `.barra`, `.renglon`, `.aviso`, `.boton`, `.seg` y las tablas. Antes de escribir una nueva, conviene ver si una de estas sirve.

## Reglas

1. **Una cosa manda.** Cada página abre con su hallazgo, en una frase con verbo, escrita con el dato de hoy. Lo demás va por orden de importancia y más chico.
2. **Una cifra nunca va sola.** Lleva su regla, o su línea si no hay diez años, y dice de dónde viene: «antes 2.1 ▲» en una lista, y «▲ 1.2, desde 2.1 %» en la ficha de una serie, que es donde cabe la resta. Dice periodo, fuente y si es original, desestacionalizada o calculada (`fichas.clase`).
3. **El verde es el último dato** y nada más: ni enlaces, ni botones, ni títulos. Con dos series, la segunda va en gris punteado. Con tres o cuatro, `--tercera` y `--cuarta`. Las letras nunca llevan el color de una línea. El nombre de cada una va escrito junto a ella (`nombra`); si alguno no cabe, sale la leyenda, y por eso conviene un nombre corto, con lo demás en `.medida`.
4. **No hay semáforo.** ▲ y ▼ van en la tinta del texto. En una acción, subir es bueno; en la inflación o en la desocupación, no. La palabra de la regla describe el lugar del dato y no si es buena noticia.
5. **El eje va a la derecha**, junto al último dato, que lleva su etiqueta verde. Nunca hay dos ejes. Un pronóstico lleva la misma etiqueta, pero abierta.
6. **El título de una gráfica dice lo que se ve** y se escribe con una condición, para que siga siendo cierto cuando cambie el dato. Qué se mide, en qué unidad y de cuándo es va en `.medida`.
7. **Nada esencial detrás de un clic.** Un botón o un `details` sirve para el detalle, el método y la descarga.
8. **Un enlace se ve como enlace**: azul y, dentro de un texto, subrayado. En un menú o en una lista donde cada renglón es un enlace basta el azul, y la raya sale al pasar. Una palabra del glosario va en la tinta del texto con un subrayado de puntos. Una cifra que lleva a su origen no lleva marca, porque en el Boletín son más de sesenta: lo dice la primera línea y se ve al pasar.
9. **Primero el celular**, a 380 píxeles. Una página de tema no pasa de cinco pantallas de 844. La portada, unas seis sin contar la lectura del autor: las cinco cifras se ven sin bajar, cada tema dice lo esencial y un botón abre su detalle (`.mas`, en `web/css/hoy.css`), también en una computadora. Lo que se esconde siempre se puede abrir.
10. **Lo que interpretamos va en cursiva** (`<em>`) y se dice en la página. Un pronóstico lleva su banda y el círculo abierto.
11. **Lo que se mueve se puede detener.** El tablero tiene su botón y no se mueve si el equipo pide menos movimiento.
12. **Nada se adivina.** Una columna de cifras lleva su título, que en una lista larga se queda a la vista al bajar. Un hueco lleva una raya y la página dice por qué. La clave de un dibujo va antes del dibujo. Ninguna letra mide menos de 14 píxeles.
13. **Cada cosa se dice una vez.** Lo que comparten los renglones de un grupo va en su encabezado; un párrafo no repite las cifras que tiene al lado; la clave de una serie sale en su página y en el buscador, no en cada lista.
14. **Una sola separación.** A un renglón lo separa una línea fina: ni fondo alterno, ni otra raya, ni caja. La barra de color es de los recuadros, que son pocos.
15. **Si todo resalta, nada resalta.** En una lista solo van en negritas la cifra y la palabra de lo que está fuera de lo común.
16. **Hay un límite.** La revisión de pantallas falla si una página usa más de 14 estilos de letra, contando familia, tamaño, peso y cursiva, o si enseña más de 70 cifras antes de bajar.

## La regla

Es la pieza que hace reconocible al sitio. La línea junta los últimos diez años; la franja, ocho de cada diez datos, con sus dos límites escritos debajo; la marca negra es el dato anterior, y el punto verde, el último. El círculo abierto es un pronóstico que todavía no se confirma.

Si la serie tiene un rango oficial, un recuadro con ese rango ocupa el lugar de la franja. Los dos encimados se confundían, y el que decide la palabra es el oficial. Solo salen juntos en `/aprender`, donde se explican (`ambos=True`); ahí el rango es un corchete.

Los límites llevan un decimal, pues sirven para saber por dónde anda lo común y no para citarlos. Una tasa que se mueve de cuarto en cuarto se escribe entera: 4.25. Si los dos números no caben, van en uno solo, «2.8 a 3.4».

La palabra sale del lugar del dato entre los de esos diez años:

| Lugar | Palabra |
|---|---|
| Debajo del 10 % | inusualmente bajo |
| De 10 a 30 % | bajo |
| De 30 a 70 % | normal |
| De 70 a 90 % | alto |
| Arriba del 90 % | inusualmente alto |

Con un rango oficial, manda el rango: 4.68 % de inflación es común en diez años y aun así está arriba del rango de Banxico. No llevan regla las series con menos de cinco años ni las que casi siempre crecen en nivel (`nivel=True`), como las exportaciones en dólares.

## De dónde salen estas decisiones

En diciembre de 2026 se buscaron estudios y guías anteriores a noviembre de 2022 sobre cómo se leen mejor las cifras. Esto es lo que se tomó de cada uno.

| Fuente | Qué encontró | Qué se hizo |
|---|---|---|
| [Ehrenberg, 1977](https://worrydream.com/refs/Ehrenberg_1977_-_Rudiments_of_Numeracy.pdf) | Las cifras que se comparan van juntas y con los dígitos que varían. Es un argumento con ejemplos, no un experimento. | El dato anterior junto al cambio; un decimal en los límites de la franja. |
| [Zikmund-Fisher y otros, 2017](https://doi.org/10.1093/jamia/ocw169) | Con una línea de rango, 1,620 adultos distinguieron mejor lo casi normal de lo urgente que con una tabla. | La regla se quedó. |
| [Zikmund-Fisher y otros, 2018](https://doi.org/10.2196/jmir.8889) | Un punto de referencia con nombre cambia cómo se interpreta un valor cercano al límite. | Los límites de la franja, escritos. |
| [Estudio de rangos meta, 2018](https://doi.org/10.2196/11027) | Con 6,776 adultos, se entendió mejor cuando el rango meta sustituyó al normal que cuando se agregó. | El rango de Banxico en lugar de la franja. |
| [Brewer y otros, 2012](https://doi.org/10.1177/0272989X12441395) | Las barras se leyeron más rápido que las tablas, sobre todo con muchos resultados. | Cada renglón conserva su dibujo. |
| [Milroy y Poulton, 1978](https://doi.org/10.1080/00140137808931693) | El nombre sobre la línea se lee más rápido que una clave dentro o debajo de la gráfica. | `nombra`. |
| [Gillan y otros, 1998](https://www.hfes.org/Portals/0/Documents/HF1998GillanGuidelines.pdf) | Una leyenda obliga a ir y volver; si hace falta, va cerca y en el orden de las líneas. | La leyenda, solo si los nombres no caben. |
| [Naciones Unidas, UNECE, 2009](https://digitallibrary.un.org/record/682692/files/MDM_Part2_English.pdf) | Nombres en vez de leyenda, unidad a la vista y cuadrícula más clara que los datos. | Unidad y título en cada columna. |
| [Wainer, Hambleton y Meara, 1999](https://sites.stat.columbia.edu/gelman/communication/WainerHambletonMeara1999.pdf) | Responsables de política educativa contestaron más rápido y mejor con tablas y gráficas rehechas. | Títulos de columna y orden por tamaño. |
| [Legge y Bigelow, 2011](https://doi.org/10.1167/11.5.8), y [Bababekova y otros, 2011](https://doi.org/10.1097/opx.0b013e3182198792) | Leer de corrido pide letras de al menos 0.2 grados de alto, y el teléfono se sostiene a unos 32 cm. | 14 píxeles como mínimo, que es una cuenta propia con esos dos datos. |

De casi todos los artículos se leyó el resumen; de Ehrenberg, Gillan, la UNECE y Wainer, los pasajes que se usan. Los estudios de rangos son de pacientes que leen sus análisis, así que aplicarlos a la economía es una inferencia. No se encontró un experimento que mida solo el efecto de escribir los límites de la franja.

### La saturación

A finales de diciembre de 2026 se midieron las 70 páginas en celular y en computadora: palabras, cifras, enlaces, líneas, estilos de letra y qué tan complicada es la imagen. La portada repetía 6.25 % nueve veces, el sitio usaba 28 tamaños de letra y cada renglón se separaba de tres maneras. De estos estudios salen las reglas 13 a 16.

| Fuente | Qué encontró | Qué se hizo |
|---|---|---|
| [Tullis, 1984](https://core.ac.uk/display/4438915) | En 520 pantallas de datos, los grupos fueron lo que mejor explicó cuánto se tarda en buscar; lo apretado y lo desalineado, qué tan difícil se siente. | Menos elementos por renglón y un encabezado por grupo. |
| [Tuch y otros, 2009](https://doi.org/10.1016/j.ijhcs.2009.04.002) | 48 personas y 36 páginas. Las más complejas gustaron menos, se buscó más lento en ellas y se recordaron peor. | Se mide igual, con lo que pesa la imagen de la página. |
| [Moacdieh y Sarter, 2017](https://doi.org/10.1109/THMS.2017.2717899) | Muchos datos y mal orden aumentan el tiempo y los errores, y juntos empeoran. | Los temas de la portada, en dos columnas parejas. |
| [Rosenholtz y otros, 2007](https://pubmed.ncbi.nlm.nih.gov/18217832) | La saturación medida en la imagen predice cuánto se tarda en buscar, y la variedad de color cuenta. | Una sola escala de letra y su límite. |
| [Parush y otros, 2005](https://pure.psu.edu/en/publications/the-impact-of-visual-layout-factors-on-performance-in-web-pages-a/) | Muchos enlaces con densidad dispareja dieron los peores tiempos. | Los menús sin rayas; el detalle, detrás de un botón. |
| [Halverson y Hornof, 2004](https://www.cs.uoregon.edu/research/cm-hci/Text_Search/) | La gente busca primero en los grupos con más aire y ahí tarda menos por palabra. | Más espacio entre grupos y ninguna raya de más. |
| [Nielsen, 1997](https://www.chnm.gmu.edu/digitalhistory/links/pdf/chapter4/4.17c.pdf) y [2008](https://nngroup.com/articles/how-little-do-users-read/) | Con la mitad de palabras, un sitio fue 58 % más fácil de usar. En una visita se lee entre 20 y 28 % del texto. | Cada cosa, una vez. |
| [Ajani y otros, 2021](https://visualcognition.psych.northwestern.edu/publications/Ajani_Declutter_2021.pdf) | 24 personas. Limpiar una gráfica la hizo ver más profesional, pero solo se recordó mejor cuando además resaltaba lo importante. | Las negritas se guardan para la cifra y lo fuera de lo común. |

De casi todos se leyó el resumen; de Ajani, el artículo. Quitar tampoco es siempre mejor: en un [estudio de Gillan y Sorenson](https://news.ncsu.edu/2009/11/wmsgillangraphs), un fondo que contrasta ayudó a leer gráficas, y por eso las de aquí conservan el suyo. Parush no encontró que alinear acelere la búsqueda.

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
- El README y `/acerca` van en primera persona, porque los firma el autor. «Yo» es para lo que decide él; «nosotros» es la voz del laboratorio y nunca un modelo de lenguaje. Un cambio ahí lo revisa él antes de publicarse.

## Antes de entregar

`node tests/pantallas.cjs --fotos carpeta --solo /precios` abre la página a 380 y 1440 píxeles y falla si algo se desborda, se encima, tiene poco contraste, mide menos de 14 píxeles, muestra un hueco o pasa los límites de la regla 16. Después hay que ver las fotos: la prueba no sabe si la página se entiende.
