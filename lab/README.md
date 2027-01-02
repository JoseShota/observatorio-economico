# Banco de pruebas

Aquí se decide, con reglas fijadas de antemano, si un pronóstico sirve. Los resultados están en [`pronosticos/`](../pronosticos/README.md): los de la inflación y, aparte, los del [dólar, Banxico y el PIB](../pronosticos/variables.md).

```bash
python -m lab.sello                           # vista previa de lo que toca sellar hoy
python -m lab.sello --revisa                  # comprueba que ningún sello cambió
python -m lab.califica                        # recalcula las calificaciones
python -m lab.versiones mx_pib 2024-10-01     # qué se sabía del PIB ese día
python -m lab.inflacion.datos                 # baja las quincenas nuevas del INPC, sus subcomponentes y sus clases
python -m lab.variables.datos                 # baja lo nuevo del FIX, los Cetes, las encuestas y las ediciones del PIB
python -m lab.variables.boletines             # lee los boletines nuevos de INEGI, con la primera cifra de cada dato; necesita pypdf
python -m lab.efectos                         # cuánto llega del dólar a los precios y cuánto pesa Estados Unidos (menos de medio minuto)
python -m lab.variables.motor                 # recalcula los resultados del dólar, Banxico, el PIB y el IGAE (poco más de un minuto)
```

Necesita `pip install -r requirements.txt -r requirements-lab.txt`. La página no usa nada de esta carpeta. Calificar tarda dos o tres minutos, porque los modelos se vuelven a estimar en cada mes desde 2005.

| Archivo | Qué hace |
|---|---|
| `versiones.py` | Dada una serie y una fecha, devuelve lo que se sabía entonces |
| `rivales.py` | Qué se pronostica y quién compite |
| `metricas.py` | Error, sesgo, banda, cobertura y prueba de Diebold y Mariano |
| `sello.py` | Guarda cada pronóstico antes del dato y vigila que no cambie |
| `califica.py` | Compara con el dato y escribe los resultados |
| `inflacion/` | Los modelos propios de inflación, sus insumos y la [ficha de cada uno](inflacion/README.md) |
| `variables/` | Lo mismo para el [dólar, Banxico y el PIB](variables/README.md). `datos.py` baja los insumos, cada tema tiene su archivo y `motor.py` los recorre, los califica y arma sus sellos |
| `efectos/` | Cuánto llega del dólar a los precios, cuánto pesa Estados Unidos, cómo reacciona Banxico y cuánto frena la incertidumbre. Son estimaciones, no pronósticos, y tienen [sus propias reglas](efectos/README.md) |

## Reglas, fijadas el 27 de diciembre de 2026

- **Información.** Cada mes se pronostica en dos momentos. Uno es antes de la primera quincena, cuando lo último que se conoce es el INPC del mes anterior. El otro es con la encuesta de Banxico ya publicada y el INPC del mes todavía no. Solo se comparan pronósticos del mismo momento.
- **Competidores.** Inflación del mes en curso y del siguiente: la encuesta contra el promedio del mismo mes en los cinco años previos. Inflación a 12 meses: la encuesta contra suponer que nada cambia. Desde el 28 de diciembre también los [modelos propios](inflacion/README.md): estacional, por componentes, factores y, solo a 12 meses, bosque aleatorio y VAR bayesiano. Su promedio simple es el pronóstico oficial.
- **Error.** Dato observado menos pronóstico. Se reporta con todos los meses desde 2005, sin 2020 ni 2021, y desde 2020.
- **Banda.** El intervalo que habría contenido 50 u 80 % de los errores propios de los últimos diez años que ya se conocían en el corte. Pide al menos cinco años.
- **Comparación.** Prueba de Diebold y Mariano (1995) sobre el error cuadrático, con la corrección de Harvey, Leybourne y Newbold (1997). Una diferencia cuenta como distinguible del azar con p menor que 0.05. Cada modelo propio se compara con la regla simple y, cuando ya hay encuesta, también con ella. Con tantas comparaciones, alguna puede pasar de 0.05 por pura suerte: una sola no prueba nada.
- **Historial y sellados van aparte.** El historial se reconstruye hoy; los sellados se guardaron de verdad antes del dato.

Agregar un competidor o cambiar una regla se anota aquí, con fecha y motivo.

| Fecha | Cambio |
|---|---|
| 2026-12-27 | Primera versión |
| 2026-12-28 | Se agrega el momento anterior a la primera quincena, donde compiten las reglas simples. Con un solo momento, un modelo propio no podía sellarse antes de que se conociera la mitad del mes. No cambia ninguna calificación. |
| 2026-12-28 | Entran los modelos estacional y por componentes, y su promedio simple, que es el pronóstico oficial. Su especificación completa se fijó en [`inflacion/README.md`](inflacion/README.md) antes de calcular un solo error. Motivo: tener un pronóstico propio, no solo rivales. El historial se separa por momento, porque un modelo propio sabe más con la primera quincena que sin ella. |
| 2026-12-28 | Entran factores, bosque aleatorio y VAR bayesiano, y se pronostica también la inflación del mes siguiente, contra lo que la encuesta de Banxico espera para ese mes. Su especificación se fijó en [`inflacion/README.md`](inflacion/README.md) antes de calcular sus errores. El promedio pasa de dos modelos a tres, y a cinco a 12 meses: los pronósticos ya sellados conservan el promedio con que se guardaron. Motivo: completar los cinco modelos del plan. |
| 2026-12-29 | Se pronostican también el dólar, la próxima decisión de Banxico y el PIB del trimestre. Sus modelos, sus momentos y cómo se califica cada uno se fijaron en [`variables/README.md`](variables/README.md) antes de calcular el error de ningún modelo propio. No cambia nada de la inflación. Motivo: son las otras tres cifras que más mueven una decisión. |
| 2027-01-02 | Entra el IGAE, con el mismo diseño: la primera cifra que publica INEGI, lo que se sabía en cada fecha, una regla simple y un rival, que aquí es el indicador oportuno de INEGI. Además se dice qué dato movió el pronóstico. Su especificación se fijó en [`variables/README.md`](variables/README.md) antes de calcular un solo error. |

## Cuándo corre

El flujo revisa cada día, pero casi siempre no hay nada que guardar. Escribe en `main` cuando se abre una ventana o sale un dato:

| Qué se publica | Cuándo | Qué hace |
|---|---|---|
| INPC del mes (INEGI) | Entre el 7 y el 10 | Califica el mes que cerró y sella el que empieza: la regla simple y los modelos propios |
| Encuesta de Banxico | Los primeros días del mes siguiente; la de diciembre, a mediados de ese mes | Sella a todos los competidores |
| Último FIX del mes y encuesta de ese mes | Los primeros días del mes siguiente | Sella el dólar de ese mes y el de 12 meses. Pasado el día 10 ya no: se conocería demasiado del mes |
| Decisión de Banxico | Ocho veces al año | Califica esa reunión y sella la siguiente. Cinco días antes de que ocurra la sella otra vez, con la encuesta |
| PIB oportuno (INEGI) | Un mes después de cada trimestre | Califica el trimestre. El siguiente se sella con la encuesta de su primer mes y otra vez con la de su último mes |

El día en que se publica un dato, o en que Banxico decide, ya no se sella nada para él.

## Cómo comprobar un sello

Cada archivo de `pronosticos/sellados/` dice cuándo se guardó, con qué datos, qué versión del código lo hizo y en qué corrida de GitHub Actions.

1. **Que existía antes del dato:** `gh attestation verify ARCHIVO --repo JoseShota/observatorio-economico` muestra la firma con fecha, guardada en un registro público fuera de este repositorio.
2. **Que no ha cambiado:** `python -m lab.sello --revisa` lo compara con el archivo original en la historia de git.
3. **Que sale del código:** `python -m lab.sello --repite ARCHIVO` lo vuelve a calcular con el código y los datos que había en el commit que indica `codigo`. Necesita la historia completa de git y `requirements-lab.txt`.

## Contra qué se comprobó

- **Encuesta.** Capistrán y López-Moctezuma ([Banco de México, documento 2008-11](https://ideas.repec.org/p/bdm/wpaper/2008-11.html), cuadro 2) la calificaron de enero de 2002 a abril de 2008. Mismos 76 meses: en el mes en curso reportan una raíz del error cuadrático medio de 0.102 y aquí sale 0.096; a 12 meses, 0.970 y 0.937. No es idéntico porque ellos usan el promedio de los especialistas y este sitio la mediana.
- **Versiones del PIB.** El crecimiento anual que se conocía a mediados de 2024, a finales de septiembre y a finales de diciembre coincide con los comunicados 309/24, 490/24 y 677/24 de INEGI: 1.9, 1.0 y 1.6 %.
- **Modelo estacional.** El de Capistrán, Constandse y Ramos-Francia ([Banco de México, documento 2009-05](https://ideas.repec.org/p/bdm/wpaper/2009-05.html), cuadro 2), repetido con su especificación y los datos de hoy: reportan un error a 12 meses de 0.725 con tendencia y 1.121 en diferencias; aquí salen 0.731 y 1.134.
- **Pesos de los subcomponentes.** Con ellos la suma da el INPC en todas las quincenas desde 2002, con una diferencia máxima de 8 millonésimas. Coinciden con los publicados por INEGI para 2010, 2018 y 2024.
- **Dólar, Banxico y PIB.** Sus comprobaciones están en [`variables/README.md`](variables/README.md#contra-qué-se-comprobó).
- **Diebold y Mariano.** El estadístico y su probabilidad coinciden con los de statsmodels y scipy sobre los mismos datos.

## Límites

- La fecha de la encuesta está comprobada con los calendarios de Banxico de 2025 a 2027. Para los años anteriores se supone la misma regla.
- La OCDE solo dice el mes de cada edición, así que se da por conocida hasta el mes siguiente. Desde 2015, la primera cifra de cada trimestre que trae suele ser la estimación oportuna, no el PIB completo.
- De la OCDE no se guarda copia completa: se consulta cada vez. Del PIB sí se guarda, en `datos/pib_fotos.json`, lo que cada pronóstico usó de su edición.
- El registro propio empieza el 26 de diciembre de 2026. No anota el mes en curso, los cambios que no se notan con los decimales de la página ni la fecha en que una serie nueva entró al sitio.
- En la inflación del mes, la encuesta conoce ya la primera quincena, salvo en diciembre, y la regla simple no. Los modelos propios usan esa misma información. Las respuestas se reciben en la segunda mitad del mes: alguna pudo enviarse antes de la quincena, y eso favorecería un poco a los modelos.
- De los subcomponentes y las clases del INPC no hay versiones pasadas: el historial usa los índices como están hoy. En la inflación general la diferencia es de milésimas; por subcomponente y por clase no se ha medido. Las 70 clases son las que tienen historia completa hasta hoy, algo que en 2005 no se podía saber.
