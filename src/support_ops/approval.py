import json
import uuid
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from support_ops.tools import get_order

REFUND_LIMIT = 100.0  # refunds above this amount need a person to approve them
DEFAULT_STORE = Path("data/refund_requests.json")

Status = Literal["auto_approved", "pending_approval", "approved", "rejected", "denied_invalid"]


class RefundRequest(BaseModel):
    id: str
    order_id: str
    amount: float
    reason: str
    status: Status
    note: str = ""


def _load(store: Path) -> dict[str, RefundRequest]:
    if not store.exists():
        return {}
    rows = json.loads(store.read_text(encoding="utf-8"))
    return {row["id"]: RefundRequest(**row) for row in rows}


def _save(store: Path, requests: dict[str, RefundRequest]) -> None:
    store.parent.mkdir(parents=True, exist_ok=True)
    store.write_text(
        json.dumps([r.model_dump() for r in requests.values()], indent=2),
        encoding="utf-8",
    )


def request_refund(order_id: str, amount: float, reason: str, store: Path = DEFAULT_STORE) -> RefundRequest:
    """Record a refund request. Small valid refunds are cleared; large ones wait for a person."""
    order = get_order(order_id)
    requests = _load(store)
    request_id = uuid.uuid4().hex[:8]

    if "error" in order:
        status, note = "denied_invalid", order["error"]
    elif amount <= 0 or amount > order["total"]:
        status, note = "denied_invalid", f"Amount must be above 0 and at most the order total of {order['total']}"
    elif amount <= REFUND_LIMIT:
        status, note = "auto_approved", "Within the automatic limit"
    else:
        status, note = "pending_approval", f"Above the {REFUND_LIMIT} limit, so a person must approve it"

    req = RefundRequest(
        id=request_id,
        order_id=order_id.strip().upper(),
        amount=amount,
        reason=reason,
        status=status,
        note=note,
    )
    requests[req.id] = req
    _save(store, requests)
    return req


def decide(request_id: str, approve: bool, store: Path = DEFAULT_STORE) -> RefundRequest:
    """Called by a person, never by the agent. Only pending requests can be decided."""
    requests = _load(store)
    req = requests.get(request_id)
    if req is None:
        raise KeyError(f"No refund request with ID {request_id}")
    if req.status != "pending_approval":
        raise ValueError(f"Request {request_id} is {req.status}, not pending approval")

    req.status = "approved" if approve else "rejected"
    req.note = "Approved by a person" if approve else "Rejected by a person"
    _save(store, requests)
    return req