// Cambia las gráficas que el servidor dejó dibujadas en <div data-grafica> por las que se recorren; ver `grafica` en app/sitio.py. Ocupan lo mismo, para que la página no brinque.
import {$} from './util.js';
import {grafica} from './grafica.js';

const celular = matchMedia('(max-width:820px)');

export function dibuja(raiz = document) {
  for (const caja of raiz.querySelectorAll('[data-grafica]')) {
    const {series, anios = 99, alto = 300, banda, ...opts} = JSON.parse($('script', caja).textContent), lugar = document.createElement('div'), clave = $('.leyenda', caja);
    let elegido = anios;
    const pinta = () => {
      caja.querySelectorAll('[data-anios]').forEach(b => b.setAttribute('aria-pressed', +b.dataset.anios === elegido));
      grafica(lugar, series, {...opts, alto: celular.matches ? Math.round(alto * .68) : alto, anios: elegido, banda: banda || undefined, alNombrar: clave && {alto, avisa: caben => { clave.hidden = caben; }}});
    };
    $('.lienzo', caja).replaceWith(lugar);
    caja.addEventListener('click', ev => { const b = ev.target.closest('[data-anios]'); if (b) { elegido = +b.dataset.anios; pinta(); } });
    pinta();
  }
}
dibuja();
