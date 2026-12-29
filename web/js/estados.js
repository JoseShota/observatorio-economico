// Desocupación e informalidad por entidad.
import {$, esc, num, signo, per, liga} from './util.js';
import {grafica, leyenda} from './grafica.js';

const elegido = {ind: 'informalidad', clave: null}; // se conserva cuando la página se renueva sola

export function estados(m, P) {
  const E = P.estados;
  if (!E) { m.innerHTML = '<h1>Por estado</h1><p class="nota g17">Los datos por estado llegan en cuanto responde el servidor.</p>'; return; }
  const n = E.periodos.length - 1, q = E.periodos[n], antes = E.periodos.indexOf(`${q.slice(0, 4) - 1}${q.slice(4)}`), [pais, ...filas] = E.filas;
  m.innerHTML = `<h1>Un país, 32 mercados de trabajo</h1><p class="nota g17">La tasa nacional esconde diferencias enormes. Elige un indicador y un estado para verlo contra el país.</p>
    <div class="barraop"><div class="seg" role="group" aria-label="Indicador">${E.indicadores.map(i => `<button data-ind="${i.id}">${esc(i.nombre)}</button>`).join('')}</div>
      <label class="elige">Estado <select>${[...filas].sort((a, b) => a.nombre.localeCompare(b.nombre, 'es')).map(f => `<option value="${f.clave}">${esc(f.nombre)}</option>`).join('')}</select></label></div>
    <div class="est"><div class="fijo"><h2 id="et"></h2><p class="sub" id="er"></p><div id="el"></div><div id="eg"></div><div id="en"></div><dl id="ed"></dl>
      <div class="pie"><span>Calculado aquí con <a href="${liga(E.url)}">${esc(E.fuente)}</a></span><a href="/api/estados?formato=csv" download="estados.csv">Descargar CSV</a></div></div>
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
