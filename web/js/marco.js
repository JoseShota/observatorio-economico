// Lo de todas las páginas: el parpadeo del ojo, el tablero de salidas, la tecla / para ir al buscador, el aviso de que ya hay una versión más reciente y la cuenta de visitas.
import {$, soyAutor} from './util.js';

const raiz = document.documentElement;

// ---------- el ojo parpadea cada quince segundos
// El parpadeo está en base.css y aquí solo vuelve a empezar: como animación sin fin, el navegador trabajaría sesenta veces por segundo aunque nada se moviera.
const parpado = $('.parpado');
setInterval(() => {
  if (document.hidden || parpado.closest('a').matches(':hover')) return;
  parpado.style.animation = 'none';
  parpado.getBoundingClientRect(); // sin leer algo en medio, el navegador junta los dos cambios y no ve ninguno
  parpado.style.animation = '';
}, 15000);

// ---------- el tablero de salidas
// La lista que escribió el servidor se cambia por los renglones que quepan, con una ficha por letra. Cada siete segundos pasan los siguientes: cada ficha gira por unas
// letras cualquiera hasta llegar a la suya, de izquierda a derecha. Se detiene con su botón, al pasar encima, con el teclado dentro o si la pestaña no se ve.
const LARGO = 27, PASO = 70, TAMBOR = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789';
function salidas(caja) {
  const lista = $('ul', caja), boton = $('button', caja), pantalla = document.createElement('div');
  const datos = [...lista.querySelectorAll('a')].map(a => {
    const de = a.firstChild.length, hasta = de + $('b', a).textContent.length;
    return {href: a.href, title: a.title, dice: a.textContent.replace(/\s+/g, ' ').trim(), letras: [...a.textContent.toLocaleUpperCase('es').padEnd(LARGO)].slice(0, LARGO), fuerte: i => i >= de && i < hasta};
  });
  let renglones = [], primero = 0, reloj;
  const nombra = (r, d) => { r.a.href = d.href; r.a.title = d.title; r.a.setAttribute('aria-label', d.dice); };
  const pon = (f, letra, clase) => { f.e.textContent = letra; f.e.className = clase; };
  function arma() {
    const mide = (pantalla.firstChild || $('a', lista)).offsetWidth, hueco = parseFloat(getComputedStyle(pantalla).columnGap);
    lista.hidden = true;
    const caben = Math.max(1, Math.min(datos.length, Math.floor((pantalla.clientWidth + hueco) / (mide + hueco))));
    if (caben === renglones.length) return;
    renglones = Array.from({length: caben}, (_, k) => {
      const a = document.createElement('a'), d = datos[(primero + k) % datos.length], r = {a, fichas: d.letras.map((c, i) => ({e: document.createElement('i'), meta: c, fuerte: d.fuerte(i), pasos: 0, espera: 0}))};
      r.fichas.forEach(f => pon(f, f.meta, f.fuerte ? 'c' : ''));
      a.append(...r.fichas.map(f => f.e));
      nombra(r, d);
      return r;
    });
    pantalla.replaceChildren(...renglones.map(r => r.a));
  }
  function gira() {
    let faltan = false;
    for (const f of renglones.flatMap(r => r.fichas)) {
      if (!f.pasos) continue;
      faltan = true;
      if (f.espera-- > 0) continue;
      f.e.dataset.de = f.e.textContent;
      f.vez = !f.vez;
      pon(f, --f.pasos ? TAMBOR[Math.random() * TAMBOR.length | 0] : f.meta, (f.vez ? 'x' : 'y') + (f.pasos || !f.fuerte ? '' : ' c'));
    }
    if (!faltan) { clearInterval(reloj); reloj = 0; }
  }
  function sigue() {
    if (reloj || document.hidden || caja.classList.contains('quieto') || caja.matches(':hover, :focus-within')) return;
    primero = (primero + renglones.length) % datos.length;
    renglones.forEach((r, k) => {
      const d = datos[(primero + k) % datos.length];
      nombra(r, d);
      r.fichas.forEach((f, i) => {
        const igual = f.meta === d.letras[i];
        Object.assign(f, {meta: d.letras[i], fuerte: d.fuerte(i), pasos: igual && f.meta === ' ' ? 0 : 2 + (Math.random() * 4 | 0), espera: k * 3 + (i / 3 | 0)});
      });
    });
    reloj = setInterval(gira, PASO);
  }
  pantalla.className = 'pantalla';
  caja.firstChild.prepend(pantalla);
  arma();
  addEventListener('resize', arma);
  setInterval(sigue, 7000);
  boton.addEventListener('click', () => {
    const quieto = caja.classList.toggle('quieto'), dice = quieto ? 'Mover el tablero' : 'Detener el tablero';
    boton.textContent = quieto ? '►' : '■'; boton.title = dice; boton.setAttribute('aria-label', dice);
  });
}
if ($('.solari') && !matchMedia('(prefers-reduced-motion:reduce)').matches) salidas($('.solari'));

addEventListener('keydown', ev => {
  if (ev.key !== '/' || ev.ctrlKey || ev.metaKey || ev.target.closest?.('input, textarea, select, [contenteditable]')) return;
  const caja = [...document.querySelectorAll('.consulta input')].find(x => x.checkVisibility());
  if (caja) { ev.preventDefault(); caja.focus(); }
});

// ---------- ¿sigue al día?
// La página sale al instante con la última copia. Si esa copia tiene más de diez minutos, aquí se le pide al servidor que consulte las fuentes. Si nada
// cambió, solo se corrige la hora; si algo cambió, se avisa y quien lee decide cuándo verlo.
const horas = (r = document) => r.querySelectorAll('[data-al]');
export function sella(nueva) {
  Object.assign(raiz.dataset, {hecha: nueva.documentElement.dataset.hecha, huella: nueva.documentElement.dataset.huella});
  const otras = horas(nueva);
  horas().forEach((e, i) => { e.innerHTML = otras[i].innerHTML; e.removeAttribute('role'); });
}
let revisando = false;
async function revisa() {
  const {hecha, huella} = raiz.dataset;
  if (!hecha || revisando || Date.now() - Date.parse(hecha) < 600000) return;
  revisando = true;
  try {
    const {actualizado} = await (await fetch('/api/estado')).json();
    for (let i = 0; i < 4 && Date.parse(actualizado) > Date.parse(hecha); i++) {
      const nueva = new DOMParser().parseFromString(await (await fetch(location.pathname + location.search)).text(), 'text/html'), d = nueva.documentElement.dataset;
      if (raiz.dataset.hecha !== hecha) break; // mientras tanto se eligió otra cosa y la página ya es otra
      if (Date.parse(d.hecha) > Date.parse(hecha)) { d.huella === huella ? sella(nueva) : avisa(); break; }
      await new Promise(r => setTimeout(r, 2000)); // la red todavía entrega la de antes
    }
  } catch { /* sin conexión, la página dice de cuándo es */ }
  revisando = false;
}
function avisa() {
  const [franja] = horas();
  franja.setAttribute('role', 'status');
  franja.innerHTML = '<b>Hay una versión nueva.</b> <a href="">Verla</a>';
  $('a', franja).addEventListener('click', ev => { ev.preventDefault(); location.reload(); });
}
revisa();
document.addEventListener('visibilitychange', () => document.hidden || revisa()); // quien deja la pestaña abierta la encuentra al día al volver

// ---------- las visitas
// Las cuenta Vercel, y solo en la dirección principal: no entran las pruebas, las vistas previas, el autor ni quien pide en su navegador que no lo sigan. Lo que va
// después del «?» se borra antes de mandar nada, porque ahí viajan el sueldo o la renta de quien usa una herramienta. /privacidad lo explica a quien visita.
if (location.host === new URL($('link[rel=canonical]').href).host && !soyAutor() && !navigator.globalPrivacyControl && navigator.doNotTrack !== '1') {
  window.va = (...x) => (window.vaq ??= []).push(x);
  window.va('beforeSend', ev => ({...ev, url: ev.url.split(/[?#]/)[0]}));
  document.head.append(Object.assign(document.createElement('script'), {src: '/_vercel/insights/script.js'}));
}
