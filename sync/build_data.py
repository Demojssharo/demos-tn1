"""Une los datos de ERPNext, Medusa y los de ejemplo en web/data/app.json
y genera dist/index.html (versión autónoma con los datos incrustados).

Protección de datos: por defecto solo se publican clientes cuyo nombre contenga
"(Demo)" o "(Ejemplo)". GitHub Pages es público; para publicar datos reales hay
que poner PUBLICAR_DATOS_REALES=true y usar un alojamiento con control de acceso.
"""
import json
import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PUBLICAR_REALES = os.getenv("PUBLICAR_DATOS_REALES", "false").lower() == "true"
ESTADOS_ERPNEXT = {"Draft": "Borrador", "Open": "Enviado", "Ordered": "Firmado", "Lost": "Perdido", "Expired": "Caducado"}


def leer(ruta, defecto=None):
    p = RAIZ / ruta
    return json.loads(p.read_text()) if p.exists() else defecto


def publicable(nombre: str) -> bool:
    return PUBLICAR_REALES or "(Demo)" in nombre or "(Ejemplo)" in nombre


def construir():
    erp = leer("data/erpnext/snapshot.json", {})
    medusa = leer("data/medusa/catalogo.json")
    cat = medusa or leer("data/seed/catalogo.json")
    ops = leer("data/seed/operaciones.json")

    # Relación catálogo ↔ artículos de ERPNext
    enlaces = {"prod-ser-1": "TV-MANT", "prod-ser-2": "TV-REP"}
    for p in cat["productos"]:
        p.setdefault("erpnext_item", enlaces.get(p["id"]))

    clientes = [{"nombre": c["name"], "tipo": c["customer_type"], "origen": "erpnext"} for c in erp.get("customers", [])]
    clientes += [{"nombre": c, "tipo": "—", "origen": "ejemplo"} for c in ops["clientes"]]

    presupuestos = list(ops["presupuestos"])
    for q in erp.get("quotations", []):
        presupuestos.append({
            "id": q["name"], "cliente": q["party_name"], "version": 1, "fecha": q["transaction_date"],
            "lineas": [{"producto": i["item_name"], "cantidad": i["qty"], "importe": i["amount"]} for i in q["items"]],
            "base": q["net_total"], "total": q["grand_total"], "estado": ESTADOS_ERPNEXT.get(q["status"], q["status"]),
            "canal": None, "recordatorios": [], "origen": "erpnext",
        })

    # Flujo de cobro: presupuesto -> pedido (proforma) -> anticipo 50 % -> factura total
    for pr in presupuestos:
        if pr.get("origen") != "erpnext":
            continue
        so = next((s for s in erp.get("sales_orders", []) if s.get("quotation") == pr["id"]), None)
        if not so:
            continue
        cobros = [p for p in erp.get("payments", []) if any(r["reference_name"] == so["name"] for r in p.get("references", []))]
        fact = next((f for f in erp.get("sales_invoices", []) if f["customer"] == so["customer"]), None)
        anticipo_ok = any(p["docstatus"] == 1 for p in cobros)
        pendiente = next((p for p in cobros if p["docstatus"] == 0), None)
        pr["flujo"] = {
            "pedido": so["name"], "total": so["grand_total"], "plazos": so["payment_schedule"],
            "cobrado": sum(p["paid_amount"] for p in cobros if p["docstatus"] == 1),
            "cobro_pendiente": pendiente and {"id": pendiente["name"], "importe": pendiente["paid_amount"],
                                              "justificante": pendiente["justificante_bancario"]},
            "factura": fact and {"id": fact["name"], "estado": "Emitida" if fact["docstatus"] == 1 else "Borrador",
                                 "pendiente": fact.get("outstanding_amount")},
            "paso": 5 if fact else 4 if anticipo_ok else 3,
        }
        pr["estado"] = "Facturado" if fact else "Anticipo cobrado" if anticipo_ok else "Firmado · proforma enviada"

    produccion = list(ops["produccion"])
    for pr in erp.get("projects", []):
        fases = [{"fase": t["subject"], "inicio": t["exp_start_date"][:10], "fin": t["exp_end_date"][:10]}
                 for t in erp.get("tasks", []) if t["project"] == pr["name"]]
        produccion.append({"id": pr["name"], "cliente": pr["customer"], "producto": pr["project_name"],
                           "fases": fases, "origen": "erpnext"})

    montajes = list(ops["montajes"])
    for t in erp.get("tasks", []):
        pr = next((p for p in erp.get("projects", []) if p["name"] == t["project"]), {})
        montajes.append({"tarea": t["subject"], "cliente": pr.get("customer", ""), "tecnico": "Sin asignar",
                         "inicio": t["exp_start_date"][:10], "fin": t["exp_end_date"][:10],
                         "estado": "Planificada" if t["status"] == "Open" else t["status"], "origen": "erpnext"})

    # Embudo comercial: leads, oportunidades y presupuestos de ERPNext
    ESTADO_LEAD = {"Lead": "Nuevo lead", "Open": "Contactado", "Replied": "Contactado", "Interested": "Contactado"}
    embudo = []
    for l in erp.get("leads", []):
        if l["status"] in ESTADO_LEAD:
            embudo.append({"id": l["name"], "tipo": "Lead", "cliente": l.get("company_name") or l["lead_name"],
                           "contacto": l["lead_name"], "etapa": ESTADO_LEAD[l["status"]], "importe": 0,
                           "origen_lead": l.get("utm_source"), "fecha": (l.get("creation") or "")[:10], "origen": "erpnext"})
    for o in erp.get("opportunities", []):
        if o["status"] in ("Open", "Replied", "Quotation"):
            embudo.append({"id": o["name"], "tipo": "Oportunidad", "cliente": o.get("customer_name") or o["party_name"],
                           "etapa": o.get("sales_stage") or "Contactado", "importe": o.get("opportunity_amount") or 0,
                           "probabilidad": o.get("probability"), "cierre": o.get("expected_closing"),
                           "origen_lead": o.get("utm_source"), "fecha": o.get("transaction_date"), "origen": "erpnext"})
    for q in erp.get("quotations", []):
        etapa = {"Open": "Presupuesto enviado", "Draft": "Presupuesto enviado", "Ordered": "Ganado", "Lost": "Perdido"}.get(q["status"])
        if etapa:
            embudo.append({"id": q["name"], "tipo": "Presupuesto", "cliente": q["party_name"], "etapa": etapa,
                           "importe": q["net_total"], "fecha": q["transaction_date"], "origen": "erpnext"})

    def filtra(lista, campo="cliente"):
        return [x for x in lista if publicable(x[campo])]

    datos = {
        "hoy": ops["hoy"],
        "fuentes": {
            "erpnext": {"url": erp.get("source"), "actualizado": erp.get("fetched_at"), "empresa": erp.get("company")},
            "catalogo": "medusa" if medusa else "ejemplo",
            "medusa": {"url": os.getenv("MEDUSA_ADMIN_URL") or None},
        },
        "catalogo": cat,
        "clientes": filtra(clientes, "nombre"),
        "presupuestos": filtra(presupuestos),
        "embudo": filtra(embudo),
        "pedidos": filtra(ops["pedidos"]),
        "produccion": filtra(produccion),
        "entregas": filtra(ops["entregas"]),
        "montajes": filtra(montajes),
        "tecnicos": ops["tecnicos"],
    }
    (RAIZ / "web/data").mkdir(parents=True, exist_ok=True)
    (RAIZ / "web/data/app.json").write_text(json.dumps(datos, ensure_ascii=False, indent=1))

    html = (RAIZ / "web/index.html").read_text()
    css = (RAIZ / "web/styles.css").read_text()
    js = (RAIZ / "web/app.js").read_text()
    incrustado = (html.replace('<link rel="stylesheet" href="styles.css">', f"<style>\n{css}\n</style>")
                  .replace('<script src="app.js"></script>',
                           "<script>window.DATOS_DEMO = " + json.dumps(datos, ensure_ascii=False).replace("</", "<\\/")
                           + ";</script>\n<script>\n" + js + "\n</script>"))
    (RAIZ / "dist").mkdir(exist_ok=True)
    (RAIZ / "dist/index.html").write_text(incrustado)
    print(f"app.json: {len(datos['presupuestos'])} presupuestos, {len(datos['produccion'])} órdenes, "
          f"{len(datos['montajes'])} tareas de montaje; dist/index.html generado")


if __name__ == "__main__":
    construir()
