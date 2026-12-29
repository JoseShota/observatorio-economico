// El tablero va completo en la dirección. Aquí solo se recuerda el último, para que /tablero abra donde se quedó.
import './elige.js';

const main = document.querySelector('#main');
const guarda = () => { try { if (location.search) localStorage.tablero = location.search; } catch { /* sin memoria, queda la dirección */ } };
try { if (!location.search && localStorage.tablero) location.replace(location.pathname + localStorage.tablero); } catch { /* igual */ }
guarda();
main.addEventListener('cambio', guarda);
main.addEventListener('focusin', ev => { if (ev.target.matches('.avisos input')) ev.target.select(); });
