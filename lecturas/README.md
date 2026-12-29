# Lecturas

La Carta la escriben reglas. La conclusión la escribe el autor del observatorio, como ejercicio para entrenar su intuición: qué significa el dato y qué cree que sigue.

Se escriben en [`/cuaderno/escribir`](https://observatorio-economico-nine.vercel.app/cuaderno/escribir) y cada una es un archivo con su fecha, `AAAA-MM-DD.md`. Al guardarse, el sitio se publica solo: la lectura aparece debajo de la Carta de ese día y en [`/cuaderno`](https://observatorio-economico-nine.vercel.app/cuaderno).

| Título | Qué va |
|---|---|
| `## Dato` | Qué se leyó, con su periodo y su fuente. |
| `## Pregunta` | La que dejó la Carta. |
| `## Mis respuestas` | Una por título `###`. La línea `A ojo: alto. Con el dato: normal.` es lo que contestó antes de verlo. |
| `## Mi lectura` | Hasta 80 palabras. Es lo único obligatorio. |
| `## Qué me haría cambiar de opinión` | Opcional. |
| `## Mi apuesta` | Opcional. Algo que se pueda comprobar con un dato. |
| `## Cómo se califica` | La regla, como `mx_inflacion@2027-01 > 4.5`. Sin ella, la apuesta se califica a mano. |
| `## Probabilidad` | De 0 a 100 %. |
| `## Lo que suele pasar` | Qué tan seguido pasó algo así en diez años. La calcula el sitio. |
| `## Se comprueba el` | El día en que sale el dato, `AAAA-MM-DD`. |
| `## Se cumplió` | Sí o no. Solo en una apuesta sin regla. |
| `## Qué aprendí` | Se agrega cuando ya se conoce el resultado. |

Una apuesta no se cambia después de guardarse: `python -m app.lecturas` compara cada archivo con su primera versión y falla si algo se movió. Si la lectura estaba equivocada, se escribe otra que diga por qué. Las cuentas están en [`docs/cuaderno.md`](../docs/cuaderno.md).
