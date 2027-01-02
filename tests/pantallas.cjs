// Abre cada página en celular y en computadora y falla si algo no se puede leer:
// un desborde a lo ancho, un texto con poco contraste o muy chico, un hueco como «undefined», demasiadas letras o cifras distintas a la vez, o un error de JavaScript.
//
//     npm install --no-save playwright-core && node tests/pantallas.cjs     # usa el Chrome instalado
//     node tests/pantallas.cjs --fotos carpeta                              # guarda además una imagen de cada una
//     node tests/pantallas.cjs --solo /precios,/tasas                       # nada más esas
//
// Pide las dependencias de requirements.txt. PYTHON y CHROME cambian el intérprete y el navegador.
const {spawn} = require('child_process'), fs = require('fs');
const {chromium} = (() => { try { return require('playwright-core'); } catch { return require('playwright'); } })();

const PUERTO = 8123, SITIO = `http://127.0.0.1:${PUERTO}`, CONTRASTE = 4.5, GRANDE = 3, MINIMO = 14, ESTILOS = 14, CIFRAS = 70;
// tests/test_app.py comprueba que aquí estén todas las de app/paginas.py
const TODAS = ['/', '/temas', '/precios', '/productos', '/tasas', '/produccion', '/empleo', '/estados', '/estados?indicador=remesas&estado=tabasco', '/estados?indicador=credito&estado=morelos', '/estados?indicador=desocupacion&estado=jalisco', '/exterior', '/finanzas', '/bienestar', '/sectores', '/sectores?sector=hoteles&periodo=2020-Q2', '/serie/mx_balance', '/mundo', '/serie/mx_inflacion', '/serie/usdmxn', '/serie/mx_pobreza', '/serie/mx_implicita', '/serie/mx_viajeros', '/estados?estado=ciudad-de-mexico&indicador=desocupacion', '/productos?producto=huevo&periodo=2026-11&horizonte=periodo', '/pronosticos', '/boletin', '/aprender', '/cuaderno', '/cuaderno/escribir', '/cuaderno/escribir?dato=mx_exportaciones', '/cuaderno/2026-11-30', '/datos', '/acerca', '/privacidad', '/autor', '/carta/2020-06-30', '/no-existe'];
TODAS.push('/pronosticos/dolar', '/pronosticos/dolar?precio=21', '/pronosticos/banxico', '/pronosticos/pib', '/pronosticos/igae');
TODAS.push('/consulta', '/consulta?q=salario', '/aprender/ejemplos', '/aprender/inflacion', '/aprender/tasa-de-banxico', '/aprender/dolar', '/aprender/actividad', '/aprender/desocupacion', '/aprender/consumo', '/aprender/inversion',
  '/aprender/fabricas', '/aprender/salario', '/aprender/petroleo', '/aprender/tasa-de-la-fed', '/aprender/industria-de-eua');
TODAS.push('/herramientas', '/camino', '/camino?ritmo=5.5&que=214&cuanto=20', '/tu-inflacion', '/tu-inflacion?perfil=1', '/junta', '/junta?inflacion=esperada&neutral=3.6&a=1&b=0', '/que-pasa-si', '/que-pasa-si?dolar=-20&eua=4', '/que-pasa-si?dolar=0&eua=0', '/cruza', '/cruza?a=usdmxn&b=mx_subyacente&meses=6&sin=1',
  '/parecidos', '/parecidos?elegidas=1&inflacion=1&petroleo=1', '/calor', '/calor?anios=20', '/bolsillo', '/bolsillo?cuenta=sueldo', '/bolsillo?cuenta=renta', '/bolsillo?cuenta=ahorro', '/agenda', '/tablero', '/tablero?ver=usdmxn,mx_gini&menos.usdmxn=25');
const PAGINAS = process.argv.includes('--solo') ? process.argv[process.argv.indexOf('--solo') + 1].split(',') : TODAS;
const CASOS = [{ancho: 380}, {ancho: 1440}];
const carpeta = process.argv.includes('--fotos') && process.argv[process.argv.indexOf('--fotos') + 1];

/** Corre dentro de la página y devuelve lo que no se puede leer. */
function revisa({CONTRASTE, GRANDE, MINIMO}) {
  const fallas = [], lienzo = document.createElement('canvas').getContext('2d', {willReadFrequently: true});
  const color = c => { // el navegador traduce cualquier forma de escribir un color
    lienzo.clearRect(0, 0, 1, 1); lienzo.fillStyle = c; lienzo.fillRect(0, 0, 1, 1);
    const [r, g, b, a] = lienzo.getImageData(0, 0, 1, 1).data;
    return [r, g, b, a / 255];
  };
  const encima = (a, b) => [0, 1, 2].map(i => a[i] * a[3] + b[i] * (1 - a[3])).concat(1);
  const luz = c => { const [r, g, b] = c.map(v => (v /= 255) <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * r + .7152 * g + .0722 * b; };
  const contraste = (a, b) => { const [x, y] = [luz(a), luz(b)].sort((p, q) => q - p); return (x + .05) / (y + .05); };
  const fondo = e => {
    const capas = [];
    for (; e; e = e.parentElement) { const c = color(getComputedStyle(e).backgroundColor); if (c[3]) capas.push(c); if (c[3] === 1) break; }
    return capas.reduceRight((abajo, c) => encima(c, abajo), color('#fff'));
  };
  const ancho = document.documentElement.clientWidth;
  if (document.documentElement.scrollWidth > ancho) {
    const culpable = [...document.querySelectorAll('body *')].find(e => e.getBoundingClientRect().right > ancho + 1 && !e.closest('.scroll, .tabla'));
    fallas.push(`se desborda a ${document.documentElement.scrollWidth} px${culpable ? ` por <${culpable.tagName.toLowerCase()} class="${culpable.getAttribute('class') || ''}">` : ''}`);
  }
  const vistos = new Set(), textos = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (textos.nextNode()) {
    const t = textos.currentNode.data.trim(), e = textos.currentNode.parentElement;
    if (!t || e.closest('script, style, noscript, template') || !e.checkVisibility({opacityProperty: true, visibilityProperty: true})) continue;
    if (/\b(undefined|NaN|null|Infinity)\b|\[object/.test(t)) fallas.push(`hueco: «${t.slice(0, 60)}»`);
    const s = getComputedStyle(e), px = parseFloat(s.fontSize), tinta = color(e.closest('svg') ? s.fill : s.color), clave = [s.color, s.fill, px, s.fontWeight, e.tagName, e.className.baseVal ?? e.className].join();
    if (vistos.has(clave)) continue;
    vistos.add(clave);
    const placa = e.previousElementSibling?.matches('rect[data-fondo]') && color(getComputedStyle(e.previousElementSibling).fill); // la etiqueta del último dato, dentro de un dibujo
    const abajo = placa || fondo(e), hay = contraste(encima(tinta, abajo), abajo), pide = px >= 24 || px >= 18.66 && +s.fontWeight >= 700 ? GRANDE : CONTRASTE;
    if (hay < pide) fallas.push(`contraste de ${hay.toFixed(1)} a 1 en «${t.slice(0, 40)}»`);
    if (px < MINIMO) fallas.push(`letra de ${px} px en «${t.slice(0, 40)}»`);
  }
  // dos letreros del mismo renglón, de la misma regla o de la misma gráfica, o dos tablas que van juntas, uno encima del otro
  const cajas = e => { const r = document.createRange(); r.selectNodeContents(e); return [...r.getClientRects()].filter(c => c.width > 1); };
  for (const f of document.querySelectorAll('.lista :is(a, li:not(:has(a))), .renglon, .cinco li, .regla, .lienzo, .mueven>div')) {
    const hijos = [...f.children].filter(e => e.textContent.trim() && !e.matches('svg') && e.checkVisibility({opacityProperty: true, visibilityProperty: true})).map(e => [e.textContent.trim(), cajas(e)]);
    for (const [i, [t, a]] of hijos.entries()) for (const [u, b] of hijos.slice(i + 1))
      if (a.some(x => b.some(y => Math.min(x.right, y.right) - Math.max(x.left, y.left) > 1.5 && Math.min(x.bottom, y.bottom) - Math.max(x.top, y.top) > 5))) fallas.push(`se enciman «${t.slice(0, 24)}» y «${u.slice(0, 24)}»`);
  }
  if (!document.querySelector('h1')) fallas.push('no tiene título');
  return [...new Set(fallas)];
}

/** Lo que satura una página, según docs/diseno.md: demasiados estilos de letra (familia, tamaño, peso y cursiva) y demasiadas cifras antes de bajar. No cuentan los días de un calendario ni el tablero, que pasa de tres en tres. */
function satura({ESTILOS, CIFRAS}) {
  const main = document.querySelector('main'), estilos = new Set(), textos = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let cifras = 0;
  while (textos.nextNode()) {
    const e = textos.currentNode.parentElement;
    if (!textos.currentNode.data.trim() || e.closest('script, style, noscript, template, option, datalist, .hoja, .solari') || !e.checkVisibility({opacityProperty: true, visibilityProperty: true})) continue;
    const s = getComputedStyle(e);
    if (main.contains(e)) estilos.add([s.fontFamily.split(',')[0], s.fontSize, s.fontWeight, s.fontStyle].join(' '));
    if (e.getBoundingClientRect().top + scrollY < innerHeight) cifras += (textos.currentNode.data.match(/\d[\d.,]*/g) || []).length;
  }
  return [estilos.size > ESTILOS && `satura: ${estilos.size} estilos de letra y el límite son ${ESTILOS}`, cifras > CIFRAS && `satura: ${cifras} cifras antes de bajar y el límite son ${CIFRAS}`].filter(Boolean);
}

/** Una página mala a propósito: si la revisión no encuentra sus seis fallas, no sirve de nada que las demás salgan limpias. */
async function control(contexto) {
  const p = await contexto.newPage();
  await p.setContent('<body style="background:#fff"><p style="width:3000px">ancho</p><p style="color:#aaa">pálido</p><p style="font-size:7px">chico</p><p>undefined</p><ul class="lista"><li><b style="position:absolute">uno</b><b style="position:absolute">dos</b></li></ul>');
  const fallas = (await p.evaluate(revisa, {CONTRASTE, GRANDE, MINIMO})).join('; ');
  await p.close();
  for (const debe of ['se desborda', 'contraste de 2.3', 'letra de 7 px', 'hueco', 'se enciman', 'no tiene título']) if (!fallas.includes(debe)) throw Error(`la revisión no detecta «${debe}»: ${fallas}`);
}

/** Una copia vieja sale al instante y luego se pone al día: si nada cambió corrige la hora, y si algo cambió avisa y espera a que la persona lo pida. */
async function alDia(contexto) {
  for (const cambio of [false, true]) {
    const p = await contexto.newPage(), ahora = new Date().toISOString(), vieja = new Date(Date.now() - 36e5).toISOString(); // la copia guardada puede tener menos de diez minutos, y esa no se revisa
    let al = 0;
    await p.route('**/api/estado', r => { al++; return r.fulfill({json: {actualizado: ahora}}); });
    await p.route(SITIO + '/precios', async r => {
      const h = await (await r.fetch()).text();
      if (r.request().resourceType() === 'document' && !al) return r.fulfill({contentType: 'text/html', body: h.replace(/data-hecha="[^"]+"/, `data-hecha="${vieja}"`)});
      return r.fulfill({contentType: 'text/html', body: h.replace(/data-hecha="[^"]+"/, `data-hecha="${ahora}"`).replace(/data-huella="[^"]+"/, m => cambio ? 'data-huella="otra"' : m).replace(/<span data-al>Datos al [^<]+/, '<span data-al>Datos al día de hoy')});
    });
    await p.goto(SITIO + '/precios');
    const franja = p.locator('.franja-alta [data-al]');
    if (cambio) {
      await franja.getByRole('link', {name: 'Verla'}).waitFor();
      const fallas = await p.evaluate(revisa, {CONTRASTE, GRANDE, MINIMO});
      if (fallas.length) throw Error(`el aviso de una versión nueva no se lee: ${fallas.join('; ')}`);
      if (carpeta) await p.screenshot({path: `${carpeta}/aviso.png`});
      await franja.getByRole('link').click();
    }
    await p.locator('.franja-alta', {hasText: 'Datos al día de hoy'}).waitFor();
    if (al !== 1) throw Error(`la página consultó las fuentes ${al} veces y debía ser una`);
    await p.close();
  }
}

/** Las visitas se cuentan solo en la dirección principal y sin lo que alguien escribió en una herramienta. Al autor y a quien pide que no lo sigan no se les cuenta. */
async function visitas(navegador) {
  const CASA = 'https://www.ofertaymirada.com';
  const cuenta = async (base, prepara = () => {}) => {
    const x = await navegador.newContext(), p = await x.newPage(), manda = [];
    await x.route(CASA + '/**', async r => r.fulfill({response: await r.fetch({url: r.request().url().replace(CASA, SITIO)})}));
    await x.route('**/_vercel/insights/*', r => { // como el de Vercel: lee lo pendiente y manda la dirección que le devuelven
      if (r.request().method() === 'POST') { manda.push(r.request().postData()); return r.fulfill({body: ''}); }
      return r.fulfill({contentType: 'text/javascript', body: "for (const [t, f] of vaq) if (t === 'beforeSend') fetch('/_vercel/insights/view', {method: 'POST', body: f({type: 'pageview', url: location.href}).url});"});
    });
    await x.addInitScript(prepara);
    await p.goto(base + '/bolsillo?sueldo=18765#cuenta', {waitUntil: 'networkidle'});
    await x.close();
    return manda.join();
  };
  const casos = [['en la dirección principal', CASA + '/bolsillo', CASA], ['en una prueba', '', SITIO], ['del autor', '', CASA, () => localStorage.setItem('cuaderno-autor', '1')],
    ['de quien pide que no lo sigan', '', CASA, () => Object.defineProperty(navigator, 'doNotTrack', {value: '1'})]];
  for (const [cual, quiero, ...x] of casos) {
    const hay = await cuenta(...x);
    if (hay !== quiero) throw Error(`la visita ${cual} mandó «${hay}» y debía mandar «${quiero}»`);
  }
}

/** El tablero de salidas, en la portada, sin lo que ya está en las cinco cifras: caben los renglones que caben, cambia solo, se detiene con su botón y sigue en beige aunque el equipo esté en oscuro. */
async function tablero(navegador, {ancho}) {
  const p = await navegador.newPage({viewport: {width: ancho, height: 900}, colorScheme: 'dark'}), errores = [];
  p.on('pageerror', e => errores.push(e.message));
  p.setDefaultTimeout(15000);
  await p.goto(SITIO);
  const renglones = p.locator('.pantalla a'), lee = async () => (await renglones.allTextContents()).map(x => x.trim()), quiero = ancho < 500 ? 1 : 3;
  await renglones.first().waitFor();
  const antes = await lee();
  if (antes.length !== quiero || !antes[0].startsWith('SUBYACENTE ')) throw Error(`el tablero enseña a ${ancho} px ${antes.length} renglones: ${antes}`);
  if (await p.evaluate(() => getComputedStyle(document.body).backgroundColor) !== 'rgb(240, 230, 210)') throw Error('en un equipo en oscuro la página no sale en beige');
  await p.waitForFunction(() => document.querySelector('.pantalla :is(.x, .y)'));
  await p.waitForTimeout(2500); // lo que tarda en acomodarse la última ficha
  const luego = await lee(), dicen = await renglones.evaluateAll(l => l.map(a => a.getAttribute('aria-label').toLocaleUpperCase('es')));
  if (luego.some((x, i) => x === antes[i] || x.replace(/\s+/g, ' ') !== dicen[i])) throw Error(`el tablero no cambió bien: ${luego} por ${dicen}`);
  await p.getByRole('button', {name: 'Detener el tablero'}).click();
  await p.mouse.move(0, 0);
  await p.getByRole('button', {name: 'Mover el tablero'}).evaluate(b => b.blur());
  await p.waitForTimeout(7500);
  if ((await lee()).join() !== luego.join()) throw Error('el tablero siguió después de detenerlo');
  const fallas = [...errores, ...await p.evaluate(revisa, {CONTRASTE, GRANDE, MINIMO})];
  if (fallas.length) throw Error(`el tablero: ${fallas.join('; ')}`);
  await p.close();
}

/** La portada enseña lo esencial de cada tema y el botón abre su detalle. En una pantalla grande el dibujo pequeño de cada tema ya está a la vista; en el celular también espera. */
async function detalle(navegador, {ancho}) {
  const p = await navegador.newPage({viewport: {width: ancho, height: 900}, reducedMotion: 'reduce'}), celular = ancho < 500;
  p.setDefaultTimeout(15000);
  await p.goto(SITIO);
  const mide = () => p.evaluate(() => { const ve = q => [...document.querySelectorAll(q)].filter(e => e.checkVisibility()).length; return {botones: ve('.mas summary'), detalles: ve('.detalle'), figuras: ve('.lado table, .lado svg'), alto: document.documentElement.scrollHeight}; });
  const antes = await mide();
  if (antes.botones < (celular ? 7 : 6) || antes.detalles || (celular ? antes.figuras : antes.figuras < 4)) throw Error(`el detalle no sale cerrado: ${JSON.stringify(antes)}`);
  for (const boton of await p.locator('.mas summary').all()) if (await boton.isVisible()) await boton.click();
  const luego = await mide(), fallas = await p.evaluate(revisa, {CONTRASTE, GRANDE, MINIMO});
  if (luego.detalles < 6 || luego.figuras < 6 || luego.alto < antes.alto + (celular ? 1000 : 400)) throw Error(`el botón no abre el detalle: ${JSON.stringify([antes, luego])}`);
  if (fallas.length) throw Error(`la portada abierta: ${fallas.join('; ')}`);
  await p.close();
}

async function espera(servidor) {
  for (let i = 0; i < 100; i++) {
    if (servidor.exitCode !== null) throw Error('el servidor no arrancó');
    try { if ((await fetch(`${SITIO}/api/panel`)).ok) return; } catch { /* todavía no */ }
    await new Promise(r => setTimeout(r, 200));
  }
  throw Error('el servidor no respondió en veinte segundos');
}

async function abre(contexto, ruta, {ancho}) {
  const p = await contexto.newPage(), errores = [];
  p.on('pageerror', e => errores.push(`error de JavaScript: ${e.message}`));
  p.on('response', r => r.status() >= 400 && r.url().startsWith(SITIO) && !r.url().endsWith('/no-existe') && errores.push(`${r.status()} en ${r.url()}`));
  try {
    await p.goto(SITIO + ruta, {waitUntil: 'networkidle'});
    await p.evaluate(() => document.fonts.ready);
    if (carpeta) await p.screenshot({path: `${carpeta}/${ruta.replace(/[^\w-]+/g, '') || 'hoy'}-${ancho}.png`, fullPage: true});
    return [...errores, ...await p.evaluate(revisa, {CONTRASTE, GRANDE, MINIMO}), ...await p.evaluate(satura, {ESTILOS, CIFRAS})];
  } catch (e) {
    return [...errores, e.message.split('\n')[0]];
  } finally { await p.close(); }
}

async function recorre() {
  if (carpeta) fs.mkdirSync(carpeta, {recursive: true});
  const servidor = spawn(process.env.PYTHON || 'python', ['-m', 'uvicorn', 'tests.pantallas:app', '--port', PUERTO, '--log-level', 'warning'], {stdio: ['ignore', 'inherit', 'inherit']});
  let mal = 0;
  try {
    await espera(servidor);
    const navegador = await chromium.launch(process.env.CHROME ? {executablePath: process.env.CHROME} : {channel: process.env.CI ? 'chrome' : undefined});
    const pendientes = CASOS.flatMap(caso => PAGINAS.map(ruta => ({ruta, caso})));
    const contextos = new Map(await Promise.all(CASOS.map(async c => {
      const x = await navegador.newContext({viewport: {width: c.ancho, height: 900}, reducedMotion: 'reduce'});
      await x.route('**/api/**', r => r.continue()); // sin memoria del navegador: sus renovaciones en segundo plano nunca se dan por terminadas
      x.setDefaultTimeout(15000);
      return [c, x];
    })));
    await control(contextos.get(CASOS[0]));
    await alDia(contextos.get(CASOS[1]));
    await visitas(navegador);
    await Promise.all(CASOS.flatMap(c => [tablero(navegador, c), detalle(navegador, c)]));
    await Promise.all([1, 2, 3, 4].map(async () => { // cuatro a la vez
      for (let x; x = pendientes.shift();) {
        const fallas = await abre(contextos.get(x.caso), x.ruta, x.caso);
        mal += fallas.length;
        for (const f of fallas) console.log(`${x.ruta}  ${x.caso.ancho} px: ${f}`);
      }
    }));
    await navegador.close();
    console.log(mal ? `${mal} fallas` : `${PAGINAS.length} páginas en ${CASOS.length} pantallas, sin fallas`);
  } finally { servidor.kill(); }
  process.exitCode = mal ? 1 : 0;
}

if (require.main === module) recorre().catch(e => { console.error(e.message); process.exit(1); });
else module.exports = {chromium, revisa: p => p.evaluate(revisa, {CONTRASTE, GRANDE, MINIMO})}; // también la usa tests/cuaderno.cjs
