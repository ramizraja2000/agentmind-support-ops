import pytest

from support_ops.agent import TOOLS
from support_ops.approval import decide, request_refund


@pytest.fixture
def store(tmp_path):
    return tmp_path / "refunds.json"


def test_small_refund_is_auto_approved(store):
    req = request_refund("A-102", 50.0, "duplicate charge", store=store)
    assert req.status == "auto_approved"


def test_large_refund_waits_for_a_person(store):
    req = request_refund("A-102", 110.0, "duplicate charge", store=store)
    assert req.status == "pending_approval"


def test_amount_above_order_total_is_denied(store):
    req = request_refund("A-101", 60.0, "too much", store=store)  # A-101 total is 49.99
    assert req.status == "denied_invalid"


def test_unknown_order_is_denied(store):
    req = request_refund("A-999", 10.0, "no such order", store=store)
    assert req.status == "denied_invalid"


def test_person_can_approve_pending_request(store):
    req = request_refund("A-102", 110.0, "duplicate charge", store=store)
    approved = decide(req.id, approve=True, store=store)
    assert approved.status == "approved"


def test_person_can_reject_pending_request(store):
    req = request_refund("A-102", 110.0, "duplicate charge", store=store)
    rejected = decide(req.id, approve=False, store=store)
    assert rejected.status == "rejected"


def test_decided_request_cannot_be_decided_again(store):
    req = request_refund("A-102", 110.0, "duplicate charge", store=store)
    decide(req.id, approve=True, store=store)
    with pytest.raises(ValueError):
        decide(req.id, approve=False, store=store)


def test_agent_has_no_approval_tool():
    names = [tool["function"]["name"] for tool in TOOLS]
    assert not any("approve" in name or "decide" in name for name in names)