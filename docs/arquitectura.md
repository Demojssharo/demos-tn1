# Arquitectura y frecuencias de conexión

**ERPNext es la única fuente de verdad.** La web de la demo solo lee (no escribe) y se publica en GitHub Pages.
Medusa se descartó: TECNI-VALLÈS vende por proyecto (presupuesto → pedido → producción → entrega → montaje),
no con carrito y pago online. Si algún día se vende online con checkout, se puede añadir una tienda encima de ERPNext.

## Dónde vive cada dato en ERPNext

| Dato | En ERPNext |
|---|---|
| Familias del catálogo | Grupos de artículos bajo «Catálogo TECNI-VALLÈS» |
| Productos (foto, render, vídeo, zona, descuento) | Artículo (Item): imagen, `url_render`, `url_video`, `zona_catalogo`, `descuento_catalogo` |
| Precios | Lista de precios «Tarifa TECNI-VALLÈS 2026» (EUR) |
| Leads y ofertas | Lead → Oportunidad → Presupuesto |
| Pedido y cobros 50/40/10 | Pedido de venta con calendario de pagos, Entrada de pago (con justificante) y Factura |
| Plan de producción | Proyecto creado con la plantilla «TECNI-VALLÈS · Ascensor con montaje» |
| Plan de compra | Pedido de compra en borrador a ON LEVEL (fábrica), ligado al proyecto |
| Gantt de compañía | Tareas de todos los proyectos, por tipo: Producción, Entrega, Montaje, Gestión |
| Entregas | Tareas de tipo «Entrega» (hito del 40 %); con stock, Albarán y Viaje de entrega |
| Montaje | Tareas de tipo «Montaje», con el campo «Técnico / responsable» |

## Automatismo «oferta → plan»

Script de cliente «TV - Plan de compra y producción al confirmar pedido» (Sales Order). Al **validar** un pedido
de venta de TECNI-VALLÈS SL desde ERPNext:

1. Crea el proyecto con la plantilla (10 fases con fechas desde hoy).
2. Crea un pedido de compra en borrador a «On Level Quality SL» con las líneas de producto (precio a confirmar).
3. Muestra los dos enlaces.

Funciona al validar desde la pantalla de ERPNext (los scripts de servidor están desactivados en este plan de Frappe Cloud).

## Frecuencia

| Flujo | Frecuencia | Cómo |
|---|---|---|
| ERPNext → web | Cada 15 min, lunes a sábado, 7:00–20:00 Madrid | GitHub Actions (`sincronizar.yml`) |
| Lectura completa | Cada noche, 3:00 Madrid | GitHub Actions |
| Resúmenes de producción, entregas y montaje | Cada día a las 7:30 | GitHub Actions (`whatsapp-diario.yml`) |

Si ERPNext no responde o rechaza la clave, se publica la última lectura guardada (`data/erpnext/snapshot.json`).

## Límites

- GitHub Actions no garantiza la hora exacta de las tareas programadas: pueden retrasarse varios minutos.
- GitHub Pages es público: la demo solo publica clientes marcados «(Demo)» o «(Ejemplo)».
- La cron de WhatsApp está en UTC: en horario de verano hay que adelantarla una hora.
- El histórico del panel (YTD vs año anterior) sigue siendo de ejemplo hasta que haya ventas reales en ERPNext.

## Pendiente para pasar de demo a producción

1. Clave de API del usuario de solo lectura en los secretos de GitHub.
2. Cuenta de WhatsApp Business (Cloud API) y una plantilla aprobada para los resúmenes.
3. Firma de presupuestos: portal de ERPNext o un servicio de firma.
4. Alojamiento con control de acceso para los datos reales.
5. Lista de materiales (BOM) y stock si TECNI-VALLÈS quiere planificar compras de componentes, no solo el equipo a ON LEVEL.
