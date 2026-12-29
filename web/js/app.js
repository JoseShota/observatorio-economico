// Las páginas que todavía se dibujan en el navegador. El servidor deja el nombre del módulo en <main data-modulo> y aquí se le entregan los datos.
import {$, num, per} from './util.js';
import {limpia} from './grafica.js';
import {rango} from './comunes.js';

const main = $('#main'), {modulo, argumento} = main.dataset;
const PAGINAS = {temas: async () => (await import('./temas.js')).tema(argumento), productos: async () => (await import('./productos.js')).productos, estados: async () => (await import('./estados.js')).estados,
  mundo: async () => (await import('./mundo.js')).mundo, laboratorio: async () => (await import('./laboratorio.js')).laboratorio, aprender: async () => (await import('./aprender.js')).aprender, datos: async () => (await import('./datos.js')).datos};
const baja = async u => { const r = await fetch(u); if (!r.ok) throw Error(r.status); return r.json(); };

const [pagina, P] = await Promise.all([PAGINAS[modulo](), baja('/api/panel').catch(() => baja('/datos/panel.json'))]);
P.series = P.series.filter(s => s.datos.length > 1);
const S = Object.fromEntries(P.series.map(s => [s.id, s]));
const pinta = () => { limpia(); pagina(main, P, S, true); };
pinta();

document.addEventListener('click', async ev => {
  const r = ev.target.closest('[data-r]'), c = ev.target.closest('[data-csv]');
  if (r) {
    rango.v = +r.dataset.r;
    try { localStorage.setItem('rango', rango.v); } catch { /* sin almacenamiento */ }
    const y = scrollY; pinta(); scrollTo(0, y);
    $(`[data-r="${rango.v}"]`)?.focus({preventScroll: true});
  }
  if (c) {
    const s = S[c.dataset.csv];
    let t = 'Copiado';
    try { await navigator.clipboard.writeText(`periodo,${s.id}\n` + s.datos.map(o => o.join(',')).join('\n')); } catch { t = 'No se pudo copiar'; }
    c.textContent = t;
    setTimeout(() => { c.textContent = 'Copiar CSV'; }, 1800);
  }
});
document.addEventListener('toggle', ev => {
  const d = ev.target;
  if (d.dataset?.t && d.open) {
    const s = S[d.dataset.t];
    $('.tabla', d).innerHTML = `<table><tbody>${[...s.datos].reverse().slice(0, 120).map(o => `<tr><td>${per(o[0])}</td><td>${num(o[1], s.dec)}</td></tr>`).join('')}</tbody></table>`;
  }
}, true);
