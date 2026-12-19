import json
import re

from openai import OpenAI

from support_ops.approval import request_refund
from support_ops.config import CHAT_MODEL, OLLAMA_BASE_URL
from support_ops.guardrails import BLOCKED_REPLIES, check_message
from support_ops.memory import recall
from support_ops.search import search
from support_ops.tools import get_order

client = OpenAI(base_url=OLLAMA_BASE_URL, api_key="ollama")
MODEL = CHAT_MODEL
MAX_STEPS = 5  # hard limit so the loop cannot run forever
ORDER_ID = re.compile(r"\b[A-Za-z]-\d{3}\b")
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b")

# Order lookup is done in code (see run_agent), so the model only gets the document search and refund request.
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_docs",
            "description": "Search the company help documents about refunds, security, plans, and billing.",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string"}},
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "request_refund",
            "description": "Request a refund. Use only when the customer asks for a refund, gives an order ID, and states the amount they want back.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "string"},
                    "amount": {"type": "number"},
                    "reason": {"type": "string"},
                    "amount_stated_by_customer": {"type": "boolean"},
                },
                "required": ["order_id", "amount", "reason", "amount_stated_by_customer"],
            },
        },
    },
]

INSTRUCTIONS = """You are a support assistant. Use the tools to find facts before answering.
- Call search_docs only for questions about refunds, account security, plans, billing, or what the customer should do.
- Do not call search_docs for order status, order location, or questions outside our business such as weather.
- Call request_refund only when the customer asks for a refund and states the amount. Set amount_stated_by_customer to true only if the customer gave the amount in their own message.
- Answer only from the order details and document excerpts you are given. If they do not answer the question, say you don't know.
- If order details say no order was found, tell the customer the order could not be found and ask them to check the ID.
- When you have enough information, reply with a short final answer and no tool call."""


def run_tool(name: str, arguments: dict) -> tuple[str, str | None]:
    """Return (result for the model, customer-facing message if the tool decided an outcome)."""
    if name == "search_docs":
        hits = search(arguments["query"], k=2)
        result = [{"source": h["source"], "section": h["section"], "text": h["text"]} for h in hits]
        return json.dumps(result), None

    if name == "request_refund":
        reason = str(arguments.get("reason", "")).strip()
        if not reason:
            return json.dumps({"error": "A reason is required. Ask the customer why they want a refund."}), None
        if arguments.get("amount_stated_by_customer") is not True:
            return json.dumps({"error": "Ask the customer how much they want refunded before requesting a refund."}), None
        req = request_refund(arguments["order_id"], float(arguments["amount"]), reason)
        customer_message = {
            "auto_approved": "Your refund request has been approved.",
            "pending_approval": "Your refund request is waiting for a person to review it. We will contact you once it is decided.",
            "denied_invalid": f"Your refund could not be approved: {req.note}.",
        }.get(req.status, req.note)
        return json.dumps({"status": req.status, "request_id": req.id}), customer_message

    return json.dumps({"error": f"Unknown tool {name}"}), None


def customer_preferences(question: str) -> list[str]:
    """Stored preferences for the customer named in the question, used only to shape wording."""
    emails = {m.group(0).lower() for m in EMAIL.finditer(question)}
    prefs: list[str] = []
    for email in sorted(emails):
        prefs.extend(recall(email, "how should we contact and support this customer", limit=3))
    return prefs


def run_agent(question: str, verbose: bool = True) -> tuple[str, list[str]]:
    """Return the final answer and the names of the tools that were called, in order."""
    # Guardrails run first: a blocked message never reaches the model or any tool.
    blocked_reason = check_message(question)
    if blocked_reason:
        if verbose:
            print(f"  blocked: {blocked_reason}")
        return BLOCKED_REPLIES[blocked_reason], []

    tools_used: list[str] = []
    outcome_message: str | None = None
    messages = [
        {"role": "system", "content": INSTRUCTIONS},
        {"role": "user", "content": question},
    ]

    # Memory shapes wording only. It is shown to the model as context and never used by the refund gate.
    prefs = customer_preferences(question)
    if prefs:
        if verbose:
            print(f"  memory: {prefs}")
        messages.append({
            "role": "user",
            "content": "Known preferences for this customer (use them only to choose how to word the reply): "
                       + "; ".join(prefs),
        })

    # Enforced in code: every order ID in the question is looked up exactly once.
    for order_id in sorted({m.group(0).upper() for m in ORDER_ID.finditer(question)}):
        details = get_order(order_id)
        tools_used.append("get_order")
        if verbose:
            print(f"  pre-step: get_order({order_id}) -> {json.dumps(details)[:80]}...")
        messages.append({
            "role": "user",
            "content": f"Order {order_id} details from our system: {json.dumps(details)}",
        })

    for step in range(1, MAX_STEPS + 1):
        response = client.chat.completions.create(
            model=MODEL, messages=messages, tools=TOOLS, temperature=0
        )
        message = response.choices[0].message
        if not message.tool_calls:
            # A refund outcome is written by code, not by the model, so the customer never sees a made-up status.
            if outcome_message:
                return outcome_message, tools_used
            return message.content or "", tools_used

        messages.append(message)
        for call in message.tool_calls:
            arguments = json.loads(call.function.arguments)
            result, decided_message = run_tool(call.function.name, arguments)
            tools_used.append(call.function.name)
            if decided_message:
                outcome_message = decided_message
            if verbose:
                print(f"  step {step}: {call.function.name}({arguments}) -> {result[:80]}...")
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})

    return f"Stopped after {MAX_STEPS} steps without a final answer.", tools_used


if __name__ == "__main__":
    import sys

    question = " ".join(sys.argv[1:]) or "I was charged twice on order A-102. What do I do?"
    answer, _ = run_agent(question)
    print(answer)