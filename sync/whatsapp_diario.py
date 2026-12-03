"""Resúmenes diarios por WhatsApp: producción (Gantt), entregas y montaje.

Lee web/data/app.json y envía con la API de WhatsApp Cloud de Meta si hay credenciales;
si no, solo imprime los mensajes (modo prueba).

Variables de entorno:
  WHATSAPP_TOKEN, WHATSAPP_PHONE_ID   credenciales de WhatsApp Business (Cloud API)
  WHATSAPP_DESTINOS                   números separados por coma, formato 34600000000
  WHATSAPP_PLANTILLA                  plantilla aprobada con un parámetro de texto (obligatoria
                                      para escribir fuera de la ventana de 24 h)
"""
import json
import os
from datetime import date, timedelta
from pathlib import Path

import requests

RAIZ = Path(__file__).resolve().parent.parent


def f(s):
    return date.fromisoformat(s[:10])


def mensajes(d, hoy):
    out = []
    activas = [f"• {o['cliente']}: {fa['fase']} (hasta {f(fa['fin']):%d/%m})"
               for o in d["produccion"] for fa in o["fases"] if f(fa["inicio"]) <= hoy <= f(fa["fin"])]
    out.append(f"Producción {hoy:%d/%m}\n" + ("\n".join(activas) or "Sin fases activas hoy."))
    prox = sorted((e for e in d["entregas"] if hoy <= f(e["fecha"]) <= hoy + timedelta(days=7)), key=lambda e: e["fecha"])
    out.append("Entregas próximos 7 días\n" + ("\n".join(f"• {f(e['fecha']):%d/%m}: {e['cliente']} · {e['producto']}" for e in prox) or "Ninguna."))
    for tec in sorted({t["tecnico"] for t in d["montajes"]}):
        hoy_t = [t for t in d["montajes"] if t["tecnico"] == tec and f(t["inicio"]) <= hoy <= f(t["fin"])]
        out.append(f"Montaje · {tec} · {hoy:%d/%m}\n" + ("\n".join(f"• {t['tarea']} en {t['cliente']}" for t in hoy_t) or "Sin tareas hoy."))
    return out


def enviar(texto):
    token, phone = os.environ.get("WHATSAPP_TOKEN"), os.environ.get("WHATSAPP_PHONE_ID")
    destinos = [x.strip() for x in os.environ.get("WHATSAPP_DESTINOS", "").split(",") if x.strip()]
    if not (token and phone and destinos):
        print("[modo prueba]\n" + texto + "\n")
        return
    plantilla = os.environ.get("WHATSAPP_PLANTILLA")
    for to in destinos:
        cuerpo = ({"type": "template", "template": {"name": plantilla, "language": {"code": "es"},
                   "components": [{"type": "body", "parameters": [{"type": "text", "text": texto[:1000]}]}]}}
                  if plantilla else {"type": "text", "text": {"body": texto}})
        r = requests.post(f"https://graph.facebook.com/v21.0/{phone}/messages", timeout=30,
                          headers={"Authorization": f"Bearer {token}"},
                          json={"messaging_product": "whatsapp", "to": to, **cuerpo})
        r.raise_for_status()


if __name__ == "__main__":
    datos = json.loads((RAIZ / "web/data/app.json").read_text())
    hoy = date.fromisoformat(os.environ.get("FECHA_HOY", date.today().isoformat()))
    for m in mensajes(datos, hoy):
        enviar(m)
