// Vuelve a tomar la foto de la portada que enseña el README, con la última copia guardada de los datos.
//
//     npm install --no-save playwright-core && node docs/captura.cjs
const {spawn} = require('child_process'), path = require('path');
const {chromium} = (() => { try { return require('playwright-core'); } catch { return require('playwright'); } })();
const SITIO = 'http://127.0.0.1:8125';

(async () => {
  const servidor = spawn(process.env.PYTHON || 'python', ['-m', 'uvicorn', 'tests.pantallas:app', '--port', '8125', '--log-level', 'warning'], {cwd: path.dirname(__dirname), stdio: ['ignore', 'inherit', 'inherit']});
  try {
    for (let i = 0; i < 100 && !await fetch(`${SITIO}/api/estado`).then(r => r.ok, () => false); i++) await new Promise(r => setTimeout(r, 200));
    const navegador = await chromium.launch(process.env.CHROME ? {executablePath: process.env.CHROME} : {});
    const p = await navegador.newPage({viewport: {width: 1200, height: 748}, deviceScaleFactor: 2});
    await p.goto(SITIO, {waitUntil: 'networkidle'});
    await p.evaluate(() => document.fonts.ready);
    await p.locator('.pantalla a').first().waitFor();
    await p.evaluate(() => document.querySelector('.parpado').getAnimations().forEach(x => x.cancel()));  // con el ojo abierto
    await p.screenshot({path: path.join(__dirname, 'portada.png')});
    await navegador.close();
  } finally { servidor.kill(); }
})();
