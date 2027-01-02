# Guía para trabajar en este proyecto

Oferta y Mirada, observatorio de la economía mexicana: página, API y conector MCP con series oficiales en vivo y una sección para aprender a leerlas. En línea en https://www.ofertaymirada.com

## Principios

1. **Fuente oficial primero.** Cada serie declara sus orígenes en orden: el organismo que la produce y luego respaldos. La página dice siempre cuál se usó.
2. **Nunca inventar ni rellenar.** Un hueco se queda como hueco y se avisa. Un dato simulado no entra al repositorio.
3. **Comprobar contra lo publicado.** Todo cálculo propio lleva una prueba que lo compara con una cifra de un boletín oficial.
4. **Claves solo en variables de entorno.** Ni en el código, ni en la bitácora, ni en la memoria local.
5. **FRED no se usa.** Sus términos prohíben guardar copias y emplear los datos con modelos de lenguaje.
6. **Explicar para alguien que decide.** Cada serie tiene tres frases: qué mide, cómo se lee y con qué tener cuidado. Español de México, claro, sin adornos.

## Cómo agregar una serie

1. Confirma la clave y el título en el catálogo del organismo. No la tomes de memoria.
2. Agrégala a `SERIES` en `app/catalogo.py` con sus orígenes y sus tres frases, y a `FICHAS` en `app/fichas.py` con lo que hace falta para redactar sobre ella: nombre dentro de una oración, ajuste, si es real o nominal, cuánto tarda y su clave corta en `CLAVES`. Si se calcula con otras, va también en `DERIVADAS`.
3. Corre `python -m app.panel` y revisa el último dato contra la fuente.
4. Si es un cálculo nuevo, agrega su prueba.

## La Carta

Es la portada: el resumen de dos minutos, en `/`. La de otra fecha está en `/carta/AAAA-MM-DD`. `app/carta.py` la escribe con reglas, `app/carta_html.py` la dibuja, `app/portada.py` pone las cinco cifras, los pronósticos y la agenda, y `docs/carta.md` explica cada umbral. No la redacta un modelo de lenguaje.

- El orden no cambia: crecimiento, empleo, precios, precio del dinero, tipo de cambio y finanzas públicas (`PARTES` y `CINCO`). El titular sí puede ser de cualquier tema.
- Cada parte tiene un encabezado (`b.encabeza`), que también lleva anclas. La portada no repite la oración que ya es encabezado.
- Lo esencial va primero (`b.pon`) y lo demás es detalle (`b.detalla`), que sale al abrir cada parte, así que se tiene que entender solo. El botón nombra lo que abre (`DETALLE` y `A_LA_VISTA`, en `app/carta_html.py`).
- Una regla nueva o un umbral distinto se explica primero en `docs/carta.md`.
- `app/raras.py` revisa todas las series cada día y nombra las que están en su punto más alto o más bajo de diez años. Una unidad nueva necesita sus palabras en `UNIDAD`, y si entran varias series hay que volver a contar `COMUN`, cuántas es común que haya, con una copia nueva del panel en `tests/test_raras.py`.
- Siete preguntas se contestan con otras series (`b.agrega`, en `app/carta.py`): exportaciones, aranceles, construcción, subocupación, crédito, reservas y remesas. Van en el detalle, en su propio párrafo. Con `tema="externo"` salen también en `/exterior`.
- Toda cifra lleva su ancla, igual que en el boletín, y `valor` la vuelve a leer. Una oración que no coincide no sale y el trabajo diario avisa.
- Cada oración es `dato`, `lectura` o `pronostico`. Una lectura necesita un umbral escrito.
- La conclusión no la escriben las reglas ni un modelo: es del autor, la escribe en `/cuaderno/escribir` y vive en `lecturas/AAAA-MM-DD.md`. No la redactes por él.
- El consenso de `datos/notas.json` se agrega y no se borra: una Carta de otra fecha lo necesita.
- `datos/decisiones.json` tiene las decisiones de Banxico con su votación y las fechas de Banxico y la Fed. Lo escribe `python -m app.decisiones`; `neutral` se cambia a mano cuando Banxico publica otro rango.

## El cuaderno

Donde el autor escribe sus encabezados: `/cuaderno`, `/cuaderno/escribir` y `/cuaderno/AAAA-MM-DD`. `app/cuaderno.py` prepara el dato y las preguntas, `app/apuestas.py` califica, `app/lecturas.py` lee y guarda los archivos, y `docs/cuaderno.md` explica las cuentas.

- Es un ejercicio de intuición: antes de escribir solo se enseñan hechos. Lo que interpretan las reglas sale al terminar, en `contrasta`, y una prueba lo vigila.
- Una apuesta guardada no se edita ni se borra. `python -m app.lecturas` lo comprueba con la historia de git.
- Lo que escribe un visitante no se guarda en el servidor. Publicar pide `CUADERNO_CLAVE` y `CUADERNO_GITHUB`; sin ellas se abre GitHub con el archivo ya escrito.
- Los archivos de `tests/lecturas/` son textos de prueba. Ninguno va en `lecturas/`.

## La mesa del autor

`/autor` es donde el autor aprueba el boletín y entra a su cuaderno sin abrir GitHub, y dice en qué va lo que corre solo. `app/borrador.py` busca, corrige y publica la edición, `app/autor_html.py` y `web/js/autor.js` son la página, `app/github.py` habla con GitHub y `docs/autor.md` lo explica.

- Una edición del boletín llega en un pull request que solo agrega `boletin/AAAA-MM.toml` y `.json`. La aprueba el autor en `/autor`: no la integres por él. La valoración del borrador es una propuesta.
- Desde el sitio solo se escribe en `lecturas/` y en `boletin/`. Una función nueva que guarde algo pasa por `_autor`, en `app/main.py`, y lleva su prueba de que sin clave no entra. `/api/reloj` no pide clave porque no guarda nada: solo lanza el trabajo diario, y solo si falta el de hoy.

## El boletín por correo

`app/suscribe.py` pone el formulario, que manda el correo directo a Buttondown, y al aprobar una edición deja su envío como borrador. `app/privacidad.py` es `/privacidad`, con el aviso que pide la ley. `docs/autor.md` dice qué variables necesita.

- Sin `AVISO_DOMICILIO` y `AVISO_CORREO` no hay formulario ni aviso. Son datos del autor: no van en el código, en una prueba ni en un pull request.
- El sitio nunca recibe ni guarda la dirección de un suscriptor, y ningún envío sale solo.
- Las visitas las cuenta Vercel Web Analytics, al final de `web/js/marco.js`: solo en la dirección principal, sin el autor y sin lo que va después del «?». Una prueba de `tests/pantallas.cjs` lo vigila.
- Un servicio nuevo que reciba datos de quien visita se escribe primero en `/privacidad`.

## Inflación por producto

`app/canasta.py` calcula peso, variación e incidencia con el método de INEGI. `datos/inpc_canasta_2024.csv` tiene los ponderadores, los componentes y las canastas; `datos/inpc_canasta.json`, los índices. No van en el panel: la página los pide a `/api/canasta`.

Si INEGI cambia la canasta, `python -m app.canasta` conserva la última copia y avisa. Hay que hacer un CSV nuevo con los ponderadores del documento metodológico y el nombre de cada producto dentro de una oración (`texto`), mover `EMPALME` y volver a comparar con los boletines. Nunca se suman incidencias de dos canastas distintas.

## PIB por sector y por quién lo compra, curva de tasas, IMSS y finanzas públicas

- `SECTORES`, en `app/catalogo.py`, tiene los veinte sectores con su clave del SIE. Van en el panel como `sectores`, en pesos de 2018 y sin ajuste estacional, que es como suman exacto; `app/sectores_html.py` hace la cuenta y escribe `/sectores`. Si INEGI cambia de año base, cambian las claves.
- `demanda`, también en `app/catalogo.py`, es el PIB por quién lo compra (cuadro CR364 del SIE), y `app/demanda_html.py`, la lista de `/produccion`. `curva` es la última subasta de cada plazo (`SUBASTAS` y `CURVA`) y `app/curva_html.py`, la gráfica de `/tasas`. Los dos son bloques del panel aparte de las series: sin clave quedan vacíos y esa pieza no sale. `VECES`, en `app/curva_html.py`, cuenta qué siguió a cada distancia hasta 2025, y una prueba lo vuelve a contar.
- `app/imss.py` lee el cuadro de puestos del PDF mensual y lo guarda en `datos/imss.json`. Si un total no suma o falta un mes, conserva la última copia y avisa.
- `FISCALES` son acumulados desde enero: `t.desacumula` y la suma de doce meses los vuelven anuales, y `t.en_pib` los divide entre cuatro trimestres completos del PIB nominal.
- `tests/sie_2026-12-29.json` y `tests/sie_2027-01-02.json` son copias textuales del SIE y de INEGI para comparar con los boletines. No se actualizan.

## Por estado y lo que viene de fuera

- `/estados` tiene cuatro indicadores (`ESTATALES`, en `app/catalogo.py`). Uno que sale de una encuesta lleva `muestra=True` y su error estándar en `ee`; `app/microdatos.py` lo calcula como INEGI y `tests/enoe_errores.csv` lo comprueba. Cada mapa dice su margen de error o que no lo tiene, y «no se distingue» pide 95 % de confianza (`distinto`, en `app/estados_html.py`).
- `app/por_estado.py` lee a diario los cuadros CE100 y CF829 de Banxico y los guarda en `datos/estados.json`. El mapa, `datos/mapa_estados.json`, lo dibuja `docs/mapa.py` con el Marco Geoestadístico de INEGI y necesita shapely.
- `app/externos.py` guarda en `datos/externos.json` el arancel efectivo de Estados Unidos, tres índices de prensa y las condiciones financieras. El archivo del Censo pesa 240 megas y se lee por pedazos; su sitio a veces contesta que no existe un archivo que sí está. Los índices piden citar a sus autores: las citas están en `docs/metodo.md`.
- Las pruebas usan fotos del 2 de enero de 2027 (`tests/estados_2027-01-02.json` y `tests/externos_2027-01-02.json`), porque Banxico y los autores corrigen sus cifras.

## Herramientas

`/herramientas` y diez páginas que contestan una pregunta y dejan mover los supuestos: `app/camino.py`, `tuya.py`, `junta.py`, `efectos.py`, `cruza.py`, `parecidos.py`, `calor.py`, `bolsillo.py`, `agenda.py` y `tablero.py`. `app/herramientas.py` las junta con su API y sus funciones del conector. `docs/herramientas.md` explica cada cuenta, cada umbral y cómo agregar otra.

- Son cuentas, no pronósticos ni recomendaciones, y la página lo dice. Un pronóstico va en `lab/`.
- `app/indice.py` es el INPC como índice, `app/estadistica.py` tiene las cuentas sin numpy y `app/controles.py`, los deslizadores, listas y botones.
- `RETENCION`, en `app/bolsillo.py`, es la retención de ISR de cada año: se agrega a mano cuando sale la Ley de Ingresos, con su artículo y su enlace. Ahí mismo está el tope de la renta en la Ciudad de México; el 19 de junio de 2027 entra una ley nueva y hay que revisar el texto.
- `datos/banxico_pronosticos.json` lo escribe `python -m app.decisiones` con el cuadro de cada anuncio.
- `/que-pasa-si` lee `datos/efectos.json`, que escribe `python -m lab.efectos` con las reglas de `lab/efectos/README.md`. Se vuelve a estimar a mano con cada informe trimestral de Banxico: se agrega su tabla de holgura en `HOLGURA` y se mueve `ULTIMA`. `datos/banxico_traspaso.json` es copia textual de Banxico y no se cambia.
- `RUBROS`, en `app/tuya.py`, pone cada producto del INPC en un rubro de la ENIGH. Si cambia la canasta, hay que rehacerlo.

## Órdenes

```bash
pip install -r requirements.txt -r requirements-lab.txt pytest   # lo de lab/ va aparte: la página no lo usa
python -m pytest            # pruebas sin red
python -m pytest -m red     # contra INEGI
node tests/pantallas.cjs    # abre todas las páginas a 380 y 1440 px; antes, npm install --no-save playwright-core
python -m app.panel         # arma el panel y actualiza la copia inicial
python -m app.canasta       # guarda los índices nuevos de los 292 productos del INPC
python -m app.imss          # guarda los puestos del último informe del IMSS; necesita pypdf
python -m app.por_estado    # guarda las remesas y el crédito de cada estado; --todo, desde 2003
python -m app.externos      # guarda los aranceles de Estados Unidos y los índices de fuera; necesita xlrd
python -m app.claves        # comprueba las claves sin mostrarlas
python -m app.microdatos    # busca trimestres nuevos de la ENOE y años nuevos de la ENIGH
python -m app.revisiones    # compara el sitio con la última copia y anota los cambios
python -m app.decisiones    # guarda las decisiones nuevas de Banxico y las próximas fechas; necesita pypdf
python -m app.lecturas      # comprueba que ninguna apuesta del cuaderno cambió desde que se guardó
node tests/cuaderno.cjs     # recorre el cuaderno y /autor como una persona: escribe, apuesta, publica y aprueba el boletín en un GitHub de mentira
python -m app.carta 2026-11-30   # escribe la Carta de una fecha; sin fecha, la de hoy
python -m app.boletin 2027-01   # revisa una edición del boletín y guarda sus datos
python -m lab.sello         # vista previa de los pronósticos que toca sellar; --revisa comprueba los ya sellados
python -m lab.califica      # recalcula las calificaciones de pronosticos/ (dos o tres minutos)
python -m lab.inflacion.datos   # guarda las quincenas nuevas de los subcomponentes y las clases del INPC
python -m lab.variables.datos   # guarda lo nuevo del FIX, los Cetes, las encuestas y las ediciones del PIB
python -m lab.variables.boletines   # guarda la primera cifra de los boletines nuevos de INEGI; necesita pypdf
python -m lab.variables.motor   # recalcula los resultados del dólar, Banxico, el PIB y el IGAE (poco más de un minuto)
node docs/captura.cjs       # vuelve a tomar la foto de la portada que enseña el README
python -m lab.efectos.datos # baja los insumos de /que-pasa-si, cuando Banxico publica un informe trimestral
python -m lab.efectos       # estima cuánto pegan el dólar y Estados Unidos (menos de medio minuto)
uvicorn app.main:app --reload
```

## Pronósticos

Las reglas están en `lab/README.md` y se fijan antes de ver resultados; un cambio se anota ahí con fecha y motivo. Un archivo de `pronosticos/sellados/` no se edita, no se mueve y no se borra: solo lo escribe GitHub Actions. Un modelo nuevo entra en `OBJETIVOS` (`lab/rivales.py`) y recibe únicamente lo que se sabía en su corte.

Los modelos propios están en `lab/inflacion/`. Su especificación se escribe y se guarda en un commit antes de calcular sus errores. Si INEGI cambia la canasta, `lab.inflacion.datos` avisa y hay que agregar los pesos nuevos en `PESOS`. Ese archivo corre a diario sin `requirements-lab.txt`: no debe importar numpy ni lo demás.

El dólar, Banxico, el PIB y el IGAE están en `lab/variables/`, con su especificación y sus fichas en el `README.md` de esa carpeta. Cada tema es un archivo con sus `OBJETIVOS`, sus `ventanas` y su `corte`; `motor.py` hace lo demás. Las fotos de `datos/pib_fotos.json` no se corrigen ni se vuelven a tomar: son lo que se sabía. `lab/variables/datos.py` también corre a diario sin `requirements-lab.txt`, igual que `lab/variables/boletines.py`.

El IGAE se estima con primeras cifras, que `boletines.py` toma del boletín con que INEGI publicó cada una y guarda en `datos/boletines.json`. Una cifra guardada no se reemplaza. Cada boletín se lee de dos maneras y, si no coinciden, no se guarda y se avisa: si INEGI cambia la redacción, se agrega una lectura en `lecturas` y un fragmento en `tests/boletines_igae.json`. Su página es `app/igae_html.py`, y cada dato nuevo del modelo necesita su renglón en `PASOS`, ahí y en `lab/variables/igae.py`.

La página los lee con `app/pronosticos.py`, que solo abre `pronosticos/`: `app/` nunca importa `lab/`. La página la escribe `app/pronosticos_html.py`; sus títulos y avisos salen de reglas, explicadas al principio del archivo, y cada una tiene su prueba. Un modelo nuevo necesita su nombre corto en `CORTO` y su ficha en `FICHAS`, los dos en ese archivo, además de la larga en `lab/inflacion/README.md`. Los del dólar, Banxico, el PIB y el IGAE se leen con `app/variables.py`; las páginas de los tres primeros las escribe `app/variables_html.py` y ahí están su `CORTO`, sus `FICHAS` y las reglas de cada título.

## Despliegue

Cada cambio en `main` se despliega solo en Vercel. `datos.yml` corre a diario y guarda datos nuevos y revisiones. Lo lanza el reloj de Vercel (`vercel.json` y `/api/reloj`) y quedan de respaldo varios horarios de GitHub, que llegan con horas de retraso; trabaja solo el primero que llega después de las 6:00 de México. Al terminar lanza `pronosticos.yml`, que revisa si toca sellar o calificar y también guarda en `main`; `pruebas.yml` corre con cada cambio, con las pruebas y la revisión de pantallas.

Cada paso de `datos.yml` va por su lado (`continue-on-error`) y deja lo que falló con `avisos.entrega`. `app/avisos.py` anota desde cuándo falla cada cosa en `datos/avisos/` y abre un solo aviso en GitHub, que se corrige y se cierra solo, si dura dos días o no se va a arreglar esperando (`URGENTES` y `URGE`). `docs/autor.md` lo explica.

- Un paso nuevo lleva su `id`, su frase en `PASOS` y `continue-on-error`; una prueba lo vigila.
- Antes de guardar corren las pruebas con los datos de hoy. Una prueba que dependa de la fecha o del último dato fija el día (`carta.hoy`) o usa una copia de `tests/`: si no, un día cualquiera detiene los datos.

## Interfaz

El sitio se ve como un diario financiero de los noventa, con un solo diseño en beige. La guía es `docs/diseno.md`: léela antes de tocar una página. Lo indispensable:

- Cada página tiene su dirección, sale escrita de Python y se lee sin JavaScript. `app/sitio.py` da el marco, `app/dibujo.py` las gráficas y la regla, y `app/paginas.py` junta cada dirección con su función.
- `web/css/base.css` es de todas; cada página agrega su hoja. Los colores, las letras y sus tamaños se piden por su variable (`--titulo`, `--trazo`, `--t-dato`), nunca por su nombre ni en píxeles. Solo pesos 400 y 700, sin esquinas redondeadas.
- `app/cotiza.py` tiene el tablero de fichas de la portada (`salidas`, que `web/js/marco.js` hace girar) y el buscador (`/consulta`), que encuentra series, claves, productos, estados, palabras y páginas.
- Un tema es una lista de series y sus reglas en `app/temas.py`, y cada serie tiene su página, `/serie/{id}` (`app/serie_html.py`). Una serie nueva se agrega a un grupo de su tema. Los umbrales de los títulos están en `docs/temas.md`.
- Una página nunca espera a las fuentes: `_html`, en `app/main.py`, la escribe con `panel.copia()` y `web/js/marco.js` pide `/api/estado` si esa copia tiene más de diez minutos. Con la misma `data-huella` solo se corrige la hora; con otra, se avisa. Una hora de consulta escrita en la página lleva `data-al`, para que no cuente como cambio.
- Lo que se elige (estado, producto, periodo) va en la dirección y lo escribe el servidor; `web/js/elige.js` lo cambia sin recargar.
- `app/aprender.py` escribe las cinco preguntas y el mapa. Una palabra técnica se define en `app/glosario.py`, con su ejemplo, y se enlaza con `glosario.liga("subyacente")`; en las tres frases de una serie, que son texto, se explica ahí mismo.
- El verde (`--hoy`) es siempre el último dato y nada más: ▲ y ▼ no llevan color. Un solo eje, a la derecha. Todo debe leerse a 380 px.
- La franja de la regla lleva escritos sus límites y, con un rango oficial, lo que sale es ese rango. Un renglón dice de dónde viene la cifra (`dibujo.antes`), la ficha de una serie también la resta (`dibujo.cambio`), y cada línea lleva su nombre al lado (`dibujo.nombra`, igual que en `web/js/grafica.js`). `docs/diseno.md` tiene los estudios de donde sale cada decisión.
- Cada cosa se dice una vez, un renglón lleva una sola separación y solo van en negritas la cifra y lo que está fuera de lo común. Un grupo de series se escribe con `r.grupo`, que dice en su encabezado lo que comparten todas.
- El nombre y el subtítulo (`NOMBRE` y `LEMA`) están en `app/marca.py` y van siempre juntos. El logotipo es el ojo de ese mismo archivo, cuadro por cuadro: cuatro dibujos, del abierto al cerrado, y uno más simple para la pestaña. Si cambia, `python -m app.marca` y `python -m app.compartir` vuelven a escribir el ícono y la imagen general.
- Los textos que vienen de datos pasan por `escape()` en Python o por `esc()` en el navegador.
- `tests/pantallas.cjs` falla si algo se desborda, se encima con otro letrero, tiene un contraste menor a 4.5, mide menos de 14 px, muestra un hueco, usa más de 14 estilos de letra o enseña más de 70 cifras antes de bajar. Una página nueva se agrega a su lista.

## Datos, autoría e imágenes al compartir

- `app/datos.py` es `/datos` y `app/acerca.py`, `/acerca`. Una fuente nueva necesita su nombre en `FUENTES`. Si un cambio del registro no es una corrección de la fuente, se comprueba en la historia de git y se escribe en `MOTIVOS`.
- La dirección del sitio es `SITIO`, en `app/revisiones.py`. Lleva `www` porque en Vercel esa es la principal y `ofertaymirada.com` redirige a ella; si eso cambia en Vercel, cambia aquí. La primera, observatorio-economico-nine.vercel.app, sigue abriendo: hay enlaces y conectores que la usan, y el RSS reconoce con ella cada edición (`GUID`, en `app/boletin.py`).
- `app/compartir.py` dibuja la imagen de cada página cuando alguien la pide; `marco` pone su dirección. Una página nueva agrega su función a `PAGINAS`; sin ella sale `web/img/compartir.png`, que no lleva cifra. Una serie que casi siempre crece va en `CRECEN`, en `app/fichas.py`.
- `app/buscadores.py` escribe `/sitemap.xml`, `/robots.txt` y las fichas de schema.org. Una página de `paginas.RUTAS` entra sola al mapa. Una que lleve supuestos en la dirección va en `SUPUESTOS`: si no, un buscador recorre miles de combinaciones y gasta el plan gratuito de Vercel. `lastmod` solo se escribe si el registro de revisiones sabe la fecha.
- El título de una serie en la pestaña lleva su cifra con unidad (`pestana`, en `app/serie_html.py`). Si la unidad no cabe en pocas palabras, va solo el nombre.
- El README dice qué contesta el sitio y cómo se comprueba. Lo técnico va en `docs/metodo.md` y `docs/api.md`.

## Lo que sigue

1. Más datos por estado. Ya están informalidad, desocupación, remesas y crédito (`estados()` en `app/catalogo.py`); falta la actividad económica de cada uno, que Banxico dejó de reproducir en 2024 y hay que leer de INEGI.
