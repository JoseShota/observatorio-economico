# Guía para trabajar en este proyecto

Observatorio económico de México: página, API y conector MCP con series oficiales en vivo y una sección para aprender a leerlas. En línea en https://observatorio-economico-nine.vercel.app

## Principios

1. **Fuente oficial primero.** Cada serie declara sus orígenes en orden: el organismo que la produce y luego respaldos. La página dice siempre cuál se usó.
2. **Nunca inventar ni rellenar.** Un hueco se queda como hueco y se avisa. Un dato simulado no entra al repositorio.
3. **Comprobar contra lo publicado.** Todo cálculo propio lleva una prueba que lo compara con una cifra de un boletín oficial.
4. **Claves solo en variables de entorno.** Ni en el código, ni en la bitácora, ni en la memoria local.
5. **FRED no se usa.** Sus términos prohíben guardar copias y emplear los datos con modelos de lenguaje.
6. **Explicar para alguien que decide.** Cada serie tiene tres frases: qué mide, cómo se lee y con qué tener cuidado. Español de México, claro, sin adornos.

## Cómo agregar una serie

1. Confirma la clave y el título en el catálogo del organismo. No la tomes de memoria.
2. Agrégala a `SERIES` en `app/catalogo.py` con sus orígenes y sus tres frases. Si se calcula con otras, va también en `DERIVADAS`.
3. Corre `python -m app.panel` y revisa el último dato contra la fuente.
4. Si es un cálculo nuevo, agrega su prueba.

## Inflación por producto

`app/canasta.py` calcula peso, variación e incidencia con el método de INEGI. `datos/inpc_canasta_2024.csv` tiene los ponderadores, los componentes y las canastas; `datos/inpc_canasta.json`, los índices. No van en el panel: la página los pide a `/api/canasta`.

Si INEGI cambia la canasta, `python -m app.canasta` conserva la última copia y avisa. Hay que hacer un CSV nuevo con los ponderadores del documento metodológico, mover `EMPALME` y volver a comparar con los boletines. Nunca se suman incidencias de dos canastas distintas.

## Órdenes

```bash
pip install -r requirements.txt -r requirements-lab.txt pytest   # lo de lab/ va aparte: la página no lo usa
python -m pytest            # pruebas sin red
python -m pytest -m red     # contra INEGI
python -m app.panel         # arma el panel y actualiza la copia inicial
python -m app.canasta       # guarda los índices nuevos de los 292 productos del INPC
python -m app.claves        # comprueba las claves sin mostrarlas
python -m app.microdatos    # busca trimestres nuevos de la ENOE y años nuevos de la ENIGH
python -m app.revisiones    # compara el sitio con la última copia y anota los cambios
python -m app.boletin 2027-01   # revisa una edición del boletín y guarda sus datos
python -m lab.sello         # vista previa de los pronósticos que toca sellar; --revisa comprueba los ya sellados
python -m lab.califica      # recalcula las calificaciones de pronosticos/ (dos o tres minutos)
python -m lab.inflacion.datos   # guarda las quincenas nuevas de los subcomponentes y las clases del INPC
uvicorn app.main:app --reload
```

## Pronósticos

Las reglas están en `lab/README.md` y se fijan antes de ver resultados; un cambio se anota ahí con fecha y motivo. Un archivo de `pronosticos/sellados/` no se edita, no se mueve y no se borra: solo lo escribe GitHub Actions. Un modelo nuevo entra en `OBJETIVOS` (`lab/rivales.py`) y recibe únicamente lo que se sabía en su corte.

Los modelos propios están en `lab/inflacion/`. Su especificación se escribe y se guarda en un commit antes de calcular sus errores. Si INEGI cambia la canasta, `lab.inflacion.datos` avisa y hay que agregar los pesos nuevos en `PESOS`. Ese archivo corre a diario sin `requirements-lab.txt`: no debe importar numpy ni lo demás.

La página los lee con `app/pronosticos.py`, que solo abre `pronosticos/`: `app/` nunca importa `lab/`. Un modelo nuevo necesita su nombre corto en `CORTO` y su ficha en `FICHAS`, los dos en `web/js/laboratorio.js`, además de la larga en `lab/inflacion/README.md`.

## Despliegue

Cada cambio en `main` se despliega solo en Vercel. `datos.yml` corre a diario y guarda datos nuevos y revisiones; `pronosticos.yml` revisa a diario si toca sellar o calificar y también guarda en `main`; `pruebas.yml` corre con cada cambio.

## Interfaz

Módulos de JavaScript sin dependencias. Colores y tipografía en `web/css/estilos.css`: una serie es `--s1`, la segunda `--s2`, la tercera `--s3`. Nunca dos ejes verticales en una gráfica. Todo debe leerse a 380 px de ancho y en tema oscuro. Los textos que vienen de datos pasan por `esc()`.

## Lo que sigue

1. Más datos por estado. Ya están desocupación e informalidad, con los microdatos de la ENOE (`estados()` en `app/catalogo.py`); falta su error de muestreo y otros temas con la API de INEGI.
2. Fechas de las decisiones de Banxico y de la Fed en el calendario.
