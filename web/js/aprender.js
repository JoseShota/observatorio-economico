// Aprender: elegir una pieza del mapa sin salir de la página y mover el reloj del ciclo. Todo sale ya escrito del servidor (app/aprender.py);
// sin JavaScript cada pieza lleva a su propia página y el reloj se queda en el último dato.
import {$} from './util.js';
import './graficas.js';

// Al llegar por un enlace como /aprender#subyacente, la palabra se abre. Algunos navegadores ya lo hacen solos; los demás, con esto.
function abre() {
  const x = location.hash.length > 1 && document.getElementById(decodeURIComponent(location.hash.slice(1))), d = x && x.closest('.grupo details');
  if (d && !d.open) { d.open = true; d.scrollIntoView({block: 'start'}); }
}
addEventListener('hashchange', abre);
abre();

const mapa = $('.circuito');
if (mapa) {
  const orden = mapa.dataset.orden.split(' '), nodo = k => $(`[data-n="${k}"]`, mapa);
  let elegida = $('.elegida', mapa).dataset.n;

  function elige(k) {
    elegida = k;
    const lado = {[k]: 'elegida'};
    mapa.querySelectorAll('.f').forEach(f => {
      const {a, b} = f.dataset, sale = a === k, entra = b === k;
      f.classList.toggle('sale', sale); f.classList.toggle('entra', entra);
      if (sale) lado[b] = 'efecto';
      if (entra) lado[a] = 'causa';
      if (sale || entra) f.parentNode.append(f); // encima de las demás
    });
    for (const x of orden) { nodo(x).className = lado[x] || ''; nodo(x).toggleAttribute('aria-current', x === k); }
    nodo(k).setAttribute('aria-current', 'true');
    document.querySelectorAll('[data-f]').forEach(f => { f.hidden = f.dataset.f !== k; });
  }
  const pasos = document.createElement('div');
  pasos.className = 'pasos';
  pasos.innerHTML = '<button class="boton" data-paso="-1">Pieza anterior</button><button class="boton" data-paso="1">Pieza siguiente</button>';
  mapa.after(pasos);
  $('#mapa').addEventListener('click', ev => {
    const a = ev.target.closest('[data-n],[data-ir]'), p = ev.target.closest('[data-paso]');
    if (a && !(ev.ctrlKey || ev.metaKey || ev.shiftKey)) {
      ev.preventDefault();
      elige(a.dataset.n || a.dataset.ir);
      if (a.dataset.ir) nodo(elegida).focus({preventScroll: true});
    }
    if (p) elige(orden[(orden.indexOf(elegida) + +p.dataset.paso + orden.length) % orden.length]);
  });
}

const reloj = $('.reloj');
if (reloj) {
  const puntos = JSON.parse($('script', reloj).textContent), svg = $('svg', reloj), punto = $('circle', svg), cola = $('.cola', svg), zona = $('.zona', svg), barra = $('#mes', reloj), anda = $('[data-anda]', reloj);
  const [, , ancho, alto] = svg.getAttribute('viewBox').split(' ').map(Number);
  let reproduce = null;
  const detiene = () => { clearInterval(reproduce); reproduce = null; };

  function pinta(i) {
    barra.value = i;
    const [x, y, mes, fase, dice] = puntos[i];
    cola.setAttribute('d', 'M' + puntos.slice(Math.max(0, i - 12), i + 1).map(p => `${p[0]} ${p[1]}`).join('L'));
    punto.setAttribute('cx', x); punto.setAttribute('cy', y);
    punto.setAttribute('class', i === puntos.length - 1 ? 'hoy' : 'pasado'); // el verde es solo del último dato
    zona.setAttribute('x', /^(Exp|Des)/.test(fase) ? ancho / 2 : 0); zona.setAttribute('y', /^(Exp|Rec)/.test(fase) ? 0 : alto / 2);
    svg.querySelectorAll('text').forEach(t => t.setAttribute('class', t.textContent === fase ? 'v' : ''));
    svg.setAttribute('aria-label', `${mes}: ${fase.toLowerCase()}.`);
    barra.setAttribute('aria-valuetext', `${mes}, ${fase.toLowerCase()}`);
    $('.fase', reloj).innerHTML = `<b>${mes}: ${fase.toLowerCase()}.</b> La economía ${dice}.`;
    anda.textContent = reproduce ? 'Pausar' : 'Reproducir desde 2006';
  }
  $('.mando', reloj).hidden = false;
  barra.addEventListener('input', () => { detiene(); pinta(+barra.value); });
  anda.addEventListener('click', () => {
    if (reproduce) { detiene(); return pinta(+barra.value); }
    let i = +barra.value >= puntos.length - 1 ? 0 : +barra.value;
    reproduce = setInterval(() => { if (i >= puntos.length - 1) detiene(); else i++; pinta(i); }, 110);
    pinta(i);
  });
  reloj.addEventListener('click', ev => {
    const b = ev.target.closest('[data-mes]');
    if (b) { detiene(); pinta(Math.max(0, puntos.findIndex(p => p[5] === b.dataset.mes))); }
  });
}
