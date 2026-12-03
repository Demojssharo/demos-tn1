# Arquitectura y frecuencias de conexión

## Quién manda en cada dato

| Dato | Sistema maestro | Por qué |
|---|---|---|
| Catálogo (familias, fichas, render, vídeo, zona) | Medusa | Es contenido comercial y de web; Medusa lo publica en la tienda |
| Precio de tarifa y coste | ERPNext | Es dato contable; Medusa lo recibe |
| Descuento comercial | Medusa (metadata) | Lo decide marketing por campaña |
| Presupuestos y pedidos | ERPNext | Tienen valor fiscal; se facturan desde el ERP |
| Producción, entregas y montaje | ERPNext (proyectos y tareas) | Es planificación interna |
| Cobros | ERPNext | Contabilidad |

## Frecuencia óptima

| Flujo | Sentido | Frecuencia | Cómo |
|---|---|---|---|
| Pedido nuevo en la tienda | Medusa → ERPNext | Tiempo real | Webhook o *subscriber* de Medusa que crea el pedido de venta en ERPNext |
| Pago o cambio de estado | Medusa → ERPNext | Tiempo real | Webhook |
| Cliente nuevo | Medusa → ERPNext | Tiempo real, con su primer pedido | Webhook |
| Presupuestos, proyectos y tareas | ERPNext → demo | Cada 15 min en horario laboral | GitHub Actions (`sincronizar.yml`) |
| Precios | ERPNext → Medusa | Cada hora | GitHub Actions |
| Catálogo | Medusa → demo | Cada noche (3:00) + botón «sincronizar ahora» | GitHub Actions |
| Conciliación completa | Ambos | Cada noche | GitHub Actions |
| Resúmenes de producción, entregas y montaje | Demo → WhatsApp | Cada día a las 7:30 | GitHub Actions (`whatsapp-diario.yml`) |

Regla: **tiempo real para lo que mueve dinero** (pedidos y pagos), **periódico para lo que cambia poco** (catálogo y precios)
y **una conciliación diaria** que corrige cualquier evento perdido. El volumen de TECNI-VALLÈS (instalaciones, no miles
de pedidos) no justifica más frecuencia.

## Límites de GitHub

- GitHub Actions no garantiza la hora exacta de las tareas programadas: pueden retrasarse varios minutos.
  Por eso los flujos en tiempo real (pedidos y pagos) van por webhook en un servidor, no en Actions.
- GitHub Pages es público: la demo solo publica datos marcados como Demo o Ejemplo.
- La cron de WhatsApp está en UTC: en horario de verano hay que adelantarla una hora.

## Pendiente para pasar de demo a producción

1. Instancia de Medusa y su clave de administración.
2. Usuario de ERPNext de solo lectura para la sincronización y otro con permisos de escritura para los pedidos de la tienda.
3. Cuenta de WhatsApp Business (Cloud API) y una plantilla aprobada para los resúmenes.
4. Firma de presupuestos: integrar un servicio de firma o el portal de ERPNext.
5. Alojamiento con control de acceso para los datos reales.
