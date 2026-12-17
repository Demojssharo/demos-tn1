// Prueba de humo de la app /tv, como un visitante sin sesión (lo que ve cualquier revisor externo).
// Se ejecuta en GitHub Actions después de cada publicación. Si falla, la app no deja publicar en producción.
import { chromium } from 'playwright';

const BASE = process.env.TV_URL || 'https://demo-onlevel.z.frappe.cloud';
const fallos = [], hecho = [];
const ok = (cond, txt) => (cond ? hecho : fallos).push(txt);

const navegador = await chromium.launch();
async function pagina(url, ancho = 1280) {
  const ctx = await navegador.newContext({ viewport: { width: ancho, height: 800 } });
  const p = await ctx.newPage(), errores = [], malas = [];
  p.on('console', m => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errores.push(m.text()); });
  p.on('pageerror', e => errores.push(String(e)));
  p.on('response', r => { if (r.status() >= 400 && new URL(r.url()).host === new URL(BASE).host) malas.push(`${r.status()} ${r.url()}`); });
  await p.goto(url, { waitUntil: 'networkidle', timeout: 60000 });
  await p.waitForSelector('#tv-entrar', { timeout: 30000 }).catch(() => null);
  return { p, ctx, errores, malas };
}

const ANCLAS = ['ayuda', 'montajes', 'mismontajes', 'costes', 'facturacion', 'banco'];
for (const [n, canal] of ['pruebas', 'produccion', 'pruebas', 'produccion', 'pruebas', 'produccion'].entries()) {
  const ancla = ANCLAS[n], ruta = `/tv?canal=${canal}&r=humo#${ancla}`;
  const { p, ctx, errores, malas } = await pagina(BASE + ruta);
  const texto = await p.innerText('body');
  ok(/Área de empleados/.test(texto), `${canal} #${ancla}: sin sesión sale la entrada de empleados`);
  const href = await p.getAttribute('#tv-entrar', 'href').catch(() => null);
  ok(href && decodeURIComponent(href).endsWith(ruta), `${canal} #${ancla}: «Entrar» conserva la dirección completa (${href && decodeURIComponent(href)})`);
  await p.evaluate(() => { location.hash = '#panel'; });
  await p.waitForTimeout(300);
  const href2 = await p.getAttribute('#tv-entrar', 'href').catch(() => null);
  ok(href2 && decodeURIComponent(href2).endsWith('#panel'), `${canal} #${ancla}: «Entrar» sigue al ancla nueva`);
  ok(!errores.length, `${canal} #${ancla}: sin errores de JavaScript${errores.length ? ' → ' + errores.join(' | ') : ''}`);
  ok(!malas.length, `${canal} #${ancla}: sin respuestas 4xx/5xx del ERP${malas.length ? ' → ' + malas.join(' | ') : ''}`);
  await ctx.close();
}
// Móvil: la entrada cabe sin desplazamiento lateral.
{
  const { p, ctx } = await pagina(BASE + '/tv?canal=pruebas#hoy', 390);
  const ancho = await p.evaluate(() => document.documentElement.scrollWidth);
  ok(ancho <= 392, `móvil: sin desplazamiento lateral (${ancho}px)`);
  await ctx.close();
}
await navegador.close();

console.log('Correcto:\n  ' + hecho.join('\n  '));
if (fallos.length) { console.error('FALLOS:\n  ' + fallos.join('\n  ')); process.exit(1); }
console.log(`Prueba de humo superada (${hecho.length} comprobaciones).`);
