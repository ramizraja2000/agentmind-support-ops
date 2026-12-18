import pytest
from pydantic import ValidationError

from support_ops.schemas import TicketClassification


def test_accepts_valid_classification():
    result = TicketClassification(category="billing", priority="high", summary="Double charge.")
    assert result.category == "billing"


def test_rejects_unknown_category():
    with pytest.raises(ValidationError):
        TicketClassification(category="sales", priority="high", summary="x")