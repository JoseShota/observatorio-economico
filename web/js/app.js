// Las páginas que todavía se dibujan en el navegador. El servidor deja el nombre del módulo en <main data-modulo> y aquí se le entregan los datos.
import {$} from './util.js';
import {limpia} from './grafica.js';

const main = $('#main'), {modulo} = main.dataset;
const PAGINAS = {laboratorio: async () => (await import('./laboratorio.js')).laboratorio, aprender: async () => (await import('./aprender.js')).aprender, datos: async () => (await import('./datos.js')).datos};
const baja = async u => { const r = await fetch(u); if (!r.ok) throw Error(r.status); return r.json(); };

const [pagina, P] = await Promise.all([PAGINAS[modulo](), baja('/api/panel').catch(() => baja('/datos/panel.json'))]);
P.series = P.series.filter(s => s.datos.length > 1);
const S = Object.fromEntries(P.series.map(s => [s.id, s]));
limpia();
pagina(main, P, S, true);

document.addEventListener('click', async ev => {
  const c = ev.target.closest('[data-csv]');
  if (!c) return;
  const s = S[c.dataset.csv];
  let t = 'Copiado';
  try { await navigator.clipboard.writeText(`periodo,${s.id}\n` + s.datos.map(o => o.join(',')).join('\n')); } catch { t = 'No se pudo copiar'; }
  c.textContent = t;
  setTimeout(() => { c.textContent = 'Copiar CSV'; }, 1800);
});
