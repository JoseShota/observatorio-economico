// Gráfica de líneas en SVG con cursor, teclado y huecos visibles.
import {$, esc, num, per, pos, suf, fin} from './util.js';

const PASO = {Q: 1 / 24, M: 1 / 12, T: .25, A: 99};
let vivas = [];
export const limpia = () => { vivas.forEach(o => o.disconnect()); vivas = []; };

/** Marcas redondas de un eje y los decimales que hacen falta para escribirlas sin redondear (0.25 no es 0.3). */
export function marcas(lo, hi) {
  const bruto = (hi - lo) / 5, pot = 10 ** Math.floor(Math.log10(bruto)), paso = [1, 2, 2.5, 5, 10].map(k => k * pot).find(k => k >= bruto * .999), l = [];
  for (let v = Math.ceil(lo / paso) * paso; v <= hi + 1e-9; v += paso) l.push(Math.abs(v) < 1e-9 ? 0 : v);
  return [l, [0, 1, 2].find(d => l.every(v => Math.abs(v - v.toFixed(d)) < 1e-6)) ?? 3];
}

// La primera serie es la que importa: su último dato lleva el punto y la etiqueta verdes. La segunda va en gris punteado. El eje va a la derecha, junto al último dato.
const TRAZO = [['var(--trazo)', 2.1], ['var(--gris)', 1.7, '4 3'], ['var(--tercera)', 2], ['var(--cuarta)', 2]];
const trazo = ([c, w, d]) => `stroke="${c}" stroke-width="${w}"${d ? ` stroke-dasharray="${d}"` : ''}`;
const muestra = l => `<svg viewBox="0 0 22 8" aria-hidden="true"><path d="M0 4H22" ${trazo(l)}/></svg>`;

/** series: [{nombre, corto, unidad, dec, frec, datos, color}]. opts: alto, anios, desde, hasta, refs, banda (horizontal) y su nombre, franja ([[periodo, bajo, alto]]),
    notas ([{p, v, t}], letreros sobre un punto) y marca ({p, v}: un último dato más nuevo que la serie principal, como la quincena después del mes). */
export function grafica(caja, series, {alto = 230, anios = 99, desde = -Infinity, hasta = Infinity, refs = [], banda, nombre, franja = [], notas = [], marca} = {}) {
  if (marca) marca = {...marca, x: pos(marca.p)};
  const ser = series.map((s, i) => ({...s, linea: s.color ? [s.color, 2.2] : TRAZO[i % TRAZO.length]})).map(s => ({...s, color: s.linea[0]}));
  const tope = Math.max(...ser.map(s => pos(fin(s)[0])));
  const ini = anios < 99 && ser[0].frec !== 'A' ? tope - anios : desde;
  ser.forEach(s => s.d = s.datos.map(o => [pos(o[0]), o[1], o[0]]).filter(o => o[0] >= ini && o[0] <= hasta));
  const cinta = franja.map(o => [pos(o[0]), o[1], o[2]]).filter(o => o[0] >= ini && o[0] <= hasta);
  caja.classList.add('g');
  caja.innerHTML = `<svg tabindex="0" role="img" height="${alto}"></svg><div class="tip" hidden></div>`; // con su alto desde el principio, para que la página no brinque
  const svg = $('svg', caja), tip = $('.tip', caja);
  svg.setAttribute('aria-label', ser.map(s => `${s.nombre}: ${num(fin(s)[1], s.dec)} ${s.unidad} en ${per(fin(s)[0], true)}`).join('. ') + '. Usa las flechas para recorrer.');
  let geo, act = null;

  function pinta() {
    const W = svg.clientWidth;
    if (!W) return;
    const vals = [...ser.flatMap(s => s.d.map(o => o[1])), ...refs.map(r => r.v), ...(banda || []), ...cinta.flatMap(o => [o[1], o[2]]), ...(marca ? [marca.v] : [])];
    let lo = Math.min(...vals), hi = Math.max(...vals);
    const aire = (hi - lo || 1) * (notas.length ? .2 : .08); lo -= aire; hi += aire;
    const [tk, dt] = marcas(lo, hi);
    // el último valor va escrito al final de su línea; si quedan encimados, se separan
    const finales = ser.map(s => s.d.at(-1)).map((o, i) => marca && !i ? [marca.x, marca.v] : o).map((o, i) => o && {x: o[0], v: o[1], t: num(o[1], ser[i].dec), i}).filter(Boolean), izq = 1,
      der = 18 + Math.round(Math.max(...tk.map(v => num(v, dt).length), ...finales.map(f => f.t.length)) * 8.4); // lo mismo que app/dibujo.py, para que al cambiar una por otra nada se mueva
    const xs = [...ser.flatMap(s => s.d.map(o => o[0])), ...(marca ? [marca.x] : [])], a = Math.min(...xs), b = Math.max(...xs);
    const X = x => izq + (x - a) / (b - a || 1) * (W - izq - der), Y = v => 7 + (hi - v) / (hi - lo) * (alto - 33);
    const altos = finales.map(f => ({...f, y: Y(f.v)})).sort((p, q) => p.y - q.y);
    altos.forEach((f, k) => { if (k && f.y - altos[k - 1].y < 22) f.y = altos[k - 1].y + 22; });
    geo = {X, W};
    const halo = 'stroke="var(--fondo)" stroke-width="4" paint-order="stroke"';
    let h = `<rect x="${izq - .5}" y="6.5" width="${W - izq - der + .5}" height="${alto - 32}" fill="var(--fondo)" stroke="var(--gris)"/>`;
    if (banda) h += `<rect x="${izq}" width="${W - izq - der}" y="${Y(banda[1])}" height="${Y(banda[0]) - Y(banda[1])}" fill="var(--banda)" opacity=".8"/>`;
    if (cinta.length) h += `<path class="cinta" d="M${[...cinta.map(o => [o[0], o[2]]), ...cinta.map(o => [o[0], o[1]]).reverse()].map(([x, v]) => `${X(x).toFixed(1)} ${Y(v).toFixed(1)}`).join('L')}Z"/>`;
    h += tk.map(v => `<line x1="${izq}" x2="${W - der}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--linea)" stroke-dasharray="1 2"/>` + (altos.every(f => Math.abs(f.y - Y(v)) > 17) ? `<text x="${W - der + 8}" y="${Y(v) + 5}">${num(v, dt)}</text>` : '')).join('');
    const cada = [1, 2, 5, 10].find(k => (b - a) / k * 52 < W - izq) || 10;
    for (let y = Math.ceil(a / cada) * cada; y <= b; y += cada)
      if (X(y) > izq + 14 && X(y) < W - 22) h += `<line x1="${X(y)}" x2="${X(y)}" y1="7" y2="${alto - 26}" stroke="var(--linea)" stroke-dasharray="1 3"/><text x="${X(y)}" y="${alto - 7}" text-anchor="middle">${y}</text>`;
    h += refs.map(r => `<line x1="${izq}" x2="${W - der}" y1="${Y(r.v)}" y2="${Y(r.v)}" stroke="var(--gris)"/>` + (r.t ? `<text x="${izq + 6}" y="${Y(r.v) + 16}" ${halo}>${esc(r.t)}</text>` : '')).join('');
    if (banda && nombre) { // del lado donde la línea pasa más lejos
      const menor = lado => Math.min(...ser[0].d.filter(o => lado((o[0] - a) / (b - a))).map(o => o[1])), alFinal = menor(x => x > .55) > menor(x => x < .45);
      h += `<text x="${alFinal ? W - der - 6 : izq + 6}" y="${Y(banda[0]) - 7}"${alFinal ? ' text-anchor="end"' : ''}>${esc(nombre)}</text>`;
    }
    for (const s of [...ser].reverse()) {
      let ruta = '', ant = null;
      for (const [x, v] of s.d) { const p = X(x).toFixed(1) + ' ' + Y(v).toFixed(1); ruta += ant == null || x - ant > PASO[s.frec] * 1.5 ? `M${p}L${p}` : `L${p}`; ant = x; } // repetir el punto deja ver un dato entre dos huecos
      h += `<path d="${ruta}" fill="none" ${trazo(s.linea)} stroke-linejoin="round"${s.linea[2] ? '' : ' stroke-linecap="round"'}/>`;
      if (s.d.length < 12) h += s.d.slice(0, -1).map(o => `<circle cx="${X(o[0])}" cy="${Y(o[1])}" r="3" fill="${s.color}"/>`).join('');
    }
    if (marca) h += `<path d="M${ser[0].d.slice(-1).map(o => X(o[0]) + ' ' + Y(o[1]))}L${X(marca.x)} ${Y(marca.v)}" fill="none" stroke="var(--trazo)" stroke-width="2.1" stroke-dasharray="2 3"/>`;
    h += altos.map(f => `<circle cx="${X(f.x)}" cy="${Y(f.v)}" r="${f.i ? 3.5 : 5}" fill="${f.i ? ser[f.i].color : 'var(--hoy)'}" stroke="var(--fondo)" stroke-width="1.5"/>`
      + (f.i ? '' : `<rect data-fondo x="${W - der + 1}" y="${f.y - 12}" width="${der - 6}" height="24" fill="var(--hoy)"/>`) + `<text class="u${f.i}" x="${W - der + 8}" y="${f.y + 5}">${f.t}</text>`).join('');
    h += notas.map(n => ({...n, x: pos(n.p)})).filter(n => n.x >= a && X(n.x) < W - der - 40).map(n => `<text class="v" x="${Math.max(X(n.x), izq + n.t.length * 3.6)}" y="${Y(n.v) + (n.abajo ? 20 : -9)}" text-anchor="middle" ${halo}>${esc(n.t)}</text>`).join('');
    svg.innerHTML = h + `<line class="cx" y1="8" y2="${alto - 26}" stroke="var(--gris)" visibility="hidden"/>`;
  }

  const puntos = () => [...new Map(ser.flatMap(s => s.d.map(o => [o[2], o[0]])))].sort((p, q) => p[1] - q[1]);
  function ver(i) {
    const l = puntos();
    act = Math.max(0, Math.min(l.length - 1, i));
    const [p, x] = l[act], px = geo.X(x), c = $('.cx', svg);
    c.setAttribute('x1', px); c.setAttribute('x2', px); c.setAttribute('visibility', 'visible');
    tip.innerHTML = esc(per(p)) + ser.map(s => {
      const o = s.d.find(o => o[2] === p);
      return `<br>${ser.length > 1 ? muestra(s.linea) : ''}<b>${o ? num(o[1], s.dec) + suf(s) : 'sin dato'}</b>${ser.length > 1 ? ' ' + esc(s.corto || s.nombre) : ''}`;
    }).join('');
    tip.hidden = false;
    const w = tip.offsetWidth;
    tip.style.left = Math.max(0, Math.min(geo.W - w, px > geo.W / 2 ? px - w - 12 : px + 12)) + 'px';
  }
  const fuera = () => { tip.hidden = true; act = null; $('.cx', svg)?.setAttribute('visibility', 'hidden'); };
  const mueve = ev => {
    if (!geo) return; // todavía no se dibuja
    const x = ev.clientX - svg.getBoundingClientRect().left;
    let k = 0, m = Infinity;
    puntos().forEach(([, q], i) => { const d = Math.abs(geo.X(q) - x); if (d < m) { m = d; k = i; } });
    ver(k);
  };
  svg.addEventListener('pointermove', mueve);
  svg.addEventListener('pointerdown', mueve);
  svg.addEventListener('pointerleave', fuera);
  svg.addEventListener('blur', fuera);
  svg.addEventListener('keydown', ev => {
    const d = {ArrowLeft: -1, ArrowRight: 1}[ev.key];
    if (d) { ev.preventDefault(); ver((act ?? puntos().length) + d); }
  });
  const ro = new ResizeObserver(() => { fuera(); pinta(); });
  ro.observe(svg);
  vivas.push(ro);
}

/** Qué línea es cuál, en el mismo orden que las series. */
export const leyenda = nombres => `<div class="leyenda">${nombres.map((t, i) => `<span>${muestra(TRAZO[i])}${esc(t)}</span>`).join('')}</div>`;
