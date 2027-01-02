// Lo que pide la clave del autor: hablar con el servidor y, si hace falta, preguntar la clave ahí mismo. Lo usan el cuaderno y /autor.
import {$, esc, soyAutor} from './util.js';

export const pide = async (ruta, cuerpo) => {
  const r = await fetch(ruta, cuerpo && {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(cuerpo)});
  const x = await r.json().catch(() => ({}));
  if (!r.ok) throw Object.assign(Error([].concat(x.detail ?? 'No hubo respuesta. Tu texto sigue guardado aquí.').map(e => e.msg ?? e).join(' ')), {estado: r.status});
  return x;
};

/** Hace algo que pide clave. Si no la hay, la pide ahí mismo y vuelve a intentarlo. `lleva` pone el cursor en la clave. */
export async function conClave(caja, haz, listo, {espera = 'Guardando…', boton = 'Entrar y publicar', lleva = true} = {}) {
  caja.textContent = espera;
  try { const x = await haz(); soyAutor(true); listo(x); } catch (e) {
    if (e.estado !== 401) { caja.innerHTML = `<p class="aviso">${esc(e.message)}</p>`; return; }
    // No es un <form>: a veces va dentro de otro, y el navegador no deja anidarlos.
    caja.innerHTML = `<div class="clave"><label class="campo">Tu clave del sitio <input type="password" autocomplete="current-password"></label> <button type="button" class="boton principal">${esc(boton)}</button><p class="aviso" hidden></p></div>`;
    const clave = $('.clave input', caja), aviso = $('.clave .aviso', caja);
    const entra = async () => {
      try { await pide('/api/cuaderno/entra', {clave: clave.value}); } catch (x) { aviso.hidden = false; aviso.textContent = x.message; return; }
      conClave(caja, haz, listo, {espera, boton});
    };
    $('.clave button', caja).addEventListener('click', entra);
    clave.addEventListener('keydown', ev => { if (ev.key === 'Enter') { ev.preventDefault(); entra(); } });
    if (lleva) clave.focus();
  }
}
