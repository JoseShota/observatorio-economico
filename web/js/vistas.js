// Portada, temas, comparación internacional y datos.
import {$, esc, num, signo, resta, per, pos, fin, prev, suf, liga} from './util.js';
import {grafica, leyenda} from './grafica.js';

export const TEMAS = {
  precios: ['Precios', 'Qué tan rápido suben los precios', 'La inflación decide cuánto compra un salario y hacia dónde se mueve la tasa de Banxico. <a href="#productos">Mira qué productos la mueven</a>.', ['mx_inflacion', 'us_inflacion'], 'Inflación anual, México y Estados Unidos'],
  monetaria: ['Tasas y peso', 'Cuánto cuesta el dinero', 'Banxico fija el precio del dinero a un día. Los bonos y el tipo de cambio dicen si el mercado le cree.', ['mx_tasa_objetivo', 'us_tasa_fed'], 'Tasas de política, Banxico y Reserva Federal'],
  produccion: ['Producción', 'Cuánto produce el país', 'El PIB llega tarde y se revisa. Los indicadores mensuales muestran antes hacia dónde va.', ['mx_consumo', 'mx_inversion'], 'Los dos motores internos: consumo e inversión, cambio anual'],
  empleo: ['Empleo', 'Quién trabaja y cuánto gana', 'En México el desempleo abierto es bajo casi siempre. La señal está en la informalidad, las horas y el salario real.', ['mx_desempleo', 'us_desempleo'], 'Desempleo, México y Estados Unidos'],
  externo: ['Sector externo', 'Qué se vende y a quién', 'Alrededor de cuatro quintas partes de lo que México exporta va a Estados Unidos, así que su ciclo industrial se siente aquí.', ['us_imp_mexico', 'us_imp_china', 'us_imp_canada'], 'De dónde importa Estados Unidos, % del total de bienes'],
  bienestar: ['Bienestar', 'Cómo vive la gente', 'Pobreza, desigualdad e ingreso se miden cada uno o dos años. Sirven para juzgar una década, no un trimestre.']};
const CORTO = {mx_inflacion: 'México', us_inflacion: 'Estados Unidos', mx_tasa_objetivo: 'Banxico', us_tasa_fed: 'Reserva Federal', mx_consumo: 'Consumo privado', mx_inversion: 'Inversión fija', mx_desempleo: 'México', us_desempleo: 'Estados Unidos', us_imp_mexico: 'México', us_imp_china: 'China', us_imp_canada: 'Canadá'};
const REFS = {mx_inflacion: [{v: 3, t: 'Meta: 3 %'}], mx_subyacente: [{v: 3, t: 'Meta: 3 %'}], mx_confianza: [{v: 50, t: '50 = equilibrio'}], mx_adelantado: [{v: 100, t: 'Tendencia'}], mx_igae_indice: [{v: 100, t: 'Promedio de 2018'}]};

export const rango = {v: 10};
try { rango.v = +localStorage.getItem('rango') || 10; } catch { /* sin almacenamiento */ }
const selector = () => `<div class="seg" role="group" aria-label="Años a mostrar">${[[5, '5 años'], [10, '10 años'], [99, 'Todo']].map(([v, t]) => `<button data-r="${v}" aria-pressed="${rango.v === v}">${t}</button>`).join('')}</div>`;
const varias = (S, ids) => ids.filter(i => S[i]).map(i => ({...S[i], corto: CORTO[i]}));
const barras = (partes, dec, tope = Math.max(...partes.map(p => p[1]))) => `<div class="barras">${partes.map(([n, v]) => `<div class="barra"><span>${esc(n)}</span><i style="width:${v / tope * 100}%"></i><b>${num(v, dec)}</b></div>`).join('')}</div>`;

/** Titular escrito a partir de los datos, para que siga siendo cierto cuando cambien. */
function titular(S) {
  const s = S.mx_inflacion_q || S.mx_inflacion, c = S.mx_subyacente_q || S.mx_subyacente, [p, v] = fin(s), a = prev(s)[1], k = fin(c)[1], dentro = x => x >= 2 && x <= 4;
  const verbo = v - a > .3 ? 'saltó a' : v - a > .04 ? 'subió a' : v - a < -.3 ? 'cayó a' : v - a < -.04 ? 'bajó a' : 'se mantuvo en';
  const donde = dentro(v) ? (dentro(a) ? 'y sigue dentro del rango de Banxico' : 'y volvió al rango de Banxico') : (dentro(a) ? 'y salió del rango de Banxico' : 'y sigue fuera del rango de Banxico');
  const fondo = v - k > .5 ? 'así que el empuje viene sobre todo de productos volátiles' : k - v > .5 ? 'así que la presión de fondo es mayor de lo que parece' : 'muy cerca de la general';
  return {fecha: s.publicado, t: `La inflación ${verbo} ${num(v)} % ${donde}`,
    r: `Es la cifra anual de la ${per(p, true)}; la lectura previa fue ${num(a)} %. La subyacente, que quita lo más volátil, está en ${num(k)} %, ${fondo}.`, p, v};
}

function hoy(m, P, S) {
  const T = titular(S), d = P.diarios || {}, N = P.notas || {};
  const cifra = (id, nom, u) => {
    const s = S[id], q = d[id];
    if (!s) return '';
    return `<div class="fig"><span>${nom}</span><em>${q ? `dato del ${per(q.fecha)}` : `${s.resume ? s.resume.replace('del mes', 'de ') : ''}${per(fin(s)[0])}; antes, ${num(prev(s)[1], s.dec)}`}</em><b>${num(q ? q.valor : fin(s)[1], s.dec)}<small> ${u ?? suf(s).trim()}</small></b></div>`;
  };
  const esperado = (s, p) => (N.consenso || []).find(x => x.serie === s.id && x.periodo === p);
  const nuevas = P.series.filter(s => s.publicado && !['mx_igae_indice', 'mx_inflacion_mes'].includes(s.id) && !(s.id === 'mx_inflacion' && S.mx_inflacion_q?.publicado > s.publicado)).sort((a, b) => b.publicado.localeCompare(a.publicado)).slice(0, 9);
  const Z = S.mx_sorpresa, A = N.analisis, vigente = A && S[A.serie] && fin(S[A.serie])[0] === A.periodo;
  m.innerHTML = `<p class="fecha">INEGI, ${per(T.fecha, true)}</p><div class="lead"><div><h1>${T.t}</h1><p class="txt">${T.r}</p><div id="g0"></div>
    <p class="nota">Inflación general anual, dato mensual. La franja es el rango de Banxico, de 2 a 4 %. El punto naranja es la quincena más reciente.</p></div>
    <div>${cifra('mx_tasa_objetivo', 'Tasa de Banxico')}${cifra('usdmxn', 'Pesos por dólar', 'MXN')}${cifra('mx_igae', 'Actividad económica')}${cifra('mx_consumo', 'Consumo privado')}${cifra('mx_inversion', 'Inversión fija')}${cifra('mx_desempleo', 'Desocupación')}${cifra('mx_informalidad', 'Informalidad')}${cifra('us_tasa_fed', 'Tasa de la Fed, tope')}${cifra('petroleo_wti', 'Petróleo WTI', 'USD')}</div></div>
    <p class="invita"><a href="#leer">Aprende a leer estas cifras en cinco preguntas</a></p>
    <section><div class="lead"><div><h2>Lo más nuevo de INEGI</h2><p class="sub">Una noticia mueve al mercado por la sorpresa, no por el nivel.</p>
      <div class="scroll"><table><thead><tr><th class="name">Indicador</th><th>Antes</th><th>Ahora</th><th>Cambio</th></tr></thead><tbody>${nuevas.map(s => {
        const [p, v] = fin(s), a = prev(s)[1], x = esperado(s, p);
        return `<tr><td class="name">${esc(s.nombre.replace(', México', ''))}<small>${per(p)}, ${esc(s.unidad)}. Publicado el ${per(s.publicado)}.${x ? ` Se esperaba ${num(x.esperado)}: sorpresa de ${signo(resta(v, x.esperado))}.` : ''}${s.id === 'mx_inflacion' && Z && fin(Z)[0] === p ? ` En el mes, ${signo(fin(Z)[1])} pp contra lo que esperaban los especialistas.` : ''}</small></td><td>${num(a, s.dec)}</td><td class="obs">${num(v, s.dec)}</td><td>${signo(resta(v, a, s.dec), s.dec)}</td></tr>`;
      }).join('')}</tbody></table></div>${(N.consenso || []).some(x => nuevas.some(s => s.id === x.serie && fin(s)[0] === x.periodo)) ? `<p class="nota">Lo esperado: ${[...new Set(N.consenso.map(x => x.fuente))].map(esc).join('; ')}.</p>` : ''}</div>
      <div><h2>Lo que viene</h2><p class="sub">Calendarios oficiales de INEGI, Banxico y la Reserva Federal.</p>${(P.calendario || []).map(c => `<div class="fecha-c"><b>${per(c.fecha).replace(/ \d{4}$/, '')}</b><span>${c.nombres.map(esc).join(', ')}</span></div>`).join('')}</div></div></section>
    ${vigente ? `<section><h2>${esc(A.titulo)}</h2><p class="sub">${esc(A.nota)}</p>${barras(A.partes, 2)}</section>
    <section class="tres">${A.lecturas.map(l => `<div><h3>${esc(l.titulo)}</h3><p>${esc(l.texto)}</p></div>`).join('')}<p class="nota">Análisis escrito el ${per(A.fecha, true)}.</p></section>` : ''}`;
  const x = pos(T.p), tarde = x > pos(fin(S.mx_inflacion)[0]);
  grafica($('#g0'), [S.mx_inflacion], {alto: 330, anios: 8, banda: [2, 4], refs: REFS.mx_inflacion, marca: tarde ? {x, v: T.v, t: `${per(T.p).replace(/ \d{4}$/, '')}: ${num(T.v)}`} : null});
}

function mundo(m, P, S) {
  const c = (o, d = 1) => o ? `${num(o.valor, d)}<small>${per(o.periodo.slice(0, 7))}<br>${esc(o.fuente)}</small>` : '<small>sin dato</small>';
  m.innerHTML = `<h1>México y el mundo</h1><p class="nota g17">Cada cifra lleva su periodo y su fuente, porque los países no publican al mismo tiempo.</p>
    <div class="scroll arriba"><table><thead><tr><th class="name">País</th><th>Inflación anual, %</th><th>Tasa de política, %</th><th>Desempleo, %</th><th>Producción industrial, % anual</th></tr></thead><tbody>${P.comparacion.map(r => `<tr><td class="name">${esc(r.pais)}</td><td>${c(r.inflacion)}</td><td>${c(r.tasa, 2)}</td><td>${c(r.desempleo)}</td><td>${c(r.industria)}</td></tr>`).join('')}</tbody></table></div>
    <p class="nota">Primero se consulta al organismo de cada país. Japón, Corea y China se leen de la OCDE y el BIS porque sus oficinas piden registro o no ofrecen una API abierta. Para Estados Unidos se muestra el tope del rango de la Fed.</p>
    <section><h2>Por qué estos países</h2><div class="dos arriba"><p><b>Estados Unidos</b> fija la demanda de exportaciones, el costo del dinero en dólares y buena parte de las remesas. <b>Canadá</b> comparte el tratado comercial.</p><p><b>China</b> compite con México en el mercado estadounidense y le vende insumos. <b>Brasil</b> es la comparación natural en tasas y flujos hacia América Latina. La <b>zona euro</b>, <b>Japón</b> y <b>Corea</b> invierten en plantas aquí.</p></div></section>
    <section><h2>México, China y Canadá en las compras de Estados Unidos</h2><p class="sub">Parte de las importaciones de bienes, suma de 12 meses.</p>${selector()}${leyenda(['México', 'China', 'Canadá'])}<div id="g1"></div></section>
    <section><h2>El premio por invertir en pesos</h2><p class="sub">Tasa de Banxico menos tasa de la Fed, en puntos porcentuales.</p><div id="g2"></div></section>`;
  grafica($('#g1'), varias(S, ['us_imp_mexico', 'us_imp_china', 'us_imp_canada']), {alto: 300, anios: rango.v});
  if (S.dif_tasas) grafica($('#g2'), [S.dif_tasas], {alto: 240, anios: rango.v});
}

const elegido = {ind: 'informalidad', clave: null}; // se conserva cuando la página se renueva sola

function estados(m, P) {
  const E = P.estados;
  if (!E) { m.innerHTML = '<h1>Por estado</h1><p class="nota g17">Los datos por estado llegan en cuanto responde el servidor.</p>'; return; }
  const n = E.periodos.length - 1, q = E.periodos[n], antes = E.periodos.indexOf(`${q.slice(0, 4) - 1}${q.slice(4)}`), [pais, ...filas] = E.filas;
  m.innerHTML = `<h1>Un país, 32 mercados de trabajo</h1><p class="nota g17">La tasa nacional esconde diferencias enormes. Elige un indicador y un estado para verlo contra el país.</p>
    <div class="barraop"><div class="seg" role="group" aria-label="Indicador">${E.indicadores.map(i => `<button data-ind="${i.id}">${esc(i.nombre)}</button>`).join('')}</div>
      <label class="elige">Estado <select>${[...filas].sort((a, b) => a.nombre.localeCompare(b.nombre, 'es')).map(f => `<option value="${f.clave}">${esc(f.nombre)}</option>`).join('')}</select></label></div>
    <div class="est"><div class="fijo"><h2 id="et"></h2><p class="sub" id="er"></p><div id="el"></div><div id="eg"></div><div id="en"></div><dl id="ed"></dl>
      <div class="pie"><span>Calculado aquí con <a href="${liga(E.url)}">${esc(E.fuente)}</a></span><a href="api/estados?formato=csv" download="estados.csv">Descargar CSV</a></div></div>
    <div><h2>Los 32 estados, de mayor a menor</h2><p class="sub" id="es"></p><div class="rank" id="ek"></div></div></div>`;
  const pinta = () => {
    const I = E.indicadores.find(i => i.id === elegido.ind), v = f => f[I.id][n], orden = [...filas].sort((a, b) => v(b) - v(a)), tope = v(orden[0]);
    const f = filas.find(x => x.clave === elegido.clave) || orden[0], dif = x => antes < 0 ? null : x[I.id][n] - x[I.id][antes], brecha = v(f) - v(pais);
    const serie = x => ({nombre: `${I.nombre}, ${x.nombre}`, corto: x.nombre, unidad: I.unidad, dec: I.dec, frec: 'T', datos: E.periodos.map((p, i) => [p, x[I.id][i]])});
    m.querySelectorAll('[data-ind]').forEach(b => b.setAttribute('aria-pressed', b.dataset.ind === I.id));
    $('select', m).value = f.clave;
    $('#et').textContent = `${f.nombre}: ${num(v(f), I.dec)} %`;
    $('#er').textContent = `${I.nombre}, ${per(q, true)}, ${I.unidad}. ${Math.abs(brecha) < .05 ? 'Igual que la tasa nacional' : `${num(Math.abs(brecha), 1)} puntos ${brecha > 0 ? 'arriba' : 'abajo'} de la tasa nacional`}, que es de ${num(v(pais), I.dec)} %.${antes < 0 ? '' : ` Hace un año, en el estado: ${num(f[I.id][antes], I.dec)} %.`}`;
    $('#el').innerHTML = leyenda([f.nombre, 'Nacional']);
    grafica($('#eg'), [serie(f), serie(pais)], {alto: 270});
    $('#en').innerHTML = E.notas.filter(x => x.clave === f.clave).map(x => `<p class="aviso">Aviso de INEGI: ${esc(x.texto)} <a href="${liga(x.url)}">Ver boletín</a></p>`).join('');
    $('#ed').innerHTML = [['Mide', I.mide], ['Se lee', I.lee], ['Cuidado', I.ojo]].map(([a, b]) => `<div><dt>${a}</dt><dd>${esc(b)}</dd></div>`).join('');
    $('#es').innerHTML = `La línea <i class="nal"></i> marca la tasa nacional.${antes < 0 ? '' : ` La última columna es el cambio contra el ${per(E.periodos[antes], true)}, en puntos.`}`;
    $('#ek').innerHTML = orden.map(x => `<button data-e="${x.clave}" aria-pressed="${x === f}"><span>${esc(x.nombre)}</span><span class="riel"><i style="width:${v(x) / tope * 100}%"></i><u style="left:${v(pais) / tope * 100}%"></u></span><b>${num(v(x), I.dec)}</b><small>${dif(x) == null ? '' : signo(+dif(x).toFixed(1), 1)}</small></button>`).join('');
  };
  m.addEventListener('click', ev => {
    const i = ev.target.closest('[data-ind]'), e = ev.target.closest('[data-e]');
    if (i) elegido.ind = i.dataset.ind;
    if (e) elegido.clave = e.dataset.e;
    if (i || e) pinta();
    if (e) $(`[data-e="${elegido.clave}"]`, m).focus({preventScroll: true});
  });
  $('select', m).addEventListener('change', ev => { elegido.clave = ev.target.value; pinta(); });
  pinta();
}

const FUENTES = {
  inegi: ['INEGI, series abiertas', 'Precios, inflación por producto, IGAE, PIB, industria, inversión, consumo, empleo, balanza y calendario'], inegi_microdatos: ['INEGI, microdatos', 'ENOE y ENIGH: informalidad, subocupación, participación, datos por estado, Gini y deciles'],
  banxico: ['Banco de México, SIE', 'Tasa objetivo, tipo de cambio FIX, Cetes, reservas, remesas y encuesta de expectativas'], banxico_anuncios: ['Banco de México, anuncios', 'Decisiones de política monetaria y su votación'], bls: ['EUA, Oficina de Estadísticas Laborales', 'Inflación, desempleo y nómina'], bea: ['EUA, Oficina de Análisis Económico', 'PIB'],
  ny_fed: ['Reserva Federal de Nueva York', 'Tasa de la Fed'], tesoro: ['EUA, Departamento del Tesoro', 'Rendimiento diario del bono a 10 años'], census: ['EUA, Oficina del Censo', 'Importaciones por país de origen'], eia: ['EUA, Administración de Información Energética', 'Petróleo'],
  bce: ['Banco Central Europeo', 'Tasa e inflación de la zona euro; tipo de cambio de respaldo'], eurostat: ['Eurostat', 'Desempleo de la zona euro'], banco_canada: ['Banco de Canadá', 'Tasa de política'], statcan: ['Statistics Canada', 'Inflación y desempleo'], banco_brasil: ['Banco Central de Brasil', 'Tasa, inflación y desempleo'],
  ocde: ['OCDE', 'Comparación entre países y respaldo'], bis: ['Banco de Pagos Internacionales', 'Tasas de bancos centrales y respaldo de Banxico'], banco_mundial: ['Banco Mundial', 'Pobreza, ingreso por habitante, remesas y esperanza de vida']};

function datos(m, P, S, vivo) {
  const F = P.estado.fuentes || {}, est = k => {
    const f = F[k];
    if (!f) return 'Sin consultar';
    if (f.ok) return `Conectada<small>${new Date(f.consultado * 1000).toLocaleString('es-MX', {day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit'})}</small>`;
    return /^falta/.test(f.error || '') ? 'Lista, falta la clave' : /límite/.test(f.error || '') ? 'Límite diario agotado, usa respaldo' : `Con falla<small>${esc(f.error)}</small>`;
  };
  const dir = P.series.filter(s => s.directa === true).length, calc = P.series.filter(s => s.directa == null).length;
  m.innerHTML = `<h1>Datos y conexiones</h1><section class="junta"><h2>Fuentes</h2><p class="sub">${dir} de ${P.series.length} series llegan directo del organismo que las produce y ${calc} se calculan aquí. Las demás son el mismo dato oficial leído por medio de otro organismo.</p><div class="scroll"><table class="izq"><thead><tr><th class="name">Fuente</th><th>Qué aporta</th><th>Estado</th></tr></thead><tbody>${Object.entries(FUENTES).map(([k, [n, q]]) => `<tr><td class="name">${n}</td><td>${q}</td><td>${est(k)}</td></tr>`).join('')}</tbody></table></div>
    ${P.pendientes?.length ? `<p class="nota">Esperan una clave o que se renueve el límite de consultas: ${P.pendientes.map(p => `${esc(p.nombre)} (${esc(p.fuente)})`).join(', ')}.</p>` : ''}</section>
    <section><h2>Qué cambió</h2><p class="sub">Las estadísticas se revisan. Aquí queda anotado qué cifra es nueva y cuál corrigió su fuente, desde el 26 de diciembre de 2026.</p>${P.revisiones?.length ? `<div class="scroll tabla alta"><table><thead><tr><th class="name">Serie</th><th>Periodo</th><th>Antes</th><th>Ahora</th><th>Detectado</th></tr></thead><tbody>${P.revisiones.map(r => `<tr><td class="name">${esc(S[r.serie]?.nombre || r.serie)}</td><td>${per(r.periodo)}</td><td>${r.antes == null ? 'nuevo' : num(r.antes, S[r.serie]?.dec)}</td><td class="obs">${num(r.ahora, S[r.serie]?.dec)}</td><td>${per(r.capturado)}</td></tr>`).join('')}</tbody></table></div>` : '<p>Todavía no hay cambios anotados. El registro se actualiza cada día.</p>'}</section>
    <section><h2>Para modelos de lenguaje y programas</h2><p class="sub">${vivo ? 'Todo lo que ves aquí también se puede consultar sin la página.' : 'Direcciones del servidor. Esta vista es una copia y no las atiende.'}</p><div class="dos"><p><b>Conector MCP:</b> <code>/mcp</code><br>Herramientas: <code>carta</code> <code>panorama</code> <code>catalogo</code> <code>serie</code> <code>estados</code> <code>productos</code> <code>pronosticos</code> <code>revisiones</code></p><p><b>API:</b> <code>/api/series/mx_inflacion?desde=2020-01&amp;formato=csv</code> <code>/api/canasta/jitomate</code> <code>/api/pronosticos</code><br>Documentación en <code>/docs</code> y resumen en <code>/llms.txt</code></p></div></section>
    <section><h2>Catálogo</h2><p class="sub">${P.series.length} series.</p><div class="scroll"><table><thead><tr><th class="name">Serie</th><th>Origen</th><th>Desde</th><th>Hasta</th><th></th></tr></thead><tbody>${P.series.map(s => `<tr><td class="name">${esc(s.nombre)}<small>${s.id}</small></td><td><small>${esc(s.fuente)}<br>${esc(s.clave)}</small></td><td>${per(s.datos[0][0])}</td><td>${per(fin(s)[0])}</td><td><button class="btn" data-csv="${s.id}">Copiar CSV</button></td></tr>`).join('')}</tbody></table></div></section>`;
}

function tema(id) {
  const [, tit, idea, par, tpar] = TEMAS[id];
  return (m, P, S) => {
    const X = id === 'monetaria' && P.expectativas;
    const L = P.series.filter(s => s.tema === id), D = id === 'bienestar' && P.deciles, V = D?.valores;
    m.innerHTML = `<h1>${tit}</h1><p class="nota g17">${idea}</p>${par ? `<div class="barraop">${selector()}</div><h3 class="arriba">${tpar}</h3>${leyenda(par.map(p => CORTO[p]))}<div id="gp"></div>` : ''}
      ${X ? `<section><h2>Qué esperan los especialistas</h2><p class="sub">Medianas de la encuesta de Banxico, ${per(X.fecha, true)}.</p><div class="lead"><div>${leyenda(['Tasa de Banxico', 'Tasa esperada al cierre de cada trimestre'])}<div id="gx"></div></div><div>${X.filas.map(f => `<div class="fig una"><span>${esc(f.nombre)}</span><b>${num(f.valor)}<small>${f.unidad}</small></b></div>`).join('')}</div></div></section>` : ''}
      ${D ? `<section class="junta"><h2>Un hogar del decil más rico recibe ${num(V[9] / V[0], 0)} veces lo que uno del más pobre</h2><p class="sub">Ingreso corriente promedio por hogar en ${esc(D.anio)}, miles de pesos por trimestre. Calculado con los microdatos de la ENIGH.</p>${barras(V.map((v, i) => [i ? i === 9 ? '10, más rico' : i + 1 : '1, más pobre', v / 1000]), 1)}</section>` : ''}
      <section><div class="dos">${L.map(s => `<article class="card" id="s-${s.id}"><div class="cab"><div><h3>${esc(s.nombre)}</h3><span class="uni">${esc(s.unidad)}, ${per(fin(s)[0])}${s.clase ? `. ${esc(s.clase)}` : ''}</span></div><span class="val">${num(fin(s)[1], s.dec)}${suf(s)}</span></div>
        <div data-g="${s.id}"></div><dl><div><dt>Mide</dt><dd>${esc(s.mide)}</dd></div><div><dt>Se lee</dt><dd>${esc(s.lee)}</dd></div><div><dt>Cuidado</dt><dd>${esc(s.ojo)}</dd></div></dl>
        ${s.avisos.length ? `<p class="aviso">Aviso de datos: ${esc(s.avisos.join('; '))}.</p>` : ''}
        <div class="pie"><span>${s.directa ? 'Directo de ' : s.directa === false ? 'Por medio de ' : ''}<a href="${liga(s.url)}">${esc(s.fuente)}</a></span><button class="btn" data-csv="${s.id}">Copiar CSV</button><details data-t="${s.id}"><summary>Ver tabla</summary><div class="tabla"></div></details></div></article>`).join('')}</div></section>`;
    if (par) grafica($('#gp'), varias(S, par), {alto: 300, anios: rango.v});
    if (X) grafica($('#gx'), [{...S.mx_tasa_objetivo, corto: 'observada'}, {...S.mx_tasa_objetivo, nombre: 'Tasa esperada', corto: 'esperada', frec: 'T', datos: X.tasa}], {alto: 280, desde: pos(X.fecha) - 4});
    for (const s of L) grafica($(`[data-g="${s.id}"]`, m), [s], {anios: s.frec === 'Q' ? 99 : rango.v, refs: REFS[s.id] || (s.datos.some(o => o[1] < 0) ? [{v: 0, t: ''}] : [])});
  };
}

export const VISTAS = {hoy, estados, mundo, datos, ...Object.fromEntries(Object.keys(TEMAS).map(k => [k, tema(k)]))};
