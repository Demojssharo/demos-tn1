# TECNI-VALLÈS · Demo operativa

## Operativa en una página (dentro de ERPNext)

| URL | Quién | Qué ve |
|---|---|---|
| **https://demo-onlevel.z.frappe.cloud/operativa** (antes /tv) | Empleados (usuarios de sistema) | Todo, ordenado por el recorrido del cliente: Hoy · Clientes · Obras · Facturación · Catálogo · Ajustes |
| **https://demo-onlevel.z.frappe.cloud/productos** (antes /home) | Compradores (rol «Comprador TV», usuario web) | Solo la home: productos publicados, pedir visita / oferta / comprar y sus solicitudes |

**Perfiles.** El perfil sale del tipo de usuario de ERPNext: *System User* = empleado; *Website User* con rol
«Comprador TV» = comprador. Los compradores solo tienen permiso de lectura sobre «TV Producto Home» y de crear/leer
sus propias «TV Solicitud»: no pueden ver artículos internos, costes, clientes ni ofertas. Los empleados invitan
compradores desde *Solicitudes → Invitar comprador*.

**Catálogo = base maestra.** Cada artículo tiene:
- «Se vende» (`is_sales_item`) y «Mostrar en la home» (`mostrar_en_home`).
- Lista de materiales opcional (BOM de ERPNext) con **proveedor por línea** (campo `proveedor` en BOM Item) y coste
  de la tarifa de compras «Costes TECNI-VALLÈS 2026». Producto sencillo = sin lista de materiales.
- La home es un espejo (doctype «TV Producto Home») que la app mantiene sincronizado al guardar productos.

**Menú.** Seis entradas con pestañas: *Hoy* (qué hay que hacer y cifras por fase) · *Clientes* (expedientes en
columnas Lead → Visita → Oferta → Firma → Obra y cobros, configurador, solicitudes, visitas, ofertas, leads) · *Obras*
(Gantt, entregas, montaje, previsto vs real) · *Facturación* (cobros por hito y facturas) · *Catálogo* (productos y
home) · *Ajustes* (captación y CAC, opciones del configurador, usuarios, plantilla de obra, ayuda). El asistente de
texto y voz se abre desde el menú lateral como una columna que no tapa el contenido.

**Expediente.** Un cliente y su obra en una pantalla, compuesto con los enlaces de ERPNext (TV Visita → Lead,
TV Solicitud, Quotation, Sales Order, Project, Payment Schedule): fases, siguiente paso y alertas de atasco.

**Flujo actual.** Lead (web, email, teléfono, WhatsApp o manual; cada lead crea su TV Visita) → visita presencial →
presupuesto en la visita con el **configurador** (modelo, medidas, acabados, puertas, techos, suelos, colores y obra:
proyecto, licencia, albañilería, pintura, electricidad, desmontaje; precio al momento) → oferta en borrador con la
configuración guardada (`Quotation.configuracion`, se puede reconfigurar) → validar, adjuntar contrato y planos →
firma presencial o remota = aprobación → pedido 50/40/10, proyecto y compras. Las opciones están en el doctype
«TV Opcion» y se editan en *Ajustes → Opciones del configurador*. **Los precios actuales son de demostración.**

**Catálogo real.** Los 18 modelos de tecnivalles.com (ascensores domésticos C25/C50, elevadores verticales, sillas y
plataformas salvaescaleras, montacargas) con foto, datos técnicos y enlace a su ficha PDF (`Item.url_ficha`).

**Flujo de venta (detalle).** Home → solicitud (visita, oferta o compra) → *Solicitudes* → oportunidad / oferta / pedido →
«Aceptada» crea el pedido de venta 50/40/10, el proyecto con 10 fases y **un pedido de compra por proveedor** a partir
de la lista de materiales (ON LEVEL, albañil, pintor, montaje). Sin lista de materiales, el equipo se pide a ON LEVEL.
El margen del Panel sale de esos pedidos de compra.

Código: `web/app/tv.js`. Las páginas web «tv» y «home» de ERPNext solo contienen un cargador que trae ese archivo
desde GitHub Pages: cada push a `main` publica la nueva versión (GitHub Pages puede tardar hasta 10 minutos en servirla).
No hay claves en el navegador: usa la sesión de ERPNext.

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

## Versiones (pruebas → producción)

- **Producción** carga una copia fija de `tv.js` guardada en el propio ERPNext (`/files/tv-vAAAAMMDD-hash.js`). Lo que se suba a GitHub **no** llega al equipo hasta publicarlo.
- **Pruebas**: abrir `/operativa?canal=pruebas` usa en ese navegador la última versión de GitHub Pages (aparece una etiqueta amarilla). `/operativa?canal=produccion` vuelve a la fijada.
- **Publicar**: Ajustes → Versiones → «Publicar la versión de pruebas en producción» (solo dirección). Sube la copia, comprueba que coincide y cambia el cargador de `/tv`, `/home` y las páginas `/firma/…`.
- **Volver atrás**: en el historial, «Volver a esta» en cualquier versión anterior.
