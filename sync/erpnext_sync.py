"""Lee de ERPNext los datos de TECNI-VALLÈS y los guarda en data/erpnext/snapshot.json.

Variables de entorno (secretos del repositorio en GitHub):
  ERPNEXT_URL         p. ej. https://demo-onlevel.z.frappe.cloud
  ERPNEXT_API_KEY     clave API de un usuario de solo lectura
  ERPNEXT_API_SECRET  secreto de esa clave
  ERPNEXT_COMPANY     por defecto "TECNI-VALLÈS SL"
"""
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests

RAIZ = Path(__file__).resolve().parent.parent
URL = os.environ.get("ERPNEXT_URL", "").strip().rstrip("/")
for _sufijo in ("/desk", "/app"):
    if URL.endswith(_sufijo):
        URL = URL[: -len(_sufijo)]
CLAVE = os.environ.get("ERPNEXT_API_KEY", "").strip()
SECRETO = os.environ.get("ERPNEXT_API_SECRET", "").strip()
EMPRESA = os.environ.get("ERPNEXT_COMPANY", "TECNI-VALLÈS SL")
GRUPO_CATALOGO = os.environ.get("ERPNEXT_GRUPO_CATALOGO", "Catálogo TECNI-VALLÈS")
TARIFA = os.environ.get("ERPNEXT_TARIFA", "Tarifa TECNI-VALLÈS 2026")
S = requests.Session()
S.headers["Authorization"] = f"token {CLAVE}:{SECRETO}"


def comprobar_acceso():
    """Falla con un mensaje claro (sin mostrar las claves) si ERPNext rechaza la clave."""
    r = S.get(f"{URL}/api/method/frappe.auth.get_logged_user", timeout=30)
    if r.status_code == 401 or r.status_code == 403:
        sys.exit(
            f"ERPNext rechaza la clave ({r.status_code}). Revisa que ERPNEXT_API_KEY y ERPNEXT_API_SECRET "
            f"sean la pareja generada en la misma pulsación de 'Generar claves' (longitudes: clave {len(CLAVE)}, "
            f"secreto {len(SECRETO)}; ambas suelen ser 15) y que el usuario esté habilitado. Huella de la clave: "
            f"{__import__('hashlib').sha256(CLAVE.encode()).hexdigest()[:8]}"
        )
    r.raise_for_status()
    print("Conectado a ERPNext como", r.json().get("message"))


def lista(doctype, campos, filtros=None, orden=None, limite=500):
    params = {"fields": json.dumps(campos), "limit_page_length": limite}
    if filtros:
        params["filters"] = json.dumps(filtros)
    if orden:
        params["order_by"] = orden
    r = S.get(f"{URL}/api/resource/{doctype}", params=params, timeout=30)
    r.raise_for_status()
    return r.json()["data"]


def doc(doctype, nombre):
    r = S.get(f"{URL}/api/resource/{doctype}/{requests.utils.quote(nombre, safe='')}", timeout=30)
    r.raise_for_status()
    return r.json()["data"]


def main():
    if not URL:
        sys.exit("Falta ERPNEXT_URL: no se sincroniza (se mantiene el snapshot actual).")
    comprobar_acceso()
    presupuestos = []
    for q in lista("Quotation", ["name", "party_name", "transaction_date", "valid_till", "status", "docstatus",
                                 "net_total", "grand_total"], [["company", "=", EMPRESA]], "transaction_date desc", 200):
        d = doc("Quotation", q["name"])
        q["items"] = [{k: i[k] for k in ("item_code", "item_name", "qty", "rate", "amount")} for i in d["items"]]
        presupuestos.append(q)
    proyectos = lista("Project", ["name", "project_name", "customer", "expected_start_date", "expected_end_date",
                                  "status", "percent_complete", "sales_order"], [["company", "=", EMPRESA]])
    tareas = lista("Task", ["name", "subject", "project", "exp_start_date", "exp_end_date", "status", "progress",
                            "type", "tecnico"],
                   [["project", "in", [p["name"] for p in proyectos] or ["-"]]], "exp_start_date asc")
    # Catálogo: familias (grupos bajo GRUPO_CATALOGO), artículos con zona/render/vídeo/descuento y tarifa
    familias = lista("Item Group", ["name"], [["parent_item_group", "=", GRUPO_CATALOGO]], "lft asc")
    articulos = lista("Item", ["item_code", "item_name", "description", "item_group", "image", "url_video",
                               "url_render", "zona_catalogo", "descuento_catalogo"],
                      [["disabled", "=", 0], ["item_group", "in", [f["name"] for f in familias] or ["-"]]], "item_code asc")
    precios = {ip["item_code"]: ip["price_list_rate"] for ip in
               lista("Item Price", ["item_code", "price_list_rate"], [["price_list", "=", TARIFA]])}
    for a in articulos:
        a["precio"] = precios.get(a["item_code"])
    pedidos = []
    for so in lista("Sales Order", ["name", "customer", "transaction_date", "grand_total", "advance_paid", "per_billed", "status"],
                    [["company", "=", EMPRESA], ["docstatus", "=", 1]], "transaction_date desc", 200):
        d = doc("Sales Order", so["name"])
        so["quotation"] = (d["items"] or [{}])[0].get("prevdoc_docname")
        so["payment_schedule"] = [{k: p.get(k) for k in ("payment_term", "description", "invoice_portion", "payment_amount", "due_date")}
                                  for p in d.get("payment_schedule", [])]
        pedidos.append(so)
    cobros = []
    for pe in lista("Payment Entry", ["name", "party", "paid_amount", "docstatus", "posting_date", "mode_of_payment", "justificante_bancario"],
                    [["company", "=", EMPRESA], ["payment_type", "=", "Receive"], ["docstatus", "<", 2]], "posting_date desc", 500):
        d = doc("Payment Entry", pe["name"])
        pe["justificante_bancario"] = bool(pe.get("justificante_bancario"))  # no se publica el archivo, solo si existe
        pe["references"] = [{k: r.get(k) for k in ("reference_doctype", "reference_name", "allocated_amount")} for r in d.get("references", [])]
        cobros.append(pe)
    leads = lista("Lead", ["name", "lead_name", "company_name", "status", "utm_source", "creation"],
                  [["company", "=", EMPRESA]], "creation desc", 500)
    oportunidades = lista("Opportunity", ["name", "party_name", "customer_name", "opportunity_from", "sales_stage", "status",
                                          "opportunity_amount", "probability", "expected_closing", "transaction_date", "utm_source"],
                          [["company", "=", EMPRESA]], "transaction_date desc", 500)
    facturas = lista("Sales Invoice", ["name", "customer", "grand_total", "outstanding_amount", "docstatus", "status", "posting_date"],
                     [["company", "=", EMPRESA], ["docstatus", "<", 2]], "posting_date desc", 500)
    compras = lista("Purchase Order", ["name", "supplier", "project", "status", "docstatus", "schedule_date", "grand_total"],
                    [["company", "=", EMPRESA], ["docstatus", "<", 2]], "transaction_date desc", 500)
    clientes = {q["party_name"] for q in presupuestos} | {p["customer"] for p in proyectos if p.get("customer")}
    snap = {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "source": URL,
        "company": EMPRESA,
        "customers": lista("Customer", ["name", "customer_type", "customer_group", "territory"], [["name", "in", sorted(clientes) or ["-"]]]),
        "item_groups": familias,
        "items": articulos,
        "quotations": presupuestos,
        "projects": proyectos,
        "tasks": tareas,
        "sales_orders": pedidos,
        "payments": cobros,
        "sales_invoices": facturas,
        "purchase_orders": compras,
        "leads": leads,
        "opportunities": oportunidades,
    }
    (RAIZ / "data/erpnext/snapshot.json").write_text(json.dumps(snap, ensure_ascii=False, indent=1, default=str))
    print(f"ERPNext: {len(presupuestos)} presupuestos, {len(proyectos)} proyectos, {len(tareas)} tareas")


if __name__ == "__main__":
    main()
