import json
from pathlib import Path

ORDERS_FILE = Path("data/orders.json")


def get_order(order_id: str) -> dict:
    """Look up an order by ID. Returns an error dict if the order does not exist."""
    orders = json.loads(ORDERS_FILE.read_text(encoding="utf-8"))
    order = orders.get(order_id.strip().upper())
    if order is None:
        return {"error": f"No order found with ID {order_id}"}
    return {"order_id": order_id.strip().upper(), **order}