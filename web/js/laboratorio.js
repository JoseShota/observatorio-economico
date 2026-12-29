// Pronósticos: qué plazo y qué momento se ven, qué meses se califican y la gráfica de diez años. Todo lo demás sale escrito de app/pronosticos_html.py.
import {$, baja} from './util.js';
import {grafica, leyenda} from './grafica.js';

const m = $('#historial'), elegido = {objetivo: 'inflacion_mes', momento: 'encuesta'};

m.addEventListener('click', ev => {
  const b = ev.target.closest('.seg button');
  if (!b) return;
  Object.assign(elegido, b.dataset);
  m.querySelectorAll('.seg button').forEach(x => x.setAttribute('aria-pressed', Object.entries(x.dataset).every(([k, v]) => elegido[k] === v)));
  const abierto = !!$('.caso:not([hidden]) .todo[open]', m);
  m.querySelectorAll('.caso').forEach(c => { c.hidden = c.dataset.objetivo !== elegido.objetivo || c.dataset.momento !== elegido.momento; });
  $('.caso:not([hidden]) .todo', m).open = abierto; // si ya estaba viendo el detalle, sigue en el detalle
});
m.addEventListener('change', ev => ev.target.closest('.todo').querySelectorAll('.califica').forEach(t => { t.hidden = t.dataset.muestra !== ev.target.value; }));
m.addEventListener('toggle', ev => { if (ev.target.matches('.todo') && ev.target.open && !ev.target.dataset.lista) larga(ev.target); }, true);

/** El dato, el pronóstico propio con su banda y la encuesta, mes por mes. */
async function larga(d) {
  const caja = $('.linea-larga', d), {ruta, unidad, meta} = d.dataset;
  d.dataset.lista = 1;
  try {
    const {filas} = await baja(ruta), de = r => filas.filter(f => f.competidor === r && f.observado != null), p = de('promedio'), e = de('encuesta');
    const linea = (nombre, l, k) => ({nombre, corto: nombre, unidad, dec: 2, frec: 'M', datos: l.map(f => [f.periodo, f[k]])});
    const series = [linea('Dato de INEGI', p, 'observado'), linea('Observatorio', p, 'pronostico'), ...(e.length ? [linea('Encuesta de Banxico', e, 'pronostico')] : [])];
    caja.innerHTML = `${leyenda(series.map(s => s.nombre))}<div></div><p class="ayuda">La franja es nuestra banda de 80 %.</p>`;
    grafica(caja.children[1], series, {alto: 320, anios: 10, franja: p.filter(f => f.banda80_baja != null).map(f => [f.periodo, f.banda80_baja, f.banda80_alta]), refs: +meta ? [{v: 3, t: 'Meta: 3 %'}] : [{v: 0, t: ''}]});
  } catch {
    delete d.dataset.lista;
    caja.innerHTML = '<p class="ayuda">No se pudo cargar la gráfica. Los datos están en el archivo de abajo.</p>';
  }
}
