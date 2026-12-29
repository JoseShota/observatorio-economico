// El tablero va completo en la dirección. Aquí solo se recuerda el último, para que /tablero abra donde se quedó y «Vigilarla» se sume a lo que ya había.
import './elige.js';

const main = document.querySelector('#main'), clave = 'tablero';
const lee = () => { try { return new URLSearchParams(localStorage[clave] || ''); } catch { return new URLSearchParams(); } }; // sin memoria, queda la dirección
const guarda = () => {
  if (!location.search) return;
  const q = new URLSearchParams([...new FormData(main.querySelector('form.tablero'))].filter(([k, v]) => v && k !== 'agrega'));
  try { q.has('ver') ? localStorage[clave] = q : delete localStorage[clave]; } catch { /* igual */ }
};

const aqui = new URLSearchParams(location.search), antes = lee();
if (!aqui.has('ver') && antes.has('ver')) {
  if (aqui.get('agrega')) antes.set('agrega', aqui.get('agrega'));
  location.replace(`${location.pathname}?${antes}`);
} else guarda();
main.addEventListener('cambio', guarda);
main.addEventListener('focusin', ev => { if (ev.target.matches('.avisos input')) ev.target.select(); });
