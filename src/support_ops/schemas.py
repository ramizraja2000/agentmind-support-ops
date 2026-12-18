from typing import Literal

from pydantic import BaseModel, Field

Category = Literal["billing", "technical", "account", "other"]
Priority = Literal["low", "medium", "high"]


class TicketClassification(BaseModel):
    category: Category
    priority: Priority
    summary: str = Field(description="One sentence describing the customer's problem.")