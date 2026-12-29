# Usar los datos desde un programa o un modelo

La API es pública y no pide clave. Las direcciones van después de `https://observatorio-economico-nine.vercel.app`, y [`/docs`](https://observatorio-economico-nine.vercel.app/docs) deja probarlas en el navegador.

| Dirección | Qué da |
|---|---|
| `/api/series` | Catálogo con la ficha de cada serie |
| `/api/series/mx_inflacion?desde=2020-01&formato=csv` | Una serie, en JSON o CSV |
| `/api/series/mx_igae_indice?transformacion=variacion_anual` | Con transformación: `nivel`, `diferencia`, `diferencia_anual`, `variacion`, `variacion_anual` |
| `/api/estados?estado=Oaxaca&formato=csv` | Desocupación e informalidad por entidad; sin `estado`, las 32 y el país |
| `/api/canasta?periodo=2026-11&horizonte=anual&formato=csv` | Peso, variación e incidencia de cada producto del INPC. `horizonte`: `anual` o `periodo`; `canasta`: `inpc`, `consumo_minimo` o `canasta_basica` |
| `/api/canasta/jitomate` | Historia mensual de un producto desde 2015, por nombre o clave de INEGI |
| `/api/pronosticos?objetivo=inflacion_mes` | Pronósticos sellados antes del dato, con sus bandas, y las calificaciones de cada competidor. `objetivo`: `inflacion_mes`, `inflacion_mes_siguiente`, `inflacion_12m`, `dolar_mes`, `dolar_12m`, `decision` (la próxima de Banxico, con tres probabilidades) o `pib_trimestre`. Sin él, los tres de inflación; `otros` dice cuáles más hay |
| `/api/pronosticos/historia?objetivo=inflacion_mes&momento=encuesta&formato=csv` | Historial reconstruido de cada competidor frente al dato. `momento`: `antes` o `encuesta`. El dólar solo tiene `encuesta`; en `decision`, `antes` es al terminar la reunión anterior y `encuesta`, la víspera |
| `/api/carta?fecha=2026-11-30` | El resumen de una fecha, con cada cifra atada a su dato; sin `fecha`, el de hoy |
| `/api/cuaderno` | Las lecturas del autor, que son opiniones, con el resultado de sus apuestas y su puntaje |
| `/api/cuaderno/apuesta?serie=mx_inflacion&periodo=2027-01&signo=>&umbral=4.5` | Una apuesta sobre un dato: cuándo se sabrá, qué tan seguido pasa algo así y, si ya salió, si se cumplió |
| `/api/boletin` y `/api/boletin/2026-12` | Las ediciones del boletín, y una con sus datos como estaban al cierre |
| `/api/revisiones?serie=mx_igae` | Datos nuevos y cifras corregidas, con su fecha |
| `/api/estado` | Hora de la última actualización y estado de cada fuente |
| `/llms.txt` | Resumen para modelos de lenguaje |

## El conector para modelos

`https://observatorio-economico-nine.vercel.app/mcp` es un servidor MCP sin cuenta ni contraseña. Tiene las herramientas `carta`, `panorama`, `catalogo`, `serie`, `estados`, `productos`, `pronosticos`, `revisiones` y `lecturas_del_autor`.

En Claude se agrega como conector personalizado con esa dirección. [La ayuda de Claude](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp) tiene los pasos.
