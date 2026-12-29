// Los pronósticos de inflación: el vigente con sus bandas, su historial contra el dato y las calificaciones (app/pronosticos.py los entrega).
import {$, esc, num, signo, per, pos, fin, liga, mayus, ya, baja} from './util.js';
import {grafica, leyenda, marcas} from './grafica.js';

const URL = '/api/pronosticos';
const COLOR = {promedio: 'var(--s2)', encuesta: 'var(--s3)'}; // el dato observado es siempre --s1
const CORTO = {encuesta: 'Encuesta de Banxico', mismo_mes: 'Regla simple', sin_cambio: 'Regla simple', promedio: 'Pronóstico propio', estacional: 'Estacional', componentes: 'Por componentes', factores: 'Factores', bosque: 'Bosque aleatorio', bvar: 'VAR bayesiano'};
const REGLA = {mismo_mes: 'el promedio del mismo mes en los cinco años previos', sin_cambio: 'suponer que la inflación anual no cambia'};
const MOMENTO = {antes: 'Antes de la primera quincena', encuesta: 'Con la encuesta publicada'};
const elegido = {objetivo: 'inflacion_mes', momento: 'encuesta', muestra: 'todo'}; // se conserva cuando la página se renueva sola

const PLAZO = {0: 'Mes en curso', 1: 'Mes siguiente', 12: 'A 12 meses'};
const FICHAS = [ // las largas están en lab/inflacion/README.md
  ['Estacional', 'Lo normal de cada quincena del año más el arrastre de las quincenas recientes.', 'El INPC quincenal, y nada más.', 'Es la vara de los demás: si uno más complejo no le gana, sobra.', 'Cuando se anuncia algo que no está en el pasado, como un cambio de impuestos o de tarifas.'],
  ['Por componentes', 'La misma ecuación para cada parte de la canasta, sumadas con su peso.', 'Los nueve subcomponentes del INPC.', 'Es el mejor de los propios para el mes en curso y el siguiente, por poco.', 'Después de un cambio de canasta: usa pesos nuevos con una historia hecha con los anteriores.'],
  ['Factores', 'Resume en no más de tres números lo que se mueve en común y lo usa para anticipar el INPC.', '70 clases de productos del INPC.', 'Queda casi igual que el estacional en todos los plazos: agrega muy poco.', 'Cuando el alza viene de un solo producto: los factores ven lo común.'],
  ['Bosque aleatorio', 'Promedia 500 árboles que buscan en el pasado situaciones parecidas a la de hoy.', 'Precios, factores, tipo de cambio y tasa de Banxico.', 'Es el que menos se equivoca a 12 meses. Le gana a la regla simple; con la encuesta empata.', 'Si pasa algo nunca visto en diez años: no puede pronosticar una inflación mayor que las que conoce.'],
  ['VAR bayesiano', 'Un sistema donde los precios, el dólar y la tasa se influyen entre sí.', 'INPC, subyacente, tipo de cambio y tasa de Banxico.', 'Es el peor a 12 meses, sobre todo desde 2020: prolonga de más las alzas.', 'Al salir de un episodio inflacionario: en 2022 esperaba 10.9 % para septiembre de 2023, y fue 4.45 %.'],
];
const corto = f => CORTO[f.rival] || f.nombre;
const mes = p => per(p, true);
const botones = (dato, l) => l.map(([v, t]) => `<button data-${dato}="${v}" aria-pressed="${elegido[dato] === v}">${esc(t)}</button>`).join('');
const seg = (dato, nombre, l) => `<div class="seg" role="group" aria-label="${nombre}">${botones(dato, l)}</div>`;

/** Un renglón por competidor: banda de 80 %, banda de 50 % y pronóstico. Si el dato ya salió, una línea lo marca en todos. */
function renglones(g, unidad) {
  const v = [...g.pronosticos.flatMap(f => [f.valor, ...(f.bandas?.['80'] || [])]), ...(g.observado == null ? [] : [g.observado])];
  let lo = Math.min(...v), hi = Math.max(...v);
  const aire = (hi - lo || 1) * .06; lo -= aire; hi += aire;
  const x = k => (k - lo) / (hi - lo) * 100, tramo = (c, b) => b ? `<i class="${c}" style="left:${x(b[0])}%;width:${x(b[1]) - x(b[0])}%"></i>` : '';
  const [tk, dec] = marcas(lo, hi);
  const dato = g.observado == null ? '' : `<i class="dato" style="left:${x(g.observado)}%"></i>`;
  return `<div class="lab">${g.pronosticos.map(f => `<div${f.rival === 'promedio' ? ' class="ofi"' : ''} style="--c:${COLOR[f.rival] || 'var(--mut)'}" title="${esc(corto(f))}: ${num(f.valor)} %${f.bandas ? `. Banda de 80 %: de ${num(f.bandas['80'][0])} a ${num(f.bandas['80'][1])}. Banda de 50 %: de ${num(f.bandas['50'][0])} a ${num(f.bandas['50'][1])}` : ''}">
      <span>${esc(corto(f))}</span><span class="via">${tramo('b80', f.bandas?.['80'])}${tramo('b50', f.bandas?.['50'])}${dato}<i class="pto" style="left:${x(f.valor)}%"></i></span><b>${num(f.valor)}</b></div>`).join('')}
    <div class="esc"><span>${esc(unidad)}</span><span class="via">${tk.map(k => `<span style="left:${x(k)}%">${num(k, dec)}</span>`).join('')}</span><b></b></div></div>`;
}

function vigente(o, quincenal) {
  const g = o.sellados[0], anual = o.meses_adelante === 12;
  if (!g) return `<div><h2>${esc(o.nombre)}</h2><p class="lee">Todavía no hay un pronóstico guardado antes de su dato. El primero aparece aquí en cuanto lo selle la revisión diaria.</p></div>`;
  const f = g.pronosticos.find(y => y.rival === 'promedio') || g.pronosticos[0], b = f.bandas?.['80'], corte = g.datos_hasta, nueva = corte && g.observado == null && quincenal && pos(fin(quincenal)[0]) > pos(corte) ? fin(quincenal)[0] : '';
  const lugar = b && g.observado != null ? (g.observado > b[1] ? 'por arriba de' : g.observado < b[0] ? 'por debajo de' : 'dentro de') : '';
  return `<div><h2>${g.observado == null ? 'Esperan' : 'Esperaban'} ${num(f.valor)} % ${anual ? 'anual ' : ''}en ${mes(g.periodo)}</h2><p class="lee">${b ? `${g.observado == null ? 'En ocho de cada diez casos debería quedar' : 'La banda iba'} entre ${num(b[0])} y ${num(b[1])} %.` : ''} ${g.observado == null
      ? o.meses_adelante ? `El dato se conocerá en ${mes(sigue(g.periodo))}.` : `INEGI publica el dato el ${per(g.dato_desde, true).replace(/ de \d{4}$/, '')}.`
      : `<b>El dato fue de ${num(g.observado)} %</b>, ${lugar ? `${lugar} esa banda` : `una diferencia de ${signo(g.observado - f.valor)}`}.`}</p>
    ${renglones(g, '%')}
    <p class="nota">Sellado el ${per(g.sellado.slice(0, 10), true)}${corte ? ` con datos hasta la ${per(corte, true)}` : ''}.${nueva ? ` La ${per(nueva, true)} salió después del corte y no está incluida.` : ''} <a href="${liga(f.archivo)}">Ver el archivo</a> y <a href="${liga(f.corrida)}">la corrida que lo guardó</a>.${g.momento === 'antes' ? ' La encuesta de este mes todavía no sale: se suma cuando se publique.' : ''}</p></div>`;
}

const sigue = p => { const t = +p.slice(0, 4) * 12 + +p.slice(5); return `${Math.floor(t / 12)}-${String(t % 12 + 1).padStart(2, '0')}`; };

/** Lo que dicen las comparaciones, sin llamar ganador a quien pudo acertar por azar. */
function veredicto(o, h) {
  const contra = h.rivales.encuesta ? 'encuesta' : o.regla, c = h.comparaciones.find(y => y.rival === 'promedio' && y.contra === contra);
  if (!c) return 'Todavía no hay con qué compararlo';
  const quien = contra === 'encuesta' ? 'la encuesta de Banxico' : 'la regla simple';
  return `El pronóstico propio ${!c.distinguible ? 'empata con' : c.menor_error === 'promedio' ? 'le gana a' : 'pierde contra'} ${quien}`;
}

const contra = (h, r, k) => {
  const c = h.comparaciones.find(y => y.rival === r && y.contra === k);
  if (!c) return '<td>—</td>';
  const v = Math.round((h.rivales[r].recm / h.rivales[k].recm - 1) * 100);
  return `<td${c.distinguible ? ' class="obs"' : ''}>${v ? signo(v, 0) : '0'} %<small>${c.distinguible ? 'difícil que sea azar' : 'puede ser azar'}</small></td>`;
};

export function laboratorio(m, P, S) {
  m.innerHTML = '<h1>Qué inflación esperan los modelos</h1><p class="nota g17">Cada pronóstico se guarda antes de que salga el dato y ya no se cambia. Después se califica en público, junto a la encuesta de Banxico y a una regla simple.</p><div id="lc"><p class="nota">Cargando pronósticos…</p></div>';
  const caja = $('#lc');
  let R, turno = 0;

  function dibuja() {
    caja.innerHTML = `<section class="junta"><div class="plazos">${R.objetivos.map(o => vigente(o, S.mx_inflacion_q)).join('')}</div>
        ${R.objetivos.some(o => o.sellados.length) ? `<div class="leyenda nota"><span><i class="pto"></i>pronóstico</span><span><i class="b50"></i>banda de 50 %</span><span><i class="b80"></i>banda de 80 %</span><span><i class="dato"></i>dato, cuando ya salió</span></div>` : ''}</section>
      <section><h2 id="lt"></h2><p class="sub" id="lx"></p>
        <div class="barraop">${seg('objetivo', 'Qué se pronostica', R.objetivos.map(o => [o.id, PLAZO[o.meses_adelante] || o.nombre]))}${seg('momento', 'Con qué información', Object.entries(MOMENTO))}</div>
        <h3 id="lh"></h3><div id="ly"></div><div id="lg"></div><p class="nota" id="ln"></p></section>
      <section><h2>Las calificaciones</h2><p class="sub">Todos se miden sobre los mismos meses y con la información que había en cada fecha.</p>
        <div class="barraop"><label class="elige">Periodo <select id="lm"></select></label><a id="ld" download>Descargar el historial en CSV</a></div>
        <div class="scroll" tabindex="0" role="region" aria-label="Calificaciones"><table class="califica"><thead><tr><th class="name">Quién pronostica</th><th>Error, puntos</th><th>Sesgo, puntos</th><th>Aciertos de su banda de 80 %</th><th>Error frente a la regla simple</th><th class="ce">Error frente a la encuesta</th></tr></thead><tbody id="lq"></tbody></table></div>
        <p class="nota">Error es la raíz del error cuadrático medio: castiga más las fallas grandes. El sesgo es positivo si la inflación salió, en promedio, más alta que lo pronosticado. Una buena banda de 80 % acierta 80 de cada cien veces.</p></section>
      <section id="ls"></section>
      <section class="modelos"><h2>Los modelos, uno por uno</h2><p class="sub">Todos se vuelven a estimar en cada fecha, con los diez años anteriores. Sus ajustes se fijaron antes de ver cuál acertaba más.</p>
        <div class="plazos">${FICHAS.map(([n, ...l]) => `<div class="card"><h3>${n}</h3><dl>${['Qué hace', 'Datos', 'Cómo le va', 'Cuándo no'].map((t, i) => `<div><dt>${t}</dt><dd>${l[i]}</dd></div>`).join('')}</dl></div>`).join('')}</div></section>
      <section class="tres"><div><h3>Qué mide</h3><p>El pronóstico propio es el promedio simple de los modelos: tres para un mes, cinco a 12 meses. La encuesta es la mediana de los especialistas que consulta Banxico. La regla simple es lo mínimo que hay que superar.</p></div>
        <div><h3>Cómo se lee</h3><p>Mira primero la banda y luego el punto. Si dos bandas se enciman casi por completo, los pronósticos dicen lo mismo.</p></div>
        <div><h3>Con qué tener cuidado</h3><p>A 12 meses casi todos regresan a lo normal de los últimos diez años. Ninguno conoce la meta de 3 % de Banxico, y ninguno vio venir el alza de 2022.</p></div>
        <p class="nota">Cálculo propio con el INPC de INEGI y la encuesta de expectativas de Banxico. Las <a href="${liga(R.reglas)}">reglas</a> y la <a href="${liga(R.modelos)}">especificación de los modelos</a> se escribieron antes de ver resultados.</p></section>`;
    sellos();
    compara();
  }

  function sellos() {
    const filas = R.objetivos.flatMap(o => o.sellados.map(g => ({o, g}))).sort((a, b) => b.g.ronda.localeCompare(a.g.ronda) || b.g.sellado.localeCompare(a.g.sellado));
    const v = (g, r) => { const f = g.pronosticos.find(y => r.includes(y.rival)); return f ? num(f.valor) : '—'; };
    $('#ls').innerHTML = `<h2>Lo guardado antes del dato</h2><p class="sub">${filas.length ? 'Estos son los que cuentan: nadie sabía el resultado cuando se guardaron.' : 'Aquí se irá formando la lista de los que se guardaron sin saber el resultado. Todavía no hay ninguno.'}</p>` + (!filas.length ? '' : `
      <div class="scroll tabla alta" tabindex="0" role="region" aria-label="Pronósticos sellados"><table class="califica"><thead><tr><th class="name">Qué se pronosticó</th><th>Propio</th><th>Encuesta</th><th>Regla simple</th><th>Dato</th></tr></thead><tbody>${filas.map(({o, g}) => {
        const f = g.pronosticos.find(y => y.rival === 'promedio') || g.pronosticos[0];
        return `<tr><td class="name"><a href="${liga(f.archivo)}">${mayus(per(g.periodo))}, ${o.meses_adelante === 12 ? 'anual' : 'mensual'}</a><small>${esc(MOMENTO[g.momento] || g.momento)}. Sellado el ${per(g.sellado.slice(0, 10))}.</small></td><td>${v(g, ['promedio'])}</td><td>${v(g, ['encuesta'])}</td><td>${v(g, [o.regla])}</td><td${g.observado == null ? '>pendiente' : ` class="obs">${num(g.observado)}`}</td></tr>`;
      }).join('')}</tbody></table></div>`);
  }

  async function compara() {
    const yo = ++turno, o = R.objetivos.find(y => y.id === elegido.objetivo), hs = o.historial.filter(y => y.momento === elegido.momento && y.n), h = hs.find(y => y.muestra === elegido.muestra) || hs[0];
    caja.querySelectorAll('.seg button').forEach(b => { const [k, v] = Object.entries(b.dataset)[0]; b.setAttribute('aria-pressed', elegido[k] === v); });
    const q = h.rivales, anual = o.meses_adelante === 12, encuesta = !!q.encuesta;
    $('#lt').textContent = veredicto(o, h);
    $('#lx').textContent = `Su error es de ${num(q.promedio.recm)} puntos${encuesta ? `, contra ${num(q.encuesta.recm)} de la encuesta y ${num(q[o.regla].recm)} de la regla simple` : `, contra ${num(q[o.regla].recm)} de la regla simple`}, que es ${REGLA[o.regla]}. Son ${h.n} meses, de ${mes(h.desde)} a ${mes(h.hasta)}.`;
    $('#lm').innerHTML = hs.map(y => `<option value="${y.muestra}"${y === h ? ' selected' : ''}>${esc(y.nombre)}</option>`).join('');
    caja.querySelectorAll('.ce').forEach(c => { c.hidden = !encuesta; });
    const orden = ['promedio', ...Object.keys(q).filter(r => r !== 'promedio')];
    $('#lq').innerHTML = orden.map(r => `<tr><td class="name">${esc(CORTO[r] || o.rivales[r])}${r === 'promedio' ? `<small>promedio de los ${Object.keys(q).filter(k => !['promedio', 'encuesta', o.regla].includes(k)).length} modelos</small>` : ''}</td><td class="obs">${num(q[r].recm, 3)}</td><td>${signo(+q[r].sesgo.toFixed(3), 3)}</td><td>${q[r].cobertura80 == null ? 'sin banda' : `${num(q[r].cobertura80, 0)} de 100`}</td>${contra(h, r, o.regla)}${encuesta ? contra(h, r, 'encuesta') : ''}</tr>`).join('');
    const u = `${URL}/historia?objetivo=${o.id}&momento=${elegido.momento}`;
    $('#ld').href = `${u}&formato=csv`; $('#ld').download = `pronosticos_${o.id}_${elegido.momento}.csv`;
    $('#lh').textContent = anual ? 'Lo que se dijo un año antes y lo que pasó, inflación anual' : o.meses_adelante ? 'Lo que se dijo un mes antes y lo que pasó, inflación de cada mes' : 'Lo que se dijo y lo que pasó, inflación de cada mes';
    const nombres = ['Dato de INEGI', 'Pronóstico propio', ...(encuesta ? ['Encuesta de Banxico'] : [])];
    $('#ly').innerHTML = leyenda(nombres);
    $('#ln').textContent = `La franja es la banda de 80 % del pronóstico propio. Este historial se reconstruyó: cada mes usa solo lo que se sabía entonces${anual ? ', un año antes del dato' : o.meses_adelante ? ', un mes antes del dato' : ''}.`;
    try {
      const filas = (ya(u) || await baja(u)).filas;
      if (yo !== turno || !caja.isConnected) return;
      const de = r => filas.filter(f => f.competidor === r && f.observado != null), p = de('promedio'), base = {unidad: o.unidad, dec: 2, frec: 'M'};
      const linea = (nombre, l, k, color) => ({...base, nombre, corto: nombre, color, datos: l.map(f => [f.periodo, f[k]])});
      grafica($('#lg'), [linea(nombres[0], p, 'observado', 'var(--s1)'), linea(nombres[1], p, 'pronostico', 'var(--s2)'), ...(encuesta ? [linea(nombres[2], de('encuesta'), 'pronostico', 'var(--s3)')] : [])],
        {alto: 320, anios: 10, franja: p.filter(f => f.banda80_baja != null).map(f => [f.periodo, f.banda80_baja, f.banda80_alta]), refs: anual ? [{v: 3, t: 'Meta: 3 %'}] : [{v: 0, t: ''}]});
    } catch { if (yo === turno && caja.isConnected) $('#lg').innerHTML = '<p class="nota">No se pudo cargar el historial.</p>'; }
  }

  m.addEventListener('click', ev => {
    const {objetivo, momento} = ev.target.closest('.seg button')?.dataset || {};
    if (objetivo || momento) { Object.assign(elegido, objetivo ? {objetivo} : {momento}); compara(); }
  });
  m.addEventListener('change', ev => { if (ev.target.id === 'lm') { elegido.muestra = ev.target.value; compara(); } });

  (async () => {
    try { R = ya(URL) || await baja(URL); } catch {
      if (m.isConnected) caja.innerHTML = '<p class="nota">Los pronósticos llegan en cuanto responde el servidor. Si tarda, vuelve a cargar la página en un minuto.</p>';
      return;
    }
    if (m.isConnected) dibuja();
  })();
}
