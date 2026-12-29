// Arranque: muestra la última copia guardada y la cambia por datos en vivo en cuanto responde el servidor.
import {$, num, per} from './util.js';
import {limpia} from './grafica.js';
import {rango} from './comunes.js';
import {hoy} from './hoy.js';
import {TEMAS, tema} from './temas.js';
import {estados} from './estados.js';
import {mundo} from './mundo.js';
import {datos} from './datos.js';
import {aprender, detiene} from './aprender.js';
import {boletin, enRuta} from './boletin.js';
import {productos} from './productos.js';
import {laboratorio} from './laboratorio.js';

// cada página vive en su archivo; aquí solo se junta su dirección con la función que la dibuja
const VISTAS = {hoy, leer: aprender, boletin, productos, estados, mundo, laboratorio, datos, ...Object.fromEntries(Object.keys(TEMAS).map(k => [k, tema(k)]))};
const MENU = [['hoy', 'Hoy'], ['boletin', 'Boletín'], ['leer', 'Cómo leerla'], ...Object.entries(TEMAS).flatMap(([k, t]) => [[k, t[0]], ...(k === 'precios' ? [['productos', 'Por producto']] : [])]), ['estados', 'Por estado'], ['mundo', 'Mundo'], ['laboratorio', 'Laboratorio'], ['datos', 'Datos']];
const MIN = 60 * 1000, RENUEVA = 10 * MIN;
let P, S = {}, vivo = false, espera = null;

function va() {
  const h = location.hash.slice(1), id = VISTAS[h] ? h : enRuta() ? 'boletin' : 'hoy', m = document.createElement('main');
  detiene();
  limpia();
  m.id = 'main'; m.className = 'w';
  $('#main').replaceWith(m); // un <main> nuevo suelta los eventos de la vista anterior
  $('#nav').innerHTML = MENU.map(([i, n]) => `<a href="#${i}"${i === id ? ' aria-current="page"' : ''}>${n}</a>`).join('');
  $('[aria-current]').scrollIntoView({block: 'nearest', inline: 'center'});
  VISTAS[id](m, P, S, vivo);
}

function pon(nuevo, enVivo) {
  const y = scrollY;
  P = nuevo; vivo = enVivo;
  P.series = P.series.filter(s => s.datos.length > 1);
  S = Object.fromEntries(P.series.map(s => [s.id, s]));
  va();
  scrollTo(0, y);
}

const hora = () => new Date(P.estado.actualizado);
const dice = t => { $('#estado').textContent = t; };
const copia = () => `Copia del ${hora().toLocaleDateString('es-MX', {day: 'numeric', month: 'long', year: 'numeric'})}`;
const baja = async u => { const r = await fetch(u); if (!r.ok) throw Error(r.status); return r.json(); };

async function renueva() {
  try {
    const n = await baja('api/panel');
    if (!vivo || n.estado.actualizado !== P.estado.actualizado) pon(n, true);
    const h = hora().toLocaleTimeString('es-MX', {hour: '2-digit', minute: '2-digit'}), viejo = Date.now() - hora() > 15 * MIN;
    // tras un rato sin visitas, la red entrega la última respuesta mientras el servidor consulta las fuentes
    dice(viejo ? `Revisado el ${hora().toLocaleDateString('es-MX', {day: 'numeric', month: 'short'})} a las ${h.replace(/\.$/, '')}. Actualizando…` : `En vivo, revisado a las ${h}`);
    clearTimeout(espera);
    if (viejo) espera = setTimeout(renueva, MIN);
  } catch { if (!vivo) dice(P ? copia() : 'Sin datos'); }
}

document.addEventListener('click', async ev => {
  const r = ev.target.closest('[data-r]'), c = ev.target.closest('[data-csv]');
  if (r) {
    rango.v = +r.dataset.r;
    try { localStorage.setItem('rango', rango.v); } catch { /* sin almacenamiento */ }
    const y = scrollY; va(); scrollTo(0, y);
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
addEventListener('hashchange', () => { if (P) { va(); scrollTo(0, 0); } });

try { pon(await baja('datos/panel.json'), false); dice(`${copia()}. Buscando datos nuevos…`); } catch { dice('Consultando las fuentes…'); }
await renueva();
if (!P) $('#main').innerHTML = '<h1>Todavía no hay datos</h1><p class="nota">El servidor no respondió. Vuelve a cargar la página en un minuto.</p>';
if (vivo) setInterval(renueva, RENUEVA);
