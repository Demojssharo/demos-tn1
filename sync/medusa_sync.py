"""Sincronización con Medusa (v2).

  python sync/medusa_sync.py catalogo   Medusa -> data/medusa/catalogo.json (familias y productos)
  python sync/medusa_sync.py precios    ERPNext -> Medusa (precios de venta)

Variables de entorno:
  MEDUSA_URL      p. ej. https://tienda.tecnivalles.com
  MEDUSA_API_KEY  clave secreta de administración (sk_...)
  ERPNEXT_*       las mismas que erpnext_sync.py (solo para "precios")

Convenciones en Medusa:
  - Familia = categoría de producto (product category).
  - Zona, descuento, render y vídeo = metadata del producto: zona, descuento_pct, render_url, video_url.
  - Código de ERPNext = metadata erpnext_item (o SKU de la variante).

Pendiente de probar contra una instancia real: no hay instancia de Medusa en la demo.
"""
import json
import os
import sys
from pathlib import Path

import requests

RAIZ = Path(__file__).resolve().parent.parent
URL = os.environ.get("MEDUSA_URL", "").rstrip("/")
M = requests.Session()
M.auth = (os.environ.get("MEDUSA_API_KEY", ""), "")  # Medusa v2: clave secreta como usuario de Basic auth


def get(ruta, **params):
    r = M.get(f"{URL}{ruta}", params=params, timeout=30)
    r.raise_for_status()
    return r.json()


def catalogo():
    cats = get("/admin/product-categories", limit=200, fields="id,name,description")["product_categories"]
    prods, offset = [], 0
    while True:
        page = get("/admin/products", limit=100, offset=offset,
                   fields="id,title,description,thumbnail,metadata,*categories,*variants,*variants.prices")
        prods += page["products"]
        offset += 100
        if offset >= page["count"]:
            break
    productos = []
    for p in prods:
        meta = p.get("metadata") or {}
        precios = [pr for v in p.get("variants", []) for pr in v.get("prices", []) if pr.get("currency_code") == "eur"]
        productos.append({
            "id": p["id"], "familia": (p.get("categories") or [{}])[0].get("id"), "nombre": p["title"],
            "descripcion": p.get("description") or "", "zona": meta.get("zona", "—"),
            "precio": (precios[0]["amount"] if precios else 0), "descuento_pct": float(meta.get("descuento_pct", 0)),
            "render": meta.get("render_url") or p.get("thumbnail"), "video": meta.get("video_url"),
            "erpnext_item": meta.get("erpnext_item"), "origen": "medusa",
        })
    datos = {"familias": [{"id": c["id"], "nombre": c["name"], "descripcion": c.get("description") or ""} for c in cats],
             "productos": productos}
    (RAIZ / "data/medusa").mkdir(parents=True, exist_ok=True)
    (RAIZ / "data/medusa/catalogo.json").write_text(json.dumps(datos, ensure_ascii=False, indent=1))
    print(f"Medusa: {len(cats)} familias, {len(productos)} productos")


def precios():
    """Copia el precio de venta estándar de ERPNext a la variante de Medusa con el mismo SKU."""
    erp = requests.Session()
    erp.headers["Authorization"] = f"token {os.environ['ERPNEXT_API_KEY']}:{os.environ['ERPNEXT_API_SECRET']}"
    r = erp.get(f"{os.environ['ERPNEXT_URL'].rstrip('/')}/api/resource/Item Price",
                params={"fields": json.dumps(["item_code", "price_list_rate", "currency"]),
                        "filters": json.dumps([["selling", "=", 1], ["currency", "=", "EUR"]]), "limit_page_length": 1000},
                timeout=30)
    r.raise_for_status()
    tarifa = {x["item_code"]: x["price_list_rate"] for x in r.json()["data"]}
    variantes = get("/admin/product-variants", limit=1000, fields="id,sku,product_id,*prices")["variants"]
    cambios = 0
    for v in variantes:
        nuevo = tarifa.get(v.get("sku"))
        actual = next((p for p in v.get("prices", []) if p.get("currency_code") == "eur"), None)
        if nuevo is None or (actual and actual["amount"] == nuevo):
            continue
        M.post(f"{URL}/admin/products/{v['product_id']}/variants/{v['id']}",
               json={"prices": [{"currency_code": "eur", "amount": nuevo}]}, timeout=30).raise_for_status()
        cambios += 1
    print(f"Precios actualizados en Medusa: {cambios}")


if __name__ == "__main__":
    if not URL:
        sys.exit("Falta MEDUSA_URL: el catálogo sigue con los datos de ejemplo.")
    {"catalogo": catalogo, "precios": precios}[sys.argv[1] if len(sys.argv) > 1 else "catalogo"]()
