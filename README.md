# Oferta y Mirada

**Observatorio de la economía mexicana**

¿Cómo va la economía de México, qué la mueve y qué tan común es un dato frente a su propia historia? Este sitio responde todos los días con cifras oficiales, pues lo hice como una herramienta para quien tiene que tomar una decisión con ellas y también para quien quiere aprender a leerlas. El fin último de este laboratorio de economía es practicar diariamente cómo leer la economía, hasta que se vuelva un medio común en nuestro comunicar de las ideas.

**[Abrir el observatorio](https://www.ofertaymirada.com)** · [Los pronósticos y sus errores](https://www.ofertaymirada.com/pronosticos) · [In English](#in-english)

<a href="https://www.ofertaymirada.com"><img src="docs/portada.png" alt="La portada del 1 de enero de 2027, en beige, con un ojo pixelado como logotipo y un tablero de fichas: «El jitomate saca a la inflación del rango de Banxico», con la gráfica de diez años de inflación, su último dato, 4.68 %, y la economía en cinco cifras: crecimiento, desocupación, inflación, tasa de Banxico y dólar."></a>

La portada del 1 de enero de 2027, con datos de INEGI. Laboratorio desarrollado por [José Bustamante](https://github.com/JoseShota), economista mexicano.

El sitio se ve como un diario financiero de los noventa, con papel beige, letra de periódico y un tablero de fichas como los de los aeropuertos, donde van pasando los últimos datos. [La guía de diseño](docs/diseno.md) cuenta de dónde salió cada cosa.

## Qué puedes saber aquí

| Si te preguntas | La respuesta |
|---|---|
| Qué pasó esta semana en la economía | [La Carta](https://www.ofertaymirada.com), que está en la portada, se lee en dos minutos y se escribe sola con los datos del día. |
| Si 4.68 % de inflación es mucho | En [Precios](https://www.ofertaymirada.com/precios) cada cifra aparece sobre una regla con sus últimos diez años. |
| Qué productos empujan la inflación | [Por producto](https://www.ofertaymirada.com/productos) desglosa lo que aporta cada uno de los 292 de la canasta. |
| Qué sectores empujan a la economía | [El PIB por sector](https://www.ofertaymirada.com/sectores) muestra cuántos puntos puso o quitó cada uno de los veinte. |
| Qué espera el mercado de la tasa de Banxico | [Tasas y peso](https://www.ofertaymirada.com/tasas) compara lo que paga el gobierno por pedir prestado a nueve plazos, de un mes a treinta años. |
| Si el gobierno gasta más de lo que recibe | [Finanzas públicas](https://www.ofertaymirada.com/finanzas) compara ingresos, gasto, déficit, intereses y deuda con el tamaño del PIB. |
| Cómo está el empleo en tu estado | La informalidad y la desocupación están [por estado](https://www.ofertaymirada.com/estados), con un mapa que dice cuáles se distinguen de verdad del país. También las remesas y el crédito a las empresas. |
| Cuánto cobra Estados Unidos por lo que México le vende | [Sector externo](https://www.ofertaymirada.com/exterior) lleva el arancel efectivo de México junto al de China, al de Canadá y al de todos los países, cada mes desde 2010. |
| Cuánto llega del dólar a los precios y cuánto pesa Estados Unidos | [Qué pasa si](https://www.ofertaymirada.com/que-pasa-si) repite la estimación de Banxico, le agrega los meses que siguieron y deja mover el dólar, con su margen de error. |
| Cuándo regresa la inflación a la meta, qué tasa pediría una regla o si te alcanzó el aumento | Las [herramientas](https://www.ofertaymirada.com/herramientas) contestan diez preguntas como estas y dejan sus supuestos a la vista para que los muevas. |
| Qué se sabía cuando se tomó una decisión | Las fuentes corrigen sus cifras con el tiempo, así que [Qué cambió](https://www.ofertaymirada.com/datos#cambios) anota cada corrección con su fecha. |
| Si tu intuición sobre la economía acierta | En [el cuaderno](https://www.ofertaymirada.com/cuaderno) lees un dato, escribes qué concluyes y apuestas a lo que sigue; cuando sale, se califica. |
| Cómo leer un dato económico | [Aprender](https://www.ofertaymirada.com/aprender) parte de cinco preguntas que sirven para cualquier dato y las acompaña con ejemplos y un glosario. |

## Los pronósticos se guardan antes de que salga el dato

Un pronóstico que se enseña cuando el dato ya salió no prueba nada. Por ello, GitHub Actions guarda y firma cada uno con anticipación, y una revisión falla si alguien cambia el archivo después. Cuando INEGI publica, el pronóstico se califica junto a la encuesta de Banxico y a una regla simple, que es el promedio del mismo mes en los cinco años previos.

El primero fue el de la inflación de diciembre de 2026, que se guardó el día 28, diez días antes de la fecha del dato. Dice que los precios suben 0.46 % en el mes, mientras que la encuesta esperaba 0.41 %. [Así le fue](https://www.ofertaymirada.com/pronosticos). Cualquiera puede comprobar la firma:

```bash
gh attestation verify pronosticos/sellados/2026-12/inflacion_mes--promedio.json --repo JoseShota/observatorio-economico
```

También hay un historial reconstruido desde 2005, aunque no equivale a haberlo guardado entonces. En esos 263 meses el error típico (RECM) es de 0.094 puntos para el pronóstico propio, 0.097 para la encuesta y 0.271 para la regla simple; la ventaja sobre la encuesta es tan chica que puede ser azar. Las [calificaciones completas](pronosticos/README.md) están en este repositorio, al igual que las [reglas](lab/README.md), que se fijaron antes de ver los resultados.

Con las mismas reglas se pronostican otras cuatro variables, y sus resultados están [en una tabla](pronosticos/variables.md), incluso los malos.

- **[El dólar](https://www.ofertaymirada.com/pronosticos/dolar).** Nadie le ha ganado con claridad a suponer que no cambia, por lo que la página enseña sobre todo cuánto podría moverse.
- **[La próxima decisión de Banxico](https://www.ofertaymirada.com/pronosticos/banxico).** Aquí el pronóstico es una probabilidad para cada salida, es decir, que la tasa baje, siga igual o suba.
- **[El PIB del trimestre](https://www.ofertaymirada.com/pronosticos/pib).** Al cerrar el trimestre, el modelo se equivoca 17 % menos que una regla simple, si bien esa cuenta deja fuera 2020 y 2021.
- **[La actividad del mes, antes de que salga](https://www.ofertaymirada.com/pronosticos/igae).** Un día antes del dato, el modelo se equivoca 33 % menos que una regla simple y casi lo mismo que la estimación de INEGI, también sin 2020 ni 2021. La página dice qué dato movió el pronóstico.

## Cómo se comprueba lo demás

- Todo lo que se calcula aquí lleva una prueba contra lo publicado. La informalidad y la desocupación por estado se comparan con 15 boletines de INEGI, su margen de error con el que INEGI calcula, y la inflación por producto, con seis boletines y con la incidencia oficial de cada componente. Para el PIB por sector se usan los veinte del boletín y, para las finanzas públicas, el cuadro de Hacienda.
- La Carta la escriben [reglas públicas](docs/carta.md) y no un modelo de lenguaje. Antes de publicarla, cada cifra se vuelve a leer de su fuente; si una oración no coincide, no sale.
- Las [herramientas](docs/herramientas.md) explican su método y sus umbrales. Un ejemplo es la inflación por nivel de ingreso, que toma el gasto de la ENIGH tal como sale en su boletín y, al juntar los diez grupos de hogares, da la inflación que publica INEGI.
- Cuando una fuente no responde, el hueco se queda o se usa otro organismo, y en ambos casos la página lo dice.

Las fuentes, las pruebas y los límites están en [el método](docs/metodo.md).

## Cuatro decisiones y por qué las tomé

- **Los textos diarios siguen la misma estructura para priorizar las señales que nos ofrecen los datos, aunque las conclusiones y reflexiones las escribimos nosotros.** Las consultas son diarias, por lo que la información debe presentarse de una manera estructurada y seguir un patrón. La conclusión es nuestra manera de medir qué tan bien entendemos la economía (véase [el cuaderno](docs/cuaderno.md) para entender mejor).
- **Cada pronóstico se guarda antes del dato y se califica en público.** Así podemos poner a prueba los modelos y corregir sus errores cada vez. Ante todo, parte de la labor de un estadístico o econometrista es minimizar el error.
- **La portada es una carta que se lee en dos minutos.** Simula la lectura de un newsletter de economía mexicana.
- **Los indicadores se abren en sus partes.** El crecimiento se reparte entre veinte sectores, el empleo entre los estados y la inflación entre sus 292 productos. Creo que esta es una manera de entender qué es lo que realmente está moviendo la economía.

## Quién hizo cada parte

Yo decido qué se mide, cómo se explica y qué se publica, y apruebo cada cambio del código. El programa y los textos fijos los escribió Claude, un modelo de lenguaje, con mis indicaciones y con una guía de estilo que salió de ensayos míos. El historial de este repositorio lo muestra cambio por cambio.

## Úsalo o córrelo

Los datos también salen por una [API pública](docs/api.md), que no pide clave, y por un conector para modelos de lenguaje: `https://www.ofertaymirada.com/mcp`.

```bash
git clone https://github.com/JoseShota/observatorio-economico.git
cd observatorio-economico
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Abre http://localhost:8000. Lo primero que aparece es la última copia guardada, mientras el programa consulta las fuentes por detrás y avisa si salió algo nuevo. Está hecho con Python y FastAPI, y las páginas salen escritas del servidor, por lo que se leen sin JavaScript. Las claves opcionales, el mapa del código y los pasos para desplegarlo están en [el método](docs/metodo.md#cómo-está-hecho).

## In English

I am José Bustamante, an economist trained at CIDE, and Oferta y Mirada is my live observatory of the Mexican economy. The name plays on *oferta y demanda*, supply and demand, with *mirada*, a look, in place of demand. It reads official statistics from the agencies that produce them (INEGI, Banco de México, BLS, Census, the New York Fed, the ECB and others) and shows each figure against its own ten-year history. The site itself is in Spanish.

- Inflation forecasts are sealed and signed before each release, then scored in public against the central bank's survey of analysts. Over 263 reconstructed months the typical error is 0.094 points, against 0.097 for the survey; the gap may be chance.
- The daily front page is written by published rules, not by a language model, and every figure is read back from its source before it goes out.
- Calculations from survey microdata are tested against INEGI's own bulletins, and every revision by a source is logged with its date.

I decide what is measured, how it is explained and what is published. Claude, a language model, wrote the code and the fixed texts under my direction. The data are also available through a [public API](docs/api.md) and an MCP server.

## Licencia

El código usa la licencia MIT. Los datos son de cada organismo y conservan sus propios términos de uso.
