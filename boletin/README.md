# Cómo se hace una edición

Cada edición son dos archivos: `AAAA-MM.toml`, el texto, y `AAAA-MM.json`, los datos como estaban al cierre. El segundo lo escribe el programa.

1. Copia la edición anterior con el mes nuevo y cambia el texto.
2. Pon junto a cada número de dónde sale: `[4.68 %](mx_inflacion_q@2026-12-q1)`.
3. Corre `python -m app.boletin AAAA-MM`. Compara cada cifra con los datos y, si todo coincide, guarda el `.json`. Mientras sea borrador, `--rehacer` lo repite con los datos de hoy.
4. Corre `python -m pytest` y abre un pull request que **solo agregue esos dos archivos**, desde una rama de este repositorio. Si lleva cualquier otra cosa, `/autor` no lo enseña.
5. El autor lo lee en [`/autor`](https://observatorio-economico-nine.vercel.app/autor), escribe su valoración y lo aprueba. Integrarlo es publicar la edición en la página y en el RSS, así que nadie más lo integra. Los pasos están en [`docs/autor.md`](../docs/autor.md).

El borrador se escribe el día 1, con los datos del mes que terminó. Cada texto va entre comillas dobles y en un solo renglón, para que se pueda corregir desde `/autor`.

## Qué lleva, en el orden en que se lee

| Pieza | Campo | Regla |
|---|---|---|
| El mes en una frase | `titulo` y `entrada` | El título lleva verbo y la noticia del mes. La entrada, una oración. |
| Seis puntos | `puntos = ["…", "…"]` | Hasta seis, cada uno de menos de 25 palabras, con sus cifras ancladas. Muchos lectores solo leen esto. |
| Tres temas | `[[hechos]]` | Uno por apartado y en orden de importancia: el primero es la noticia y su gráfica va a todo el ancho. |
| Qué cambió en lo esperado | `[esperado]` | La encuesta de Banxico, antes y ahora. |
| Un concepto | `[concepto]` | Explicado con las cifras del mes. |
| Valoración | `valoracion` | La opinión del autor. En el borrador va una propuesta y él la cambia. |
| Lo que no sabemos | `no_sabemos = ["…", "…"]` | Las dudas que dejan los datos: qué no prueban y qué falta por salir. |
| Qué vigilar | `[[vigilar]]` | Fechas posteriores al cierre. |

`puntos` y `no_sabemos` son obligatorios desde enero de 2027 y van arriba, antes de `[[hechos]]`. La edición de diciembre de 2026 es anterior y no los tiene: en su lugar abre con un índice de sus tres temas, y cierra con qué vigilar. El programa comprueba cuántos puntos son y cuántas palabras lleva cada uno.

En la página, la cifra del índice sale de la primera serie de cada gráfica. Lleva su regla si la serie tiene cinco años o más y no es de las que casi siempre crecen (`CRECEN`, en `app/fichas.py`); si no, el dato anterior.

## Anclas

| Ancla | Qué da |
|---|---|
| `mx_igae@2026-10` | El dato de una serie del catálogo |
| `usdmxn@2026-12-24` | El dato diario. Úsalo para el mes en curso, porque su promedio todavía va a cambiar |
| `mx_igae_indice@2026-10/variacion` | Con una transformación de `app/transforma.py` |
| `mx_inflacion_q@2026-12-q1 - bloomberg:4` | Una resta, en puntos |
| `usdmxn@2026-12-24 contra usdmxn@2026-08` | Un cambio porcentual |
| `mayor_desde dif_tasas@2026-12`, `menor_desde …` | La última vez que estuvo igual o más arriba, o más abajo. Se escribe como periodo: `marzo de 2007` |
| `maximo mx_igae_indice` | El periodo del máximo de la serie |
| `inpc:0.502` | Una cifra de un documento, que debe aparecer en su `cita` |

La cifra se escribe con los decimales que quieras y se compara con ese redondeo. Un número sin ancla detiene la edición; solo se libran los años y las fechas con mes.

## Lo que el revisor no ve

- Los números escritos con letra y las palabras como «subió» o «casi». Hay que leerlos.
- Si la cita de un documento está bien copiada. Hay que cotejarla con el original.

## Después de publicar

El texto y sus datos no se tocan. Si una fuente corrige una cifra, la página lo avisa sola en esa edición.
