# Observatorio económico de México

La economía mexicana con datos oficiales en vivo, y una sección visual para aprender a leerla.

**[Ver en vivo](https://observatorio-economico-nine.vercel.app/)**

Hecho por [José Bustamante](https://github.com/JoseShota), economista (CIDE).

> **In English.** A live dashboard and visual primer on the Mexican economy. A FastAPI service reads about 50 series directly from statistical agencies and central banks (INEGI, Banxico, BLS, Census, NY Fed, ECB and others), falls back to a second official source when one is down, validates every series, and serves them as a web page, a REST API and an MCP server for language models. It also computes informality, inequality and income deciles from INEGI survey microdata, tested against INEGI's published figures, and logs every data revision so past decisions can be judged with what was known at the time. A forecast test bench seals each forecast before the data release and scores it afterwards. Python, FastAPI, vanilla JavaScript and SVG, deployed on Vercel.

![Mapa de conexiones entre indicadores](docs/leer.png)

## Qué tiene

- **Hoy:** la última lectura de inflación en contexto, lo más nuevo de INEGI y su calendario de publicaciones.
- **La Carta (en prueba):** un resumen de dos minutos en [`/carta`](https://observatorio-economico-nine.vercel.app/carta), que se escribe solo con los datos del día. Lo redactan [reglas públicas](docs/carta.md), no un modelo de lenguaje, y cada cifra se vuelve a leer de su fuente antes de salir. También reconstruye la de cualquier fecha desde 2010.
- **Cómo leerla:** cinco preguntas para entender cualquier dato, con un mapa de cómo se conectan los indicadores, un termómetro histórico, un reloj del ciclo económico y ejercicios sobre efecto base y valores reales.
- **Seis temas:** precios, tasas y peso, producción, empleo, sector externo y bienestar. Cada serie dice qué mide, cómo se lee y con qué hay que tener cuidado.
- **Por producto:** los 292 productos y servicios del INPC, con su peso en el gasto, su cambio de precio y los puntos que aporta cada uno a la inflación, por mes y por quincena. También para la canasta de consumo mínimo y la canasta básica.
- **Por estado:** desocupación e informalidad de las 32 entidades, por trimestre desde 2023, frente a la tasa nacional.
- **México y el mundo:** comparación con siete economías.
- **Boletín mensual:** qué pasó y qué importa, con cada cifra atada a su dato. Una prueba falla si un número no coincide con su fuente.
- **Laboratorio:** el pronóstico de inflación del mes, del siguiente y a 12 meses, con sus bandas de 50 y 80 %, y qué tan bien le ha ido frente a los demás. Cada pronóstico se guarda y se firma antes de que salga el dato, y se califica después. Compiten la encuesta de Banxico, una regla simple y cinco [modelos propios de inflación](lab/inflacion/README.md) (estacional, por componentes, factores, bosque aleatorio y VAR bayesiano): [resultados](pronosticos/README.md) y [reglas](lab/README.md).
- **Historial de revisiones:** cada día se anota qué cifra es nueva y cuál corrigió su fuente. Sirve para juzgar una decisión, o probar un pronóstico, con lo que se sabía en esa fecha.

![Portada](docs/portada.png)

![Inflación por producto](docs/productos.png)

## De dónde salen los datos

Primero se consulta al organismo que produce el dato. Si no responde o falta su clave, se usa el mismo dato oficial reproducido por otro organismo, y la página lo dice.

| Fuente | Qué aporta | Clave |
|---|---|---|
| INEGI, índices de precios | Los 292 productos del INPC: índices, ponderadores y canastas | No |
| INEGI, series abiertas | Precios, IGAE, PIB, industria, inversión, consumo, empleo, balanza, calendario | No |
| INEGI, microdatos | ENOE y ENIGH: informalidad, subocupación, datos por estado, Gini, deciles | No |
| Banco de México, comunicados | Decisiones de política monetaria, votación y calendario | No |
| Banco de México, SIE | Tasa objetivo, FIX, Cetes, reservas, remesas y encuesta de expectativas | `BANXICO_TOKEN` |
| BLS | Inflación, desempleo y nómina de EUA | `BLS_KEY`, opcional |
| BEA | PIB de EUA | `BEA_KEY` |
| EIA | Petróleo | `EIA_KEY`, opcional |
| Census, Fed de Nueva York, Tesoro de EUA | Comercio por país, tasa de la Fed, bonos | No |
| BCE, Eurostat, Banco de Canadá, StatCan, Banco Central de Brasil | Comparación internacional | No |
| OCDE, BIS, Banco Mundial | Comparables y respaldo | No |

FRED no se usa: sus términos prohíben guardar copias de los datos y emplearlos con modelos de lenguaje.

## Correrlo

```bash
git clone https://github.com/JoseShota/observatorio-economico.git
cd observatorio-economico
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Abre http://localhost:8000. Muestra al instante la última copia guardada y la cambia por datos en vivo en menos de un minuto.

Las claves son gratuitas y opcionales. `.env.example` dice dónde pedir cada una. Van en variables de entorno, nunca en el código. Para comprobarlas sin mostrarlas:

```bash
set -a; source .env; set +a
python -m app.claves
```

## Desplegarlo en Vercel

Importa el repositorio en [vercel.com/new](https://vercel.com/new), agrega las claves en *Environment Variables* y despliega. No necesita configuración. La red de Vercel guarda la respuesta diez minutos y la renueva en segundo plano, así que nadie espera a las fuentes.

## Usarlo desde un programa o un modelo

| Dirección | Qué da |
|---|---|
| `/api/series` | Catálogo con la ficha de cada serie |
| `/api/series/mx_inflacion?desde=2020-01&formato=csv` | Una serie, en JSON o CSV |
| `/api/series/mx_igae_indice?transformacion=variacion_anual` | Con transformación: `nivel`, `diferencia`, `diferencia_anual`, `variacion`, `variacion_anual` |
| `/api/estados?estado=Oaxaca&formato=csv` | Desocupación e informalidad por entidad; sin `estado`, las 32 y el país |
| `/api/canasta?periodo=2026-11&horizonte=anual&formato=csv` | Peso, variación e incidencia de cada producto del INPC. `horizonte`: `anual` o `periodo`; `canasta`: `inpc`, `consumo_minimo` o `canasta_basica` |
| `/api/canasta/jitomate` | Historia mensual de un producto desde 2015, por nombre o clave de INEGI |
| `/api/pronosticos?objetivo=inflacion_mes` | Pronósticos sellados antes del dato, con sus bandas, y las calificaciones de cada competidor. `objetivo`: `inflacion_mes`, `inflacion_mes_siguiente` o `inflacion_12m` |
| `/api/pronosticos/historia?objetivo=inflacion_mes&momento=encuesta&formato=csv` | Historial reconstruido de cada competidor frente al dato. `momento`: `antes` o `encuesta` |
| `/api/carta?fecha=2026-11-30` | El resumen de una fecha, con cada cifra atada a su dato; sin `fecha`, el de hoy |
| `/api/revisiones?serie=mx_igae` | Datos nuevos y cifras corregidas, con su fecha |
| `/docs` | Documentación interactiva |
| `/mcp` | Conector MCP con las herramientas `carta`, `panorama`, `catalogo`, `serie`, `estados`, `productos`, `pronosticos` y `revisiones` |
| `/llms.txt` | Resumen para modelos de lenguaje |

## Cómo está hecho

```
app/fuentes.py      un lector por organismo, con memoria en SQLite y respaldo
app/catalogo.py     las series, sus fuentes en orden de preferencia y su ficha de lectura
app/transforma.py   variaciones, deflactado y sumas móviles; nunca rellena huecos
app/microdatos.py   indicadores calculados con ENOE y ENIGH, nacionales y por estado
app/canasta.py      peso, variación e incidencia de los 292 productos del INPC
app/pronosticos.py  lee lo sellado y sus calificaciones; no calcula nada
app/panel.py        arma, valida y renueva el panel
app/fichas.py       cómo se nombra cada serie en una oración, su ajuste y cuánto tarda en salir
app/carta.py        las reglas que escriben la Carta; app/carta_html.py la dibuja
app/decisiones.py   decisiones de Banxico con su votación, y las fechas de Banxico y la Fed
app/revisiones.py   historial de datos nuevos y corregidos
app/main.py         página, API y MCP
web/                página sin dependencias: módulos de JavaScript y SVG
datos/notas.json    consenso y análisis con fecha; se escriben a mano
app/boletin.py      revisa y cierra cada edición de boletin/
lecturas/           la conclusión del autor sobre una Carta; se escribe a mano
lab/                banco de pruebas: qué se sabía en cada fecha, sello, métricas y calificación
lab/inflacion/      modelos propios de inflación, sus insumos y sus fichas
pronosticos/        pronósticos sellados y sus resultados; los escribe GitHub Actions
```

## Pruebas

```bash
pip install -r requirements-lab.txt pytest
python -m pytest            # sin red
python -m pytest -m red     # contra INEGI
npm install --no-save playwright-core && node tests/pantallas.cjs   # abre cada página en celular y computadora, en claro y oscuro
```

Las cifras de la ENOE y la ENIGH se comparan con los boletines de INEGI. Las estatales, con el cuadro por entidad de los 15 boletines trimestrales de 2023-Q1 a 2026-Q3 (`tests/enoe_boletines.csv`).

La inflación por producto se compara con 120 productos de seis boletines (`tests/inpc_boletines.csv`), con la incidencia oficial de cada componente en todas las quincenas y los meses desde agosto de 2024 (`tests/inpc_incidencias.csv`) y con los índices oficiales de las dos canastas (`tests/inpc_canastas.csv`).

## Límites

- La sorpresa mensual se mide contra la encuesta de Banxico y necesita `BANXICO_TOKEN`. El consenso previo a cada quincena no tiene una API abierta: se captura a mano en `datos/notas.json`.
- Los datos por estado son originales, sin ajuste estacional, y no traen su error de muestreo: una diferencia de décimas entre dos estados puede ser azar de la muestra.
- La incidencia por producto empieza con la canasta vigente: septiembre de 2024 la mensual y agosto de 2025 la anual. Antes se muestra el cambio de precio, sin incidencia.
- El componente de cada producto del INPC se dedujo de los documentos de INEGI y se comprobó contra sus índices oficiales. En la canasta de consumo mínimo, dos de los 170 productos se dedujeron igual (claves 130 y 143).
- Qué parte de la inflación explica cada producto solo se da en el cambio anual. En un mes o una quincena las alzas y las bajas se cancelan en buena parte, y unos cuantos productos pasan de 100 %: ahí se muestran puntos.
- Los pronósticos propios usan la historia de los precios; a 12 meses, dos de los cinco modelos miran también el tipo de cambio y la tasa de Banxico. Casi todos regresan a lo normal de los últimos diez años, ninguno conoce la meta de 3 % y ninguno vio venir el alza de 2022.
- Una Carta de otra fecha usa los plazos habituales de publicación y los datos de hoy, que pueden traer correcciones que entonces no se conocían.
- El historial de revisiones empieza el 26 de diciembre de 2026.
- Las relaciones del mapa son las típicas de los libros de texto, no estimaciones de este proyecto.

## Licencia

Código bajo licencia MIT. Los datos pertenecen a cada organismo y conservan sus propios términos de uso.
