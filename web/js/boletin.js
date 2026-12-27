// Boletín mensual. El servidor entrega cada edición ya escrita y escapada (app/boletin.py); aquí se dibujan sus gráficas y el archivo.
import {$, esc, per} from './util.js';
import {grafica, leyenda} from './grafica.js';

const ruta = location.pathname.match(/^\/boletin(?:\/(\d{4}-\d{2}))?\/?$/);
export const enRuta = () => !!ruta;

// En /boletin/2026-12 la edición ya viene en la página: se guarda antes de que la vista la reemplace.
const escrita = $('[data-edicion]'), textos = new Map(escrita ? [[escrita.dataset.edicion, escrita.innerHTML]] : []);
let archivo = null, id = ruta?.[1] || escrita?.dataset.edicion;
const baja = async u => { const r = await fetch(u); if (!r.ok) throw Error(r.status); return r.json(); };

const lista = () => archivo.map(e => `<p>${e.edicion === id ? `<b>${esc(per(e.edicion, true))}</b>` : `<a href="/boletin/${esc(e.edicion)}">${esc(per(e.edicion, true))}</a>`}: ${esc(e.titulo)}</p>`).join('');

function muestra(m) {
  m.innerHTML = `<article>${textos.get(id)}</article>
    <section><h2>Archivo</h2><div class="archivo"><div id="archivo">${archivo ? lista() : ''}</div><a href="/boletin.xml">Suscribirse por RSS</a></div>
    <p class="nota">Una edición publicada no se cambia. Si una fuente corrige después una cifra, aquí se avisa. <a href="/boletin/${esc(id)}">Enlace permanente a esta edición</a>.</p></section>`;
  m.querySelectorAll('[data-grafica]').forEach(caja => {
    const {series, corto, refs} = JSON.parse(caja.textContent);
    caja.innerHTML = `${corto.length > 1 ? leyenda(corto) : ''}<div></div>`;
    grafica(caja.lastElementChild, series, {alto: 300, refs});
  });
  let origen;
  m.addEventListener('click', ev => {
    const c = ev.target.closest('.cifra');
    if (ev.target.closest('.lig')) origen.scrollIntoView({block: 'center'});
    if (!c) return;
    ev.preventDefault();
    const fila = $(c.hash, m);
    $('.vista', m)?.classList.remove('vista');
    $('.lig', m)?.remove();
    $('#cifras', m).open = true;
    fila.classList.add('vista');
    fila.lastElementChild.insertAdjacentHTML('beforeend', '<button class="lig">Volver al texto</button>');
    origen = c;
    fila.scrollIntoView({block: 'center'});
  });
}

export async function boletin(m) {
  const escritaYa = id && textos.has(id);
  if (escritaYa) muestra(m); // sin esperar a la red: al renovarse los datos la página conserva su lugar
  if (escritaYa && archivo) return;
  try {
    archivo ||= await baja('api/boletin');
    id ||= archivo[0].edicion;
    if (!textos.has(id)) textos.set(id, (await baja(`api/boletin/${id}`)).html);
    if (!m.isConnected) return;
    if (escritaYa) $('#archivo', m).innerHTML = lista(); else muestra(m);
  } catch { if (m.isConnected && !escritaYa) m.innerHTML = '<h1>Boletín</h1><p class="nota g17">No se pudo cargar la edición. Vuelve a intentarlo en un minuto.</p>'; }
}
