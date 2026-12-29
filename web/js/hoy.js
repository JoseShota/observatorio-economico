// La portada.
import {$, esc, num, signo, resta, per, pos, fin, prev, suf} from './util.js';
import {grafica} from './grafica.js';
import {REFS, barras} from './comunes.js';

/** Titular escrito a partir de los datos, para que siga siendo cierto cuando cambien. */
function titular(S) {
  const s = S.mx_inflacion_q || S.mx_inflacion, c = S.mx_subyacente_q || S.mx_subyacente, [p, v] = fin(s), a = prev(s)[1], k = fin(c)[1], dentro = x => x >= 2 && x <= 4;
  const verbo = v - a > .3 ? 'saltó a' : v - a > .04 ? 'subió a' : v - a < -.3 ? 'cayó a' : v - a < -.04 ? 'bajó a' : 'se mantuvo en';
  const donde = dentro(v) ? (dentro(a) ? 'y sigue dentro del rango de Banxico' : 'y volvió al rango de Banxico') : (dentro(a) ? 'y salió del rango de Banxico' : 'y sigue fuera del rango de Banxico');
  const fondo = v - k > .5 ? 'así que el empuje viene sobre todo de productos volátiles' : k - v > .5 ? 'así que la presión de fondo es mayor de lo que parece' : 'muy cerca de la general';
  return {fecha: s.publicado, t: `La inflación ${verbo} ${num(v)} % ${donde}`,
    r: `Es la cifra anual de la ${per(p, true)}; la lectura previa fue ${num(a)} %. La subyacente, que quita lo más volátil, está en ${num(k)} %, ${fondo}.`, p, v};
}

export function hoy(m, P, S) {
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
