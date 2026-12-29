// Formatos y ayudas compartidas.
export const $ = (s, r = document) => r.querySelector(s);
export const esc = s => String(s ?? '').replace(/[&<>"']/g, c => '&#' + c.charCodeAt() + ';');
const MES = 'ene feb mar abr may jun jul ago sep oct nov dic'.split(' ');
const MESES = 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split(' ');

export const num = (v, d = 2) => v == null ? 's. d.' : v.toLocaleString('es-MX', {minimumFractionDigits: d, maximumFractionDigits: d}).replace(/^-(?=[0.]*$)/, '').replace('-', '−'); // −0.04 con un decimal es 0.0
export const mayus = t => t[0].toUpperCase() + t.slice(1);
export const signo = (v, d = 2) => (v > 0 ? '+' : v < 0 ? '−' : '') + num(Math.abs(v), d);
// la resta de dos cifras como se ven en pantalla: 3.05 menos 3.23 es −0.18, aunque con todos los decimales sea −0.17
const visto = (v, d) => +v.toLocaleString('en-US', {maximumFractionDigits: d, useGrouping: false});
export const resta = (a, b, d = 2) => visto(a, d) - visto(b, d);

/** Periodo legible: 2026-12-q1, 2026-Q3, 2026-11, 2026-12-24 o 2026. */
export function per(p, largo = false) {
  const m = largo ? MESES : MES, y = p.slice(0, 4), mes = m[+p.slice(5, 7) - 1], de = largo ? ' de ' : ' ';
  if (p.includes('-q')) return `${p.endsWith('1') ? '1.ª' : '2.ª'} quincena de ${mes}${de}${y}`;
  if (p.includes('Q')) return largo ? `${['primer', 'segundo', 'tercer', 'cuarto'][p.slice(-1) - 1]} trimestre de ${y}` : `T${p.slice(-1)} ${y}`;
  if (p.length === 4) return y;
  return p.length === 7 ? `${mes}${de}${y}` : `${+p.slice(8)}${de}${mes}${de}${y}`;
}

/** Posición del periodo en años decimales. */
export function pos(p) {
  const y = +p.slice(0, 4);
  if (p.includes('Q')) return y + (+p.slice(-1) - .5) / 4;
  if (p.length === 4) return y + .5;
  return y + (+p.slice(5, 7) - 1 + (p.includes('-q') ? (p.endsWith('1') ? .25 : .75) : .5)) / 12;
}

export const fin = s => s.datos[s.datos.length - 1];
export const prev = s => s.datos[s.datos.length - 2];
export const suf = s => s.unidad.startsWith('%') ? ' %' : '';
export const liga = u => /^https:/.test(u) ? esc(u) : '/datos';

/** Cambio porcentual contra n periodos antes; los huecos quedan fuera. */
export function cambio(datos, n) {
  const d = new Map(datos), atras = p => {
    const t = +p.slice(0, 4) * 12 + +p.slice(5) - 1 - n;
    return `${Math.floor(t / 12)}-${String(t % 12 + 1).padStart(2, '0')}`;
  };
  return datos.filter(([p]) => d.has(atras(p))).map(([p, v]) => [p, (v / d.get(atras(p)) - 1) * 100]);
}

// Lo ya descargado se dibuja sin esperar, para que la página no salte cuando se renueva sola.
const bajado = new Map();
export const ya = u => { const x = bajado.get(u); return x && Date.now() - x.hora < 36e5 ? x.v : null; };
export async function baja(u) {
  const r = await fetch(u);
  if (!r.ok) throw Error(r.status);
  const v = await r.json();
  bajado.set(u, {v, hora: Date.now()});
  return v;
}
