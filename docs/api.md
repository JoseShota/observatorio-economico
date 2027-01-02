# Usar los datos desde un programa o un modelo

La API es pública y no pide clave. Las direcciones van después de `https://www.ofertaymirada.com`, y [`/docs`](https://www.ofertaymirada.com/docs) deja probarlas en el navegador.

| Dirección | Qué da |
|---|---|
| `/api/series` | Catálogo con la ficha de cada serie |
| `/api/series/mx_inflacion?desde=2020-01&formato=csv` | Una serie, en JSON o CSV |
| `/api/series/mx_igae_indice?transformacion=variacion_anual` | Con transformación: `nivel`, `diferencia`, `diferencia_anual`, `variacion`, `variacion_anual` |
| `/api/estados?estado=Oaxaca&formato=csv` | Informalidad, desocupación, remesas por habitante y crédito a empresas por entidad, con el margen de error de las dos primeras; sin `estado`, las 32 y el país |
| `/api/sectores?periodo=2026-Q3&formato=csv` | El PIB por sector: cuánto pesaba, cuánto cambió en un año y cuántos puntos puso cada uno de los veinte; sin `periodo`, el último trimestre |
| `/api/demanda?periodo=2026-Q3&formato=csv` | Quién compra lo que se produce: los puntos que pusieron al PIB los hogares, la inversión privada y pública, el gobierno y el comercio con el exterior, y cuánto pesaba cada uno; sin `periodo`, el último trimestre |
| `/api/curva?periodo=2026-12&formato=csv` | Lo que paga el gobierno por pedir prestado a nueve plazos, de un mes a treinta años, con la última subasta de cada uno, y lo que pagaba un año antes; sin `periodo`, el último mes |
| `/api/canasta?periodo=2026-11&horizonte=anual&formato=csv` | Peso, variación e incidencia de cada producto del INPC. `horizonte`: `anual` o `periodo`; `canasta`: `inpc`, `consumo_minimo` o `canasta_basica` |
| `/api/canasta/jitomate` | Historia mensual de un producto desde 2015, por nombre o clave de INEGI |
| `/api/pronosticos?objetivo=inflacion_mes` | Pronósticos sellados antes del dato, con sus bandas, y las calificaciones de cada competidor. `objetivo`: `inflacion_mes`, `inflacion_mes_siguiente`, `inflacion_12m`, `dolar_mes`, `dolar_12m`, `decision` (la próxima de Banxico, con tres probabilidades), `pib_trimestre` o `igae_mes`, que en `movio` dice cuánto cambió el pronóstico con cada dato. Sin él, los tres de inflación; `otros` dice cuáles más hay |
| `/api/pronosticos/historia?objetivo=inflacion_mes&momento=encuesta&formato=csv` | Historial reconstruido de cada competidor frente al dato. `momento`: `antes` o `encuesta`. El dólar solo tiene `encuesta`; en `decision`, `antes` es al terminar la reunión anterior y `encuesta`, la víspera |
| `/api/carta?fecha=2026-11-30` | El resumen de una fecha, con cada cifra atada a su dato; sin `fecha`, el de hoy. `resumen` son tres oraciones sobre la economía completa y cada parte trae su `encabezado`; en `frases`, las que llevan `detalle` van después de las esenciales. `raras` son las series en su punto más alto o más bajo de diez años: `comparadas`, cuántas se revisaron; `comun`, entre cuántas suele haber, y `series`, la oración de cada una |
| `/api/cuaderno` | Las lecturas del autor, que son opiniones, con el resultado de sus apuestas y su puntaje |
| `/api/cuaderno/apuesta?serie=mx_inflacion&periodo=2027-01&signo=>&umbral=4.5` | Una apuesta sobre un dato: cuándo se sabrá, qué tan seguido pasa algo así y, si ya salió, si se cumplió |
| `/api/boletin` y `/api/boletin/2026-12` | Las ediciones del boletín, y una con sus datos como estaban al cierre |
| `/api/camino?ritmo=4` | A dónde llega la inflación anual si los precios suben a ese ritmo, y lo que espera Banxico. `producto` y `cambio` agregan un golpe |
| `/api/tu-inflacion` | Inflación de los hogares por nivel de ingreso y por rubro. `periodo`: un mes o una quincena |
| `/api/junta?inflacion=subyacente` | La tasa de una regla de Taylor y la de Banxico, desde 2008. `inflacion`: `general`, `subyacente` o `esperada`; también `neutral`, `peso_inflacion` y `peso_actividad` |
| `/api/que-pasa-si?dolar=10&eua=-1` | Cuánto cambiarían en un año la inflación, la tasa de Banxico y el PIB si el dólar cambia ese porcentaje o Estados Unidos crece esos puntos de más, con margen de 90 % |
| `/api/cruza?a=us_industria&b=mx_manufactura` | Correlación entre dos series y con cada adelanto. `como`: `usual`, `nivel` o `cambio` |
| `/api/parecidos` | Los cinco meses más parecidos a hoy, qué siguió y si esto ha servido para anticipar |
| `/api/calor` | Cada indicador frente a sus diez años |
| `/api/pesos?monto=1000&desde=2016-11` | Pesos de un mes en pesos de otro, con el INPC desde 2000 |
| `/api/agenda` | Los próximos datos, con el último y lo que se espera. Para suscribirse, `/agenda.ics` |
| `/avisos.xml?ver=usdmxn&mas.usdmxn=20` | RSS que avisa cuando una serie cruza tu límite o trae dato nuevo |
| `/api/revisiones?serie=mx_igae` | Datos nuevos y cifras corregidas, con su fecha |
| `/api/estado` | Hora de la última actualización y estado de cada fuente |
| `/api/boletin/2026-12/correo` | El correo que anuncia una edición, en Markdown. El primer renglón es el asunto |
| `/llms.txt` | Resumen para modelos de lenguaje |
| `/sitemap.xml` y `/robots.txt` | Las páginas del sitio, con la fecha de su último cambio, y qué puede recorrer un buscador |

## El conector para modelos

`https://www.ofertaymirada.com/mcp` es un servidor MCP sin cuenta ni contraseña. Tiene las herramientas `carta`, `panorama`, `catalogo`, `serie`, `estados`, `sectores`, `demanda`, `curva_de_tasas`, `productos`, `pronosticos`, `revisiones` y `lecturas_del_autor`, y las de [Herramientas](herramientas.md): `camino_de_la_inflacion`, `inflacion_por_ingreso`, `regla_de_tasa`, `que_pasa_si`, `cruza_series`, `meses_parecidos`, `pesos_de_hoy` y `agenda_de_datos`.

En Claude se agrega como conector personalizado con esa dirección. [La ayuda de Claude](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp) tiene los pasos.
