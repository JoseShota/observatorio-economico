# La mesa del autor

[`/autor`](https://observatorio-economico-nine.vercel.app/autor) es la página desde la que el autor lleva el sitio, sin abrir GitHub. Ahí aprueba el boletín, entra a su cuaderno y ve si lo que corre solo va al día. Cualquiera puede abrirla, pero solo entra quien tiene la clave.

## Qué corre solo y qué espera al autor

| Qué | Cada cuándo | Quién lo publica |
|---|---|---|
| Cifras, Carta y registro de cambios | Cada mañana. GitHub a veces se retrasa unas horas | `datos.yml`, solo |
| Pronósticos | Se sellan antes del dato y se califican cuando sale | `pronosticos.yml`, solo |
| Empleo del IMSS | Cada mes | `datos.yml`, si el IMSS deja leer a GitHub. Si no, lo lee Claude el día 12 y lo publica cuando pasa las comprobaciones; con cualquier duda, pregunta |
| Boletín | El borrador llega el día 1 de cada mes | El autor, en `/autor` |
| Cuaderno | Cuando el autor quiere | El autor, en `/cuaderno/escribir` |

El trabajo diario lo lanza el reloj de Vercel entre las 6:25 y las 11:40 de la mañana, hora del centro de México, si ese día no ha corrido (`vercel.json` y `/api/reloj`). Los horarios de GitHub quedan de respaldo, porque llegan con horas de retraso.

## Cuando algo falla

Casi siempre alguna de las veinte fuentes tarda en responder, y se arregla sola. Por eso una falla se anota con su fecha en `datos/avisos/` y solo te avisa en dos casos:

- lleva dos días seguidos;
- esperar no la arregla o sale caro: los datos no pasaron las pruebas o no se pudieron guardar, INEGI cambió la canasta, una cifra de la Carta no coincidió, no se pudo sellar un pronóstico o tu clave de GitHub vence en menos de 30 días.

El aviso es uno solo: [*Algo del observatorio necesita atención*](https://github.com/JoseShota/observatorio-economico/issues), asignado a ti. Se corrige con lo que haya cada día y se cierra solo cuando todo vuelve a funcionar. `/autor` dice lo mismo. Para resolverlo, pídele a Claude en el proyecto que lo revise.

Mientras tanto el sitio sigue en línea con la última copia buena de cada dato. Cada paso del trabajo diario va por su lado, así que se guarda lo que sí salió. Antes de guardar corren las pruebas: si alguna falla, los datos de ese día no se publican y se vuelve a intentar en el siguiente horario.

Para que GitHub te mande el correo, en [*Notification settings*](https://github.com/settings/notifications) debe estar encendido *Email* en *Participating, @mentions and custom*.

## Aprobar el boletín

1. Claude escribe la edición y abre un pull request que solo agrega sus dos archivos, `boletin/AAAA-MM.toml` y `.json`.
2. `/autor` la enseña como va a salir. El autor escribe su valoración, que es la única parte de opinión, y puede corregir cualquier otro texto.
3. *Ver cómo queda* revisa cada cifra contra su origen y vuelve a dibujar la edición, sin publicar nada.
4. *Aprobar y publicar* se pulsa dos veces. Guarda los cambios en el borrador, integra el pull request y la edición sale en unos dos minutos.

Las tablas, las gráficas y los documentos no se cambian desde ahí: se piden en el hilo del boletín.

### Lo que lo protege

- Solo cuenta un pull request de una rama de este repositorio que agregue los dos archivos de una edición nueva. Si toca cualquier otra cosa, `/autor` no lo enseña y no lo puede integrar.
- Se publica lo que se leyó. Si el borrador cambió mientras tanto, pide volver a cargar la página.
- Una cifra que no coincide con su origen, o un número sin origen, detiene la publicación.
- Una edición publicada no se puede reemplazar.

## Las dos claves

Se ponen una sola vez, en Vercel. Sin ellas el sitio funciona igual, el cuaderno se publica en la página de GitHub y `/autor` no puede aprobar.

| Variable | Qué es |
|---|---|
| `CUADERNO_GITHUB` | Una clave de GitHub que solo alcanza este repositorio y solo puede leer y escribir su contenido. |
| `CUADERNO_CLAVE` | Una clave inventada, de 16 letras o más. Es la que pide el sitio al entrar. |

Unos cinco minutos:

1. Abre [la clave de GitHub](https://github.com/settings/personal-access-tokens/new?name=Observatorio&target_name=JoseShota&expires_in=366&contents=write). En *Repository access* elige *Only select repositories* y marca `observatorio-economico`. En *Permissions* debe decir *Contents: Read and write*. Pulsa *Generate token* y cópiala, porque solo se enseña una vez.
2. En [Vercel](https://vercel.com/dashboard) abre el proyecto, *Settings*, *Environment Variables*. Agrega `CUADERNO_GITHUB` con esa clave y `CUADERNO_CLAVE` con la que inventes, y pulsa *Save*.
3. En *Deployments*, en el más reciente, abre el menú *⋯* y pulsa *Redeploy*. Las claves nuevas valen desde ese despliegue.
4. Entra a `/autor` y escribe la clave que inventaste. Si dice «No hay ninguna edición por aprobar», quedó.

La clave se escribe una vez por navegador y dura 180 días en una galleta firmada que el código de la página no puede leer. Cambiar `CUADERNO_CLAVE` cierra todas las sesiones. La de GitHub vence al año: el sitio avisa 30 días antes y se repiten los pasos 1 a 3.

Con las claves, desde el sitio solo se pueden crear lecturas nuevas en `lecturas/`, agregar la lección a una que ya existe y publicar una edición del boletín.
