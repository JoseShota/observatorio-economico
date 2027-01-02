"""/privacidad: qué datos de quien visita se usan aquí y, si se puede pedir el boletín por correo, su aviso de privacidad completo.

El aviso lleva lo que pide el artículo 15 de la Ley Federal de Protección de Datos Personales en Posesión de los Particulares, en el mismo orden, y los plazos
del 31. Si cambia para qué se usan los correos o quién guarda la lista, se cambia aquí, se mueve `DESDE` y se avisa a los suscriptores.
"""
from html import escape

from app import sitio, suscribe, transforma as t

DESDE = "2027-01-02"
VISITAS = "https://vercel.com/docs/analytics/privacy-policy"
LEY = "https://www.diputados.gob.mx/LeyesBiblio/pdf/LFPDPPP.pdf"


def _aviso(x):
    correo = f'<a href="mailto:{escape(x["correo"])}">{escape(x["correo"])}</a>'
    return f'''<section class="prosa" id="aviso"><h2>Aviso de privacidad del boletín</h2>
<h3>Quién es responsable</h3><p>José Bustamante, con domicilio en {escape(x["domicilio"])}. Para cualquier cosa sobre tus datos, escribe a {correo}.</p>
<h3>Qué datos uso</h3><p>Tu correo electrónico. Al suscribirte, el servicio que guarda la lista registra también datos técnicos, como tu dirección IP y tu navegador. Ninguno es un dato sensible.</p>
<h3>Para qué</h3><p>Para mandarte el boletín una vez al mes, que es lo que aceptas al suscribirte y confirmar. No hay otro uso: no vendo la lista, no la presto y no mando publicidad.</p>
<h3>Quién guarda la lista</h3><p>Buttondown, LLC, una empresa de Estados Unidos que manda los correos por encargo mío. Este sitio no guarda tu dirección. Puedes leer <a href="https://buttondown.com/legal/privacy">su política de privacidad</a>.</p>
<h3>Cómo limitar el uso</h3><p>Cada envío trae un enlace para darte de baja, y desde ese momento ya no te llega nada. También puedes pedirlo por correo.</p>
<h3>Cómo ejercer tus derechos</h3><p>Puedes pedir ver los datos que tengo de ti, corregirlos, borrarlos u oponerte a que los use. Son los derechos ARCO, y es gratis. Escribe a {correo} con tu nombre, un medio para contestarte, lo que pides, los datos a los que se refiere y algo que acredite que eres tú. Te contesto en veinte días como máximo y, si procede, lo hago en los quince siguientes. La ley permite ampliar una sola vez cada plazo si el caso lo justifica. Si no quedas conforme, puedes acudir a la Secretaría Anticorrupción y Buen Gobierno.</p>
<h3>Si este aviso cambia</h3><p>Lo publico en esta página, con su fecha, y te lo aviso por correo antes de usar tus datos de otra manera.</p>
<p class="ayuda">Vigente desde el {t.periodo(DESDE)}. Lo pide la <a href="{LEY}">Ley Federal de Protección de Datos Personales en Posesión de los Particulares</a>.</p></section>'''


def pagina(panel):
    x = suscribe.responsable()
    return sitio.marco("/privacidad", "Qué datos tuyos se usan aquí", "Leer Oferta y Mirada no pide datos ni cuenta, y no hay anuncios ni cookies de rastreo.", f'''<h1>Qué datos tuyos se usan aquí</h1>
<p class="entrada">Leer el sitio no pide datos ni cuenta, y no hay anuncios ni cookies de rastreo.{" Solo el boletín por correo necesita tu dirección, y abajo está su aviso de privacidad." if x else ""}</p>
<section class="prosa"><h2>Al leer y al usar las herramientas</h2>
<p>Lo que escribes en una herramienta, como tu sueldo o tu renta, viaja en la dirección de la página para poder hacer la cuenta. El sitio no lo guarda, pero queda en el historial de tu navegador y lo ve quien reciba ese enlace.</p>
<p>Tu tablero y lo que escribes en el cuaderno se quedan en tu propio navegador.</p>
<p>El sitio está en los servidores de Vercel que, como cualquier servidor, reciben tu dirección IP para enviarte la página. <a href="https://vercel.com/legal/privacy-notice">Su política de privacidad</a></p></section>
<section class="prosa"><h2>Al contar las visitas</h2>
<p>Cuento las visitas con Vercel Web Analytics, para saber qué páginas sirven. De cada una queda la página, la hora, el sitio desde donde llegaste, tu ciudad aproximada y qué dispositivo, sistema y navegador usas.</p>
<p>Según Vercel, no usa cookies ni liga la visita a tu dirección IP. Para no contarte dos veces calcula una clave con los datos de tu conexión y la descarta a las 24 horas. <a href="{VISITAS}">Qué registra</a></p>
<p>Lo que escribes en una herramienta se borra antes de contar la visita. Y si tu navegador pide que no te sigan, con Global Privacy Control o Do Not Track, tu visita no se cuenta.</p></section>
{_aviso(x) if x else ""}''', panel, hojas=["datos"])
