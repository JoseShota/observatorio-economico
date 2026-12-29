// La tabla de los 292 productos: filtra por nombre o por grupo y ordena por columna. Las cifras y el resto de la página salen escritas del servidor (app/productos_html.py).
import {$, num} from './util.js';
import './elige.js';

const main = $('#main'), filtro = {texto: '', grupo: '', orden: 0, sube: false}; // `orden`: -1 es el nombre; 0 a 3, los puntos, el cambio, el peso y la parte
const llano = t => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
let filas, entera;

function aplica() {
  const {texto, grupo, orden, sube} = filtro, q = llano(texto.trim()), sg = sube ? 1 : -1, cuerpo = $('#todos tbody');
  const l = filas.filter(f => (!grupo || f.grupo === grupo) && (!q || f.llano.includes(q))).sort((a, b) => sg * (orden < 0 ? a.nombre.localeCompare(b.nombre, 'es') : a.v[orden] - b.v[orden]));
  cuerpo.replaceChildren(...l.map(f => f.tr));
  $('#todos').querySelectorAll('thead th').forEach((th, i) => i - 1 === orden ? th.setAttribute('aria-sort', sube ? 'ascending' : 'descending') : th.removeAttribute('aria-sort'));
  const s = l.reduce((a, f) => a + f.v[0], 0), uno = l.length === 1, d = Math.abs(s) < .1 ? 3 : 2;
  $('#suma').textContent = !l.length ? 'Ningún producto coincide. Prueba con otra palabra o con todos los grupos.' : l.length === filas.length ? entera
    : `${uno ? 'Este producto' : `Estos ${l.length} productos`} ${s < 0 ? uno ? 'resta' : 'restan' : uno ? 'aporta' : 'aportan'} ${num(Math.abs(s), d)} puntos a la inflación general, que fue de ${num(+$('#suma').dataset.inflacion)} %.`;
}

function prepara() { // también cada vez que se elige otro periodo u otra canasta: lo que se había filtrado se queda
  filas = [...$('#todos').querySelectorAll('tbody tr')].map(tr => { const nombre = $('a', tr).textContent; return {tr, nombre, llano: llano(nombre), grupo: tr.dataset.g, v: tr.dataset.v.split(',').map(Number)}; });
  entera = $('#suma').textContent;
  $('#todos').querySelectorAll('thead th').forEach((th, i) => { th.innerHTML = `<button data-o="${i - 1}">${th.textContent}</button>`; });
  $('#filtros').hidden = false;
  $('#filtra').value = filtro.texto;
  $('#grupo').value = filtro.grupo;
  if ($('#grupo').selectedIndex < 0) $('#grupo').value = filtro.grupo = '';
  if (filtro.orden > $('#todos').querySelectorAll('thead th').length - 2) filtro.orden = 0;
  aplica();
}

main.addEventListener('input', ev => { if (ev.target.id === 'filtra') { filtro.texto = ev.target.value; aplica(); } });
main.addEventListener('change', ev => { if (ev.target.id === 'grupo') { filtro.grupo = ev.target.value; aplica(); } });
main.addEventListener('click', ev => {
  const b = ev.target.closest('[data-o]');
  if (!b) return;
  const o = +b.dataset.o;
  filtro.sube = filtro.orden === o ? !filtro.sube : o < 0;
  filtro.orden = o;
  aplica();
});
main.addEventListener('cambio', prepara);
prepara();
