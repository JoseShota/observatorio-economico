// Dibuja las gráficas que el servidor dejó en la página como <div data-grafica>; ver `grafica` en app/sitio.py.
import {$} from './util.js';
import {grafica, leyenda} from './grafica.js';

const RANGOS = [[5, '5 años'], [10, '10 años'], [99, 'Todo']];

export function dibuja(raiz = document) {
  for (const caja of raiz.querySelectorAll('[data-grafica]')) {
    const {series, anios = 99, rangos, ...opts} = JSON.parse($('script', caja).textContent);
    let elegido = anios;
    caja.innerHTML = `${series.length > 1 ? leyenda(series.map(s => s.corto || s.nombre)) : ''}${rangos ? `<div class="seg" role="group" aria-label="Años a mostrar">${RANGOS.map(([v, t]) => `<button data-anios="${v}">${t}</button>`).join('')}</div>` : ''}<div></div>`;
    const pinta = () => {
      caja.querySelectorAll('[data-anios]').forEach(b => b.setAttribute('aria-pressed', +b.dataset.anios === elegido));
      grafica(caja.lastElementChild, series, {...opts, anios: elegido, banda: opts.banda || undefined});
    };
    caja.addEventListener('click', ev => { const b = ev.target.closest('[data-anios]'); if (b) { elegido = +b.dataset.anios; pinta(); } });
    pinta();
  }
}
dibuja();
