// Una edición del boletín: las gráficas se recorren y cada cifra lleva a su origen y de regreso.
import {$} from './util.js';
import './graficas.js';

const m = $('#main');
let origen;
m.addEventListener('click', ev => {
  if (ev.target.closest('.vuelve')) { origen.scrollIntoView({block: 'center'}); origen.focus({preventScroll: true}); }
  const c = ev.target.closest('.cifra');
  if (!c) return;
  ev.preventDefault();
  const fila = $(c.hash, m);
  $('.vista', m)?.classList.remove('vista');
  $('.vuelve', m)?.remove();
  $('#cifras', m).open = true;
  fila.classList.add('vista');
  fila.lastElementChild.insertAdjacentHTML('beforeend', '<button class="vuelve">Volver al texto</button>');
  origen = c;
  fila.scrollIntoView({block: 'center'});
  $('.vuelve', m).focus({preventScroll: true});
});
