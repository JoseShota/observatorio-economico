// Los 292 productos del INPC: cuánto pesan, cuánto cambian y cuánto aportan a la inflación (app/canasta.py hace las cuentas).
import {$, esc, num, signo as conSigno, per, liga} from './util.js';
import {grafica, leyenda} from './grafica.js';

const PERIODOS = 'api/canasta/periodos';
const HORIZONTES = [['anual', 'En un año'], ['periodo', 'En el periodo']];
const CANASTAS = [['inpc', 'Todo'], ['consumo_minimo', 'Consumo mínimo'], ['canasta_basica', 'Canasta básica']];
const COLUMNAS = [['producto', 'Producto'], ['peso', 'Peso, %'], ['variacion', 'Cambio, %'], ['incidencia', 'Puntos'], ['parte', 'Parte, %']];
const elegido = {horizonte: 'anual', canasta: 'inpc', periodo: '', clave: null, grupo: '', texto: '', orden: 'incidencia', sube: false}; // se conserva cuando la página se renueva sola

// Lo ya descargado se dibuja sin esperar, para que la página no salte cuando se renueva sola.
const bajado = new Map();
const ya = u => { const x = bajado.get(u); return x && Date.now() - x.hora < 36e5 ? x.v : null; };
async function baja(u) {
  const r = await fetch(u);
  if (!r.ok) throw Error(r.status);
  const v = await r.json();
  bajado.set(u, {v, hora: Date.now()});
  return v;
}

const signo = (v, d = 2) => conSigno(+v.toFixed(d), d); // sin +0.00
const llano = t => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
const corto = f => f.producto.split(',')[0];
const botones = (dato, l) => l.map(([v, t]) => `<button data-${dato}="${v}" aria-pressed="${elegido[dato] === v}">${t}</button>`).join('');
const minus = t => t[0].toLowerCase() + t.slice(1);
const enLista = l => l.map((f, i) => i ? minus(corto(f)) : corto(f)).join(', ').replace(/, ([^,]*)$/, ' y $1').replace(/ y (?=h?i[^e])/, ' e ');
const suma = l => l.reduce((a, f) => a + f.incidencia, 0);
const plural = (n, uno, varios) => `${n || 'ninguno'} ${n > 1 ? varios : uno}`;

/** Barra a los dos lados del cero. `lo` es el extremo izquierdo y `t` el ancho total, en puntos de inflación. */
const barra = (v, {lo, t}) => `<span class="eje"><i class="${v < 0 ? 'resta' : ''}" style="left:${(Math.min(v, 0) - lo) / t * 100}%;width:${Math.abs(v) / t * 100}%"></i><u style="left:${-lo / t * 100}%"></u></span>`;
const escala = l => { const lo = Math.min(0, ...l), hi = Math.max(0, ...l); return {lo, t: hi - lo || 1}; };

/** Título escrito a partir de los datos, para que siga siendo cierto cuando cambien. */
function titular(R) {
  const {canasta: C, inflacion: v, productos: L} = R;
  if (C.id !== 'inpc') {
    const x = +C.variacion.toFixed(2), d = x - v.toFixed(2);
    return `La ${esc(C.nombre.toLowerCase())} ${x ? `${x < 0 ? 'bajó' : 'subió'} ${num(Math.abs(x))}\u00a0%` : 'casi no cambió de precio'}, ${Math.abs(d) < .005 ? 'igual que' : d > 0 ? 'por arriba de' : 'por debajo de'} la inflación general`;
  }
  const l = v > 0 ? L.slice(0, 3) : L.slice(-3).reverse();
  return v > 0 ? `${esc(enLista(l))} suman ${num(suma(l))} de los ${num(v)} puntos de la inflación` : `Los precios bajaron ${num(Math.abs(v))}\u00a0%: lo que más restó fue ${esc(minus(enLista(l)))}`;
}

export function productos(m, P, S) {
  m.innerHTML = `<h1>Qué productos mueven la inflación</h1><p class="nota g17">La inflación es el promedio de 292 productos y servicios. Aquí está cada uno: cuánto pesa en el gasto, cuánto cambió su precio y cuántos puntos aporta.</p>
    <div class="barraop"><div class="seg" role="group" aria-label="Contra qué se compara">${botones('horizonte', HORIZONTES)}</div>
      <label class="elige">Periodo <select id="pp"></select></label>
      <div class="seg" role="group" aria-label="Canasta">${botones('canasta', CANASTAS)}</div></div>
    <div id="pc"><p class="nota">Cargando productos…</p></div>`;
  let R, turno = 0;
  const caja = $('#pc'), nombre = c => R.componentes.find(x => x.id === c).nombre;

  async function pinta() {
    const yo = ++turno;
    m.querySelectorAll('.seg button').forEach(b => { const [k, v] = Object.entries(b.dataset)[0]; b.setAttribute('aria-pressed', elegido[k] === v); });
    let T, r;
    try {
      T = (ya(PERIODOS) || await baja(PERIODOS))[elegido.horizonte];
      const todos = [...T.quincenal, ...T.mensual], q = todos.includes(elegido.periodo) ? elegido.periodo : todos[0]; // sin elegir uno, el más reciente
      const u = `api/canasta?horizonte=${elegido.horizonte}&canasta=${elegido.canasta}&periodo=${q}`;
      r = ya(u) || await baja(u);
    } catch {
      if (yo === turno && m.isConnected) caja.innerHTML = '<p class="nota">Los productos llegan en cuanto responde el servidor. Si tarda, vuelve a cargar la página en un minuto.</p>';
      return;
    }
    if (yo !== turno || !m.isConnected) return; // ya se pidió otra cosa
    R = r;
    $('#pp').innerHTML = [['Quincenas', T.quincenal], ['Meses', T.mensual]].map(([t, l]) => `<optgroup label="${t}">${l.map(p => `<option value="${p}"${p === R.periodo ? ' selected' : ''}>${per(p)}</option>`).join('')}</optgroup>`).join('');
    dibuja();
  }

  function dibuja() {
    const {canasta: C, componentes: G, productos: L, inflacion: v} = R, anual = R.horizonte === 'anual', quincena = R.periodo.includes('q');
    const cuenta = f => L.filter(p => f(+p.variacion.toFixed(2))).length, suben = L.filter(p => p.incidencia > 0).slice(0, 10), bajan = L.filter(p => p.incidencia < 0).slice(-10);
    const eg = escala(G.map(g => g.incidencia)), ep = escala([...suben, ...bajan].map(p => p.incidencia));
    const contra = anual ? `contra ${quincena ? 'la misma quincena' : 'el mismo mes'} de ${R.contra.slice(0, 4)}` : `contra ${quincena ? 'la quincena anterior' : 'el mes anterior'}`;
    const boton = p => `<button data-p="${p.clave}"><span>${esc(p.producto)}</span>${barra(p.incidencia, ep)}<b>${signo(p.incidencia, 3)}</b><small>${signo(p.variacion, 1)} %</small></button>`;
    caja.innerHTML = `<p class="nota">${esc(C.origen)}</p>
      <section class="junta"><div class="lead par"><div><h2>${titular(R)}</h2><p class="txt">${quincena ? 'En la' : 'En'} ${per(R.periodo, true)}, ${contra}. ${C.id === 'inpc' ? '' : `Estos ${C.productos} productos aportan ${num(C.incidencia)} puntos a la inflación general, que fue de ${num(v)} %. `}De los ${C.productos}, ${plural(cuenta(x => x > 0), 'subió', 'subieron')} de precio, ${plural(cuenta(x => x < 0), 'bajó', 'bajaron')} y ${plural(cuenta(x => x === 0), 'quedó', 'quedaron')} igual.</p>
          <div class="arriba"><div class="fig"><span>${C.id === 'inpc' ? 'Inflación general' : `Inflación de esta canasta`}</span><em>Cambio de precio, ${contra}</em><b>${num(C.id === 'inpc' ? v : C.variacion)}<small> %</small></b></div>
          <div class="fig"><span>Los diez que más empujan</span><em>Lo que suman a la inflación general</em><b>${num(suma(suben))}<small> puntos</small></b></div>
          <div class="fig"><span>Los diez que más frenan</span><em>Lo que le restan</em><b>${num(suma(bajan))}<small> puntos</small></b></div></div></div>
        <div><h3>Puntos que aporta cada grupo</h3><div class="grupos">${G.map(g => `<div><span>${esc(g.nombre)}</span>${barra(g.incidencia, eg)}<b>${signo(g.incidencia, 2)}</b></div>`).join('')}</div>
          <p class="nota">Los primeros ${G.filter(g => g.subyacente).length} forman la inflación subyacente. Los demás son los más volátiles o los que fija un gobierno.</p></div></div></section>
      <section class="est"><div class="fijo" id="pf"></div>
        <div><h2>Los que más empujan y los que más frenan</h2><p class="sub">Puntos porcentuales que cada uno suma o resta a la inflación general y, al final, su cambio de precio. Elige uno para verlo a detalle.</p>
          <div class="rank incid">${suben.map(boton).join('')}${bajan.length ? `<hr>${bajan.map(boton).join('')}` : ''}</div></div></section>
      <section><h2>Los ${C.productos} productos, uno por uno</h2><p class="sub">Su peso en el gasto, su cambio de precio ${contra}, los puntos que aportan a la inflación general y qué parte de ella explican.</p>
        <div class="barraop"><label class="elige">Buscar <input type="search" id="pb" value="${esc(elegido.texto)}" placeholder="tortilla, gasolina, renta"></label>
          <label class="elige">Grupo <select id="pg"><option value="">Todos</option>${G.map(g => `<option value="${g.id}"${g.id === elegido.grupo ? ' selected' : ''}>${esc(g.nombre)}</option>`).join('')}</select></label>
          <a href="api/canasta?horizonte=${R.horizonte}&canasta=${C.id}&periodo=${R.periodo}&formato=csv" download="inflacion_por_producto_${R.periodo}.csv">Descargar CSV</a></div>
        <div class="scroll tabla alta fija" tabindex="0" role="region" aria-label="Tabla de productos"><table><thead><tr>${COLUMNAS.map(([k, t]) => `<th${k === 'producto' ? ' class="name"' : ''}><button class="ord" data-o="${k}">${t}</button></th>`).join('')}</tr></thead><tbody id="pt"></tbody></table></div>
        <p class="nota" id="pn" role="status"></p></section>
      <section class="tres"><div><h3>Qué mide</h3><p>Los puntos de la inflación que vienen de cada producto: su peso en el gasto por lo que cambió su precio. La suma de los 292 da la inflación general.</p></div>
        <div><h3>Cómo se lee</h3><p>Lo que pesa mucho mueve la inflación aunque suba poco. Lo que pesa poco necesita dispararse. Por eso conviene mirar los puntos y no solo el cambio de precio.</p></div>
        <div><h3>Con qué tener cuidado</h3><p>Los pesos salen del gasto promedio de los hogares en 2022. Una familia que paga renta o que gasta más en comida vive otra inflación.</p></div>
        <p class="nota">Calculado aquí con los índices y ponderadores del <a href="${liga(R.url)}">INPC de INEGI</a> y su <a href="${liga(R.metodo)}">método oficial</a>. INEGI publica en cada boletín los 20 productos que más empujan y más frenan: se compararon los de seis boletines y todos coinciden. El grupo de cada producto se dedujo de sus documentos y se comprobó contra los índices oficiales de cada grupo. En la canasta de consumo mínimo hay dos productos deducidos de la misma forma: complementos de vestir y otros servicios relacionados con la vivienda.</p></section>`;
    tabla();
    ficha();
  }

  function tabla() {
    const {orden: o, sube, grupo, texto} = elegido, q = llano(texto.trim()), sg = sube ? 1 : -1;
    const l = R.productos.filter(p => (!grupo || p.componente === grupo) && (!q || llano(p.producto).includes(q)))
      .sort((a, b) => sg * (o === 'producto' ? a.producto.localeCompare(b.producto, 'es') : (a[o] ?? a.incidencia) - (b[o] ?? b.incidencia)));
    $('#pt').innerHTML = l.map(p => `<tr><td class="name"><button class="lig" data-p="${p.clave}">${esc(p.producto)}</button><small>${esc(nombre(p.componente))}</small></td><td>${num(p.peso)}</td><td>${signo(p.variacion, 1)}</td><td class="obs">${signo(p.incidencia, 3)}</td><td>${p.parte == null ? '' : num(p.parte, 1)}</td></tr>`).join('');
    caja.querySelectorAll('[data-o]').forEach(b => b.parentNode.setAttribute('aria-sort', b.dataset.o !== o ? 'none' : sube ? 'ascending' : 'descending'));
    $('#pn').textContent = !l.length ? 'Ningún producto coincide. Prueba con otra palabra o con todos los grupos.'
      : `${l.length === 292 ? `Los 292 productos suman la inflación general, ${num(R.inflacion)} %.` : `${l.length === 1 ? 'Un producto aporta' : `Estos ${l.length} productos aportan`} ${num(suma(l))} de los ${num(R.inflacion)} puntos de la inflación general.`}${l[0].parte == null ? ' Con una inflación tan cercana a cero, el porcentaje que explica cada producto no dice nada y no se muestra.' : ''}`;
  }

  async function ficha() {
    const p = R.productos.find(x => x.clave === elegido.clave) || R.productos.reduce((a, b) => Math.abs(b.incidencia) > Math.abs(a.incidencia) ? b : a), g = R.componentes.find(x => x.id === p.componente), f = $('#pf'), r = R;
    const inc = p.incidencia, sube = +p.variacion.toFixed(1), aporta = +inc.toFixed(3);
    caja.querySelectorAll('.rank [data-p]').forEach(b => b.setAttribute('aria-pressed', b.dataset.p === p.clave));
    f.innerHTML = `<h2>${esc(p.producto)}: ${signo(inc, 3)} puntos</h2><p class="sub">${sube ? `Su precio ${sube > 0 ? 'subió' : 'bajó'} ${num(Math.abs(sube), 1)} %` : 'Su precio casi no cambió'}. ${!aporta ? 'No movió la inflación general' : aporta < 0 ? 'Le restó a la inflación general' : p.parte == null ? 'Empujó la inflación general' : `Explica ${num(p.parte, 1)} % de la inflación general`}, que fue de ${num(R.inflacion)} %.</p>
      <h3 id="pm">Cambio de precio en un año, mes por mes</h3>${leyenda([corto(p), 'Inflación general'])}<div id="ph"><p class="nota">Cargando historia…</p></div>
      <dl><div><dt>Grupo</dt><dd>${esc(g.nombre)}, ${g.subyacente ? 'dentro' : 'fuera'} de la inflación subyacente.</dd></div>
        <div><dt>Cuenta</dt><dd>Pesaba ${num(p.peso, 3)} % del gasto. Por un cambio de ${signo(p.variacion)} %, son ${signo(inc, 3)} puntos.</dd></div><div><dt>Cuidado</dt><dd>${esc(g.ojo)}</dd></div></dl>
      <div class="pie"><span>Calculado aquí con <a href="${liga(R.url)}">INEGI, INPC</a></span><a href="api/canasta/${p.clave}?formato=csv" download="${p.clave}.csv">Descargar su historia</a></div>`;
    try {
      const u = `api/canasta/${p.clave}`, h = ya(u) || await baja(u), d = h.datos.filter(x => x.variacion_anual != null).map(x => [x.periodo, x.variacion_anual]), I = S.mx_inflacion;
      if (R !== r || !f.isConnected || !$('h2', f).textContent.startsWith(p.producto)) return;
      if (!d.length) { $('#ph').innerHTML = '<p class="nota">Todavía no cumple un año en la canasta.</p>'; return; }
      const general = I.datos.filter(([q]) => q >= d[0][0] && q <= d[d.length - 1][0]);
      $('#ph').innerHTML = '';
      $('#pm').textContent = `Cambio de precio en un año, mes por mes hasta ${per(d[d.length - 1][0])}`;
      grafica($('#ph'), [{nombre: p.producto, corto: corto(p), unidad: '% anual', dec: 1, frec: 'M', datos: d}, {...I, corto: 'Inflación general', dec: 1, datos: general}], {alto: 250, refs: [{v: 0, t: ''}]});
    } catch { if ($('#ph')) $('#ph').innerHTML = '<p class="nota">No se pudo cargar su historia.</p>'; }
  }

  m.addEventListener('click', ev => {
    const b = ev.target.closest('button');
    if (!b) return;
    const {horizonte, canasta, p, o} = b.dataset;
    if (horizonte || canasta) { Object.assign(elegido, horizonte ? {horizonte} : {canasta, grupo: ''}); pinta(); }
    if (p) { elegido.clave = p; ficha(); if (b.closest('table') || getComputedStyle($('#pf')).position !== 'sticky') $('#pf').scrollIntoView({block: 'start'}); }
    if (o) { elegido.sube = elegido.orden === o ? !elegido.sube : o === 'producto'; elegido.orden = o; tabla(); }
  });
  m.addEventListener('input', ev => { if (ev.target.id === 'pb') { elegido.texto = ev.target.value; tabla(); } });
  m.addEventListener('change', ev => {
    if (ev.target.id === 'pp') { elegido.periodo = ev.target.value; pinta(); }
    if (ev.target.id === 'pg') { elegido.grupo = ev.target.value; tabla(); }
  });
  pinta();
}
