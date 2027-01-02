# La mesa del autor

[`/autor`](https://www.ofertaymirada.com/autor) es la página desde la que el autor lleva el sitio, sin abrir GitHub. Ahí aprueba el boletín, entra a su cuaderno y ve si lo que corre solo va al día. Cualquiera puede abrirla, pero solo entra quien tiene la clave.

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

El aviso es uno solo: [*Algo de Oferta y Mirada necesita atención*](https://github.com/JoseShota/observatorio-economico/issues), asignado a ti. Se corrige con lo que haya cada día y se cierra solo cuando todo vuelve a funcionar. `/autor` dice lo mismo. Para resolverlo, pídele a Claude que lo revise.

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

## El boletín por correo

La lista de suscriptores vive en [Buttondown](https://buttondown.com). El formulario sale al final de cada edición y le manda la dirección directo a Buttondown, así que este sitio nunca la ve. Al aprobar una edición, su correo queda como borrador en Buttondown, con el título, lo principal y el enlace. Nada se envía solo: lo revisas y lo envías tú.

El formulario y el aviso de privacidad no aparecen hasta que estén las dos primeras variables. La ley pide decir quién junta los correos y su domicilio, y como el repositorio es público, esos datos van en Vercel y no en el código.

| Variable | Qué es |
|---|---|
| `AVISO_DOMICILIO` | Un domicilio donde te puedan notificar. Se ve en el formulario y en [`/privacidad`](https://www.ofertaymirada.com/privacidad), así que no tiene que ser tu casa. |
| `AVISO_CORREO` | El correo para pedir ver, corregir o borrar sus datos. También se ve. |
| `BUTTONDOWN_API_KEY` | La clave para dejar el borrador de cada envío. Está en [Buttondown, *API → Keys*](https://buttondown.com/keys). Sin ella, el texto se copia de `/api/boletin/AAAA-MM/correo`. |
| `BUTTONDOWN_USUARIO` | Solo si tu usuario no es `ofertaymirada`. |

Se agregan igual que las dos claves de abajo, en *Settings*, *Environment Variables*, y valen desde el siguiente *Redeploy*. Si cambia para qué se usan los correos o quién guarda la lista, hay que cambiar `app/privacidad.py`, mover su fecha y avisar a los suscriptores.

## Las visitas

[Analytics, en Vercel](https://vercel.com/jose-bustamantes-projects-9b70920d/observatorio-economico/analytics), dice qué páginas se abren, desde qué sitio llega la gente, de qué país y con qué dispositivo. Es gratis hasta 50,000 páginas vistas al mes y guarda un mes de historia, así que lo que quieras comparar después hay que anotarlo.

Solo cuentan las de www.ofertaymirada.com. Las tuyas no, en cada navegador donde hayas entrado con tu clave. Tampoco las de quien usa un bloqueador o pide que no lo sigan, así que el número real es algo mayor. Lo que alguien escribe en una herramienta se borra antes de mandar la visita. [`/privacidad`](https://www.ofertaymirada.com/privacidad) lo explica: si cambia lo que se registra, cambia ahí también.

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
