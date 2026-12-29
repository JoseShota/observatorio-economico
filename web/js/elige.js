// Lo que se elige en una página (un estado, un producto, un periodo) es una dirección que el servidor sabe escribir completa. Aquí se pide esa misma
// dirección y se cambia el contenido sin recargar. Sin JavaScript, los enlaces y el formulario llevan al mismo lugar.
import {$, num} from './util.js';
import {limpia} from './grafica.js';
import {dibuja} from './graficas.js';
import {sella} from './marco.js';

const main = $('#main');
let turno = 0;

async function ve(url, {anota = true} = {}) {
  const yo = ++turno, foco = document.activeElement, destino = new URL(url, location.href);
  main.setAttribute('aria-busy', 'true');
  let nueva;
  try {
    const r = await fetch(destino.pathname + destino.search);
    if (!r.ok) throw Error(r.status);
    nueva = new DOMParser().parseFromString(await r.text(), 'text/html');
  } catch { location.href = url; return; }
  if (yo !== turno) return; // ya se pidió otra cosa
  if (anota) history.pushState(null, '', url);
  document.title = nueva.title;
  limpia();
  main.innerHTML = nueva.querySelector('#main').innerHTML;
  sella(nueva);
  main.removeAttribute('aria-busy');
  dibuja(main);
  main.dispatchEvent(new Event('cambio'));
  const alla = destino.hash && $(destino.hash);
  if (alla && (alla.getBoundingClientRect().top < 0 || alla.getBoundingClientRect().top > innerHeight * .7)) alla.scrollIntoView({block: 'start'});
  if (alla) { alla.tabIndex = -1; alla.focus({preventScroll: true}); } else [...main.querySelectorAll('a, select, input')].find(e => foco?.id ? e.id === foco.id : e.href && e.href === foco?.href)?.focus({preventScroll: true}); // quien usa el teclado sigue donde estaba
}
const manda = f => ve(`${f.getAttribute('action')}?${new URLSearchParams([...new FormData(f)].filter(([, v]) => v))}${f.dataset.elige}`); // data-elige="#producto" dice a dónde ir después

document.addEventListener('click', ev => {
  const a = ev.target.closest('a[data-elige]');
  if (!a || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey || ev.button) return;
  ev.preventDefault();
  ve(a.getAttribute('href'));
});
main.addEventListener('submit', ev => { if (ev.target.matches('form[data-elige]')) { ev.preventDefault(); manda(ev.target); } });
main.addEventListener('change', ev => { if (ev.target.matches('form[data-elige] :is(select, input[type=range], input[type=number], input[type=month], input[type=checkbox])')) manda(ev.target.form); });
main.addEventListener('input', ev => { // un deslizador dice su valor mientras se mueve; la cuenta se hace al soltarlo
  const o = ev.target.type === 'range' && ev.target.closest('label')?.querySelector('output');
  if (o) o.textContent = num(+ev.target.value, +o.dataset.dec) + o.dataset.unidad;
});
main.addEventListener('input', ev => { // al elegir una sugerencia de la lista no hace falta pulsar nada más
  if (ev.target.list && [...ev.target.list.options].some(o => o.value === ev.target.value)) manda(ev.target.form);
});
addEventListener('popstate', () => ve(location.href, {anota: false}));
