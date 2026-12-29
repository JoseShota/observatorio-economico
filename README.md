# Observatorio económico de México

¿Cómo va la economía de México, si un dato es alto o bajo y qué lo mueve? Este sitio lo contesta cada día con cifras oficiales, para quien tiene que decidir con ellas.

**[Abrir el observatorio](https://observatorio-economico-nine.vercel.app)** · [Los pronósticos y sus errores](https://observatorio-economico-nine.vercel.app/pronosticos) · [In English](#in-english)

<a href="https://observatorio-economico-nine.vercel.app"><img src="docs/portada.png" alt="La portada del 29 de diciembre de 2026, en beige, con un ojo pixelado como logotipo y un tablero de fichas: «El jitomate saca a la inflación del rango de Banxico», con la gráfica de diez años de inflación, su último dato, 4.68 %, y la economía en cinco cifras: crecimiento, desocupación, inflación, tasa de Banxico y dólar."></a>

La portada del 29 de diciembre de 2026, con datos de INEGI. Lo hace [José Bustamante](https://github.com/JoseShota), economista por el CIDE.

Se ve como un diario financiero de los noventa: papel beige, letra de periódico y un tablero de fichas, como los de los aeropuertos, con los últimos datos. [La guía de estilo](docs/diseno.md) dice de dónde salió cada cosa.

## Qué puedes saber aquí

| Si te preguntas | La respuesta |
|---|---|
| Qué pasó esta semana en la economía | [La Carta](https://observatorio-economico-nine.vercel.app), en la portada. Se lee en dos minutos y se escribe sola con los datos del día. |
| Si 4.68 % de inflación es mucho | [Precios](https://observatorio-economico-nine.vercel.app/precios). Cada cifra va sobre una regla con sus últimos diez años. |
| Qué productos empujan la inflación | [Por producto](https://observatorio-economico-nine.vercel.app/productos). Los 292 de la canasta, con lo que aporta cada uno. |
| Qué sectores empujan a la economía | [PIB por sector](https://observatorio-economico-nine.vercel.app/sectores). Los veinte, con los puntos que puso o quitó cada uno. |
| Si el gobierno gasta más de lo que recibe | [Finanzas públicas](https://observatorio-economico-nine.vercel.app/finanzas). Ingresos, gasto, déficit, intereses y deuda, como parte del PIB. |
| Cómo está el empleo en tu estado | [Por estado](https://observatorio-economico-nine.vercel.app/estados). Desocupación e informalidad, por trimestre desde 2023. |
| Cuándo regresa la inflación a la meta, qué tasa pediría una regla o si te alcanzó el aumento | [Herramientas](https://observatorio-economico-nine.vercel.app/herramientas). Nueve preguntas con sus supuestos a la vista, para que los muevas. |
| Qué se sabía cuando se tomó una decisión | [Qué cambió](https://observatorio-economico-nine.vercel.app/datos#cambios). Cada corrección de una fuente queda anotada con su fecha. |
| Si tu intuición sobre la economía acierta | [El cuaderno](https://observatorio-economico-nine.vercel.app/cuaderno). Lees un dato, escribes qué concluyes y apuestas a lo que sigue; cuando sale, se califica. |
| Cómo leer un dato económico | [Aprender](https://observatorio-economico-nine.vercel.app/aprender). Cinco preguntas para entender cualquier dato, con ejemplos y un glosario. |

## Los pronósticos se guardan antes de que salga el dato

GitHub Actions guarda y firma cada pronóstico, y una revisión falla si alguien cambia el archivo después. Cuando INEGI publica, el pronóstico se califica junto a la encuesta de Banxico y a una regla simple, el promedio del mismo mes en los cinco años previos.

El primero fue el de diciembre de 2026. Se guardó el 28 de diciembre, diez días antes de la fecha del dato, y dice 0.46 % en el mes; la encuesta esperaba 0.41 %. [Así le fue](https://observatorio-economico-nine.vercel.app/pronosticos). Cualquiera puede comprobar la firma:

```bash
gh attestation verify pronosticos/sellados/2026-12/inflacion_mes--promedio.json --repo JoseShota/observatorio-economico
```

También hay un historial reconstruido desde 2005, que no es lo mismo que haberlo guardado entonces. En esos 263 meses el error típico (RECM) es de 0.094 puntos para el pronóstico propio, 0.097 para la encuesta y 0.271 para la regla simple. La ventaja sobre la encuesta puede ser azar. Están las [calificaciones completas](pronosticos/README.md) y las [reglas](lab/README.md), que se fijaron antes de ver los resultados.

Con las mismas reglas se pronostican otras tres cosas. Sus resultados, también los malos, están [en una tabla](pronosticos/variables.md):

- **[El dólar](https://observatorio-economico-nine.vercel.app/pronosticos/dolar).** Nadie le ha ganado con claridad a suponer que no cambia, así que la página enseña sobre todo cuánto podría moverse.
- **[La próxima decisión de Banxico](https://observatorio-economico-nine.vercel.app/pronosticos/banxico).** Da la probabilidad de que baje, deje igual o suba su tasa.
- **[El PIB del trimestre](https://observatorio-economico-nine.vercel.app/pronosticos/pib).** Al cerrar el trimestre se equivoca 17 % menos que una regla simple, sin contar 2020 ni 2021.

## Cómo se comprueba lo demás

- Lo que se calcula aquí lleva una prueba contra lo publicado. La informalidad y la desocupación por estado se comparan con 15 boletines de INEGI; la inflación por producto, con seis boletines y con la incidencia oficial de cada componente; el PIB por sector, con los veinte del boletín, y las finanzas públicas, con el cuadro de Hacienda.
- La Carta la escriben [reglas públicas](docs/carta.md). Cada cifra se vuelve a leer de su fuente, y la oración que no coincide no sale.
- Las [herramientas](docs/herramientas.md) dicen su método y sus umbrales. La inflación por nivel de ingreso, por ejemplo, suma la que publica INEGI y usa el gasto de la ENIGH tal como sale en su boletín.
- Si una fuente no responde, el hueco se queda o se usa otro organismo, y la página lo dice.

Las fuentes, las pruebas y los límites están en [el método](docs/metodo.md).

## Cuatro decisiones de José y por qué las tomó

- **Los textos diarios los escriben reglas y la conclusión la escribe él.** El sitio se consulta a diario, así que la información debe llegar estructurada y seguir siempre el mismo patrón. La conclusión es su manera de ver si interpretó bien los datos; la escribe en [el cuaderno](docs/cuaderno.md).
- **Cada pronóstico se guarda antes del dato y se califica en público.** Así se ponen a prueba los modelos y se corrigen sus errores cada vez.
- **La portada es una carta de dos minutos y no un tablero.** Se lee como un boletín de noticias sobre la economía mexicana.
- **La inflación se abre en sus 292 productos.** Es una manera de entender qué está moviendo de verdad el alza de los precios.

## Quién hizo cada parte

José decide qué se mide, cómo se explica y qué se publica, y aprueba cada cambio del código. El programa y los textos fijos los escribió Claude, un modelo de lenguaje, con sus indicaciones; el historial de este repositorio lo muestra cambio por cambio.

## Úsalo o córrelo

Los datos salen también por una [API pública](docs/api.md), sin clave, y por un conector para modelos de lenguaje: `https://observatorio-economico-nine.vercel.app/mcp`.

```bash
git clone https://github.com/JoseShota/observatorio-economico.git
cd observatorio-economico
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Abre http://localhost:8000. Enseña al instante la última copia guardada, consulta las fuentes por detrás y avisa si salió algo nuevo. Está hecho con Python y FastAPI; las páginas salen escritas del servidor y se leen sin JavaScript. [El método](docs/metodo.md#cómo-está-hecho) explica las claves opcionales, el mapa del código y cómo desplegarlo.

## In English

This is a live observatory of the Mexican economy by José Bustamante, an economist trained at CIDE. It reads official statistics from the agencies that produce them (INEGI, Banco de México, BLS, Census, the New York Fed, the ECB and others) and shows each figure against its own ten-year history. The site itself is in Spanish.

- Inflation forecasts are sealed and signed before each release, then scored in public against the central bank's survey of analysts. Over 263 reconstructed months the typical error is 0.094 points, against 0.097 for the survey; the gap may be chance.
- The daily front page is written by published rules, not by a language model, and every figure is read back from its source before it goes out.
- Calculations from survey microdata are tested against INEGI's own bulletins, and every revision by a source is logged with its date.

José decides what is measured, how it is explained and what is published. Claude, a language model, wrote the code under his direction. The data are also available through a [public API](docs/api.md) and an MCP server.

## Licencia

El código usa la licencia MIT. Los datos son de cada organismo y conservan sus propios términos de uso.
