// "Cómo leerla": cinco preguntas para entender cualquier dato, con las series vivas.
import {$, esc, num, signo, per, fin, suf, cambio, mayus} from './util.js';
import {grafica, leyenda} from './grafica.js';

/* ---------- 1. El circuito ---------- */
const NODOS = {
  us_industria: ['Industria de EUA', 1, 1], mx_manufactura: ['Fábricas en México', 2, 1], mx_desempleo: ['Desempleo', 3, 1], mx_salario_real: ['Salario real', 4, 1],
  petroleo_wti: ['Petróleo', 1, 2], mx_inversion: ['Inversión', 3, 2], mx_consumo: ['Consumo', 4, 2],
  us_tasa_fed: ['Tasa de la Fed', 1, 3], usdmxn: ['Pesos por dólar', 2, 2], mx_tasa_objetivo: ['Tasa de Banxico', 3, 3], mx_inflacion: ['Inflación', 4, 3]};
const FLECHAS = [
  ['us_industria', 'mx_manufactura', 'Cuando Estados Unidos produce más, pide más partes y autos a las fábricas mexicanas.'],
  ['mx_manufactura', 'mx_desempleo', 'Más pedidos significan más contrataciones, y baja el desempleo.'],
  ['mx_desempleo', 'mx_salario_real', 'Con menos gente buscando trabajo, las empresas pagan más para atraerla.'],
  ['mx_salario_real', 'mx_consumo', 'Un salario que compra más se convierte en gasto de los hogares.'],
  ['mx_consumo', 'mx_inflacion', 'Si se gasta más rápido de lo que se produce, los precios suben.'],
  ['petroleo_wti', 'mx_inflacion', 'El petróleo caro sube el transporte y la energía, y de ahí pasa a otros precios.'],
  ['usdmxn', 'mx_inflacion', 'Un dólar más caro encarece lo importado. El efecto es parcial y tarda meses.'],
  ['mx_inflacion', 'mx_salario_real', 'La inflación se come el aumento de los salarios.'],
  ['mx_inflacion', 'mx_tasa_objetivo', 'Si la inflación se aleja de 3 %, Banxico sube la tasa o tarda más en bajarla.'],
  ['us_tasa_fed', 'usdmxn', 'Si la Fed sube su tasa, el dólar rinde más y el peso tiende a perder valor.'],
  ['us_tasa_fed', 'mx_tasa_objetivo', 'Banxico cuida la distancia con la Fed para no provocar una salida de capitales.'],
  ['mx_tasa_objetivo', 'usdmxn', 'Una tasa alta en México atrae capital y fortalece al peso.'],
  ['mx_tasa_objetivo', 'mx_inversion', 'Crédito más caro significa menos proyectos nuevos.'],
  ['mx_tasa_objetivo', 'mx_consumo', 'Con tasas altas, las familias compran menos a crédito.'],
  ['mx_inversion', 'mx_desempleo', 'Construir y equipar plantas crea empleo hoy y capacidad mañana.']];
const ORDEN = ['us_industria', 'mx_manufactura', 'mx_desempleo', 'mx_salario_real', 'mx_consumo', 'mx_inflacion', 'mx_tasa_objetivo', 'mx_inversion', 'usdmxn', 'us_tasa_fed', 'petroleo_wti'];
let nodo = 'mx_inflacion';

function hacia(s) {
  const f = fin(s), a = s.datos[s.datos.length - 1 - (s.frec === 'T' ? 4 : 12)];
  if (!a) return '';
  const d = f[1] - a[1], u = Math.max(.1, Math.abs(a[1]) * .03), mes = s.resume ? `${s.resume.split(' ')[0]} de ${per(f[0]).split(' ')[0]}, ` : '';
  return `${mes}${num(f[1], s.dec) === num(a[1], s.dec) ? 'igual que' : Math.abs(d) < u ? 'casi igual que' : d > 0 ? 'más que' : 'menos que'} hace un año (${num(a[1], s.dec)})`;
}

function circuito(m, S, dibuja) {
  const vivos = Object.keys(NODOS).filter(k => S[k]);
  if (!S[nodo]) nodo = vivos[0];
  const mapa = $('#mapa', m);
  mapa.innerHTML = '<svg aria-hidden="true"></svg>' + vivos.map(k => {
    const s = S[k];
    return `<button data-n="${k}" style="--c:${NODOS[k][1]};--f:${NODOS[k][2]}"><span>${NODOS[k][0]}</span><b>${num(fin(s)[1], s.dec)}${suf(s)}</b><small>${hacia(s)}</small></button>`;
  }).join('');
  const svg = $('svg', mapa);

  function flechas() {
    const R = mapa.getBoundingClientRect(), chico = R.width < 640;
    if (!R.width) return;
    svg.setAttribute('viewBox', `0 0 ${R.width} ${R.height}`);
    const caja = k => { const r = $(`[data-n="${k}"]`, mapa).getBoundingClientRect(); return {x: r.left - R.left + r.width / 2, y: r.top - R.top + r.height / 2, w: r.width / 2 + 5, h: r.height / 2 + 5}; };
    const orilla = (a, b) => { const dx = b.x - a.x, dy = b.y - a.y, k = Math.min(a.w / Math.abs(dx || 1e-6), a.h / Math.abs(dy || 1e-6)); return [a.x + dx * k, a.y + dy * k]; };
    svg.innerHTML = '<defs><marker id="pf" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="context-stroke"/></marker></defs>' +
      FLECHAS.filter(([a, b]) => S[a] && S[b]).map(([a, b]) => {
        const on = a === nodo || b === nodo;
        if (chico && !on) return '';
        const A = caja(a), B = caja(b), [x1, y1] = orilla(A, B), [x2, y2] = orilla(B, A);
        const color = !on ? 'var(--rule)' : a === nodo ? 'var(--s1)' : 'var(--s2)', trazo = `stroke="${color}" stroke-width="${on ? 2.5 : 1.5}" marker-end="url(#pf)"`;
        // dos piezas de la misma columna con otra en medio: la flecha rodea por la derecha
        if (!chico && Math.abs(A.x - B.x) < 2 && Math.abs(A.y - B.y) > A.h * 3) return `<path d="M${A.x + A.w} ${A.y}C${A.x + A.w + 32} ${A.y} ${B.x + B.w + 32} ${B.y} ${B.x + B.w} ${B.y}" fill="none" ${trazo}/>`;
        return `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" ${trazo}/>`;
      }).join('');
  }

  function elige(k, foco) {
    nodo = k;
    mapa.querySelectorAll('[data-n]').forEach(b => b.setAttribute('aria-pressed', b.dataset.n === k));
    if (foco) $(`[data-n="${k}"]`, mapa).focus({preventScroll: true});
    const s = S[k], ll = FLECHAS.filter(f => f[1] === k && S[f[0]]), sa = FLECHAS.filter(f => f[0] === k && S[f[1]]);
    const lista = (l, i) => l.map(f => `<li><button class="lig" data-ir="${f[i]}">${NODOS[f[i]][0]}</button> ${f[2]}</li>`).join('');
    $('#ficha', m).innerHTML = `<h3>${NODOS[k][0]}: ${num(fin(s)[1], s.dec)}${suf(s)} <small>${esc(s.unidad.replace(/^% ?/, ''))} ${per(fin(s)[0])}</small></h3><div id="gn"></div>
      ${ll.length ? `<h4><i style="background:var(--s2)"></i>Qué la mueve</h4><ul>${lista(ll, 0)}</ul>` : '<p class="nota">En este mapa llega de fuera: México la recibe, no la decide.</p>'}
      ${sa.length ? `<h4><i style="background:var(--s1)"></i>A quién mueve</h4><ul>${lista(sa, 1)}</ul>` : ''}`;
    dibuja($('#gn', m), [{...s, color: 'var(--ink)'}], {alto: 170, anios: 8});
    flechas();
  }
  m.addEventListener('click', ev => {
    const b = ev.target.closest('[data-n],[data-ir]'), p = ev.target.closest('[data-paso]');
    if (b) elige(b.dataset.n || b.dataset.ir);
    if (p) { const o = ORDEN.filter(k => S[k]); elige(o[(o.indexOf(nodo) + +p.dataset.paso + o.length) % o.length]); }
  });
  new ResizeObserver(flechas).observe(mapa);
  elige(nodo);
}

/* ---------- 2. Termómetro ---------- */
const TERMO = ['mx_inflacion', 'mx_subyacente', 'mx_tasa_objetivo', 'mx_tasa_real', 'mx_igae', 'mx_consumo', 'mx_inversion', 'mx_desempleo', 'mx_confianza'];
function termometro(m, S) {
  const cuantil = (v, q) => { const i = (v.length - 1) * q, b = Math.floor(i); return v[b] + (v[Math.min(b + 1, v.length - 1)] - v[b]) * (i - b); };
  $('#termo', m).innerHTML = TERMO.map(k => k === 'mx_tasa_real' && S.mx_tasa_real_ex ? 'mx_tasa_real_ex' : k).filter(k => S[k]).map(k => {
    const s = S[k], v = s.datos.filter(o => o[0] >= '2006').map(o => o[1]).sort((a, b) => a - b), x = fin(s)[1];
    const [a, lo, med, hi, b] = [.02, .1, .5, .9, .98].map(q => cuantil(v, q)), min = Math.min(a, x), max = Math.max(b, x), P = y => (y - min) / (max - min) * 100;
    const pc = Math.round(v.filter(y => y < x).length / v.length * 100);
    const dicho = pc >= 90 ? 'Inusualmente alto' : pc >= 70 ? 'Alto' : pc > 30 ? 'Dentro de lo normal' : pc > 10 ? 'Bajo' : 'Inusualmente bajo';
    return `<div class="ter"><div><b>${esc(s.nombre.replace(', México', ''))}</b><small>${dicho}: supera a ${pc} de cada 100 meses</small></div>
      <div class="pista" role="img" aria-label="Hoy ${num(x, s.dec)}. Lo habitual va de ${num(lo, s.dec)} a ${num(hi, s.dec)}, con mediana de ${num(med, s.dec)}."><u style="left:${P(lo)}%;width:${P(hi) - P(lo)}%"></u><s style="left:${P(med)}%"></s><i style="left:${P(x)}%"></i></div>
      <span>${num(x, s.dec)}${suf(s)}<small>habitual: ${num(lo, 1)} a ${num(hi, 1)}</small></span></div>`;
  }).join('');
}

/* ---------- 3. Una serie, tres lecturas ---------- */
let lente = 'anual', tramo = 'pandemia';
function lecturas(m, S, dibuja) {
  const s = S.mx_igae_indice;
  if (!s) return $('#lentes', m).remove();
  const men = cambio(s.datos, 1), an = cambio(s.datos, 12), v = p => new Map(s.datos).get(p);
  const abr = new Map(an).get('2021-05'), falta = (v('2021-05') / v('2020-02') - 1) * 100, u = fin(s);
  const L = {
    nivel: ['Nivel', s.datos, 'índice, 2018 = 100', 1, `El nivel dice cuánto se produce. Aquí se ve el tamaño real del golpe y cuándo se recuperó lo perdido. Hoy el índice está en ${num(u[1], 1)}: la economía produce ${num(u[1] - 100, 1)} % ${u[1] > 100 ? 'más' : 'menos'} que en 2018.`],
    mensual: ['Cambio contra el mes anterior', men, '%', 2, `Es la lectura más rápida y la más ruidosa. Sirve para detectar un giro, pero hace falta ver tres o cuatro meses para creerlo. El último dato es ${signo(men.at(-1)[1])} %.`],
    anual: ['Cambio contra el año anterior', an, '%', 2, `Es la que usan las noticias, y puede engañar. En mayo de 2021 la actividad creció ${num(abr, 1)} % anual, pero todavía estaba ${num(Math.abs(falta), 1)} % ${falta < 0 ? 'por debajo' : 'por encima'} de febrero de 2020. El salto venía de compararse con un año hundido. Eso es el efecto base.`]};
  function pon() {
    const [n, d, un, dec, txt] = L[lente];
    m.querySelectorAll('[data-l]').forEach(b => b.setAttribute('aria-pressed', b.dataset.l === lente));
    m.querySelectorAll('[data-t]').forEach(b => b.setAttribute('aria-pressed', b.dataset.t === tramo));
    $('#txl', m).textContent = txt;
    dibuja($('#gl', m), [{...s, nombre: n, datos: d, unidad: un, dec}], {alto: 280, ...(tramo === 'pandemia' ? {desde: 2019, hasta: 2022.99} : {anios: 6}), refs: lente === 'nivel' ? [] : [{v: 0, t: ''}]});
  }
  $('#lentes', m).addEventListener('click', ev => {
    const b = ev.target.closest('[data-l],[data-t]');
    if (b) { lente = b.dataset.l || lente; tramo = b.dataset.t || tramo; pon(); }
  });
  pon();
}

/* ---------- 4. Reloj del ciclo ---------- */
let cursor = null, reloj = null;
export const detiene = () => { clearInterval(reloj); reloj = null; };
function ciclo(m, S) {
  const s = S.mx_adelantado;
  if (!s) return $('#ciclo', m).remove();
  const d = s.datos.map((o, i, a) => i > 2 ? [o[0], o[1] - 100, o[1] - a[i - 3][1]] : null).filter(o => o && o[0] >= '2006');
  const svg = $('#gr', m), barra = $('#mes', m), boton = $('#anda', m), mx = Math.max(...d.map(o => Math.abs(o[1]))), my = Math.max(...d.map(o => Math.abs(o[2])));
  const fase = o => o[1] >= 0 ? (o[2] >= 0 ? ['Expansión', 'está por encima de su tendencia y sigue acelerando'] : ['Desaceleración', 'está por encima de su tendencia, pero pierde fuerza'])
    : (o[2] < 0 ? ['Recesión', 'está por debajo de su tendencia y sigue cayendo'] : ['Recuperación', 'está por debajo de su tendencia, pero ya mejora']);
  barra.max = d.length - 1;
  cursor = Math.min(cursor ?? d.length - 1, d.length - 1);
  function pinta() {
    const W = svg.clientWidth, H = Math.min(420, W);
    if (!W) return;
    svg.setAttribute('height', H);
    // raíz con signo: la pandemia no aplasta al resto de los ciclos
    const r = v => Math.sign(v) * Math.sqrt(Math.abs(v)), X = v => W / 2 + r(v) / Math.sqrt(mx) * (W / 2 - 16), Y = v => H / 2 - r(v) / Math.sqrt(my) * (H / 2 - 26);
    const cola = d.slice(Math.max(0, cursor - 12), cursor + 1), o = d[cursor], [f, q] = fase(o);
    const zona = (x, y, n) => `<text class="${n === f ? 'v' : ''}" x="${x ? W - 12 : 12}" y="${y ? H - 12 : 22}" text-anchor="${x ? 'end' : 'start'}">${n}</text>`;
    svg.innerHTML = `<rect x="${o[1] >= 0 ? W / 2 : 0}" y="${o[2] >= 0 ? 0 : H / 2}" width="${W / 2}" height="${H / 2}" fill="var(--soft)"/>
      <line x1="${W / 2}" x2="${W / 2}" y1="0" y2="${H}" stroke="var(--rule)"/><line x1="0" x2="${W}" y1="${H / 2}" y2="${H / 2}" stroke="var(--rule)"/>
      ${zona(1, 0, 'Expansión')}${zona(1, 1, 'Desaceleración')}${zona(0, 1, 'Recesión')}${zona(0, 0, 'Recuperación')}
      <path d="${cola.map((c, i) => (i ? 'L' : 'M') + X(c[1]) + ' ' + Y(c[2])).join('')}" fill="none" stroke="var(--s1)" stroke-width="2"/>
      ${cola.slice(0, -1).map((c, i) => `<circle cx="${X(c[1])}" cy="${Y(c[2])}" r="3" fill="var(--s1)" opacity="${.25 + i / 18}"/>`).join('')}
      <circle cx="${X(o[1])}" cy="${Y(o[2])}" r="8" fill="var(--s2)" stroke="var(--bg)" stroke-width="2"/>`;
    svg.setAttribute('aria-label', `${per(o[0], true)}: ${f}`);
    barra.value = cursor;
    barra.setAttribute('aria-valuetext', `${per(o[0], true)}, ${f}`);
    $('#fase', m).innerHTML = `<b>${mayus(per(o[0], true))}: ${f.toLowerCase()}.</b> La economía ${q}.`;
    boton.textContent = reloj ? 'Pausar' : 'Reproducir desde 2006';
  }
  barra.addEventListener('input', () => { detiene(); cursor = +barra.value; pinta(); });
  boton.addEventListener('click', () => {
    if (reloj) { detiene(); return pinta(); }
    if (cursor >= d.length - 1) cursor = 0;
    reloj = setInterval(() => { if (!svg.isConnected || cursor >= d.length - 1) detiene(); else cursor++; pinta(); }, 110);
    pinta();
  });
  m.querySelectorAll('[data-m]').forEach(b => b.addEventListener('click', () => { detiene(); const i = d.findIndex(o => o[0] === b.dataset.m); cursor = i < 0 ? d.length - 1 : i; pinta(); }));
  new ResizeObserver(pinta).observe(svg);
}

/* ---------- 5. Nominal y real ---------- */
function real(m, S, dibuja) {
  const w = S.mx_salario_nominal, p = S.mx_inflacion, r = S.mx_salario_real;
  if (!w || !r) return $('#real', m).remove();
  const f = fin(r), n = fin(w), pp = p.datos.find(o => o[0] === f[0]);
  $('#txr', m).textContent = `En ${per(f[0], true)} el salario por hora en las fábricas subió ${num(n[1], 1)} % en un año. Los precios subieron ${num(pp[1], 1)} %. Lo que de verdad ganó el trabajador es la diferencia: ${num(f[1], 1)} %. Cuando la línea naranja va por encima, el salario pierde aunque suba.`;
  dibuja($('#grr', m), [{...w, corto: 'Salario'}, {...p, corto: 'Precios'}], {alto: 280, anios: 12});
}

export function aprender(m, P, S) {
  m.innerHTML = `<h1>Cómo leer la economía</h1><p class="nota g17">Cinco preguntas que sirven para cualquier dato. Todo se dibuja con las cifras de hoy.</p>
  <section id="circ"><h2>¿Dónde encaja?</h2><p class="sub">Ningún dato vive solo. Toca una pieza para ver qué la mueve y a quién mueve.</p>
    <div class="barraop"><div class="fila"><button class="btn" data-paso="-1">Anterior</button><button class="btn" data-paso="1">Siguiente</button></div>${leyenda(['a quién mueve', 'qué la mueve'])}</div>
    <div class="circ"><div id="mapa"></div><div id="ficha" aria-live="polite"></div></div>
    <p class="nota">Son relaciones típicas, con rezagos distintos. No siempre dominan: en 2020 y 2021 varias se rompieron a la vez.</p></section>
  <section><h2>¿Es alto o es bajo?</h2><p class="sub">Un número solo no dice nada. Compáralo con su propia historia desde 2006.</p>
    <div class="leyenda"><span><i class="ran"></i>lo habitual, ocho de cada diez meses</span><span><i class="med"></i>mediana</span><span><i class="hoy"></i>hoy</span></div><div id="termo"></div></section>
  <section id="lentes"><h2>¿Es el nivel o es el cambio?</h2><p class="sub">La misma serie, la actividad económica mensual, cuenta tres historias distintas.</p>
    <div class="barraop"><div class="seg" role="group" aria-label="Forma de leer la serie"><button data-l="nivel">Nivel</button><button data-l="mensual">Mes a mes</button><button data-l="anual">Contra hace un año</button></div>
    <div class="seg" role="group" aria-label="Periodo"><button data-t="pandemia">2019 a 2022</button><button data-t="hoy">Últimos 6 años</button></div></div>
    <div id="gl"></div><p id="txl" class="lee" aria-live="polite"></p></section>
  <section id="ciclo"><h2>¿Hacia dónde va?</h2><p class="sub">La economía gira. A la derecha está por encima de su tendencia; arriba, mejorando.</p>
    <div class="lead"><div><svg id="gr" role="img"></svg></div><div><p id="fase" class="lee"></p>
      <label class="nota" for="mes">Mueve la barra para viajar en el tiempo</label><input type="range" id="mes" min="0" step="1">
      <div class="fila"><button class="btn" id="anda"></button><button class="btn" data-m="2009-01">Crisis de 2009</button><button class="btn" data-m="2020-05">Pandemia</button><button class="btn" data-m="hoy">Hoy</button></div>
      <p class="nota">Usa el indicador adelantado de la OCDE y su cambio en tres meses. La escala está comprimida para que quepan las crisis. Los últimos meses se revisan.</p></div></div></section>
  <section id="real"><h2>¿Es nominal o es real?</h2><p class="sub">Un aumento solo cuenta si le gana a los precios.</p>${leyenda(['Salario por hora en manufacturas, % anual', 'Precios, % anual'])}<div id="grr"></div><p id="txr" class="lee"></p>
    <p class="nota">El salto de 2021 y 2022 coincide con la reforma de subcontratación, que pasó trabajadores a la nómina de las empresas. Parte de esa alza puede ser de registro y no de pago.</p></section>`;
  circuito($('#circ', m), S, grafica);
  termometro(m, S);
  lecturas(m, S, grafica);
  ciclo(m, S);
  real(m, S, grafica);
}
