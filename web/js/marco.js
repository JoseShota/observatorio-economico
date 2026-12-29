// Lo del encabezado: los dos aspectos, el teletipo que se detiene y la tecla / para ir al buscador.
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
