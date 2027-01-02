# El método y sus límites

De dónde sale cada dato, cómo se comprueba, qué no puede decir este sitio y cómo correrlo. Las reglas de la portada están en [`carta.md`](carta.md) y las de los pronósticos, en [`lab/README.md`](../lab/README.md).

## De dónde salen los datos

Primero se consulta al organismo que produce el dato. Si no responde o falta su clave, se usa el mismo dato oficial reproducido por otro organismo, y la página lo dice.

| Fuente | Qué aporta | Clave |
|---|---|---|
| INEGI, índices de precios | Los 292 productos del INPC: índices, ponderadores y canastas | No |
| INEGI, series abiertas | Precios, IGAE, PIB, industria, inversión, consumo, empleo, balanza, calendario | No |
| INEGI, microdatos | ENOE y ENIGH: informalidad, subocupación, datos por estado, Gini, deciles | No |
| Banco de México, comunicados | Decisiones de política monetaria, votación y calendario | No |
| Banco de México, SIE | Tasa objetivo, FIX, subastas de Cetes, bonos y Udibonos, tipo de cambio real, efectivo, reservas, remesas, encuesta de expectativas, crédito de los bancos, inversión extranjera y deuda pública neta | `BANXICO_TOKEN` |
| Banco de México, SIE, con datos de otros | El PIB por sector y por quién lo compra, la construcción y el gasto de los viajeros, de INEGI; ingresos, gasto y balance del sector público, de Hacienda; la mezcla mexicana, de Pemex; el salario mínimo, de la Conasami. INEGI no da el PIB por sector ni por quién lo compra en sus archivos abiertos | `BANXICO_TOKEN` |
| Banco de México, cuadros CE100 y CF829 | Remesas y crédito de cada estado | No |
| Census, archivo mensual de importaciones (IMDB) | El arancel que Estados Unidos cobra a México, Canadá, China y todos los países | No |
| Junta de la Reserva Federal | Condiciones financieras de Estados Unidos (FCI-G, con tres años de historia) | No |
| Baker, Bloom y Davis; Caldara e Iacoviello | Incertidumbre económica en México; incertidumbre comercial y riesgo geopolítico | No |
| IMSS, informe mensual en PDF | Puestos de trabajo registrados, desde 2010 | No |
| BLS | Inflación, desempleo y nómina de EUA | `BLS_KEY`, opcional |
| BEA | PIB de EUA | `BEA_KEY` |
| EIA | Petróleo | `EIA_KEY`, opcional |
| Census, Fed de Nueva York, Tesoro de EUA | Comercio por país, tasa de la Fed, bonos | No |
| BCE, Eurostat, Banco de Canadá, StatCan, Banco Central de Brasil | Comparación internacional | No |
| OCDE, BIS, Banco Mundial | Comparables y respaldo | No |

Los tres índices de prensa son de sus autores, que permiten usarlos si se les cita: Scott Baker, Nicholas Bloom y Steven J. Davis, «Measuring Economic Policy Uncertainty», con datos de [policyuncertainty.com](https://www.policyuncertainty.com/mexico_monthly.html); Dario Caldara, Matteo Iacoviello, Patrick Molligo, Andrea Prestipino y Andrea Raffo (2020), «The Economic Effects of Trade Policy Uncertainty», *Journal of Monetary Economics*, 109, con datos de [matteoiacoviello.com/tpu.htm](https://www.matteoiacoviello.com/tpu.htm), y Dario Caldara y Matteo Iacoviello (2022), «Measuring Geopolitical Risk», *American Economic Review*, 112(4), con datos de [matteoiacoviello.com/gpr.htm](https://www.matteoiacoviello.com/gpr.htm). Se bajan a diario; la fecha de la última descarga con cambios es la del archivo `datos/externos.json`.

FRED no se usa. [Sus términos](https://fred.stlouisfed.org/legal/) prohíben guardar cualquier parte de su contenido, incluirlo en una base de datos y usarlo para desarrollar o entrenar programas, entre ellos los modelos de lenguaje. Este sitio guarda copias para saber qué se conocía en cada fecha y las ofrece por una API y un conector. Además, FRED reproduce datos de otros organismos, y aquí se leen directo de quien los produce.

## Cómo se comprueba

**Antes de publicarse.** Cada serie se revisa sola: si está atrasada, si le faltan periodos o si trae un valor imposible. El aviso sale junto a la serie y en la [página de datos](https://www.ofertaymirada.com/datos). Un hueco no se rellena.

**Contra los boletines.** Todo cálculo propio lleva una prueba que lo compara con una cifra publicada:

- Las cifras de la ENOE y la ENIGH, con los boletines de INEGI. Las estatales, con el cuadro por entidad de los 15 boletines trimestrales de 2023-Q1 a 2026-Q3 (`tests/enoe_boletines.csv`). Su margen de error, con los errores estándar y las pruebas de cambios que INEGI publica en sus tabulados (`tests/enoe_errores.csv`).
- Las remesas por estado, con el total del país; el crédito por estado, con la serie nacional, y el arancel efectivo, con lo que Estados Unidos cobró cada año de 2010 a 2024 según su [Comisión de Comercio Internacional](https://www.usitc.gov/documents/dataweb/ave_table_1891_2024.pdf) y, para México, con lo que publicaron el [IMCO](https://imco.org.mx/wp-content/uploads/2026/06/MetricasExitoComercial_Investigacion.pdf) y [Excélsior](https://www.excelsior.com.mx/finanzas/mexico-registro-arancel-2-7-exportaciones-eu-octubre-nivel-mas-bajo) con datos del Censo.
- La inflación por producto, con 120 productos de seis boletines (`tests/inpc_boletines.csv`), con la incidencia oficial de cada componente en todas las quincenas y los meses desde agosto de 2024 (`tests/inpc_incidencias.csv`) y con los índices oficiales de las dos canastas (`tests/inpc_canastas.csv`).
- El PIB por sector, con los veinte sectores del boletín de INEGI del tercer trimestre de 2026, y los puntos de cada uno, que deben sumar el cambio del PIB en todos los trimestres.
- Las finanzas públicas como parte del PIB, con el cuadro de 2020 a 2024 de los Criterios Generales de Política Económica 2027, de Hacienda; el crédito, con el boletín de Banxico de octubre de 2026; el empleo del IMSS, con su informe de noviembre, y la inversión extranjera, con la cifra de la Secretaría de Economía de enero a septiembre de 2026. Todas están en `tests/test_sectores.py`, con una copia de los datos de ese día.
- El PIB por quién lo compra, con el cuadro de contribuciones del boletín 800/26 de INEGI (18 de diciembre de 2026), y la demanda total, con ese mismo boletín; el gasto de los viajeros, con el del 14 de diciembre; el efectivo sin inflación, con el de agregados monetarios de Banxico del 30 de noviembre, y el salario mínimo, con el Diario Oficial del 21 de diciembre. Están en `tests/test_faltan.py`.
- Las cuentas de [Herramientas](herramientas.md): el INPC como índice, con toda la inflación publicada desde 2001; el gasto por rubro, con el boletín de la ENIGH 2024, y los pronósticos de Banxico, con los trimestres que ya se observaron.

**Después de publicarse.** Cada día se compara lo que dice cada fuente con la copia de ayer y la diferencia se anota en [`datos/revisiones.csv`](../datos/revisiones.csv). Sirve para juzgar una decisión, o probar un pronóstico, con lo que se sabía en esa fecha.

Las pruebas y la revisión de pantallas corren en GitHub con cada cambio:

```bash
pip install -r requirements.txt -r requirements-lab.txt pytest
python -m pytest            # sin red
python -m pytest -m red     # contra INEGI
npm install --no-save playwright-core && node tests/pantallas.cjs   # abre cada página en celular y computadora
node tests/cuaderno.cjs     # publica una lectura y aprueba un boletín de prueba, con un GitHub de mentira
```

## Límites

- La sorpresa mensual se mide contra la encuesta de Banxico y necesita `BANXICO_TOKEN`. El consenso previo a cada quincena no tiene una API abierta: se captura a mano en `datos/notas.json`.
- Las finanzas públicas se dividen entre el PIB de los últimos cuatro trimestres con las cifras de hoy de INEGI. Por eso un año reciente puede diferir de lo que publicó Hacienda: su documento de septiembre de 2026 da un déficit de 3.9 % del PIB en 2025 y aquí sale 3.8, porque después INEGI corrigió hacia arriba el PIB.
- Por la tarde Banxico ya publica la tasa objetivo del día siguiente. El último día de un mes, el sitio no enseña la del mes que sigue hasta que empieza en México.
- La deuda es la neta que calcula Banxico. No es la medida más amplia de Hacienda, el saldo histórico de los requerimientos financieros (SHRFSP), que es mayor.
- El mercado no dice qué espera: se deduce de las tasas. Las de plazo largo y la inflación implícita incluyen un cobro por el riesgo que cambia con el tiempo y que aquí no se separa.
- El tipo de cambio real y la mezcla mexicana se leen del SIE de Banxico y no llevan cuenta propia, salvo el promedio del mes de la mezcla.
- El PIB por sector usa cifras originales, las únicas que suman exacto. Su total puede diferir una décima del PIB desestacionalizado.
- El empleo del IMSS cuenta puestos registrados y no personas: sube también cuando una empresa registra a quien ya trabajaba.
- Los datos por estado son originales, sin ajuste estacional. Los de la ENOE traen su margen de error, y una diferencia que cabe en él puede ser azar de la muestra. El cuadro de Banxico no aclara si el estado de una remesa es donde se cobró o donde vive quien la recibe, ni si el de un crédito es el de la sede de la empresa o donde usa el dinero.
- El arancel efectivo es el que se declara al entrar. Otras cuentas dan cifras algo distintas, sobre todo para China: en abril de 2026 aquí sale 22.5 %, el IMCO da 20.3 y [Penn Wharton](https://budgetmodel.wharton.upenn.edu/p/2026-06-16-effective-tariff-rates-and-revenues-updated-june-16-2026/), 24. No descuenta devoluciones, no cuenta las cuotas antidumping y baja si deja de venderse lo que más paga. El Censo corrige sus archivos una vez al año; aquí se repasan a diario los últimos 36 meses, uno por día.
- Los índices de incertidumbre y de riesgo cuentan palabras en la prensa y no hechos.
- La incidencia por producto empieza con la canasta vigente: septiembre de 2024 la mensual y agosto de 2025 la anual. Antes se muestra el cambio de precio, sin incidencia.
- El componente de cada producto del INPC se dedujo de los documentos de INEGI y se comprobó contra sus índices oficiales. En la canasta de consumo mínimo, dos de los 170 productos se dedujeron igual (claves 130 y 143).
- Qué parte de la inflación explica cada producto solo se da en el cambio anual. En un mes o una quincena las alzas y las bajas se cancelan en buena parte, y unos cuantos productos pasan de 100 %: ahí se muestran puntos.
- Los pronósticos propios usan la historia de los precios; a 12 meses, dos de los cinco modelos miran también el tipo de cambio y la tasa de Banxico. Casi todos regresan a lo normal de los últimos diez años, ninguno conoce la meta de 3 % y ninguno vio venir el alza de 2022.
- Del dólar nadie ha sabido más que suponer que no cambia: lo que sirve es la banda. De Banxico se sabe poco semanas antes y bastante en la víspera. Del PIB, solo al cerrar el trimestre; y en 2020 la encuesta supo mucho más que los modelos.
- Una Carta de otra fecha usa los plazos habituales de publicación y los datos de hoy, que pueden traer correcciones que entonces no se conocían.
- El historial de revisiones empieza el 26 de diciembre de 2026.
- Las relaciones del mapa de «Aprender» son las típicas de los libros de texto, no estimaciones de este proyecto.

## Cómo está hecho

Python con FastAPI. Cada página sale escrita del servidor, con sus gráficas en SVG, y se lee sin JavaScript. La guía visual está en [`diseno.md`](diseno.md).

```
app/fuentes.py      un lector por organismo, con memoria en SQLite y respaldo
app/catalogo.py     las series, sus fuentes en orden de preferencia y su ficha de lectura
app/fichas.py       cómo se nombra cada serie en una oración, su ajuste y cuánto tarda en salir
app/transforma.py   variaciones, deflactado y sumas móviles; nunca rellena huecos
app/microdatos.py   indicadores calculados con ENOE y ENIGH, nacionales y por estado
app/por_estado.py   remesas y crédito de cada estado, leídos de los cuadros de Banxico
app/externos.py     aranceles de Estados Unidos, incertidumbre, riesgo geopolítico y condiciones financieras
app/canasta.py      peso, variación e incidencia de los 292 productos del INPC
app/imss.py         puestos de trabajo, leídos del informe mensual del IMSS
app/panel.py        arma, valida y renueva el panel
app/revisiones.py   historial de datos nuevos y corregidos
app/raras.py        qué series están en su punto más alto o más bajo de diez años
app/carta.py        las reglas que escriben la Carta; app/carta_html.py la dibuja, con las cinco cifras, los pronósticos y la agenda de app/portada.py
app/lecturas.py     lo que concluye el autor: lo lee, lo guarda y vigila que ninguna apuesta cambie
app/apuestas.py     una apuesta sobre un dato y cómo se califica
app/cuaderno.py     el dato y las preguntas para escribir una lectura; app/cuaderno_html.py, sus páginas
app/decisiones.py   decisiones de Banxico con su votación, y las fechas de Banxico y la Fed
app/boletin.py      revisa y cierra cada edición de boletin/
app/suscribe.py     el formulario del boletín por correo y el borrador de cada envío en Buttondown; app/privacidad.py, el aviso de privacidad
app/borrador.py     la edición que espera aprobación; app/autor_html.py, la página /autor, y app/github.py, lo que el sitio guarda en el repositorio
app/pronosticos.py  lee lo sellado y sus calificaciones; no calcula nada. app/variables.py, lo del dólar, Banxico y el PIB
app/sitio.py        el marco de todas las páginas; app/dibujo.py, sus gráficas y la regla
app/cotiza.py       el tablero de salidas, las claves cortas y el buscador
app/temas.py        Temas y sus siete páginas; app/renglones.py, una serie en un renglón
app/serie_html.py   la página de cada serie; productos_html.py, sectores_html.py, estados_html.py y mundo_html.py, las suyas; curva_html.py y demanda_html.py, dos piezas de Tasas y Producción
app/pronosticos_html.py  la página de Pronósticos; variables_html.py, las del dólar, Banxico y el PIB; igae_html.py, la del IGAE
app/aprender.py     las cinco preguntas, el mapa y los ejemplos; app/glosario.py, las palabras
app/herramientas.py la sección Herramientas: portada, API y conector; cada una en su archivo (camino, tuya, junta, cruza, parecidos, calor, bolsillo, agenda, tablero)
app/indice.py       el INPC como índice; app/estadistica.py, las cuentas; app/controles.py, los deslizadores y las listas
app/datos.py        la página de datos; app/acerca.py, la de quién lo hace
app/compartir.py    la imagen que sale al compartir cada página
app/buscadores.py   lo que leen los buscadores: el mapa del sitio, qué no recorrer y de qué trata cada página
app/main.py         páginas, API y MCP
web/                hojas de estilo, letras y módulos de JavaScript, sin dependencias
datos/notas.json    consenso y análisis con fecha; se escriben a mano
lecturas/           las conclusiones del autor y sus apuestas; las escribe él en /cuaderno/escribir
lab/                banco de pruebas: qué se sabía en cada fecha, sello, métricas y calificación
lab/inflacion/      modelos propios de inflación, sus insumos y sus fichas
lab/variables/      lo mismo para el dólar, las decisiones de Banxico, el PIB y el IGAE
pronosticos/        pronósticos sellados y sus resultados; los escribe GitHub Actions
```

**La imagen al compartir.** `/compartir/precios.png` dibuja la cifra del día de esa página sobre su regla de diez años, con los mismos datos y la misma función que la página. Se hace al pedirla y la red de Vercel la guarda diez minutos, así que no hay archivos diarios en el repositorio. Si falta la serie o algo falla, sale `web/img/compartir.png`, que no lleva cifra.

**Los buscadores.** `/sitemap.xml` lista cada página que contesta una pregunta distinta: temas, series, estados, sectores, los 292 productos y las ediciones del boletín. Lleva la fecha de su último cambio solo cuando el registro de revisiones la sabe; Google deja de creer en una fecha que no se cumple. `/robots.txt` cierra las combinaciones de supuestos de las herramientas: sin él, abrir 600 páginas descubría más de 2,100 direcciones y seguían saliendo, y cada una gasta el tiempo de servidor gratuito de Vercel. Con él, seguir todos los enlaces termina en unas 700. Las redes sociales sí pueden leer cualquier enlace, para enseñar su título y su imagen.

El encabezado de cada serie lleva una ficha con el vocabulario de [schema.org](https://schema.org/Dataset) que dice qué mide, quién la produce, de cuándo a cuándo va y dónde se descarga. Es lo que lee Google Dataset Search. La portada, `/acerca` y cada boletín llevan la suya.

**Las fotos del README** se vuelven a tomar con `node docs/captura.cjs`.

### Las claves

Son gratuitas y opcionales. [`.env.example`](../.env.example) dice dónde pedir cada una. Van en variables de entorno, nunca en el código. Para comprobarlas sin mostrarlas:

```bash
set -a; source .env; set +a
python -m app.claves
```

### Desplegarlo en Vercel

Importa el repositorio en [vercel.com/new](https://vercel.com/new), agrega las claves en *Environment Variables* y despliega. No necesita configuración. La red de Vercel guarda cada página diez minutos. Si los datos tienen más que eso, la página sale de todos modos al instante con la última copia, le pide al servidor que consulte las fuentes y, si algo cambió, ofrece la versión nueva en la franja de arriba. La API y el conector sí esperan los datos nuevos, unos segundos.
