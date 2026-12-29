// Una edición del boletín: las gráficas se recorren y cada cifra lleva a su origen y de regreso.
import {$} from './util.js';
import './graficas.js';

const m = $('#main');
let origen;
m.addEventListener('click', ev => {
  const c = ev.target.closest('.cifra');
  if (ev.target.closest('.lig')) origen.scrollIntoView({block: 'center'});
  if (!c) return;
  ev.preventDefault();
  const fila = $(c.hash, m);
  $('.vista', m)?.classList.remove('vista');
  $('.lig', m)?.remove();
  $('#cifras', m).open = true;
  fila.classList.add('vista');
  fila.lastElementChild.insertAdjacentHTML('beforeend', '<button class="lig">Volver al texto</button>');
  origen = c;
  fila.scrollIntoView({block: 'center'});
});
