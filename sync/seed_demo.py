"""Genera los datos de EJEMPLO de la demo (catálogo estilo Medusa y operaciones).

Todo lo que sale de aquí está marcado con origen "ejemplo". Los datos reales llegan
de ERPNext (erpnext_sync.py) y de Medusa (medusa_sync.py) cuando están configurados.
"""
import json
import os
import random
from datetime import date, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
HOY = date.fromisoformat(os.environ.get("FECHA_DEMO", date.today().isoformat()))
rnd = random.Random(2026)

FAMILIAS = [
    {"id": "fam-asc", "nombre": "Ascensores unifamiliares", "descripcion": "Ascensores para vivienda, sin foso o con foso reducido."},
    {"id": "fam-pla", "nombre": "Plataformas elevadoras", "descripcion": "Plataformas verticales para accesibilidad en interior y exterior."},
    {"id": "fam-sal", "nombre": "Salvaescaleras", "descripcion": "Sillas y plataformas para escalera recta o curva."},
    {"id": "fam-mon", "nombre": "Montacargas", "descripcion": "Elevación de cargas para comercio e industria ligera."},
    {"id": "fam-ser", "nombre": "Mantenimiento y servicios", "descripcion": "Contratos de mantenimiento, reparaciones e inspecciones."},
]

PRODUCTOS = [
    ("prod-asc-1", "fam-asc", "Ascensor unifamiliar 2 paradas", "Interior", 22900, 5, "Cabina 900×1200, 2 paradas, sin foso."),
    ("prod-asc-2", "fam-asc", "Ascensor unifamiliar 3 paradas", "Interior", 27400, 5, "Cabina 1000×1250, 3 paradas, puertas automáticas."),
    ("prod-asc-3", "fam-asc", "Ascensor panorámico exterior", "Exterior", 34800, 0, "Estructura autoportante acristalada para fachada."),
    ("prod-pla-1", "fam-pla", "Plataforma vertical 1,5 m", "Interior", 9800, 8, "Recorrido hasta 1,5 m, silla de ruedas."),
    ("prod-pla-2", "fam-pla", "Plataforma vertical exterior 3 m", "Exterior", 14200, 0, "Tratamiento anticorrosión y cerramiento."),
    ("prod-sal-1", "fam-sal", "Silla salvaescaleras recta", "Interior", 3950, 10, "Tramo recto hasta 6 m, plegable."),
    ("prod-sal-2", "fam-sal", "Silla salvaescaleras curva", "Interior", 8900, 5, "Guía a medida para escalera curva."),
    ("prod-mon-1", "fam-mon", "Montacargas 300 kg", "Interior", 16500, 0, "Carga 300 kg, 2 paradas, comercio."),
    ("prod-ser-1", "fam-ser", "Contrato de mantenimiento anual", "Barcelona y Vallès", 1200, 0, "Visitas preventivas y asistencia prioritaria."),
    ("prod-ser-2", "fam-ser", "Reparación y asistencia técnica (hora)", "Barcelona y Vallès", 65, 0, "Hora de técnico; desplazamiento aparte."),
]

TECNICOS = ["Marc", "Laia", "Jordi"]
CLIENTES_EJEMPLO = ["Hotel Sant Cugat (Ejemplo)", "Clínica Terrassa (Ejemplo)", "Família Soler (Ejemplo)",
                    "Restaurant El Vallès (Ejemplo)", "Comunitat Gran Via 40 (Ejemplo)"]


def catalogo():
    productos = []
    for pid, fam, nombre, zona, precio, dto, desc in PRODUCTOS:
        productos.append({
            "id": pid, "familia": fam, "nombre": nombre, "descripcion": desc,
            "zona": zona, "precio": precio, "descuento_pct": dto,
            "render": None, "video": None,  # se rellenan con las URLs del catálogo real
            "origen": "ejemplo",
        })
    return {"familias": FAMILIAS, "productos": productos}


def operaciones():
    clientes = CLIENTES_EJEMPLO
    presupuestos, pedidos = [], []
    n = 100
    # Presupuestos recientes (dos versiones por cliente en algunos casos)
    for i, cli in enumerate(clientes):
        for v in (1, 2) if i % 2 == 0 else (1,):
            p = PRODUCTOS[(i * 3 + v) % 8]
            fecha = HOY - timedelta(days=rnd.randint(1, 40))
            estado = rnd.choice(["Enviado", "Firmado", "Pendiente de enviar", "Enviado"]) if v == 1 else "Enviado"
            base = round(p[4] * (1 - p[5] / 100))
            presupuestos.append({
                "id": f"PRE-2026-{n}", "cliente": cli, "version": v, "fecha": fecha.isoformat(),
                "lineas": [{"producto": p[2], "cantidad": 1, "importe": base}],
                "base": base, "estado": estado,
                "canal": rnd.choice(["email", "whatsapp", "email y whatsapp"]) if estado != "Pendiente de enviar" else None,
                "recordatorios": [] if estado != "Enviado" else [(fecha + timedelta(days=d)).isoformat() for d in (3, 7, 14)],
                "origen": "ejemplo",
            })
            n += 1
    # Histórico de pedidos para el panel (año actual y anterior)
    for year in (2025, 2026):
        for k in range(46 if year == 2025 else 52):
            d = date(year, 1, 1) + timedelta(days=rnd.randint(0, 364 if year == 2025 else (HOY - date(2026, 1, 1)).days))
            p = rnd.choice(PRODUCTOS[:8])
            importe = round(p[4] * rnd.uniform(0.9, 1.1))
            coste = round(importe * rnd.uniform(0.62, 0.78))
            firmado = rnd.random() < 0.75
            cobrado = firmado and (d < HOY - timedelta(days=45) or rnd.random() < 0.4)
            pedidos.append({"fecha": d.isoformat(), "cliente": rnd.choice(clientes), "producto": p[2],
                            "importe": importe, "coste": coste, "firmado": firmado, "cobrado": cobrado, "origen": "ejemplo"})
    # Producción (fabricación en ON LEVEL) para los pedidos en curso
    fases = [("Ingeniería", 5), ("Fabricación", 15), ("Pintura y acabados", 5), ("Control de calidad", 3), ("Expedición", 2)]
    produccion, entregas, montajes = [], [], []
    inicio = HOY - timedelta(days=20)
    for j, cli in enumerate(clientes[:4]):
        t = inicio + timedelta(days=j * 9)
        orden = {"id": f"OF-{300 + j}", "cliente": cli, "producto": PRODUCTOS[j][2], "fases": [], "origen": "ejemplo"}
        for nombre, dias in fases:
            fin = t + timedelta(days=dias)
            orden["fases"].append({"fase": nombre, "inicio": t.isoformat(), "fin": fin.isoformat()})
            t = fin
        produccion.append(orden)
        entrega = t + timedelta(days=2)
        entregas.append({"fecha": entrega.isoformat(), "cliente": cli, "producto": orden["producto"], "orden": orden["id"],
                         "transportista": rnd.choice(["Propio", "Transportes Vallès"]), "origen": "ejemplo"})
        m0 = entrega + timedelta(days=3)
        for nombre, dias in [("Replanteo y preparación", 1), ("Montaje mecánico", 3), ("Conexión eléctrica", 1), ("Puesta en marcha y pruebas", 1)]:
            montajes.append({"tarea": nombre, "cliente": cli, "tecnico": TECNICOS[j % 3], "inicio": m0.isoformat(),
                             "fin": (m0 + timedelta(days=dias - 1)).isoformat(), "estado": "Planificada", "origen": "ejemplo"})
            m0 += timedelta(days=dias)
    return {"hoy": HOY.isoformat(), "clientes": clientes, "presupuestos": presupuestos, "pedidos": pedidos,
            "produccion": produccion, "entregas": entregas, "montajes": montajes, "tecnicos": TECNICOS}


if __name__ == "__main__":
    (RAIZ / "data/seed").mkdir(parents=True, exist_ok=True)
    (RAIZ / "data/seed/catalogo.json").write_text(json.dumps(catalogo(), ensure_ascii=False, indent=1))
    (RAIZ / "data/seed/operaciones.json").write_text(json.dumps(operaciones(), ensure_ascii=False, indent=1))
    print("Datos de ejemplo generados en data/seed/")
