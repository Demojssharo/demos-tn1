# TECNI-VALLÈS · Demo operativa

## Operativa en una página (dentro de ERPNext)

**https://demo-onlevel.z.frappe.cloud/tv** · entra con tu usuario de ERPNext.

- Menú lateral: Panel (por defecto), Catálogo, Leads y oportunidades, Ofertas, Gantt de compañía, Entregas, Montaje.
- Formularios cortos que **escriben directamente en ERPNext**: producto (con foto, render, vídeo, zona, precio y descuento), oferta, lead.
- «Aceptada» en una oferta crea el pedido con cobros 50/40/10, el proyecto con sus fases y el pedido de compra a ON LEVEL.
- Gantt, entregas y montaje editables (fechas, estado, técnico).
- Asistente de texto y voz (dictado en Chrome) que navega, consulta y abre formularios.

Código: `web/app/tv.js`. La página web «tv» de ERPNext solo contiene un cargador que trae ese archivo desde GitHub Pages,
así que **cada push a `main` publica la nueva versión**. No hay claves en el navegador: usa la sesión de ERPNext.

## Demo estática (pública, solo lectura)

Demo web de la operativa de TECNI-VALLÈS. **Todo sale de ERPNext**: catálogo, CRM, presupuestos, cobros, proyectos, entregas y montaje.
Se publica en **GitHub Pages** y se actualiza sola con **GitHub Actions**.

## Estructura de la demo

| Sección | Qué muestra | Origen de los datos |
|---|---|---|
| Catálogo | Familias → productos con zona, precio, descuento, render y vídeo; botón para crear producto | ERPNext (artículos y tarifa) |
| Leads y ofertas | Embudo comercial | ERPNext (CRM) |
| Presupuestos | Por cliente, varias versiones, envío por email y WhatsApp, firma y recordatorios (3, 7 y 14 días) | ERPNext + ejemplo |
| Gantt de compañía | Todos los proyectos por fase (producción, entrega, montaje, gestión) y su pedido de compra | ERPNext (proyectos y tareas) |
| Calendario de entregas | Entregas en obra por día y lista, con resumen diario por WhatsApp | ERPNext (tareas «Entrega») |
| Tareas de montaje | Tareas por técnico, con resumen diario por WhatsApp | ERPNext (tareas «Montaje») |
| Panel | Día / mes / YTD frente al año anterior: ofertas, pedidos firmados no cobrados, ventas y rentabilidad | Ejemplo (pedidos de ERPNext cuando haya histórico) |

Cada registro lleva su origen: «ERPNext» o «ejemplo». Ver `docs/arquitectura.md` para el automatismo oferta → plan de compra y producción.

## Carpetas

```
web/                 página (index.html, styles.css, app.js) y web/data/app.json
data/erpnext/        última lectura de ERPNext
data/seed/           datos de ejemplo
sync/                scripts de sincronización y WhatsApp
.github/workflows/   automatizaciones programadas
docs/arquitectura.md flujo de datos y frecuencias
```

## Puesta en marcha en GitHub

1. Crear el repositorio y subir esta carpeta a la rama `main`.
2. **Settings → Pages → Source: GitHub Actions.**
3. **Settings → Secrets and variables → Actions**, crear los secretos que se vayan a usar:
   - `ERPNEXT_URL`, `ERPNEXT_API_KEY`, `ERPNEXT_API_SECRET` (usuario de ERPNext de **solo lectura**).
   - `WHATSAPP_TOKEN`, `WHATSAPP_PHONE_ID`, `WHATSAPP_DESTINOS`, `WHATSAPP_PLANTILLA` (WhatsApp Business Cloud API).
4. **Actions → Sincronizar y publicar → Run workflow** para la primera publicación.

Sin secretos, la demo funciona igual con la última lectura guardada y los datos de ejemplo.

## Probar en local

```bash
pip install -r requirements.txt
python sync/seed_demo.py          # datos de ejemplo
python sync/erpnext_sync.py       # opcional, con las variables ERPNEXT_*
python sync/build_data.py         # genera web/data/app.json y dist/index.html
python -m http.server -d web 8000 # abrir http://localhost:8000
```

## Protección de datos

GitHub Pages es **público**. Por defecto solo se publican clientes cuyo nombre contiene «(Demo)» o «(Ejemplo)».
Para trabajar con datos reales hay que usar un alojamiento con control de acceso (por ejemplo, Cloudflare Pages con Access)
y poner `PUBLICAR_DATOS_REALES=true`. Nunca se guardan claves en el código: van como secretos del repositorio.
