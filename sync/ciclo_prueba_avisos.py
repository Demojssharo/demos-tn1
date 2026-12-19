"""Ciclo de prueba completo de los mensajes y avisos (lo lanza el flujo «Ciclo de prueba de avisos» de GitHub).

Prepara datos de prueba marcados «(Prueba)», activa los avisos en MODO PRUEBA (todo llega a email_direccion)
y ejecuta los avisos como si fueran las 8 h. Con LIMPIAR=1 deshace lo que creó (anula el cobro y borra el resto).

  · Montadores «Equipo 1» y «Equipo 2»: email jss.haro+montador1@gmail.com y +montador2 (llegan a tu Gmail).
  · Cliente «Cliente avisos (Prueba)» con email jss.haro+cliente@gmail.com.
  · Visita agendada para mañana (gracias por la solicitud + confirmación de visita).
  · Obra «Avisos (Prueba)» con dos fases de hoy: una para cada montador (su trabajo de hoy).
  · Partes de ayer: Equipo 1 6 h y Equipo 2 6 h con incidencia, sobre 4 h previstas (horas de ayer y desviación).
  · Un cobro de 100 € del cliente (gracias por el pago, con el estado de su cuenta).
  · Tú pasas a ser también «Comercial» en los avisos (resumen de pendientes del comercial).
La factura nueva y el recordatorio de cobro necesitan una factura confirmada: el script deja una en BORRADOR
para que la confirmes tú en la app; al confirmarla, el siguiente aviso (cada hora) manda el email con el PDF.
"""
import json
import os
import sys
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.dirname(__file__))
import avisos as A  # noqa: E402

YO = "jss.haro@gmail.com"
CLIENTE = "Cliente avisos (Prueba)"
OBRA = "Avisos (Prueba)"
MONT = {"Equipo 1": "jss.haro+montador1@gmail.com", "Equipo 2": "jss.haro+montador2@gmail.com"}
HOY = date.today()
AYER = HOY - timedelta(days=1)


def crear(doc):
    return A.api("POST", f"/api/resource/{doc['doctype']}", json=doc)["data"]


def fijar(dt, n, v):
    return A.api("PUT", f"/api/resource/{dt}/{A.requests.utils.quote(n, safe='')}", json=v)["data"]


def metodo(m, **kw):
    return A.api("POST", f"/api/method/{m}", json=kw).get("message")


def uno(dt, filtros, campos=("name",)):
    r = A.lista(dt, list(campos), filtros, limite=1)
    return r[0] if r else None


def preparar():
    log = []
    aj = A.leer("TV Ajustes", "TV Ajustes")
    for n, e in MONT.items():
        if uno("TV Montador", [["name", "=", n]]):
            fijar("TV Montador", n, {"email": e, "activo": 1}); log.append(f"montador {n} → {e}")
    cli = uno("Customer", [["customer_name", "=", CLIENTE]])
    if not cli:
        cli = crear({"doctype": "Customer", "customer_name": CLIENTE, "customer_type": "Individual", "email_id": "jss.haro+cliente@gmail.com"})
    else:
        fijar("Customer", cli["name"], {"email_id": "jss.haro+cliente@gmail.com", "disabled": 0})
    log.append(f"cliente {cli['name']}")
    if not uno("TV Visita", [["nombre", "=", CLIENTE], ["estado", "!=", "Cancelada"]]):
        v = crear({"doctype": "TV Visita", "nombre": CLIENTE, "cliente": cli["name"], "email": "jss.haro+cliente@gmail.com", "telefono": "600000000",
                   "direccion": "C/ Prueba 1", "poblacion": "Sabadell", "producto_nombre": "Ascensor unifamiliar", "origen": "Teléfono",
                   "estado": "Agendada", "fecha": f"{HOY + timedelta(days=1)} 10:00:00", "comercial": YO, "notas": "PRUEBA de avisos"})
        log.append(f"visita {v['name']}")
    pr = uno("Project", [["project_name", "=", OBRA]])
    if not pr:
        pr = crear({"doctype": "Project", "project_name": OBRA, "company": A.EMPRESA, "customer": cli["name"], "status": "Open",
                    "expected_start_date": str(AYER), "expected_end_date": str(HOY + timedelta(days=3))})
    log.append(f"obra {pr['name']}")
    tareas = {}
    for i, (m, prev) in enumerate([("Equipo 1", 4), ("Equipo 2", 4)], 1):
        t = uno("Task", [["project", "=", pr["name"]], ["tecnico", "=", m]])
        if not t:
            t = crear({"doctype": "Task", "project": pr["name"], "subject": f"Montaje prueba avisos · fase {i}", "type": "Montaje", "tecnico": m,
                       "exp_start_date": str(AYER), "exp_end_date": str(HOY + timedelta(days=1)), "expected_time": prev, "status": "Open"})
        tareas[m] = t["name"]
    for m, h, causa in [("Equipo 1", 6, None), ("Equipo 2", 6, "Falta material o pieza")]:
        if not uno("TV Parte", [["tarea", "=", tareas[m]], ["fecha", "=", str(AYER)]]):
            crear({"doctype": "TV Parte", "empresa": A.EMPRESA, "proyecto": pr["name"], "tarea": tareas[m], "fecha": str(AYER), "montador": m, "operario": m,
                   "horas": h, "avance": 50, "hito": "Incidencia" if causa else "Avance", "actividad": "Mecánica", "causa": causa,
                   "descripcion": "PRUEBA de avisos" + (f" · Incidencia: {causa}" if causa else ""), "origen": "Ciclo de prueba de avisos"})
        fijar("Task", tareas[m], {"horas_reales": h})
    log.append("partes de ayer: Equipo 1 6 h, Equipo 2 6 h con incidencia (4 h previstas cada uno)")
    if not uno("Payment Entry", [["party", "=", cli["name"]], ["docstatus", "=", 1]]):
        banco = uno("Account", [["company", "=", A.EMPRESA], ["account_type", "=", "Bank"], ["is_group", "=", 0]])
        pe = crear({"doctype": "Payment Entry", "payment_type": "Receive", "company": A.EMPRESA, "posting_date": str(HOY), "mode_of_payment": "Transferencia bancaria",
                    "party_type": "Customer", "party": cli["name"], "paid_to": banco["name"], "paid_amount": 100, "received_amount": 100,
                    "reference_no": "PRUEBA-AVISOS", "reference_date": str(HOY), "remarks": "PRUEBA de avisos: se anula al limpiar"})
        metodo("frappe.client.submit", doc=A.leer("Payment Entry", pe["name"]))
        log.append(f"cobro {pe['name']} de 100 €")
    if not uno("Sales Invoice", [["customer", "=", cli["name"]], ["docstatus", "<", 2]]):
        si = crear({"doctype": "Sales Invoice", "company": A.EMPRESA, "customer": cli["name"], "posting_date": str(HOY), "due_date": str(HOY + timedelta(days=3)),
                    "items": [{"item_code": "TV-REP", "qty": 1, "rate": 50, "description": "PRUEBA de avisos: confírmala para probar la factura con PDF"}],
                    "remarks": "PRUEBA de avisos"})
        log.append(f"factura en BORRADOR {si['name']} (confírmala tú para probar el email con PDF)")
    tipos = A.jsn(aj.get("usuarios_tipo"), {})
    if "comercial" not in tipos.get(YO, []):
        tipos[YO] = list(dict.fromkeys((tipos.get(YO) or ["direccion"]) + ["comercial"]))
        A.fijar_ajuste("usuarios_tipo", json.dumps(tipos))
    cfg = A.jsn(aj.get("avisos_config"), {})
    cfg.update({"clientes_activo": True, "modo_prueba": True, "internos_activo": True, "desde": str(AYER)})
    cfg.setdefault("horas", [8, 14, 16])
    A.fijar_ajuste("avisos_config", json.dumps(cfg))
    log.append("avisos activados en MODO PRUEBA (todo a email_direccion), desde ayer")
    return log


def limpiar():
    log = []
    cli = uno("Customer", [["customer_name", "=", CLIENTE]])
    if cli:
        for pe in A.lista("Payment Entry", ["name"], [["party", "=", cli["name"]], ["docstatus", "=", 1]]):
            metodo("frappe.client.cancel", doctype="Payment Entry", name=pe["name"]); log.append(f"anulado {pe['name']}")
        for si in A.lista("Sales Invoice", ["name", "docstatus"], [["customer", "=", cli["name"]], ["docstatus", "<", 2]]):
            if si["docstatus"] == 0:
                metodo("frappe.client.delete", doctype="Sales Invoice", name=si["name"]); log.append(f"borrada {si['name']}")
            else:
                log.append(f"{si['name']} está confirmada: haz una nota de abono si quieres anularla (no la toco)")
    pr = uno("Project", [["project_name", "=", OBRA]])
    if pr:
        for p in A.lista("TV Parte", ["name"], [["proyecto", "=", pr["name"]]]):
            metodo("frappe.client.delete", doctype="TV Parte", name=p["name"])
        for t in A.lista("Task", ["name"], [["project", "=", pr["name"]]]):
            metodo("frappe.client.delete", doctype="Task", name=t["name"])
        fijar("Project", pr["name"], {"status": "Cancelled"}); log.append(f"obra {pr['name']} cancelada, fases y partes borrados")
    for v in A.lista("TV Visita", ["name"], [["nombre", "=", CLIENTE]]):
        fijar("TV Visita", v["name"], {"estado": "Cancelada"}); log.append(f"visita {v['name']} cancelada")
    if cli:
        fijar("Customer", cli["name"], {"disabled": 1}); log.append("cliente desactivado")
    aj = A.leer("TV Ajustes", "TV Ajustes")
    cfg = A.jsn(aj.get("avisos_config"), {}); cfg.update({"clientes_activo": False, "internos_activo": False, "modo_prueba": True})
    A.fijar_ajuste("avisos_config", json.dumps(cfg)); log.append("avisos desactivados otra vez")
    return log


if __name__ == "__main__":
    if not A.diagnostico():
        sys.exit("ERPNext no acepta la clave: revisa ERPNEXT_API_KEY y ERPNEXT_API_SECRET (ver el diagnóstico de arriba)")
    if os.environ.get("LIMPIAR") == "1":
        print("\n".join(limpiar()))
    else:
        print("\n".join(preparar()))
        if not os.environ.get("FORZAR_HORA"):
            os.environ["FORZAR_HORA"] = "8"
        A.main()
