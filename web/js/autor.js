// /autor: la edición del boletín que espera aprobación. Se lee como va a salir, se cambian las palabras y se publica. Lo que se escribe se guarda en este navegador hasta aprobarla.
import {$, esc} from './util.js';
import {pide, conClave} from './clave.js';
import {dibuja} from './graficas.js';
import './boletin.js';

const caja = $('.mesa-boletin'), LLAVE = 'boletin-borrador';
const lee = () => { try { return JSON.parse(localStorage.getItem(LLAVE)) || {}; } catch { return {}; } };
const anota = x => { try { x ? localStorage.setItem(LLAVE, JSON.stringify(x)) : localStorage.removeItem(LLAVE); } catch { /* sin dónde guardar, sigue en la página */ } };

function campo({ruta, nombre, texto}, escrito) {
  return `<label class="campo ancho">${esc(nombre)} <textarea class="papel" data-ruta="${esc(ruta)}" rows="${ruta === 'valoracion' ? 6 : 2}" maxlength="3000">${esc(escrito ?? texto)}</textarea></label>`;
}

function muestra({pendiente: b, falta}) {
  if (falta) { caja.innerHTML = '<p class="aviso">Al sitio todavía le faltan las dos claves para publicar desde aquí.</p>'; return; }
  if (!b) { caja.innerHTML = '<p>No hay ninguna edición por aprobar.</p>'; return; }
  const antes = lee(), mios = antes.version === b.version ? antes.cambios : {}, grupos = b.textos.slice(1).reduce((m, x) => m.set(x.grupo, [...m.get(x.grupo) || [], x]), new Map());
  const original = new Map(b.textos.map(x => [x.ruta, x.texto])), pon = x => campo(x, mios[x.ruta]);
  caja.innerHTML = `<p>La edición de <b>${esc(b.nombre)}</b> espera tu visto bueno. Léela, escribe tu valoración y apruébala al final.</p>
<div class="recuadro borrador"><h3>Así va a salir</h3><article>${b.html}</article></div>
<form class="corrige"><h3>Tu valoración</h3><p class="ayuda">Es la única parte que es opinión y sale con tu nombre. Lo que está escrito es una propuesta: cámbialo hasta que diga lo que piensas.</p>${pon(b.textos[0])}
<details><summary>Corregir otra parte</summary><p class="ayuda">Cada cifra va entre corchetes, con su origen entre paréntesis. Puedes mover las palabras o quitar la cifra completa, pero una que no coincida con su origen no se publica.</p>
${[...grupos].map(([g, l]) => `<details><summary>${esc(g)}</summary>${l.map(pon).join('')}</details>`).join('')}</details>
<p class="acciones"><button type="button" class="boton" data-haz="prueba">Ver cómo queda</button> <button class="boton principal">Aprobar y publicar</button></p><div class="resultado" role="status"></div></form>`;
  const f = $('.corrige', caja), articulo = $('article', caja), resultado = $('.resultado', f), aprobar = $('.principal', f);
  const cambios = () => Object.fromEntries([...f.querySelectorAll('[data-ruta]')].filter(x => x.value.trim() !== original.get(x.dataset.ruta)).map(x => [x.dataset.ruta, x.value.trim()]));
  const manda = () => ({edicion: b.edicion, version: b.version, cambios: cambios()});
  const seguro = si => { aprobar.classList.toggle('seguro', si); aprobar.textContent = si ? '¿Publicar? Pulsa otra vez' : 'Aprobar y publicar'; };
  dibuja(articulo);
  f.addEventListener('input', () => { anota({version: b.version, cambios: cambios()}); seguro(false); });
  $('[data-haz=prueba]', f).addEventListener('click', () => conClave(resultado, () => pide('/api/cuaderno/boletin/prueba', manda()), x => {
    articulo.innerHTML = x.html;
    dibuja(articulo);
    resultado.innerHTML = '<p class="aviso">Arriba está como quedaría. Todavía no se publica.</p>';
    $('.borrador', caja).scrollIntoView({block: 'start'});
  }, {espera: 'Revisando cada cifra…', boton: 'Entrar y ver'}));
  f.addEventListener('submit', ev => {
    ev.preventDefault();
    if (!aprobar.classList.contains('seguro')) { seguro(true); resultado.innerHTML = '<p class="ayuda">Una edición publicada ya no se cambia.</p>'; return; } // publicar no se deshace: se pide dos veces
    f.inert = true;
    conClave(resultado, () => pide('/api/cuaderno/boletin/aprueba', manda()), x => {
      anota(null);
      caja.innerHTML = `<p><b>Publicada.</b> La edición de ${esc(b.nombre)} sale en <a href="/boletin/${esc(b.edicion)}">su página</a> en unos dos minutos. <a href="${esc(x.enlace)}" target="_blank" rel="noopener">Ver el cambio</a></p>${x.correo ? `<p>Su correo quedó como borrador en Buttondown y nadie lo ha recibido. Cuando la página ya esté en línea, <a href="${esc(x.correo)}" target="_blank" rel="noopener">revísalo y envíalo</a>.</p>` : x.correo === '' ? `<p class="aviso">Buttondown no aceptó el borrador del correo. <a href="/api/boletin/${esc(b.edicion)}/correo">Aquí estará el texto</a> para copiarlo.</p>` : ''}`;
    }, {espera: 'Publicando. Tarda unos segundos…'}).then(() => { f.inert = false; seguro(false); });
  });
}

conClave(caja, () => pide('/api/cuaderno/boletin'), muestra, {espera: 'Buscando si hay una edición por aprobar…', boton: 'Entrar', lleva: false});
