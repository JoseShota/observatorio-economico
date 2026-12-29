// Lo que comparten varias páginas: nombres cortos, líneas de referencia, el rango de años y las barras.
import {$, esc, num} from './util.js';

export const CORTO = {mx_inflacion: 'México', us_inflacion: 'Estados Unidos', mx_tasa_objetivo: 'Banxico', us_tasa_fed: 'Reserva Federal', mx_consumo: 'Consumo privado', mx_inversion: 'Inversión fija', mx_desempleo: 'México', us_desempleo: 'Estados Unidos', us_imp_mexico: 'México', us_imp_china: 'China', us_imp_canada: 'Canadá'};
export const REFS = {mx_inflacion: [{v: 3, t: 'Meta: 3 %'}], mx_subyacente: [{v: 3, t: 'Meta: 3 %'}], mx_confianza: [{v: 50, t: '50 = equilibrio'}], mx_adelantado: [{v: 100, t: 'Tendencia'}], mx_igae_indice: [{v: 100, t: 'Promedio de 2018'}]};

export const rango = {v: 10};
try { rango.v = +localStorage.getItem('rango') || 10; } catch { /* sin almacenamiento */ }
export const selector = () => `<div class="seg" role="group" aria-label="Años a mostrar">${[[5, '5 años'], [10, '10 años'], [99, 'Todo']].map(([v, t]) => `<button data-r="${v}" aria-pressed="${rango.v === v}">${t}</button>`).join('')}</div>`;
export const varias = (S, ids) => ids.filter(i => S[i]).map(i => ({...S[i], corto: CORTO[i]}));
export const barras = (partes, dec, tope = Math.max(...partes.map(p => p[1]))) => `<div class="barras">${partes.map(([n, v]) => `<div class="barra"><span>${esc(n)}</span><i style="width:${v / tope * 100}%"></i><b>${num(v, dec)}</b></div>`).join('')}</div>`;
