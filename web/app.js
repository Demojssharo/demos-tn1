{
const IVA = 0.21;
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const eur = n => new Intl.NumberFormat('es-ES', {style:'currency', currency:'EUR', maximumFractionDigits: n % 1 ? 2 : 0}).format(n);
const pd = s => { const [y,m,d] = String(s).slice(0,10).split('-').map(Number); return new Date(y, m-1, d); };
const iso = d => `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;
const fmt = (s, o={day:'numeric', month:'short'}) => pd(s).toLocaleDateString('es-ES', o);
const addD = (d, n) => new Date(d.getFullYear(), d.getMonth(), d.getDate() + n);
const origen = o => o === 'erpnext' ? '<span class="tag erp">ERPNext</span>' : '<span class="tag">ejemplo</span>';
const ERP = () => (D.fuentes.erpnext.url || 'https://demo-onlevel.z.frappe.cloud').replace(/\/$/, '');
const erpLink = (ruta, txt) => `<a href="${ERP()}/desk/${ruta}" target="_blank" rel="noopener">${esc(txt)} ↗</a>`;
const toast = t => { const e = document.createElement('div'); e.className = 'toast'; e.textContent = t; document.body.append(e); setTimeout(() => e.remove(), 2200); };
const copiar = async t => { try { await navigator.clipboard.writeText(t); toast('Copiado'); } catch { toast('No se pudo copiar: selecciona el texto'); } };

let D, HOY;
const st = { tipo: 'Todo', familia: 'todas', cli: null, pre: null, carrito: [], mes: null, periodo: 'ytd' };
try { st.periodo = localStorage.getItem('tv-periodo') || 'ytd'; } catch {}

const RENDERS = {
  'fam-asc': '<rect x="70" y="20" width="100" height="130" rx="4" fill="none" stroke="currentColor" stroke-width="4"/><rect x="82" y="34" width="76" height="104" fill="var(--soft)"/><line x1="120" y1="34" x2="120" y2="138" stroke="currentColor" stroke-width="3"/><rect x="176" y="70" width="10" height="20" rx="2" fill="#e4002b"/><line x1="40" y1="160" x2="200" y2="160" stroke="currentColor" stroke-width="4"/>',
  'fam-pla': '<line x1="60" y1="20" x2="60" y2="160" stroke="currentColor" stroke-width="5"/><rect x="60" y="88" width="110" height="10" fill="currentColor"/><path d="M90 88v-34h60v34" fill="none" stroke="currentColor" stroke-width="3"/><circle cx="120" cy="70" r="10" fill="#e4002b"/><line x1="30" y1="160" x2="210" y2="160" stroke="currentColor" stroke-width="4"/>',
  'fam-sal': '<path d="M30 160h40v-28h40v-28h40v-28h40v-28h20" fill="none" stroke="currentColor" stroke-width="5"/><line x1="40" y1="140" x2="200" y2="40" stroke="currentColor" stroke-width="3"/><rect x="104" y="72" width="30" height="34" rx="4" fill="#e4002b"/><rect x="104" y="58" width="8" height="22" fill="currentColor"/>',
  'fam-mon': '<rect x="60" y="30" width="120" height="120" fill="none" stroke="currentColor" stroke-width="4"/><path d="M60 30l120 120M180 30L60 150" stroke="var(--rule)" stroke-width="2"/><rect x="90" y="100" width="60" height="40" fill="#e4002b"/><line x1="30" y1="160" x2="210" y2="160" stroke="currentColor" stroke-width="4"/>',
  'fam-ser': '<rect x="70" y="30" width="100" height="125" rx="6" fill="none" stroke="currentColor" stroke-width="4"/><rect x="100" y="22" width="40" height="16" rx="3" fill="currentColor"/><path d="M88 70l10 10 20-22M88 105l10 10 20-22" fill="none" stroke="#e4002b" stroke-width="4"/><line x1="128" y1="76" x2="156" y2="76" stroke="currentColor" stroke-width="3"/><line x1="128" y1="111" x2="156" y2="111" stroke="currentColor" stroke-width="3"/>'
};

// ---------- Catálogo ----------
function vCatalogo() {
  const C = D.catalogo, fams = C.familias;
  const prods = C.productos.filter(p => st.familia === 'todas' || p.familia === st.familia);
  const nf = id => fams.find(f => f.id === id)?.nombre || '';
  const famSel = fams.find(f => f.id === st.familia);
  const nuevo = `${ERP()}/desk/item/new?item_group=${encodeURIComponent(famSel ? famSel.nombre : (fams[0]?.nombre || ''))}&is_stock_item=0`;
  return `<h2>Catálogo</h2><p class="lead">Familias y productos con zona, precio, descuento, render y vídeo. ${D.fuentes.catalogo === 'erpnext' ? 'Se gestionan en ERPNext (artículos del grupo «Catálogo TECNI-VALLÈS» y «Tarifa TECNI-VALLÈS 2026»); lo que se crea o cambia allí se publica aquí en la siguiente sincronización.' : 'Datos de ejemplo.'}</p>
  <div class="bar"><a class="btn red" href="${nuevo}" target="_blank" rel="noopener">+ Nuevo producto en ERPNext ↗</a><a class="btn" href="${ERP()}/desk/item?item_group=${encodeURIComponent(famSel ? famSel.nombre : 'Catálogo TECNI-VALLÈS')}" target="_blank" rel="noopener">Gestionar catálogo ↗</a><a class="btn" href="${ERP()}/desk/item-price?price_list=${encodeURIComponent('Tarifa TECNI-VALLÈS 2026')}" target="_blank" rel="noopener">Tarifa de precios ↗</a></div>
  <div class="bar" role="group" aria-label="Familias"><button data-fam="todas" class="${st.familia==='todas'?'on':''}">Todas (${C.productos.length})</button>${fams.map(f => `<button data-fam="${esc(f.id)}" class="${st.familia===f.id?'on':''}">${esc(f.nombre)} (${C.productos.filter(p=>p.familia===f.id).length})</button>`).join('')}</div>
  ${st.carrito.length ? `<p class="box">En el presupuesto: ${st.carrito.length} producto(s). <a class="btn" href="#presupuestos">Ver presupuesto nuevo</a></p>` : ''}
  <div class="grid">${prods.map(p => { const fin = p.precio * (1 - p.descuento_pct/100); return `<article class="card">
    ${p.imagen ? `<img class="render" src="${esc(/^https?:/.test(p.imagen) ? p.imagen : ERP() + p.imagen)}" alt="${esc(p.nombre)}">` : `<svg class="render" viewBox="0 0 240 180" role="img" aria-label="Ilustración de ${esc(p.nombre)}">${RENDERS[p.familia] || ''}</svg>`}
    <div class="meta"><span>${esc(nf(p.familia))}</span>${origen(p.origen)}${p.erpnext_item && p.origen === 'erpnext' ? `<span>${erpLink('item/' + encodeURIComponent(p.erpnext_item), p.erpnext_item)}</span>` : ''}</div>
    <h3>${esc(p.nombre)}</h3><p>${esc(p.descripcion)}</p>
    <div class="meta"><span>Zona: <b>${esc(p.zona)}</b></span><span>Render: ${p.render ? `<a href="${esc(p.render)}" target="_blank" rel="noopener">ver</a>` : 'pendiente'}</span><span>Vídeo: ${p.video ? `<a href="${esc(p.video)}" target="_blank" rel="noopener">ver</a>` : 'pendiente'}</span></div>
    <div class="price"><b>${eur(fin)}</b>${p.descuento_pct ? `<s>${eur(p.precio)}</s><span class="tag red">−${p.descuento_pct}%</span>` : ''}<small>sin IVA</small></div>
    <button data-add="${esc(p.id)}">Añadir a presupuesto</button></article>`; }).join('')}</div>`;
}

// ---------- Leads y ofertas ----------
const ETAPAS = ['Nuevo lead', 'Contactado', 'Visita técnica', 'Presupuesto enviado', 'Negociación', 'Ganado'];
function vLeads() {
  const E = (D.embudo || []), erp = (D.fuentes.erpnext.url || '').replace(/\/$/, '');
  const ruta = {Lead: 'lead', Oportunidad: 'opportunity', Presupuesto: 'quotation'};
  const link = c => erp ? `${erp}/desk/${ruta[c.tipo]}/${encodeURIComponent(c.id)}` : '#';
  const abiertos = E.filter(c => c.etapa !== 'Ganado' && c.etapa !== 'Perdido');
  const pipeline = abiertos.reduce((s, c) => s + (c.importe || 0), 0);
  const ponderado = abiertos.reduce((s, c) => s + (c.importe || 0) * ((c.probabilidad ?? (c.tipo === 'Presupuesto' ? 50 : 20)) / 100), 0);
  const ganado = E.filter(c => c.etapa === 'Ganado').reduce((s, c) => s + (c.importe || 0), 0);
  const origenes = {}; E.forEach(c => { if (c.origen_lead) origenes[c.origen_lead] = (origenes[c.origen_lead] || 0) + 1; });
  const maxO = Math.max(1, ...Object.values(origenes));
  return `<h2>${abiertos.length} leads y oportunidades abiertos, ${eur(pipeline)} en juego</h2>
  <p class="lead">Embudo comercial de TECNI-VALLÈS leído de ERPNext: lead → oportunidad → presupuesto. El presupuesto ganado pasa a proforma, anticipo y factura (pestaña Presupuestos).</p>
  <div class="bar">${erp ? `<a class="btn red" href="${esc(erp)}/desk/lead/new" target="_blank" rel="noopener">Nuevo lead en ERPNext ↗</a><a class="btn" href="${esc(erp)}/desk/sales-funnel" target="_blank" rel="noopener">Embudo en ERPNext ↗</a>` : ''}</div>
  <div class="kpis" style="margin-bottom:22px">
   <div class="kpi"><div class="l">En el embudo</div><div class="v">${eur(pipeline)}</div><div>${abiertos.length} registros abiertos</div></div>
   <div class="kpi"><div class="l">Previsión ponderada</div><div class="v">${eur(ponderado)}</div><div>importe × probabilidad</div></div>
   <div class="kpi"><div class="l">Ganado</div><div class="v" style="color:var(--ok)">${eur(ganado)}</div><div>${E.filter(c => c.etapa === 'Ganado').length} presupuesto(s) firmados</div></div>
  </div>
  <div class="scroll"><div class="kanban">${ETAPAS.map(et => { const cs = E.filter(c => c.etapa === et); return `<section class="col"><header><b>${esc(et)}</b><span>${cs.length} · ${eur(cs.reduce((s, c) => s + (c.importe || 0), 0))}</span></header>
    ${cs.map(c => `<a class="kcard ${et === 'Ganado' ? 'win' : ''}" href="${esc(link(c))}" target="_blank" rel="noopener"><b>${esc(c.cliente)}</b><span>${esc(c.tipo)} ${esc(c.id)}</span>${c.importe ? `<span class="num">${eur(c.importe)}${c.probabilidad != null ? ` · ${esc(c.probabilidad)} %` : ''}</span>` : ''}${c.origen_lead ? `<span class="tag">${esc(c.origen_lead)}</span>` : ''}</a>`).join('') || '<p class="vacio">Sin registros</p>'}</section>`; }).join('')}</div></div>
  <h3 style="margin-top:26px">Origen de los leads</h3>
  <div class="origenes">${Object.entries(origenes).sort((a, b) => b[1] - a[1]).map(([o, n]) => `<div class="orow"><span>${esc(o)}</span><div class="obar"><i style="width:${n / maxO * 100}%"></i></div><b class="num">${n}</b></div>`).join('') || '<p>Sin datos.</p>'}</div>
  <p class="lead" style="margin-top:14px">Clic en una tarjeta para abrirla en ERPNext. Se actualiza cada 15 minutos.</p>`;
}

// ---------- Presupuestos ----------
function totales(lineas) { const base = lineas.reduce((s, l) => s + l.importe, 0); return { base, iva: base * IVA, total: base * (1 + IVA) }; }
function mensajePre(p) { const t = totales(p.lineas); return `Hola, le enviamos el presupuesto ${p.id} (versión ${p.version}) de TECNI-VALLÈS por ${eur(t.total)} IVA incluido. Puede revisarlo y firmarlo en el enlace adjunto. Gracias.`; }
function vPresupuestos() {
  const pres = D.presupuestos.slice().sort((a, b) => b.fecha.localeCompare(a.fecha));
  const clientes = [...new Set(pres.map(p => p.cliente))];
  if (!st.cli || !clientes.includes(st.cli)) st.cli = clientes[0];
  const delCli = pres.filter(p => p.cliente === st.cli).sort((a, b) => a.version - b.version);
  if (!st.pre || !delCli.find(p => p.id === st.pre)) st.pre = delCli[0]?.id;
  const p = delCli.find(x => x.id === st.pre);
  const nuevo = st.carrito.length ? `<div class="box" style="margin-bottom:18px"><h3>Presupuesto nuevo</h3><table><thead><tr><th>Producto</th><th class="num">Importe</th><th></th></tr></thead><tbody>${st.carrito.map((l,i) => `<tr><td>${esc(l.producto)}</td><td class="num">${eur(l.importe)}</td><td class="num"><button data-quitar="${i}" aria-label="Quitar">Quitar</button></td></tr>`).join('')}</tbody></table>
    <div class="bar"><label for="nuevo-cli">Cliente</label><select id="nuevo-cli">${D.clientes.map(c => `<option>${esc(c.nombre)}</option>`).join('')}</select><button class="red" id="crear">Crear como versión nueva</button></div>
    <p class="lead">En producción se guardaría en ERPNext como presupuesto en borrador.</p></div>` : '';
  const t = p ? totales(p.lineas) : null;
  const estado = /Firmado|Anticipo|Facturado/.test(p?.estado || '') ? `<span class="tag" style="border-color:var(--ok)">${esc(p.estado)}</span>` : `<span class="tag red">${esc(p?.estado)}</span>`;
  return `<h2>Presupuestos</h2><p class="lead">Por cliente, con varias versiones. Se guardan en ERPNext, se envían por email y WhatsApp, se firman online y generan recordatorios a los 3, 7 y 14 días.</p>${nuevo}
  <div class="split"><div class="list" role="list">${clientes.map(c => { const ps = pres.filter(x => x.cliente === c); return `<button class="row ${c===st.cli?'sel':''}" data-cli="${esc(c)}"><span>${esc(c)}<br><small>${ps.length} presupuesto(s) · ${esc(ps[0].estado)}</small></span><span class="num">${eur(ps.reduce((s,x)=>s+x.base,0))}</span></button>`; }).join('')}</div>
  <div>${p ? `<div class="bar">${delCli.map(x => `<button data-pre="${esc(x.id)}" class="${x.id===p.id?'on':''}">Presupuesto ${x.version}</button>`).join('')}</div>
    <div class="box"><div class="meta">${origen(p.origen)}<span>${esc(p.id)}</span><span>${fmt(p.fecha, {day:'numeric', month:'long', year:'numeric'})}</span>${estado}</div>
    <h3 style="margin:8px 0">${esc(p.cliente)}</h3>
    <table class="stack"><thead><tr><th>Concepto</th><th class="num">Cant.</th><th class="num">Importe</th></tr></thead><tbody>${p.lineas.map(l => `<tr><td data-l="Concepto">${esc(l.producto)}</td><td class="num" data-l="Cant.">${esc(l.cantidad)}</td><td class="num" data-l="Importe">${eur(l.importe)}</td></tr>`).join('')}
    <tr><td>Base imponible</td><td></td><td class="num">${eur(t.base)}</td></tr><tr><td>IVA 21 %</td><td></td><td class="num">${eur(t.iva)}</td></tr><tr><td><b>Total</b></td><td></td><td class="num"><b>${eur(t.total)}</b></td></tr></tbody></table>
    <div class="bar"><a class="btn" href="mailto:?subject=${encodeURIComponent('Presupuesto ' + p.id + ' TECNI-VALLÈS')}&body=${encodeURIComponent(mensajePre(p))}">Enviar por email</a><a class="btn" href="https://wa.me/?text=${encodeURIComponent(mensajePre(p))}">Enviar por WhatsApp</a><button data-copy="pre">Copiar mensaje</button><button data-firmar="${esc(p.id)}" ${p.estado!=='Enviado' && p.estado!=='Pendiente de enviar' && p.estado!=='Borrador' ? 'disabled' : ''}>Marcar como firmado</button></div>
    <p><b>Canal:</b> ${esc(p.canal || 'sin enviar')} · <b>Recordatorios:</b> ${p.recordatorios.length ? p.recordatorios.map(r => fmt(r)).join(', ') : 'ninguno programado'}</p></div>${p.flujo ? vFlujo(p.flujo) : ''}` : '<p>Sin presupuestos.</p>'}</div></div>`;
}

function vFlujo(f) {
  const erp = (D.fuentes.erpnext.url || '').replace(/\/$/, '');
  const link = (ruta, txt) => erp ? `<a href="${esc(erp + ruta)}" target="_blank" rel="noopener">${esc(txt)} ↗</a>` : esc(txt);
  const pasos = [
    ['Presupuesto firmado', 'Validado en ERPNext y convertido en pedido de venta.'],
    ['Factura proforma enviada', `Sin efecto fiscal. Pide el 50 % por Bizum o transferencia. ${link('/printview?doctype=Sales%20Order&name=' + encodeURIComponent(f.pedido) + '&format=' + encodeURIComponent('Factura proforma TECNI-VALLÈS'), 'Ver proforma ' + f.pedido)}`],
    ['Anticipo del 50 % cobrado', f.paso >= 4 ? `Cobrado: ${eur(f.cobrado)}.` : f.cobro_pendiente ? `Cobro ${link('/desk/payment-entry/' + encodeURIComponent(f.cobro_pendiente.id), f.cobro_pendiente.id)} preparado por ${eur(f.cobro_pendiente.importe)}: ${f.cobro_pendiente.justificante ? 'justificante subido, falta validar.' : 'falta subir el pantallazo del banco y validar.'}` : 'Pendiente de registrar el cobro con su justificante bancario.'],
    ['Factura total emitida', f.factura ? `${link('/desk/sales-invoice/' + encodeURIComponent(f.factura.id), f.factura.id)} (${esc(f.factura.estado)}), con el anticipo descontado.` : 'Se crea al validar el anticipo: total con el 50 % cobrado y el 40 % y 10 % pendientes.']
  ];
  const cobrado = f.cobrado;
  let acum = 0;
  return `<div class="box" style="margin-top:16px"><h3>Cobro y facturación</h3>
  <ol class="pasos">${pasos.map(([t, d], i) => `<li class="${i + 1 < f.paso ? 'hecho' : i + 1 === f.paso ? 'ahora' : ''}"><b>${esc(t)}</b><br><span>${d}</span></li>`).join('')}</ol>
  <table class="stack"><thead><tr><th>Plazo</th><th class="num">%</th><th class="num">Importe</th><th>Vence</th><th>Estado</th></tr></thead><tbody>
  ${f.plazos.map(pl => { acum += pl.payment_amount; const ok = cobrado >= acum - 0.01; return `<tr><td data-l="Plazo">${esc(pl.description || pl.payment_term)}</td><td class="num" data-l="%">${esc(pl.invoice_portion)} %</td><td class="num" data-l="Importe">${eur(pl.payment_amount)}</td><td data-l="Vence" style="white-space:nowrap">${fmt(pl.due_date)}</td><td data-l="Estado">${ok ? '<span class="tag" style="border-color:var(--ok)">Cobrado</span>' : '<span class="tag">Pendiente</span>'}</td></tr>`; }).join('')}
  </tbody></table>
  <div class="meter" aria-label="Cobrado ${Math.round(cobrado / f.total * 100)} %"><span style="width:${Math.min(100, cobrado / f.total * 100)}%"></span></div>
  <p class="lead" style="margin:6px 0 0">Cobrado ${eur(cobrado)} de ${eur(f.total)}.</p></div>`;
}

// ---------- Gantt de compañía ----------
const TIPOS = ['Producción', 'Entrega', 'Montaje', 'Gestión'];
const TIPO_CLS = {'Producción': 't-prod', 'Entrega': 't-ent', 'Montaje': 't-mon', 'Gestión': 't-ges'};
const sinNum = s => String(s).replace(/^\d+ · /, '');
function resumenProduccion() {
  const h = iso(HOY), activas = [];
  D.produccion.forEach(o => o.fases.forEach(f => { if (f.inicio <= h && h <= f.fin && (f.tipo || 'Producción') !== 'Gestión') activas.push(`• ${o.cliente}: ${sinNum(f.fase)} (hasta ${fmt(f.fin)})`); }));
  return `Planificación ${fmt(h, {weekday:'long', day:'numeric', month:'long'})}\n${activas.length ? activas.join('\n') : 'Sin fases activas hoy.'}`;
}
function vProduccion() {
  const vis = f => st.tipo === 'Todo' || (f.tipo || 'Producción') === st.tipo;
  const all = D.produccion.flatMap(o => o.fases);
  const lo = addD(pd(all.reduce((m, f) => f.inicio < m ? f.inicio : m, '9999')), -2), hi = addD(pd(all.reduce((m, f) => f.fin > m ? f.fin : m, '0000')), 2);
  const span = (hi - lo) / 864e5, x = s => ((pd(s) - lo) / 864e5) / span * 100;
  const ticks = []; for (let d = new Date(lo); d <= hi; d = addD(d, 14)) ticks.push(iso(d));
  const erp = D.produccion.some(o => o.origen === 'erpnext');
  return `<h2>Gantt de compañía</h2><p class="lead">Todos los proyectos en curso con sus fases de producción, entrega, montaje y gestión. ${erp ? 'Sale de los proyectos y tareas de ERPNext: al confirmar un pedido de venta se crea el proyecto con la plantilla «TECNI-VALLÈS · Ascensor con montaje» y el pedido de compra a ON LEVEL.' : ''} La línea roja es hoy.</p>
  <div class="bar" role="group" aria-label="Tipo de fase">${['Todo', ...TIPOS].map(t => `<button data-tipo="${t}" class="${st.tipo===t?'on':''}">${t === 'Todo' ? 'Todo' : `<span class="sw ${TIPO_CLS[t]}"></span>${t}`}</button>`).join('')}${erp ? `<a class="btn" href="${ERP()}/desk/task/view/gantt?project=${encodeURIComponent(JSON.stringify(['in', D.produccion.map(o => o.id)]))}" target="_blank" rel="noopener">Gantt en ERPNext ↗</a>` : ''}</div>
  <div class="scroll"><div class="gantt" style="min-width:720px"><div class="gscale"><span></span><div class="gtrack">${ticks.map(t => `<span class="gtick" style="left:${x(t)}%">${fmt(t)}</span>`).join('')}</div></div>
  ${D.produccion.map(o => `<div class="grow"><div class="glabel">${esc(o.cliente.replace(/ \((Ejemplo|Demo)\)/, ''))}<small>${o.origen === 'erpnext' ? erpLink('project/' + encodeURIComponent(o.id), o.id) : esc(o.id)} · ${esc(o.producto)}${o.compra ? ` · compra ${erpLink('purchase-order/' + encodeURIComponent(o.compra.id), o.compra.id)}` : ''}</small></div><div class="gtrack">${o.fases.filter(vis).map((f, i) => `<span class="gbar ${f.tipo ? TIPO_CLS[f.tipo] || 't-ges' : 'f' + (i % 5)} ${f.estado === 'Completed' ? 'done' : ''}" title="${esc(sinNum(f.fase))}${f.responsable ? ' · ' + esc(f.responsable) : ''}: ${fmt(f.inicio)} – ${fmt(f.fin)}" style="left:${x(f.inicio)}%;width:${Math.max(.8, x(f.fin) - x(f.inicio))}%"></span>`).join('')}<span class="gtoday" style="left:${x(iso(HOY))}%"></span></div></div>`).join('')}</div></div>
  <div class="legend">${TIPOS.map(t => `<span><span class="sw ${TIPO_CLS[t]}"></span>${t}</span>`).join('')}<span>Rayado: fase terminada</span><span>Pasa el ratón por una barra para ver fase y responsable</span></div>
  ${waBox('produccion', resumenProduccion())}`;
}
function waBox(id, txt) { return `<div class="box" style="margin-top:22px"><h3>WhatsApp diario · 7:30</h3><p class="lead">Mensaje que envía la automatización cada mañana al grupo de producción y montaje.</p><div class="wa" id="wa-${id}">${esc(txt)}</div><div class="bar"><button data-copy="wa-${id}">Copiar mensaje</button><a class="btn" href="https://wa.me/?text=${encodeURIComponent(txt)}">Abrir en WhatsApp</a></div></div>`; }

// ---------- Calendario de entregas ----------
function resumenEntregas() {
  const prox = D.entregas.filter(e => pd(e.fecha) >= HOY && pd(e.fecha) <= addD(HOY, 7)).sort((a,b) => a.fecha.localeCompare(b.fecha));
  return `Entregas próximos 7 días\n${prox.length ? prox.map(e => `• ${fmt(e.fecha, {weekday:'short', day:'numeric', month:'short'})}: ${e.cliente} · ${e.producto} (${e.transportista})`).join('\n') : 'Ninguna entrega prevista.'}`;
}
function vEntregas() {
  if (!st.mes) { const f = D.entregas.map(e => e.fecha).sort().find(f => f >= iso(HOY)) || iso(HOY); st.mes = f.slice(0, 7); }
  const [y, m] = st.mes.split('-').map(Number), first = new Date(y, m - 1, 1), start = addD(first, -((first.getDay() + 6) % 7));
  const cells = []; for (let i = 0; i < 42; i++) cells.push(addD(start, i));
  const titulo = first.toLocaleDateString('es-ES', {month:'long', year:'numeric'});
  return `<h2>Calendario de entregas</h2><p class="lead">Entregas de material en obra, por día. ${D.entregas.some(e => e.origen === 'erpnext') ? 'Salen de las tareas de tipo «Entrega» de cada proyecto en ERPNext; al hacerse la entrega se emite el 40 %.' : 'Se planifican desde el Gantt (expedición + 2 días).'}</p>
  <div class="bar"><button data-mes="-1" aria-label="Mes anterior">←</button><b style="min-width:10em;text-align:center;text-transform:capitalize">${esc(titulo)}</b><button data-mes="1" aria-label="Mes siguiente">→</button></div>
  <div class="cal">${['Lun','Mar','Mié','Jue','Vie','Sáb','Dom'].map(d => `<div class="h">${d}</div>`).join('')}${cells.map(d => { const ds = iso(d), ev = D.entregas.filter(e => e.fecha === ds); return `<div class="${d.getMonth() !== m - 1 ? 'out' : ''} ${ds === iso(HOY) ? 'today' : ''}">${d.getDate()}${ev.map(e => `<span class="ev ${e.estado === 'Completed' ? 'done' : ''}" title="${esc(e.producto)} · ${esc(e.transportista)}">${esc(e.cliente.replace(/ \((Ejemplo|Demo)\)/, ''))}</span>`).join('')}</div>`; }).join('')}</div>
  ${tablaEntregas()}
  ${waBox('entregas', resumenEntregas())}`;
}
function tablaEntregas() {
  const rows = D.entregas.slice().sort((a, b) => a.fecha.localeCompare(b.fecha));
  return `<h3 style="margin-top:26px">Todas las entregas</h3><div class="scroll"><table class="stack"><thead><tr><th>Fecha</th><th>Cliente</th><th>Producto</th><th>Proyecto</th><th>Transporte</th><th>Estado</th></tr></thead><tbody>
  ${rows.map(e => `<tr><td data-l="Fecha" style="white-space:nowrap">${fmt(e.fecha, {weekday:'short', day:'numeric', month:'short'})}</td><td data-l="Cliente">${esc(e.cliente)}</td><td data-l="Producto">${esc(e.producto)}</td><td data-l="Proyecto">${e.origen === 'erpnext' ? erpLink('task/' + encodeURIComponent(e.tarea), e.orden) : esc(e.orden)}</td><td data-l="Transporte">${esc(e.transportista)}</td><td data-l="Estado">${esc({Open: 'Planificada', Working: 'En curso', Completed: 'Entregada', Overdue: 'Retrasada'}[e.estado] || e.estado || 'Planificada')}</td></tr>`).join('')}</tbody></table></div>`;
}

// ---------- Tareas de montaje ----------
function resumenMontaje(tec) {
  const h = iso(HOY), hoy = D.montajes.filter(t => t.inicio <= h && h <= t.fin && (!tec || t.tecnico === tec));
  const prox = D.montajes.filter(t => t.inicio > h && (!tec || t.tecnico === tec)).sort((a,b) => a.inicio.localeCompare(b.inicio)).slice(0, 3);
  return `Montaje ${tec ? '· ' + tec : ''} ${fmt(h, {weekday:'long', day:'numeric', month:'long'})}\nHoy: ${hoy.length ? hoy.map(t => `${t.tarea} en ${t.cliente}`).join('; ') : 'sin tareas'}\nPróximas:\n${prox.map(t => `• ${fmt(t.inicio)}: ${t.tarea} · ${t.cliente}`).join('\n') || '• ninguna'}`;
}
function vMontaje() {
  const tecs = [...new Set(D.montajes.map(t => t.tecnico))];
  const rows = D.montajes.slice().sort((a, b) => a.inicio.localeCompare(b.inicio));
  return `<h2>Tareas de montaje</h2><p class="lead">Tareas en obra por técnico. ${D.montajes.some(t => t.origen === 'erpnext') ? 'Salen de las tareas de tipo «Montaje» de los proyectos de ERPNext (campo «Técnico / responsable»).' : ''} El resumen de cada técnico sale por WhatsApp a diario.</p>
  <div class="scroll"><table class="stack"><thead><tr><th>Fechas</th><th>Tarea</th><th>Cliente</th><th>Técnico</th><th>Estado</th><th>Origen</th></tr></thead><tbody>
  ${rows.map(t => `<tr><td data-l="Fechas" style="white-space:nowrap">${fmt(t.inicio)}${t.fin !== t.inicio ? ' – ' + fmt(t.fin) : ''}</td><td data-l="Tarea">${t.id ? erpLink('task/' + encodeURIComponent(t.id), t.tarea) : esc(t.tarea)}</td><td data-l="Cliente">${esc(t.cliente)}</td><td data-l="Técnico">${esc(t.tecnico)}</td><td data-l="Estado">${esc(t.estado)}</td><td data-l="Origen">${origen(t.origen)}</td></tr>`).join('')}</tbody></table></div>
  <div class="bar" style="margin-top:22px"><label for="tec">Resumen para</label><select id="tec">${tecs.map(t => `<option>${esc(t)}</option>`).join('')}</select></div>
  <div id="wa-montaje-box">${waBox('montaje', resumenMontaje(tecs[0]))}</div>`;
}

// ---------- Panel ----------
function rango(periodo, anyo) {
  const h = new Date(anyo, HOY.getMonth(), HOY.getDate());
  if (periodo === 'dia') return [h, h];
  if (periodo === 'mes') return [new Date(anyo, HOY.getMonth(), 1), h];
  return [new Date(anyo, 0, 1), h];
}
function kpis(periodo, anyo) {
  const [a, b] = rango(periodo, anyo), en = p => { const d = pd(p.fecha); return d >= a && d <= b; };
  const ped = D.pedidos.filter(en), firm = ped.filter(p => p.firmado);
  const ventas = firm.reduce((s, p) => s + p.importe, 0), coste = firm.reduce((s, p) => s + p.coste, 0);
  return { ofertas: ped.length, ofertasImp: ped.reduce((s, p) => s + p.importe, 0), ventas, margen: ventas ? (ventas - coste) / ventas * 100 : 0, pedidos: firm.length };
}
function delta(act, ant, pct) {
  if (!ant) return '<span class="delta">sin datos del año anterior</span>';
  const d = pct ? act - ant : (act - ant) / ant * 100, up = d >= 0;
  return `<span class="delta ${up ? 'up' : 'down'}">${up ? '▲' : '▼'} ${Math.abs(d).toFixed(1)}${pct ? ' pt' : ' %'} vs año anterior</span>`;
}
function vPanel() {
  const y = HOY.getFullYear(), A = kpis(st.periodo, y), B = kpis(st.periodo, y - 1);
  const pend = D.pedidos.filter(p => p.firmado && !p.cobrado), pendImp = pend.reduce((s, p) => s + p.importe, 0);
  const nombre = {dia:'Hoy', mes:'Mes en curso', ytd:'Año hasta hoy'}[st.periodo];
  const titulo = !A.ventas && !B.ventas ? 'Panel de ventas y cobros' : !B.ventas ? `Ventas de ${eur(A.ventas)} en el periodo` : A.ventas >= B.ventas ? `Las ventas van un ${Math.round((A.ventas/B.ventas - 1)*100)} % por encima del año pasado` : `Las ventas van un ${Math.round((1 - A.ventas/B.ventas)*100)} % por debajo del año pasado`;
  return `<h2>${esc(titulo)}</h2><p class="lead">${nombre}, comparado con el mismo periodo del año anterior. Datos de ejemplo hasta conectar los pedidos de ERPNext.</p>
  <div class="bar" role="group" aria-label="Periodo">${[['dia','Día'],['mes','Mes'],['ytd','YTD']].map(([k, l]) => `<button data-per="${k}" class="${st.periodo===k?'on':''}">${l}</button>`).join('')}</div>
  <div class="kpis">
   <div class="kpi"><div class="l">Ofertas emitidas</div><div class="v">${A.ofertas}</div><div>${eur(A.ofertasImp)}</div>${delta(A.ofertas, B.ofertas)}</div>
   <div class="kpi"><div class="l">Pedidos firmados no cobrados</div><div class="v" style="color:var(--red)">${eur(pendImp)}</div><div>${pend.length} pedidos pendientes de cobro (total a hoy)</div></div>
   <div class="kpi"><div class="l">Ventas firmadas</div><div class="v">${eur(A.ventas)}</div><div>${A.pedidos} pedidos</div>${delta(A.ventas, B.ventas)}</div>
   <div class="kpi"><div class="l">Rentabilidad</div><div class="v">${A.margen.toFixed(1)} %</div><div>margen bruto sobre ventas</div>${delta(A.margen, B.margen, true)}</div>
  </div>
  <h3 style="margin-top:28px">Ventas firmadas por mes, ${y} frente a ${y - 1}</h3><div class="fig" id="chart"><svg role="img" aria-label="Ventas por mes"></svg></div>
  <div class="legend"><span><b style="color:var(--red)">■</b> ${y}</span><span><b style="color:var(--mute)">■</b> ${y - 1}</span></div>`;
}
function drawChart() {
  const box = document.getElementById('chart'); if (!box) return; const s = box.querySelector('svg');
  const W = s.clientWidth, H = s.clientHeight, y = HOY.getFullYear(), L = 64, R = 12, T = 12, Bm = 28;
  const meses = [...Array(12).keys()], serie = yy => meses.map(m => D.pedidos.filter(p => p.firmado && pd(p.fecha).getFullYear() === yy && pd(p.fecha).getMonth() === m).reduce((s2, p) => s2 + p.importe, 0));
  const a = serie(y), b = serie(y - 1), max = Math.max(...a, ...b, 1), step = Math.pow(10, Math.floor(Math.log10(max))) * (max / Math.pow(10, Math.floor(Math.log10(max))) > 5 ? 2 : 1);
  const top = Math.ceil(max / step) * step, cw = (W - L - R) / 12, bw = Math.max(3, cw * .32), Y = v => T + (H - T - Bm) * (1 - v / top);
  const nombres = ['ene','feb','mar','abr','may','jun','jul','ago','sep','oct','nov','dic'];
  let g = ''; for (let v = 0; v <= top; v += step) g += `<line x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--rule)"/><text x="${L - 8}" y="${Y(v) + 4}" text-anchor="end">${v >= 1000 ? Math.round(v / 1000) + ' k€' : v}</text>`;
  meses.forEach(m => { const x = L + m * cw + cw / 2; g += `<rect x="${x - bw - 1}" y="${Y(b[m])}" width="${bw}" height="${Y(0) - Y(b[m])}" fill="var(--mute)" opacity=".45"/>`;
    if (y === HOY.getFullYear() && m > HOY.getMonth()) {} else g += `<rect x="${x + 1}" y="${Y(a[m])}" width="${bw}" height="${Y(0) - Y(a[m])}" fill="#e4002b"/>`;
    if (W >= 520 || m % 2 === 0) g += `<text x="${x}" y="${H - 8}" text-anchor="middle">${nombres[m]}</text>`; });
  s.innerHTML = g;
}

const VISTAS = { catalogo: vCatalogo, leads: vLeads, presupuestos: vPresupuestos, produccion: vProduccion, entregas: vEntregas, montaje: vMontaje, panel: vPanel };
const main = document.getElementById('vista');
const chartObs = new ResizeObserver(() => drawChart());
function render() {
  const v = VISTAS[location.hash.slice(1)] ? location.hash.slice(1) : 'catalogo';
  document.querySelectorAll('#tabs a').forEach(a => { if (a.dataset.v === v) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current'); });
  main.innerHTML = VISTAS[v]();
  const c = document.getElementById('chart'); chartObs.disconnect(); if (c) { chartObs.observe(c); drawChart(); }
}
main.addEventListener('click', e => {
  const t = e.target.closest('button, a'); if (!t) return; const ds = t.dataset;
  if (ds.fam) { st.familia = ds.fam; render(); }
  else if (ds.add) { const p = D.catalogo.productos.find(x => x.id === ds.add); st.carrito.push({producto: p.nombre, cantidad: 1, importe: Math.round(p.precio * (1 - p.descuento_pct / 100))}); toast('Añadido al presupuesto nuevo'); render(); }
  else if (ds.quitar) { st.carrito.splice(+ds.quitar, 1); render(); }
  else if (ds.cli) { st.cli = ds.cli; st.pre = null; render(); }
  else if (ds.pre) { st.pre = ds.pre; render(); }
  else if (ds.firmar) { const p = D.presupuestos.find(x => x.id === ds.firmar); p.estado = 'Firmado'; p.recordatorios = []; toast('Firmado (simulado en la demo)'); render(); }
  else if (ds.mes) { const [y, m] = st.mes.split('-').map(Number), d = new Date(y, m - 1 + +ds.mes, 1); st.mes = iso(d).slice(0, 7); render(); }
  else if (ds.tipo) { st.tipo = ds.tipo; render(); }
  else if (ds.per) { st.periodo = ds.per; try { localStorage.setItem('tv-periodo', ds.per); } catch {} render(); }
  else if (ds.copy) { if (ds.copy === 'pre') { const p = D.presupuestos.find(x => x.id === st.pre); copiar(mensajePre(p)); } else copiar(document.getElementById(ds.copy).textContent); }
  else if (t.id === 'crear') { const cli = document.getElementById('nuevo-cli').value, prev = D.presupuestos.filter(p => p.cliente === cli);
    const n = {id: 'PRE-NUEVO-' + (D.presupuestos.length + 1), cliente: cli, version: prev.length + 1, fecha: iso(HOY), lineas: st.carrito.slice(), base: st.carrito.reduce((s, l) => s + l.importe, 0), estado: 'Pendiente de enviar', canal: null, recordatorios: [], origen: 'ejemplo'};
    D.presupuestos.push(n); st.carrito = []; st.cli = cli; st.pre = n.id; toast('Presupuesto creado en la demo'); render(); }
});
main.addEventListener('change', e => { if (e.target.id === 'tec') { document.getElementById('wa-montaje-box').innerHTML = waBox('montaje', resumenMontaje(e.target.value)); } });
window.addEventListener('hashchange', render);

function fuentes() {
  const e = D.fuentes.erpnext, act = e.actualizado ? new Date(e.actualizado).toLocaleString('es-ES', {day:'numeric', month:'short', hour:'2-digit', minute:'2-digit'}) : '—';
  if (e.url) document.getElementById('link-erp').href = e.url.replace(/\/$/, '') + '/desk';
  document.getElementById('fuentes').innerHTML = `<span class="pill"><span class="dot"></span>ERPNext · ${esc(e.empresa || '')} · ${esc(act)}</span><span class="pill"><span class="dot ${D.fuentes.catalogo === 'erpnext' ? '' : 'warn'}"></span>Catálogo: ${D.fuentes.catalogo === 'erpnext' ? 'ERPNext' : 'ejemplo'}</span>`;
}
async function start() {
  try { D = window.DATOS_DEMO || await fetch('data/app.json').then(r => r.json()); }
  catch { main.innerHTML = '<p>No se pudieron cargar los datos (data/app.json).</p>'; return; }
  HOY = pd(D.hoy); fuentes(); render();
}
start();
}
