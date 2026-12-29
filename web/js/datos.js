// El buscador de series y el botón que copia la dirección del conector. La lista ya viene escrita del servidor.
import {$} from './util.js';

const caja = $('.buscador'), campo = $('input', caja), temas = [...document.querySelectorAll('[data-tema]')], cuantas = $('#cuantas'), deInicio = cuantas.textContent;
const llano = t => t.toLowerCase().normalize('NFD').replace(/\p{M}/gu, '').trim();

function filtra() {
  const palabras = llano(campo.value).split(/\s+/).filter(Boolean);
  let n = 0;
  for (const tema of temas) {
    let aqui = 0;
    for (const fila of tema.querySelectorAll('[data-busca]')) {
      fila.hidden = !palabras.every(p => fila.dataset.busca.includes(p));
      aqui += !fila.hidden;
    }
    tema.hidden = !aqui;
    tema.open = !!palabras.length && !!aqui;
    n += aqui;
  }
  cuantas.textContent = !palabras.length ? deInicio : n ? `${n === 1 ? 'Una serie' : `${n} series`} con «${campo.value.trim()}».` : `Ninguna serie dice «${campo.value.trim()}». Prueba con otra palabra.`;
  history.replaceState(null, '', palabras.length ? `?q=${encodeURIComponent(campo.value.trim())}` : location.pathname);
}
caja.hidden = false;
campo.value = new URLSearchParams(location.search).get('q') || '';
if (campo.value) filtra();
campo.addEventListener('input', filtra);

const copia = $('[data-copia]');
copia.hidden = !navigator.clipboard;
copia.addEventListener('click', async () => {
  try { await navigator.clipboard.writeText(copia.dataset.copia); copia.textContent = 'Copiada'; } catch { copia.textContent = 'No se pudo copiar'; }
  setTimeout(() => { copia.textContent = 'Copiar'; }, 1800);
});
