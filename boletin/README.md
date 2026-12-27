# Cómo se hace una edición

Cada edición son dos archivos: `AAAA-MM.toml`, el texto, y `AAAA-MM.json`, los datos como estaban al cierre. El segundo lo escribe el programa.

1. Copia la edición anterior con el mes nuevo y cambia el texto.
2. Pon junto a cada número de dónde sale: `[4.68 %](mx_inflacion_q@2026-12-q1)`.
3. Corre `python -m app.boletin AAAA-MM`. Compara cada cifra con los datos y, si todo coincide, guarda el `.json`. Mientras sea borrador, `--rehacer` lo repite con los datos de hoy.
4. Corre `python -m pytest` y abre un pull request. Integrarlo es aprobar la edición: se publica sola en la página y en el RSS.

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
