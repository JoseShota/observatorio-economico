// Formatos y ayudas compartidas.
export const $ = (s, r = document) => r.querySelector(s);
/** Si este navegador es el del autor: lo es desde que entra con su clave. */
export const soyAutor = si => { try { if (si) localStorage.setItem('cuaderno-autor', '1'); return !!localStorage.getItem('cuaderno-autor'); } catch { return !!si; } };
export const esc = s => String(s ?? '').replace(/[&<>"']/g, c => '&#' + c.charCodeAt() + ';');
const MES = 'ene feb mar abr may jun jul ago sep oct nov dic'.split(' ');
const MESES = 'enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split(' ');

export const num = (v, d = 2) => v == null ? 's. d.' : v.toLocaleString('es-MX', {minimumFractionDigits: d, maximumFractionDigits: d}).replace(/^-(?=[0.]*$)/, '').replace('-', '−'); // −0.04 con un decimal es 0.0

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
export const suf = s => s.unidad.startsWith('%') ? ' %' : '';

export async function baja(u) {
  const r = await fetch(u);
  if (!r.ok) throw Error(r.status);
  return r.json();
}
