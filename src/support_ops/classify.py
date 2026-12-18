import json
import os

from dotenv import load_dotenv
from openai import OpenAI

from support_ops.schemas import TicketClassification

load_dotenv()

# Free local model through Ollama, which speaks the OpenAI API format.
BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")
MODEL = os.getenv("MODEL", "llama3.2:3b")
client = OpenAI(base_url=BASE_URL, api_key="ollama")  # Ollama ignores the key; the SDK requires one

INSTRUCTIONS = """You classify customer support tickets.
Categories:
- billing: charges, refunds, invoices, payment methods, billing address and payment details
- technical: errors, bugs, crashes, performance
- account: login, password, profile, access
- other: anything else
Priority:
- high: money lost, service fully down, or a deadline stated
- medium:  a problem stops one task or gives wrong information, but the customer has a way forward or can wait
- low: questions, feature requests, minor issues

Reply with one JSON object only, with exactly these keys: category, priority, summary.
Example reply for "My card was charged twice":
{"category": "billing", "priority": "high", "summary": "Customer was charged twice and wants a refund."}"""


def classify_ticket(ticket: str) -> TicketClassification:
    """Return a validated classification. Raises ValueError if the output is invalid."""
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": INSTRUCTIONS},
            {"role": "user", "content": ticket},
        ],
        response_format={"type": "json_object"},
        temperature=0,
    )
    content = response.choices[0].message.content or ""
    # Raises pydantic's ValidationError (a ValueError) if the JSON doesn't match the schema.
    return TicketClassification.model_validate_json(content)


def classify_with_retry(ticket: str, attempts: int = 2) -> TicketClassification:
    """Retry only when the output fails validation. Connection and API errors are raised immediately."""
    last_error: Exception | None = None
    for _ in range(attempts):
        try:
            return classify_ticket(ticket)
        except ValueError as error:
            last_error = error
    raise RuntimeError(f"Classification failed after {attempts} attempts") from last_error