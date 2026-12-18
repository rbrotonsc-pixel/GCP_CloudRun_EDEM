"""
clean-row - Cloud Run function (HTTP)

The same clean_row() as the on_upload function, but published as an HTTP
endpoint: you send ONE row as JSON and it answers with the clean row,
or {"dropped": true} if the row must be discarded.

  curl -X POST <URL> -H "Content-Type: application/json" \
    -d '{"order_id":"A1","order_date":"2026-11-05","country":" es","product":"USB-C Hub","quantity":"2","unit_price":"39.9"}'
"""
import datetime

import functions_framework


def clean_row(row: dict) -> dict | None:
    """Return a clean row ready for BigQuery, or None to drop it."""
    # 1. Descartar si product viene vacío, nulo o solo con espacios
    product = str(row.get("product") or "").strip()
    if not product:
        return None

    # 3. Normalizar country y exigir exactamente 2 letras (código ISO)
    country = str(row.get("country") or "").strip().upper()
    if len(country) != 2 or not (country.isalpha() and country.isascii()):
        return None

    # 4. Convertir números sin detener todo el archivo si hay texto o nulos
    try:
        quantity = int(row.get("quantity"))
        unit_price = float(row.get("unit_price"))
    except (ValueError, TypeError):
        return None

    # 2. Descartar cantidades o precios menores o iguales a 0
    if quantity <= 0 or unit_price <= 0:
        return None

    return {
        "order_id": row.get("order_id"),
        "order_date": row.get("order_date"),
        "country": country,
        "product": product,
        "quantity": quantity,
        "unit_price": unit_price,
    }


@functions_framework.http
def clean(request):
    row = request.get_json(silent=True) or {}   # the row sent in the request body
    result = clean_row(row)
    print(f"IN: {row}  OUT: {result}")          # visible in Cloud Logging
    if result is None:
        return {"dropped": True}
    return result
