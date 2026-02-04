import os
import time
import requests
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple


SHIPSTATION_ORDERS_URL = "https://ssapi.shipstation.com/orders"
OPEN_STATUSES = ["awaiting_shipment", "on_hold"]
PAGE_SIZE = 100


def _auth() -> Tuple[str, str]:
    return (os.environ["SHIPSTATION_API_KEY"], os.environ["SHIPSTATION_API_SECRET"])


def _parse_ss_dt(s: str) -> Optional[datetime]:
    """
    ShipStation puede devolver 7 decimales: 2026-01-26T20:27:51.0000000
     6 microsegundos para datetime.fromisoformat.
    """
    if not s:
        return None
    s = s.strip()

    if "." in s:
        left, right = s.split(".", 1)
        digits = "".join(ch for ch in right if ch.isdigit())
        digits = (digits + "000000")[:6]
        s = f"{left}.{digits}"

    try:
        return datetime.fromisoformat(s)
    except ValueError:
        return None


def _fmt_dt_for_sheet(s: Optional[str]) -> str:
    dt = _parse_ss_dt(s or "")
    if not dt:
        return ""
    # Formato tipo Excel: m/d/YYYY h:mm:ss AM/PM
    hour12 = dt.hour % 12
    if hour12 == 0:
        hour12 = 12
    ampm = "AM" if dt.hour < 12 else "PM"
    return f"{dt.month}/{dt.day}/{dt.year} {hour12}:{dt.minute:02d}:{dt.second:02d} {ampm}"


def _fetch_orders_by_status(order_status: str, retries: int = 4) -> List[Dict[str, Any]]:
    page = 1
    out: List[Dict[str, Any]] = []

    while True:
        params = {"orderStatus": order_status,
                  "page": page, "pageSize": PAGE_SIZE}

        r = None
        last_err: Optional[Exception] = None

        for attempt in range(1, retries + 1):
            try:
                r = requests.get(
                    SHIPSTATION_ORDERS_URL,
                    params=params,
                    auth=_auth(),
                    timeout=(10, 60),
                )

                if r.status_code == 429:
                    retry_after = r.headers.get("Retry-After")
                    sleep_s = int(retry_after) if retry_after and retry_after.isdigit() else min(
                        30, 2**attempt)
                    time.sleep(max(1, sleep_s))
                    continue

                r.raise_for_status()
                break
            except Exception as e:
                last_err = e
                if attempt < retries:
                    time.sleep(min(30, 2**attempt))
                else:
                    raise last_err

        assert r is not None
        data = r.json() if r.content else {}
        orders = data.get("orders", []) or []
        out.extend(orders)

        if len(orders) < PAGE_SIZE:
            break
        page += 1

    return out


def fetch_open_orders_rows() -> List[List[Any]]:

    # Traer todas las órdenes open
    orders_all: List[Dict[str, Any]] = []
    for st in OPEN_STATUSES:
        orders_all.extend(_fetch_orders_by_status(st))

    #  Dedupe por orderId
    seen = set()
    orders_unique: List[Dict[str, Any]] = []
    for o in orders_all:
        oid = o.get("orderId")
        if oid in seen:
            continue
        seen.add(oid)
        orders_unique.append(o)

    #  Flatten items
    rows: List[List[Any]] = []
    for order in orders_unique:
        status = (order.get("orderStatus") or "").strip()
        order_date = _fmt_dt_for_sheet(order.get("orderDate"))
        order_num = (order.get("orderNumber") or "").strip()

        for item in (order.get("items") or []):
            sku = (item.get("sku") or "").strip()
            if not sku:

                sku = (item.get("fulfillmentSku") or "").strip()

            raw_qty = item.get("quantity", 0)
            try:
                qty = int(float(raw_qty))
            except (TypeError, ValueError):
                qty = 0

            rows.append([status, order_date, order_num, sku, qty])

    return rows
