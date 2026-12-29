// Lo del encabezado: los dos aspectos, el teletipo que se detiene, la tecla / para ir al buscador y el aviso de que ya hay una versión más reciente.
import {$} from './util.js';

const raiz = document.documentElement, oscuro = matchMedia('(prefers-color-scheme:dark)'), botones = document.querySelectorAll('button[data-aspecto]');
const cual = () => raiz.dataset.aspecto || (oscuro.matches ? 'terminal' : 'pagina');
const marca = () => botones.forEach(b => b.setAttribute('aria-pressed', b.dataset.aspecto === cual()));
botones.forEach(b => b.addEventListener('click', () => {
  raiz.dataset.aspecto = b.dataset.aspecto;
  try { localStorage.aspecto = b.dataset.aspecto; } catch { /* sin memoria, dura lo que la página */ }
  marca();
}));
oscuro.addEventListener('change', marca);
marca();

const cinta = $('.teletipo'), alto = $('.teletipo button');
alto?.addEventListener('click', () => {
  const quieta = cinta.classList.toggle('quieto'), dice = quieta ? 'Mover la cinta' : 'Detener la cinta';
  alto.textContent = quieta ? '►' : '■'; alto.title = dice; alto.setAttribute('aria-label', dice);
});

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
