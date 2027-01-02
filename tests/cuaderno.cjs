// Recorre la página de escribir como lo haría una persona: contesta a ojo, escribe, apuesta, cierra, vuelve, termina y publica.
// Un servidor va sin claves, como cualquiera lo ve; el otro, con ellas. Los dos guardan en un GitHub de mentira (tests/cuaderno.py).
//
//     node tests/cuaderno.cjs                    # antes, npm install --no-save playwright-core
//     node tests/cuaderno.cjs --fotos carpeta    # guarda además una imagen de cada paso
const {spawn} = require('child_process'), fs = require('fs'), {chromium, revisa} = require('./pantallas.cjs');

const CLAVE = 'clave de prueba para el cuaderno', carpeta = process.argv.includes('--fotos') && process.argv[process.argv.indexOf('--fotos') + 1];
const LECTURA = 'Texto de prueba: esto no dice nada de la economía. <img src=x onerror="window.colado=1">';
const servidores = [];
let pasos = 0;
function debe(x, que) { if (!x) throw Error(`no pasa: ${que}`); pasos++; }

async function sirve(puerto, env = {}) {
  const s = spawn(process.env.PYTHON || 'python', ['-m', 'uvicorn', 'tests.cuaderno:app', '--port', puerto, '--log-level', 'warning'], {stdio: ['ignore', 'inherit', 'inherit'], env: {...process.env, CUADERNO_CLAVE: '', CUADERNO_GITHUB: '', ...env}});
  servidores.push(s);
  for (let i = 0; i < 150; i++) {
    if (s.exitCode !== null) throw Error('el servidor no arrancó');
    try { if ((await fetch(`http://127.0.0.1:${puerto}/api/panel`)).ok) return `http://127.0.0.1:${puerto}`; } catch { /* todavía no */ }
    await new Promise(r => setTimeout(r, 200));
  }
  throw Error('el servidor no respondió en treinta segundos');
}

async function abre(navegador, sitio, {ancho = 1440} = {}) {
  const c = await navegador.newContext({viewport: {width: ancho, height: 900}, reducedMotion: 'reduce', baseURL: sitio, deviceScaleFactor: 2});
  await c.route('**/api/**', r => r.continue()); // sin memoria del navegador, como en tests/pantallas.cjs
  c.setDefaultTimeout(10000);
  const p = await c.newPage();
  p.errores = [];
  p.on('pageerror', e => p.errores.push(e.message));
  p.foto = async (nombre, sel) => carpeta && (sel ? p.locator(sel) : p).screenshot({path: `${carpeta}/${nombre}.png`, ...(!sel && {fullPage: true})});
  p.limpia = async donde => { const f = [...p.errores, ...await revisa(p)]; debe(!f.length, `${donde}: ${f.join('; ')}`); };
  return p;
}
const guia = (p, id) => p.locator(`.guia[data-id="${id}"]`);

/** Contesta, escribe y apuesta. */
async function escribe(p) {
  const historia = guia(p, 'historia'), rumbo = guia(p, 'rumbo');
  await historia.getByRole('button', {name: 'Normal', exact: true}).click();
  debe(await historia.locator('details').getAttribute('open') !== null, 'al elegir a ojo se abre el dato');
  debe(/^(Coincide|Con el dato)/.test(await historia.locator('.veredicto').textContent()), 'dice si coincide');
  debe(await historia.locator('.ojo button:not(:disabled)').count() === 0, 'la respuesta a ojo ya no se cambia');
  await rumbo.locator('summary').click();
  await rumbo.locator('.veredicto', {hasText: 'no cuenta'}).waitFor();
  debe(await rumbo.locator('.ojo button:not(:disabled)').count() === 0, 'si se ve el dato antes de elegir, no cuenta');
  await guia(p, 'encaja').locator('textarea').fill('Respuesta de prueba.');
  await p.locator('[name=lectura]').fill(LECTURA);
  debe(await p.locator('.cuenta-palabras output').textContent() === '13', 'cuenta las palabras');
  await p.locator('[name=cambio]').fill('Otro texto de prueba.');
  await p.locator('[name=serie]').selectOption('mx_inflacion');
  await p.locator('[name=umbral]').fill('4.4');
  await p.locator('[name=probabilidad]').fill('65');
  await p.waitForFunction(() => /^La inflación anual del mes será mayor que 4\.40.%.*Se sabrá el/.test(document.querySelector('.oracion').textContent));
  await p.locator('.con-serie [data-signo="<"]').click();
  await p.waitForFunction(() => document.querySelector('.oracion').textContent.includes('menor que'));
  await p.locator('.habitual summary').click();
  debe(/en cerca de \d+ de cada cien/.test(await p.locator('.habitual p').textContent()), 'dice qué tan seguido pasa');
}

/** Lo que se lee al volver. */
async function sigue(p) {
  debe(await p.locator('[name=lectura]').inputValue() === LECTURA, 'el borrador guarda la lectura');
  debe(await guia(p, 'encaja').locator('textarea').inputValue() === 'Respuesta de prueba.', 'y las respuestas');
  debe(await guia(p, 'historia').locator('.ojo [aria-pressed=true]').textContent() === 'Normal' && await guia(p, 'historia').locator('.ojo button:not(:disabled)').count() === 0, 'y lo elegido a ojo, sin poder cambiarlo');
  debe(await guia(p, 'rumbo').locator('.ojo button:not(:disabled)').count() === 0, 'y lo que ya se había visto');
  debe(await p.locator('[name=umbral]').inputValue() === '4.4' && await p.locator('[name=probabilidad]').inputValue() === '65' && await p.locator('.con-serie [aria-pressed=true]').getAttribute('data-signo') === '<', 'y la apuesta');
}

async function sinClave(navegador, sitio) {
  const p = await abre(navegador, sitio);
  const [prepara] = await Promise.all([p.waitForRequest('**/api/estado'), p.goto('/cuaderno/escribir', {waitUntil: 'networkidle'})]);
  debe(prepara, 'al abrir le pide al servidor que tenga los datos listos');
  await p.locator('.fin .principal').click();
  await p.locator('.errores:not([hidden])').waitFor();
  debe((await p.locator('.errores').textContent()).includes('lectura'), 'sin lectura avisa qué falta');
  debe(await p.locator('#final').isHidden(), 'y no enseña con qué comparar');
  await escribe(p);
  await p.foto('escribir');
  await p.reload({waitUntil: 'networkidle'});
  await sigue(p);

  await p.route('**/api/cuaderno/termina', async r => { await new Promise(x => setTimeout(x, 700)); await r.continue(); }); // un servidor lento
  await p.locator('.fin .principal').click();
  await p.locator('.fin .principal', {hasText: 'Comparando…'}).waitFor();
  await p.locator('#final:not([hidden])').waitFor();
  debe(await p.locator('.fin .principal').textContent() === 'Terminar y comparar', 'mientras espera lo dice, y luego el botón vuelve');
  const final = await p.locator('#final').textContent();
  debe(final.includes(LECTURA) && final.includes('Ahora compara') && final.includes('65'), 'al terminar se ve lo escrito y con qué compararlo');
  debe(!await p.evaluate(() => window.colado) && await p.locator('#final img').count() === 0, 'lo que parece código se queda en texto');
  await p.limpia('al terminar');
  await p.foto('comparar', '#final');

  await p.getByRole('button', {name: 'Publicar en el sitio'}).click();
  const enlace = new URL(await p.getByRole('link', {name: 'Abrir en GitHub'}).getAttribute('href'));
  debe(enlace.host === 'github.com' && enlace.pathname.endsWith('/new/main'), 'sin claves, publica en la página de GitHub');
  debe(/^lecturas\/\d{4}-\d\d-\d\d\.md$/.test(enlace.searchParams.get('filename')) && enlace.searchParams.get('value').includes('## Cómo se califica\n\n`mx_inflacion@'), 'con el archivo ya escrito');

  debe(await p.locator('#mias article').count() === 1, 'queda guardada en este dispositivo');
  await p.locator('.otro-dato select').selectOption('usdmxn');
  await p.waitForURL('**/cuaderno/escribir?dato=usdmxn');
  await p.waitForLoadState('networkidle');
  debe(await p.locator('[name=lectura]').inputValue() === '', 'otro dato empieza en blanco');
  const seguir = p.locator('#mias article a', {hasText: 'Seguir'});
  debe((await seguir.getAttribute('href')).includes('dato=mx_inflacion'), 'y se puede volver al anterior');
  await p.evaluate(() => { // el mismo borrador, sin terminar y de otro día
    const x = JSON.parse(localStorage.cuaderno), [k, b] = Object.entries(x).find(([, b]) => b.lectura);
    localStorage.cuaderno = JSON.stringify({[`2026-12-01 ${b.dato}`]: {...b, fecha: '2026-12-01', terminada: false}});
  });
  await p.reload({waitUntil: 'networkidle'});
  await p.getByRole('button', {name: 'Seguir hoy'}).click();
  await p.waitForURL('**/cuaderno/escribir?dato=mx_inflacion*');
  await p.waitForLoadState('networkidle');
  await sigue(p); // un borrador de otro día se puede terminar hoy
  await p.locator('.fin .principal').click();
  await p.locator('#final:not([hidden])').waitFor();
  await p.getByRole('button', {name: 'Borrar'}).click();
  debe(await p.locator('#mias article').count() === 1, 'borrar pide confirmar');
  await p.getByRole('button', {name: '¿Borrar? Pulsa otra vez'}).click();
  debe(await p.locator('#mias').isHidden(), 'y entonces sí borra');
  await p.context().close();

  const c = await abre(navegador, sitio, {ancho: 380}); // en el celular, el recorrido completo también se lee
  await c.goto('/cuaderno/escribir', {waitUntil: 'networkidle'});
  await escribe(c);
  await c.limpia('celular, con la apuesta puesta');
  await c.foto('celular-escribir');
  await c.locator('.fin .principal').click();
  await c.locator('#final:not([hidden])').waitFor();
  await c.limpia('celular, al terminar');
  await c.foto('celular-comparar', '#final');
  await c.context().close();
}

async function conClave(navegador, sitio) {
  const p = await abre(navegador, sitio);
  await p.goto('/cuaderno/escribir', {waitUntil: 'networkidle'});
  debe(await p.locator('.por-cerrar').isHidden(), 'lo que falta cerrar solo lo ve el autor');
  await escribe(p);
  await p.locator('.fin .principal').click();
  await p.getByRole('button', {name: 'Publicar en el sitio'}).click();
  await p.locator('.clave input').fill('otra cosa');
  await p.getByRole('button', {name: 'Entrar y publicar'}).click();
  await p.locator('.clave .aviso:not([hidden])').waitFor();
  debe((await p.locator('.clave .aviso').textContent()).includes('no es la clave'), 'una clave equivocada no entra');
  await p.foto('clave', '#final');
  await p.locator('.clave input').fill(CLAVE);
  await p.getByRole('button', {name: 'Entrar y publicar'}).click();
  await p.locator('.publica b', {hasText: 'Publicada.'}).waitFor();
  const fecha = await p.locator('#hoja').getAttribute('data-fecha'), {texto} = await (await p.request.get(`/prueba/guardado/lecturas/${fecha}.md`)).json();
  debe(texto.includes(LECTURA) && texto.includes('## Probabilidad\n\n65 %') && texto.includes('A ojo: normal. Con el dato:'), 'el archivo guardado lleva lo que se escribió');
  debe(await p.evaluate(() => !JSON.stringify(localStorage).includes('clave de prueba') && !document.cookie), 'la clave no se queda en el navegador');

  await p.locator('.fin .principal').click();
  await p.getByRole('button', {name: 'Publicar en el sitio'}).click();
  await p.locator('.publica .aviso').waitFor();
  debe((await p.locator('.publica').textContent()).includes('no se cambia'), 'una lectura publicada no se reemplaza');

  await p.goto('/carta/escribir', {waitUntil: 'networkidle'});
  debe(p.url().endsWith('/cuaderno/escribir?autor=1'), 'la dirección de antes sigue sirviendo');
  const cierre = p.locator('.cierre[data-fecha="2026-12-01"]');
  await cierre.locator('textarea').fill('Lección de prueba.');
  await cierre.getByRole('button', {name: 'Guardar lo que aprendí'}).click();
  debe((await cierre.locator('[role=status]').textContent()).includes('si se cumplió'), 'una apuesta con palabras propias pide su resultado');
  await cierre.getByRole('button', {name: 'No se cumplió'}).click();
  await p.foto('cerrar', '.por-cerrar');
  await cierre.getByRole('button', {name: 'Guardar lo que aprendí'}).click();
  await cierre.locator('[role=status]', {hasText: 'Guardado.'}).waitFor();
  const cerrada = (await (await p.request.get('/prueba/guardado/lecturas/2026-12-01.md')).json()).texto;
  debe(cerrada.endsWith('## Se cumplió\n\nNo\n\n## Qué aprendí\n\nLección de prueba.\n'), 'la lección queda al final y lo demás no se toca');
  await p.limpia('al cerrar');
  await p.context().close();

  const d = await abre(navegador, sitio); // en otro dispositivo, la clave se pide dentro de la misma tarjeta
  await d.goto('/cuaderno/escribir?autor=1', {waitUntil: 'networkidle'});
  const otra = d.locator('.cierre').first();
  await otra.locator('textarea').fill('Otra.');
  if (await otra.locator('[data-cumplio="1"]').count()) await otra.locator('[data-cumplio="1"]').click();
  await otra.getByRole('button', {name: 'Guardar lo que aprendí'}).click();
  await otra.locator('.clave input').waitFor();
  debe(true, 'sin haber entrado, la lección pide la clave');
  await d.context().close();
}

/** El boletín: lo lee, le cambia una opinión, lo prueba y lo aprueba. */
async function boletin(navegador, sitio) {
  const p = await abre(navegador, sitio, {ancho: 380}), caja = p.locator('.mesa-boletin'), valoracion = p.locator('[data-ruta="valoracion"]');
  await p.goto('/autor', {waitUntil: 'networkidle'});
  await caja.locator('.clave input').fill(CLAVE);
  await caja.locator('.clave input').press('Enter');
  await caja.locator('.borrador').waitFor();
  debe((await caja.textContent()).includes('enero de 2027') && await caja.locator('.borrador svg').count() >= 3, 'el borrador se ve como va a salir, con sus gráficas');
  await p.waitForTimeout(300);
  await p.limpia('celular, el borrador');
  await p.foto('celular-borrador');
  await valoracion.fill('Creo que subirá a 5 %.');
  await p.getByRole('button', {name: 'Ver cómo queda'}).click();
  await caja.locator('.resultado .aviso', {hasText: 'número sin ancla'}).waitFor();
  debe(!(await caja.locator('article').textContent()).includes('Creo que'), 'una cifra sin origen no pasa');
  await valoracion.fill('Opinión de prueba. <img src=x onerror="window.colado=true">');
  await p.getByRole('button', {name: 'Ver cómo queda'}).click();
  await caja.locator('article', {hasText: 'Opinión de prueba.'}).waitFor();
  debe(!await p.evaluate(() => window.colado) && await caja.locator('article img').count() === 0, 'lo que parece código se queda en texto');
  await p.reload({waitUntil: 'networkidle'});
  await caja.locator('.borrador').waitFor();
  debe((await valoracion.inputValue()).startsWith('Opinión de prueba.'), 'lo escrito sigue ahí al volver, y la clave ya no se pide');
  await p.getByRole('button', {name: 'Aprobar y publicar'}).click();
  debe((await (await p.request.get('/prueba/guardado/boletin/2027-01.toml')).json()).texto === null, 'publicar se pide dos veces');
  await p.foto('celular-aprobar', '.corrige');
  await p.getByRole('button', {name: '¿Publicar? Pulsa otra vez'}).click();
  await caja.locator('b', {hasText: 'Publicada.'}).waitFor();
  const {texto} = await (await p.request.get('/prueba/guardado/boletin/2027-01.toml')).json();
  debe(texto.includes('valoracion = "Opinión de prueba.') && texto.includes('El jitomate llevó la inflación'), 'lo publicado lleva su opinión y lo demás igual');
  await p.reload({waitUntil: 'networkidle'});
  await caja.getByText('No hay ninguna edición por aprobar.').waitFor();
  await p.limpia('celular, sin nada por aprobar');
  await p.context().close();
}

(async () => {
  if (carpeta) fs.mkdirSync(carpeta, {recursive: true});
  const navegador = await chromium.launch(process.env.CHROME ? {executablePath: process.env.CHROME} : {channel: process.env.CI ? 'chrome' : undefined});
  const [solo, clave] = await Promise.all([sirve(8124), sirve(8125, {CUADERNO_CLAVE: CLAVE, CUADERNO_GITHUB: 'de mentira'})]);
  await sinClave(navegador, solo);
  await conClave(navegador, clave);
  await boletin(navegador, clave);
  await navegador.close();
  console.log(`el cuaderno, ${pasos} comprobaciones sin fallas`);
})().catch(e => { console.error(e.message); process.exitCode = 1; }).finally(() => { servidores.forEach(s => s.kill()); if (process.exitCode) process.exit(1); });
