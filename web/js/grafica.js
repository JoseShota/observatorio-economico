// Gráfica de líneas en SVG con cursor, teclado y huecos visibles.
import {$, esc, num, per, pos, suf, fin} from './util.js';

const PASO = {Q: 1 / 24, M: 1 / 12, T: .25, A: 99};
let vivas = [];
export const limpia = () => { vivas.forEach(o => o.disconnect()); vivas = []; };

/** Marcas redondas de un eje y los decimales que hacen falta para escribirlas sin redondear (0.25 no es 0.3). */
export function marcas(lo, hi) {
  const bruto = (hi - lo) / 4, pot = 10 ** Math.floor(Math.log10(bruto)), paso = [1, 2, 2.5, 5, 10].map(k => k * pot).find(k => k >= bruto), l = [];
  for (let v = Math.ceil(lo / paso) * paso; v <= hi + 1e-9; v += paso) l.push(Math.abs(v) < 1e-9 ? 0 : v);
  return [l, [0, 1, 2].find(d => l.every(v => Math.abs(v - v.toFixed(d)) < 1e-6)) ?? 3];
}

/** series: [{nombre, corto, unidad, dec, frec, datos, color}]. opts: alto, anios, desde, hasta, refs, banda (horizontal), franja ([[periodo, bajo, alto]], alrededor de la segunda serie), marca. */
export function grafica(caja, series, {alto = 230, anios = 99, desde = -Infinity, hasta = Infinity, refs = [], banda, franja = [], marca} = {}) {
  const ser = series.map((s, i) => ({...s, color: s.color || `var(--s${i + 1})`}));
  const tope = Math.max(...ser.map(s => pos(fin(s)[0])));
  const ini = anios < 99 && ser[0].frec !== 'A' ? tope - anios : desde;
  ser.forEach(s => s.d = s.datos.map(o => [pos(o[0]), o[1], o[0]]).filter(o => o[0] >= ini && o[0] <= hasta));
  const cinta = franja.map(o => [pos(o[0]), o[1], o[2]]).filter(o => o[0] >= ini && o[0] <= hasta);
  caja.classList.add('g');
  caja.innerHTML = '<svg tabindex="0" role="img"></svg><div class="tip" hidden></div>';
  const svg = $('svg', caja), tip = $('.tip', caja);
  svg.setAttribute('aria-label', ser.map(s => `${s.nombre}: ${num(fin(s)[1], s.dec)} ${s.unidad} en ${per(fin(s)[0], true)}`).join('. ') + '. Usa las flechas para recorrer.');
  let geo, act = null;

  function pinta() {
    const W = svg.clientWidth;
    if (!W) return;
    svg.setAttribute('height', alto);
    const vals = [...ser.flatMap(s => s.d.map(o => o[1])), ...refs.map(r => r.v), ...(banda || []), ...cinta.flatMap(o => [o[1], o[2]]), ...(marca ? [marca.v] : [])];
    let lo = Math.min(...vals), hi = Math.max(...vals);
    const aire = (hi - lo || 1) * .08; lo -= aire; hi += aire;
    const [tk, dt] = marcas(lo, hi);
    const izq = 12 + Math.max(...tk.map(v => num(v, dt).length)) * 7.4, der = 16;
    const xs = [...ser.flatMap(s => s.d.map(o => o[0])), ...(marca ? [marca.x] : [])], a = Math.min(...xs), b = Math.max(...xs);
    const X = x => izq + (x - a) / (b - a || 1) * (W - izq - der), Y = v => 12 + (hi - v) / (hi - lo) * (alto - 40);
    geo = {X, W};
    const halo = 'stroke="var(--bg)" stroke-width="4" paint-order="stroke"';
    let h = banda ? `<rect x="${izq}" width="${W - izq - der}" y="${Y(banda[1])}" height="${Y(banda[0]) - Y(banda[1])}" fill="var(--soft)"/>` : '';
    if (cinta.length) h += `<path class="cinta" d="M${[...cinta.map(o => [o[0], o[2]]), ...cinta.map(o => [o[0], o[1]]).reverse()].map(([x, v]) => `${X(x).toFixed(1)} ${Y(v).toFixed(1)}`).join('L')}Z"/>`;
    h += tk.map(v => `<line x1="${izq}" x2="${W - der}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--rule)"/><text x="${izq - 8}" y="${Y(v) + 4}" text-anchor="end">${num(v, dt)}</text>`).join('');
    const cada = [1, 2, 5, 10].find(k => (b - a) / k * 52 < W - izq) || 10;
    for (let y = Math.ceil(a / cada) * cada; y <= b; y += cada)
      if (X(y) > izq + 14 && X(y) < W - 22) h += `<text x="${X(y)}" y="${alto - 6}" text-anchor="middle">${y}</text>`;
    h += refs.map(r => `<line x1="${izq}" x2="${W - der}" y1="${Y(r.v)}" y2="${Y(r.v)}" stroke="var(--ink)"/>` + (r.t ? `<text x="${izq + 6}" y="${Y(r.v) + 16}" ${halo}>${esc(r.t)}</text>` : '')).join('');
    for (const s of ser) {
      let ruta = '', ant = null;
      for (const [x, v] of s.d) { ruta += (ant == null || x - ant > PASO[s.frec] * 1.5 ? 'M' : 'L') + X(x).toFixed(1) + ' ' + Y(v).toFixed(1); ant = x; }
      h += `<path d="${ruta}" fill="none" stroke="${s.color}" stroke-width="2" stroke-linejoin="round"/>`;
      const puntos = s.d.length < 25 ? s.d : s.d.slice(-1);
      h += puntos.map(o => `<circle cx="${X(o[0])}" cy="${Y(o[1])}" r="4.5" fill="${s.color}" stroke="var(--bg)" stroke-width="2"/>`).join('');
    }
    if (marca) h += `<circle cx="${X(marca.x)}" cy="${Y(marca.v)}" r="6" fill="var(--s2)" stroke="var(--bg)" stroke-width="2"/><text class="v" x="${X(marca.x) + 6}" y="${Y(marca.v) - 16}" text-anchor="end" ${halo}>${esc(marca.t)}</text>`;
    svg.innerHTML = h + `<line class="cx" y1="8" y2="${alto - 28}" stroke="var(--mut)" visibility="hidden"/>`;
  }

  const puntos = () => [...new Map(ser.flatMap(s => s.d.map(o => [o[2], o[0]])))].sort((p, q) => p[1] - q[1]);
  function ver(i) {
    const l = puntos();
    act = Math.max(0, Math.min(l.length - 1, i));
    const [p, x] = l[act], px = geo.X(x), c = $('.cx', svg);
    c.setAttribute('x1', px); c.setAttribute('x2', px); c.setAttribute('visibility', 'visible');
    tip.innerHTML = esc(per(p)) + ser.map(s => {
      const o = s.d.find(o => o[2] === p);
      return `<br><i style="background:${s.color}"></i><b>${o ? num(o[1], s.dec) + suf(s) : 'sin dato'}</b>${ser.length > 1 ? ' ' + esc(s.corto || s.nombre) : ''}`;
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

export const leyenda = nombres => `<div class="leyenda">${nombres.map((t, i) => `<span><i style="background:var(--s${i + 1})"></i>${esc(t)}</span>`).join('')}</div>`;
