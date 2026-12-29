// La página de escribir una lectura. El borrador se guarda solo en este navegador; el servidor arma el archivo, dice con qué compararlo y, si es el autor, lo publica.
import {$, esc} from './util.js';
import './graficas.js';

const hoja = $('#hoja'), todos = (s, r = document) => [...r.querySelectorAll(s)];
const LLAVE = 'cuaderno', AUTOR = 'cuaderno-autor';

// ---------- lo guardado en este dispositivo
const lee = () => { try { return JSON.parse(localStorage.getItem(LLAVE)) || {}; } catch { return {}; } };
function escribe(x) { try { localStorage.setItem(LLAVE, JSON.stringify(x)); return true; } catch { return false; } } // en modo privado puede no haber dónde
const soyAutor = si => { try { if (si) localStorage.setItem(AUTOR, '1'); return !!localStorage.getItem(AUTOR); } catch { return !!si; } };
const clave = `${hoja.dataset.fecha} ${hoja.dataset.dato}`;
const palabras = t => t.trim() ? t.trim().split(/\s+/).length : 0;
const pide = async (ruta, cuerpo) => {
  const r = await fetch(ruta, cuerpo && {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(cuerpo)});
  const x = await r.json().catch(() => ({}));
  if (!r.ok) throw Object.assign(Error([].concat(x.detail ?? 'No hubo respuesta. Tu texto sigue guardado aquí.').map(e => e.msg ?? e).join(' ')), {estado: r.status});
  return x;
};
// El servidor vuelve a pedir los datos si los suyos tienen más de diez minutos, y eso tarda. Se le avisa al abrir y al volver a escribir después de una pausa, para que al terminar ya los tenga.
let avisado = 0;
function prepara() {
  if (Date.now() - avisado < 300000) return;
  avisado = Date.now();
  fetch('/api/estado').catch(() => {});
}
const pulsa = (grupo, b) => grupo.querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', x === b));
const pulsado = grupo => $('[aria-pressed=true]', grupo);

// ---------- el borrador
const c = hoja.elements, apostables = JSON.parse($('#apostables').textContent);
const signos = $('.con-serie .seg'), guias = todos('.guia');
let tocado = false;

function junta() {
  const respuestas = {};
  for (const g of guias) {
    const ojo = g.dataset.ojo || null, texto = $('textarea', g).value.trim();
    if (ojo || texto || g.dataset.visto) respuestas[g.dataset.id] = {ojo, texto, ...(g.dataset.visto && {visto: true})};
  }
  const s = c.serie.value, apuesta = !s ? null : s === 'libre' ? {libre: c.libre.value.trim(), comprueba: c.comprueba.value}
    : {serie: s, periodo: c.periodo.value, signo: pulsado(signos).dataset.signo, umbral: c.umbral.value === '' ? null : +c.umbral.value};
  return {dato: hoja.dataset.dato, fecha: hoja.dataset.fecha, respuestas, lectura: c.lectura.value.trim(), cambio: c.cambio.value.trim(), apuesta, probabilidad: apuesta && +c.probabilidad.value};
}
/** Lo que entiende el servidor: sin las marcas que solo sirven aquí. */
const manda = b => ({...b, respuestas: Object.fromEntries(Object.entries(b.respuestas).map(([k, {ojo, texto}]) => [k, {ojo, texto}]))});

function guarda(mas = {}) {
  const x = lee();
  x[clave] = {...x[clave], ...junta(), nombre: hoja.dataset.nombre, cifra: hoja.dataset.cifra, ...mas};
  const pudo = escribe(x);
  $('.guardado').textContent = pudo ? 'Borrador guardado en este dispositivo.' : 'Este navegador no deja guardar borradores, así que copia tu texto antes de cerrar.';
}
let espera;
hoja.addEventListener('input', () => { prepara(); tocado = true; $('#final').hidden = true; clearTimeout(espera); espera = setTimeout(guarda, 400); });
addEventListener('pagehide', () => tocado && guarda()); // lo último que se escribió, aunque se cierre la página

// ---------- las preguntas: a ojo primero, y luego el dato
function resuelve(g) {
  const {ojo, era, visto} = g.dataset, grupo = $('.ojo', g);
  if (!grupo || !(ojo || visto)) return;
  todos('button', grupo).forEach(b => { b.disabled = true; b.setAttribute('aria-pressed', b.dataset.ojo === ojo); });
  $('.veredicto', g).textContent = !ojo ? 'Ya viste el dato, así que esta vez no cuenta.' : ojo === era ? `Coincide con el dato: ${era}.` : `Con el dato es otra cosa: ${era}.`;
}
for (const g of guias) {
  $('.ojo', g)?.addEventListener('click', ev => {
    const b = ev.target.closest('button');
    if (!b || b.disabled) return;
    g.dataset.ojo = b.dataset.ojo;
    resuelve(g);
    $('details', g).open = true;
    hoja.dispatchEvent(new Event('input'));
  });
  $('details', g).addEventListener('toggle', ev => {
    if (!ev.target.open || g.dataset.ojo || g.dataset.visto || !$('.ojo', g)) return;
    g.dataset.visto = '1';
    resuelve(g);
    hoja.dispatchEvent(new Event('input'));
  });
}

// ---------- la lectura
const cuenta = () => { const n = palabras(c.lectura.value), caja = $('.cuenta-palabras'); $('output', caja).textContent = n; caja.classList.toggle('pasada', n > 80); };
c.lectura.addEventListener('input', cuenta);

// ---------- la apuesta: el servidor escribe la oración y sabe qué tan seguido pasa
let turno = 0, reloj;
function apuesta(cambiada) {
  const s = c.serie.value, x = apostables[s];
  $('.con-serie').hidden = !x; $('.con-libre').hidden = s !== 'libre'; $('.con-apuesta').hidden = !s;
  if (x && cambiada) {
    c.periodo.innerHTML = x.plazos.map(p => `<option value="${esc(p.p)}">${esc(p.texto)}</option>`).join('');
    c.umbral.value = x.valor; c.umbral.step = 10 ** -x.dec;
    $('.unidad').textContent = x.unidad;
    $('[data-signo="="]', signos).hidden = !x.iguala;
    if (!x.iguala && pulsado(signos).dataset.signo === '=') pulsa(signos, $('button', signos));
  }
  $('.habitual').hidden = !x;
  oracion();
}
function oracion() {
  clearTimeout(reloj);
  const yo = ++turno, b = junta().apuesta, sitio = $('.oracion'), seguido = $('.habitual p');
  if (!b || b.libre !== undefined) { sitio.textContent = ''; return; }
  if (b.umbral === null) { sitio.textContent = 'Falta la cifra.'; return; }
  reloj = setTimeout(async () => {
    const tarda = setTimeout(() => { if (yo === turno) sitio.textContent = 'Un momento, se están revisando los datos.'; }, 1500);
    let dice, veces = '';
    try {
      const r = await pide(`/api/cuaderno/apuesta?${new URLSearchParams(b)}`);
      const dia = apostables[b.serie].plazos.find(p => p.p === b.periodo)?.dia;
      dice = r.resultado ? 'Ese dato ya se conoce.' : `${r.texto}${b.serie === 'mx_tasa_objetivo' ? '' : ` Se sabrá el ${dia}.`}`;
      veces = r.habitual ? `Con cambios como los de los últimos diez años, en cerca de ${r.habitual.de_cien} de cada cien casos.` : 'Hay poca historia para decirlo.';
    } catch (e) { dice = e.message; }
    clearTimeout(tarda);
    if (yo === turno) { sitio.textContent = dice; seguido.textContent = veces; }
  }, 250);
}
c.serie.addEventListener('input', () => apuesta(true));
for (const e of [c.periodo, c.umbral]) e.addEventListener('input', oracion);
signos.addEventListener('click', ev => { const b = ev.target.closest('button'); if (b) { pulsa(signos, b); oracion(); hoja.dispatchEvent(new Event('input')); } });
const seguro = () => { $('.prob output').textContent = `${c.probabilidad.value} %`; };
c.probabilidad.addEventListener('input', seguro);

// ---------- volver a donde se quedó
function regresa(b) {
  if (!b) return;
  for (const g of guias) {
    const r = b.respuestas?.[g.dataset.id];
    if (!r) continue;
    $('textarea', g).value = r.texto || '';
    if (b.de && b.de !== hoja.dataset.cifra) continue; // salió otro dato desde entonces: lo que se dijo a ojo era del anterior
    if (r.ojo) g.dataset.ojo = r.ojo; else if (r.visto) g.dataset.visto = '1';
    resuelve(g);
  }
  c.lectura.value = b.lectura || ''; c.cambio.value = b.cambio || '';
  const a = b.apuesta;
  if (a) {
    c.serie.value = a.libre !== undefined ? 'libre' : apostables[a.serie] ? a.serie : '';
    apuesta(true);
    if (a.libre !== undefined) { c.libre.value = a.libre; c.comprueba.value = a.comprueba || ''; }
    else if (c.serie.value) {
      if ([...c.periodo.options].some(o => o.value === a.periodo)) c.periodo.value = a.periodo;
      c.umbral.value = a.umbral ?? '';
      const s = todos('button', signos).find(x => x.dataset.signo === a.signo && !x.hidden);
      if (s) pulsa(signos, s);
    }
    c.probabilidad.value = b.probabilidad ?? 50;
    oracion();
  }
  $('.guardado').textContent = 'Aquí te quedaste.';
}

// ---------- terminar, comparar y publicar
const errores = $('.errores');
function avisa(texto) { errores.textContent = texto; errores.hidden = !texto; }
hoja.addEventListener('submit', async ev => {
  ev.preventDefault();
  const boton = $('.principal', hoja), decia = boton.textContent;
  avisa(''); boton.disabled = true; boton.textContent = 'Comparando…';
  try {
    const r = await pide('/api/cuaderno/termina', manda(junta()));
    guarda({texto: r.texto, terminada: true, regla: r.apuesta, oracion: r.oracion, comprueba: r.comprueba});
    muestra(r);
    mias();
  } catch (e) { avisa(e.message); }
  boton.disabled = false; boton.textContent = decia;
});

function muestra(r) {
  const f = $('#final');
  f.innerHTML = `${r.html}<h2>Guárdala</h2><p class="ayuda">Ya está en este dispositivo.</p><p class="acciones"><button class="boton" data-haz="copia">Copiar el texto</button> <button class="boton" data-haz="baja">Descargar</button> <button class="boton" data-haz="publica">Publicar en el sitio (solo el autor)</button></p><div class="publica" role="status"></div>`;
  f.onclick = ev => {
    const haz = ev.target.closest('[data-haz]')?.dataset.haz;
    if (haz === 'copia') copia(r.texto, ev.target);
    if (haz === 'baja') baja(`lectura-${r.fecha}.md`, r.texto);
    if (haz === 'publica') { soyAutor(true); publica(r); }
  };
  if (soyAutor()) publica(r, true);
  f.hidden = false; f.focus({preventScroll: true}); f.scrollIntoView({block: 'start'});
}
async function copia(texto, boton) {
  const antes = boton.textContent;
  try { await navigator.clipboard.writeText(texto); boton.textContent = 'Copiado'; } catch { boton.textContent = 'No se pudo copiar'; }
  setTimeout(() => { boton.textContent = antes; }, 2000);
}
function baja(nombre, texto) {
  const a = Object.assign(document.createElement('a'), {href: URL.createObjectURL(new Blob([texto], {type: 'text/markdown'})), download: nombre});
  a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

/** Enseña cómo publicar. Con las claves puestas en el sitio, con un botón; sin ellas, en GitHub con todo escrito. */
function publica(r, solo) {
  const caja = $('.publica');
  if (r.existe) { caja.innerHTML = `<p class="aviso">Ya hay una lectura publicada con la fecha de hoy y una apuesta publicada no se cambia. <a href="/cuaderno/${esc(r.fecha)}">Ver la que está publicada</a></p>`; return; }
  if (!r.clave) {
    caja.innerHTML = r.enlace ? `<p>Se abre GitHub con todo escrito. Ahí pulsa <b>Commit changes…</b> y otra vez <b>Commit changes</b>. Sale en el sitio en unos dos minutos.</p><p class="acciones"><a class="boton principal" href="${esc(r.enlace)}" target="_blank" rel="noopener">Abrir en GitHub</a></p>`
      : `<p>Tu texto no cabe en un enlace. Cópialo, abre el archivo vacío, pégalo y pulsa <b>Commit changes…</b></p><p class="acciones"><button class="boton" data-haz="copia">Copiar el texto</button> <a class="boton principal" href="${esc(r.nuevo)}" target="_blank" rel="noopener">Abrir el archivo en GitHub</a></p>`;
    return;
  }
  const manda_ = () => conClave(caja, () => pide('/api/cuaderno/publica', {...manda(junta()), fecha: r.fecha}), x => {
    guarda({publicada: true});
    caja.innerHTML = `<p><b>Publicada.</b> Sale en el sitio en unos dos minutos. <a href="${esc(x.enlace)}" target="_blank" rel="noopener">Ver el archivo</a></p>`;
    mias();
  });
  if (!solo) { manda_(); return; }
  caja.innerHTML = '';
}

/** Hace algo que pide clave. Si no la hay, la pide ahí mismo y vuelve a intentarlo. */
async function conClave(caja, haz, listo) {
  caja.textContent = 'Guardando…';
  try { listo(await haz()); } catch (e) {
    if (e.estado !== 401) { caja.innerHTML = `<p class="aviso">${esc(e.message)}</p>`; return; }
    caja.innerHTML = '<form class="clave"><label class="campo">Tu clave del cuaderno <input type="password" name="clave" autocomplete="current-password" required></label> <button class="boton principal">Entrar y publicar</button><p class="aviso" hidden></p></form>';
    const f = $('form', caja);
    f.clave.focus();
    f.onsubmit = async ev => {
      ev.preventDefault();
      try { await pide('/api/cuaderno/entra', {clave: f.clave.value}); } catch (x) { const a = $('.aviso', f); a.hidden = false; a.textContent = x.message; return; }
      conClave(caja, haz, listo);
    };
  }
}

// ---------- lo que se aprendió
for (const f of todos('.cierre')) {
  const grupo = $('.seg', f), aviso = $('[role=status]', f);
  grupo?.addEventListener('click', ev => { const b = ev.target.closest('button'); if (b) { pulsa(grupo, b); aviso.hidden = true; } });
  f.addEventListener('submit', ev => {
    ev.preventDefault();
    aviso.hidden = false;
    const si = grupo && pulsado(grupo);
    if (grupo && !si) { aviso.textContent = 'Di primero si se cumplió.'; return; }
    const cumplio = si ? si.dataset.cumplio === '1' : null, aprendi = $('textarea', f).value;
    conClave(aviso, () => pide('/api/cuaderno/aprende', {fecha: f.dataset.fecha, aprendi, cumplio}), () => { aviso.textContent = 'Guardado. Sale en el sitio en unos dos minutos.'; $('.boton', f).disabled = true; }).catch(() => {});
  });
}

// ---------- las guardadas aquí, cada una con el resultado de su apuesta
async function mias() {
  const x = lee(), otras = Object.entries(x).filter(([k, b]) => k !== clave || b.terminada).filter(([, b]) => b.lectura || b.apuesta).sort(([a], [b]) => a < b ? 1 : -1), caja = $('#mias');
  caja.hidden = !otras.length;
  const lista = $('.lista', caja);
  lista.innerHTML = otras.map(([k, b]) => `<article data-clave="${esc(k)}"><h3>${esc(b.nombre)}, ${esc(b.cifra)}</h3><p class="ayuda">${esc(fecha(b.fecha))}${b.publicada ? '. Publicada' : b.terminada ? '' : '. Sin terminar'}.</p><p>${esc(b.lectura || 'Todavía sin conclusión.')}</p>${b.oracion ? `<p>${esc(b.oracion)} Le diste ${esc(b.probabilidad)} %. <strong class="va"></strong></p>` : ''}<p class="acciones">${b.fecha === hoja.dataset.fecha ? `<a href="/cuaderno/escribir?dato=${esc(b.dato)}">Seguir</a> ` : b.terminada ? '' : '<button class="enlace" data-mia="sigue">Seguir hoy</button> '}${b.texto ? '<button class="enlace" data-mia="baja">Descargar</button> ' : ''}<button class="enlace" data-mia="borra">Borrar</button></p></article>`).join('');
  for (const [k, b] of otras) {
    if (!b.regla) continue;
    const va = $('.va', todos('article', lista).find(a => a.dataset.clave === k));
    try {
      const {resultado: r} = await pide(`/api/cuaderno/apuesta?${new URLSearchParams(b.regla)}`);
      va.textContent = !r ? `Se comprueba el ${fecha(b.comprueba)}.` : `${r.estado === 'cumplida' ? 'Se cumplió' : 'No se cumplió'}: fue ${r.cifra}.`;
    } catch { va.textContent = b.comprueba ? `Se comprueba el ${fecha(b.comprueba)}.` : ''; }
  }
}
const fecha = d => new Date(`${d}T12:00`).toLocaleDateString('es-MX', {day: 'numeric', month: 'long', year: 'numeric'});
$('#mias').addEventListener('click', ev => {
  const b = ev.target.closest('[data-mia]'), k = b?.closest('article').dataset.clave;
  if (!b) return;
  const x = lee();
  if (b.dataset.mia === 'baja') baja(`lectura-${x[k].fecha}.md`, x[k].texto);
  else if (b.dataset.mia === 'sigue') { // un borrador de otro día pasa a hoy, salvo que hoy ya haya uno de ese dato
    const hoy = `${hoja.dataset.fecha} ${x[k].dato}`;
    if (!x[hoy]) { x[hoy] = {...x[k], fecha: hoja.dataset.fecha, de: x[k].cifra}; delete x[k]; escribe(x); }
    tocado = false; clearTimeout(espera);
    location.assign(`/cuaderno/escribir?dato=${encodeURIComponent(x[hoy].dato)}`);
  }
  else if (b.dataset.seguro) { delete x[k]; escribe(x); mias(); }
  else { b.dataset.seguro = '1'; b.textContent = '¿Borrar? Pulsa otra vez'; }
});

// ---------- empezar
$('.otro-dato select').addEventListener('change', ev => { clearTimeout(espera); if (tocado) guarda(); ev.target.form.submit(); });
if (new URLSearchParams(location.search).has('autor')) soyAutor(true);
if (soyAutor()) todos('.solo-autor').forEach(e => { e.hidden = false; });
prepara(); apuesta(false); regresa(lee()[clave]); cuenta(); seguro(); mias();
