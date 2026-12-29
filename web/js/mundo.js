// México frente a otras siete economías.
import {$, esc, num, per} from './util.js';
import {grafica, leyenda} from './grafica.js';
import {rango, selector, varias} from './comunes.js';

export function mundo(m, P, S) {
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
