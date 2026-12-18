"""Mensajes automáticos por email (fase 3). Lo lanza GitHub Actions cada hora de 8 a 20 h (hora de Madrid).

Clientes (cada hora, si están activados en la app):
  solicitud  gracias al pedir visita o presupuesto
  visita     confirmación de la visita agendada (y si cambia la fecha)
  firma      gracias al firmar, con el detalle y la proforma del pedido en PDF
  vencimiento recordatorio de cobro: 3 días antes, el día y cada 7 días mientras esté vencida
  cobro      gracias al recibir el pago
Equipo (a las 8, 14 y 16 h):
  comercial  lo pendiente de cada comercial (sus visitas, ofertas y firmas)
  operario   a las 8 h, el montaje que le toca hoy

Todo se configura en la app: Ajustes → Mensajes y avisos (TV Ajustes: plantillas_mensajes, avisos_config).
En «modo prueba» los emails de clientes van a email_direccion con el destinatario real en el asunto.
Cada envío se apunta en avisos_enviados para no repetirlo, y queda en la línea de tiempo del documento en ERPNext.

Variables: ERPNEXT_URL, ERPNEXT_API_KEY, ERPNEXT_API_SECRET. Opcional: FORZAR_HORA (pruebas), SOLO_MOSTRAR=1 (no envía).
"""
import json
import os
import sys
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import requests

URL = os.environ.get("ERPNEXT_URL", "").rstrip("/")
S = requests.Session()
S.headers["Authorization"] = f"token {os.environ.get('ERPNEXT_API_KEY')}:{os.environ.get('ERPNEXT_API_SECRET')}"
S.headers["Accept"] = "application/json"
EMPRESA = "TECNI-VALLES ASCENSORES, SL"
APP = f"{URL}/operativa"
SOLO_MOSTRAR = os.environ.get("SOLO_MOSTRAR") == "1"

DEFECTO = {
    "solicitud": {"asunto": "Hemos recibido tu solicitud · TECNI-VALLÈS",
                  "cuerpo": "Hola {nombre},\n\nGracias por contactar con TECNI-VALLÈS. Hemos recibido tu solicitud{producto_txt} y te llamaremos en menos de 24 horas laborables para concertar la visita técnica, que es gratuita.\n\nSi lo prefieres, responde a este correo y te contestamos.\n\nUn saludo,\nEl equipo de TECNI-VALLÈS"},
    "visita": {"asunto": "Tu visita técnica: {fecha_visita}",
               "cuerpo": "Hola {nombre},\n\nTe confirmamos la visita técnica el {fecha_visita} en {direccion_obra}. Nuestro técnico tomará las medidas y fotos del espacio y te explicará las opciones.\n\nSi necesitas cambiar la hora, responde a este correo.\n\nUn saludo,\nEl equipo de TECNI-VALLÈS"},
    "firma": {"asunto": "Gracias por confiar en TECNI-VALLÈS · pedido {pedido}",
              "cuerpo": "Hola {nombre},\n\nMuchas gracias por confiar en nosotros. Hemos recibido tu oferta firmada y ya hemos abierto el pedido {pedido} por {total} (IVA incluido).\n\nTe adjuntamos la factura proforma del anticipo. En cuanto lo recibamos, encargamos el equipo y te diremos la fecha prevista de montaje.\n\nForma de pago: 50 % a la aceptación, 40 % a la entrega del material y 10 % tras la revisión de la instalación.\n\nUn saludo,\nEl equipo de TECNI-VALLÈS"},
    "vencimiento": {"asunto": "Recordatorio de pago · factura {factura}",
                    "cuerpo": "Hola {nombre},\n\nTe recordamos que la factura {factura} por {importe} {vence_txt}.\n\nPuedes pagarla por transferencia o Bizum indicando el número de factura. Si ya la has pagado, gracias y disculpa este aviso.\n\nUn saludo,\nAdministración de TECNI-VALLÈS"},
    "cobro": {"asunto": "Hemos recibido tu pago · gracias",
              "cuerpo": "Hola {nombre},\n\nHemos recibido tu pago de {importe}{concepto_txt}. Muchas gracias.\n\nUn saludo,\nAdministración de TECNI-VALLÈS"},
}


def api(metodo, ruta, **kw):
    r = S.request(metodo, f"{URL}{ruta}", timeout=60, **kw)
    if r.status_code >= 400:
        raise RuntimeError(f"{metodo} {ruta}: {r.status_code} {r.text[:300]}")
    return r.json()


def lista(doctype, campos, filtros=None, orden="modified desc", limite=500, padre=None):
    datos = {"doctype": doctype, "fields": campos, "filters": filtros or [], "order_by": orden, "limit_page_length": limite}
    if padre:
        datos["parent"] = padre
    return api("POST", "/api/method/frappe.client.get_list", json=datos)["message"]


def leer(doctype, nombre):
    return api("GET", f"/api/resource/{doctype}/{requests.utils.quote(nombre, safe='')}")["data"]


def fijar_ajuste(campo, valor):
    api("PUT", "/api/resource/TV Ajustes/TV Ajustes", json={campo: valor})


def jsn(t, defecto):
    try:
        return json.loads(t) if t else defecto
    except ValueError:
        return defecto


def eur(x):
    return f"{x:,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".").replace(",00 €", " €")


def fmt(d):
    meses = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
    d = d if isinstance(d, (date, datetime)) else datetime.fromisoformat(str(d))
    txt = f"{d.day} de {meses[d.month - 1]}"
    return txt + (f" a las {d:%H:%M}" if isinstance(d, datetime) and (d.hour or d.minute) else "")


class Rellena(dict):
    def __missing__(self, k):
        return ""


def html(texto):
    from html import escape
    return "".join(f"<p>{escape(p).replace(chr(10), '<br>')}</p>" for p in texto.split("\n\n"))


def main():
    if not URL:
        sys.exit("Falta ERPNEXT_URL")
    aj = leer("TV Ajustes", "TV Ajustes")
    cfg = jsn(aj.get("avisos_config"), {})
    plant = {**DEFECTO, **{k: {**DEFECTO.get(k, {}), **v} for k, v in jsn(aj.get("plantillas_mensajes"), {}).items()}}
    enviados = jsn(aj.get("avisos_enviados"), {})
    ahora = datetime.now(ZoneInfo("Europe/Madrid"))
    hora = int(os.environ.get("FORZAR_HORA") or ahora.hour)
    hoy = ahora.date()
    prueba = cfg.get("modo_prueba", True)
    dir_email = aj.get("email_direccion")
    desde = cfg.get("desde") or hoy.isoformat()
    log = []

    def enviar(clave, para, asunto, cuerpo, ref=None, adjunto=None, cliente=True):
        # Los de prueba se apuntan aparte: al pasar a envío real, la app pone «desde» = hoy y solo salen los nuevos.
        clave = ("prueba:" if cliente and prueba else "") + clave
        if clave in enviados:
            return
        if not para:
            log.append(f"sin email: {clave}")
            return
        real = para
        if cliente and prueba:
            para, asunto = dir_email, f"[PRUEBA · para {real}] {asunto}"
        datos = {"recipients": para, "subject": asunto, "content": html(cuerpo), "send_email": 1, "communication_medium": "Email"}
        if ref:
            datos.update({"doctype": ref[0], "name": ref[1]})
        if adjunto:
            datos.update({"print_format": adjunto, "attach_document_print": 1})
        if SOLO_MOSTRAR:
            print(f"--- {clave} → {para}\n{asunto}\n{cuerpo}\n")
        else:
            api("POST", "/api/method/frappe.core.doctype.communication.email.make", json=datos)
        enviados[clave] = hoy.isoformat()
        log.append(f"{clave} → {real}{' (prueba)' if cliente and prueba else ''}")

    def plantilla(k, datos):
        p = plant[k]
        return p["asunto"].format_map(Rellena(datos)), p["cuerpo"].format_map(Rellena(datos))

    activa = lambda k: cfg.get("clientes_activo") and plant.get(k, {}).get("activa", True)

    # ---------------- clientes
    if cfg.get("clientes_activo"):
        visitas = lista("TV Visita", ["name", "nombre", "email", "estado", "fecha", "direccion", "poblacion", "producto_nombre", "creation"],
                        [["creation", ">=", desde]], "creation asc", 500)
        for v in visitas:
            d = {"nombre": (v["nombre"] or "").split(" ")[0], "producto_txt": f" de {v['producto_nombre'].lower()}" if v.get("producto_nombre") else "",
                 "direccion_obra": ", ".join(x for x in [v.get("direccion"), v.get("poblacion")] if x) or "la obra"}
            if activa("solicitud") and v["estado"] != "Cancelada":
                enviar(f"solicitud:{v['name']}", v.get("email"), *plantilla("solicitud", d), ref=("TV Visita", v["name"]))
            if activa("visita") and v["estado"] == "Agendada" and v.get("fecha") and v["fecha"][:10] >= hoy.isoformat():
                d["fecha_visita"] = fmt(datetime.fromisoformat(v["fecha"]))
                enviar(f"visita:{v['name']}:{v['fecha'][:16]}", v.get("email"), *plantilla("visita", d), ref=("TV Visita", v["name"]))
        if activa("firma"):
            for q in lista("Quotation", ["name", "party_name", "customer_name", "contact_email", "estado_firma", "fecha_firma", "grand_total"],
                           [["company", "=", EMPRESA], ["estado_firma", "=", "Firmada"], ["fecha_firma", ">=", desde]], "fecha_firma asc", 200):
                so = lista("Sales Order Item", ["parent"], [["prevdoc_docname", "=", q["name"]], ["docstatus", "=", 1]], limite=1, padre="Sales Order")
                if not so:
                    continue  # aún sin pedido: se envía cuando exista, con su proforma
                email = q.get("contact_email") or (leer("Customer", q["party_name"]).get("email_id") if q.get("party_name") else None)
                d = {"nombre": (q.get("customer_name") or "").split(" ")[0], "pedido": so[0]["parent"], "oferta": q["name"], "total": eur(q["grand_total"])}
                enviar(f"firma:{q['name']}", email, *plantilla("firma", d), ref=("Sales Order", so[0]["parent"]), adjunto="Factura proforma TECNI-VALLÈS")
        if activa("vencimiento") and hora >= 8:
            for f in lista("Sales Invoice", ["name", "customer", "customer_name", "contact_email", "due_date", "outstanding_amount", "grand_total"],
                           [["company", "=", EMPRESA], ["docstatus", "=", 1], ["outstanding_amount", ">", 0.5], ["is_return", "=", 0]], "due_date asc", 500):
                dias = (hoy - date.fromisoformat(f["due_date"])).days
                etapa = "pre" if dias == -3 else "hoy" if dias == 0 else f"v{dias}" if dias > 0 and dias % 7 == 0 else None
                if not etapa:
                    continue
                email = f.get("contact_email") or leer("Customer", f["customer"]).get("email_id")
                vence = {"pre": f"vence el {fmt(date.fromisoformat(f['due_date']))}", "hoy": "vence hoy"}.get(etapa, f"venció el {fmt(date.fromisoformat(f['due_date']))} y sigue pendiente")
                d = {"nombre": (f.get("customer_name") or "").split(" ")[0], "factura": f["name"], "importe": eur(f["outstanding_amount"]), "vence_txt": vence}
                enviar(f"vencimiento:{f['name']}:{etapa}", email, *plantilla("vencimiento", d), ref=("Sales Invoice", f["name"]))
        if activa("cobro"):
            for p in lista("Payment Entry", ["name", "party", "party_name", "contact_email", "paid_amount", "reference_no", "posting_date"],
                           [["company", "=", EMPRESA], ["docstatus", "=", 1], ["payment_type", "=", "Receive"], ["party_type", "=", "Customer"], ["creation", ">=", desde]], "creation asc", 300):
                email = p.get("contact_email") or leer("Customer", p["party"]).get("email_id")
                d = {"nombre": (p.get("party_name") or "").split(" ")[0], "importe": eur(p["paid_amount"]), "concepto_txt": ""}
                enviar(f"cobro:{p['name']}", email, *plantilla("cobro", d), ref=("Payment Entry", p["name"]))

    # ---------------- equipo
    if cfg.get("internos_activo") and hora in cfg.get("horas", [8, 14, 16]):
        franja = f"{hoy.isoformat()}:{hora}"
        tipos = jsn(aj.get("tipos_usuario"), {})
        solo = {"comercial"} | {k for k, t in tipos.items() if t.get("soloLoSuyo")}
        comerciales = [u for u, ts in jsn(aj.get("usuarios_tipo"), {}).items() if set(ts) & solo]
        if comerciales:
            vis = lista("TV Visita", ["name", "nombre", "estado", "fecha", "oferta", "comercial", "owner", "creation", "poblacion"], [["estado", "!=", "Cancelada"]], "creation desc", 500)
            ofs = {q["name"]: q for q in lista("Quotation", ["name", "docstatus", "status", "estado_firma", "transaction_date", "modified", "owner"], [["company", "=", EMPRESA], ["docstatus", "<", 2]], "modified desc", 500)}
            for u in comerciales:
                items = []
                for v in vis:
                    if (v.get("comercial") or v.get("owner")) != u:
                        continue
                    q = ofs.get(v.get("oferta"))
                    n = v["nombre"] + (f" ({v['poblacion']})" if v.get("poblacion") else "")
                    if v["estado"] == "Agendada" and (v.get("fecha") or "")[:10] == hoy.isoformat():
                        items.append(f"Visita hoy a las {v['fecha'][11:16]}: {n}")
                    elif v["estado"] == "Pendiente de agendar":
                        items.append(f"Llamar para agendar la visita: {n}")
                    elif not q and v["estado"] == "Realizada":
                        items.append(f"Hacer el presupuesto: {n}")
                    elif q and q["docstatus"] == 0:
                        items.append(f"Validar la oferta {q['name']}: {n}")
                    elif q and q["status"] == "Open" and q.get("estado_firma") != "Firmada" and (hoy - date.fromisoformat(q["transaction_date"])).days > 7:
                        items.append(f"Oferta sin firmar desde el {fmt(date.fromisoformat(q['transaction_date']))}: {n}")
                if items:
                    enviar(f"comercial:{u}:{franja}", u, f"Tus pendientes de hoy ({hora} h) · {len(items)}",
                           "Esto es lo que tienes pendiente:\n\n" + "\n".join(f"• {x}" for x in items[:25]) + f"\n\nÁbrelo en la app: {APP}#hoy", cliente=False)
        if hora == 8:
            monts = lista("TV Montador", ["name", "nombre", "email", "usuario", "activo"], [["activo", "=", 1]])
            tareas = lista("Task", ["name", "subject", "project", "exp_start_date", "exp_end_date", "status", "tecnico"],
                           [["exp_start_date", "<=", hoy.isoformat()], ["exp_end_date", ">=", hoy.isoformat()], ["status", "not in", ["Completed", "Cancelled"]], ["tecnico", "is", "set"]], limite=500)
            for m in monts:
                para = m.get("email") or m.get("usuario")
                ts = [t for t in tareas if t["tecnico"] == m["nombre"]]
                if not (para and ts):
                    continue
                lin = []
                for t in ts:
                    p = leer("Project", t["project"]) if t.get("project") else {}
                    lin.append(f"• {t['subject']} · {p.get('customer') or p.get('project_name') or t.get('project')}" + (f"\n  Nota: {p['nota_montaje']}" if p.get("nota_montaje") else ""))
                enviar(f"operario:{m['name']}:{hoy.isoformat()}", para, f"Tu trabajo de hoy · {fmt(hoy)}",
                       f"Buenos días, {m['nombre']}.\n\nHoy te toca:\n\n" + "\n".join(lin) +
                       f"\n\nAl llegar ficha la entrada y pulsa «He empezado»; al acabar, rellena el parte: {APP}#mismontajes", cliente=False)

    # limpieza: se guardan 120 días
    corte = (hoy - timedelta(days=120)).isoformat()
    enviados = {k: v for k, v in enviados.items() if v >= corte}
    if not SOLO_MOSTRAR and log:
        fijar_ajuste("avisos_enviados", json.dumps(enviados, ensure_ascii=False))
    ultimo = {"hora": ahora.strftime("%Y-%m-%d %H:%M"), "enviados": log[:40]}
    if not SOLO_MOSTRAR:
        fijar_ajuste("avisos_ultimo", json.dumps(ultimo, ensure_ascii=False))
    print(json.dumps(ultimo, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
