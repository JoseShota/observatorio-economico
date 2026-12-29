// Las seis páginas de tema.
import {$, esc, num, per, pos, fin, suf, liga} from './util.js';
import {grafica, leyenda} from './grafica.js';
import {CORTO, REFS, rango, selector, varias, barras} from './comunes.js';

export const TEMAS = {
  precios: ['Precios', 'Qué tan rápido suben los precios', 'La inflación decide cuánto compra un salario y hacia dónde se mueve la tasa de Banxico. <a href="/productos">Mira qué productos la mueven</a>.', ['mx_inflacion', 'us_inflacion'], 'Inflación anual, México y Estados Unidos'],
  monetaria: ['Tasas y peso', 'Cuánto cuesta el dinero', 'Banxico fija el precio del dinero a un día. Los bonos y el tipo de cambio dicen si el mercado le cree.', ['mx_tasa_objetivo', 'us_tasa_fed'], 'Tasas de política, Banxico y Reserva Federal'],
  produccion: ['Producción', 'Cuánto produce el país', 'El PIB llega tarde y se revisa. Los indicadores mensuales muestran antes hacia dónde va.', ['mx_consumo', 'mx_inversion'], 'Los dos motores internos: consumo e inversión, cambio anual'],
  empleo: ['Empleo', 'Quién trabaja y cuánto gana', 'En México el desempleo abierto es bajo casi siempre. La señal está en la informalidad, las horas y el salario real.', ['mx_desempleo', 'us_desempleo'], 'Desempleo, México y Estados Unidos'],
  externo: ['Sector externo', 'Qué se vende y a quién', 'Alrededor de cuatro quintas partes de lo que México exporta va a Estados Unidos, así que su ciclo industrial se siente aquí.', ['us_imp_mexico', 'us_imp_china', 'us_imp_canada'], 'De dónde importa Estados Unidos, % del total de bienes'],
  bienestar: ['Bienestar', 'Cómo vive la gente', 'Pobreza, desigualdad e ingreso se miden cada uno o dos años. Sirven para juzgar una década, no un trimestre.']};

export function tema(id) {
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
