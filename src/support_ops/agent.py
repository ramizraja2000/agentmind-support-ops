import json
import re

from openai import OpenAI

from support_ops.search import search
from support_ops.tools import get_order

client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")
MODEL = "llama3.2:3b"
MAX_STEPS = 5  # hard limit so the loop cannot run forever
ORDER_ID = re.compile(r"\b[A-Za-z]-\d{3}\b")

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_order",
            "description": "Look up an order by its ID, such as A-102. Returns status, total, and whether it was charged twice.",
            "parameters": {
                "type": "object",
                "properties": {"order_id": {"type": "string"}},
                "required": ["order_id"],
            },
        },
    },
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
]

INSTRUCTIONS = """You are a support assistant. Use the tools to find facts before answering.
- For any question about what the customer should do, how refunds work, or what policy applies, you must call search_docs before answering.
- Answer only from tool results and order details you are given. If they do not answer the question, say you don't know.
- Order details from our system are already provided in the conversation. Do not call get_order again for them.
- If order details say no order was found, tell the customer the order could not be found and ask them to check the ID.
- When you have enough information, reply with a short final answer and no tool call."""


def run_tool(name: str, arguments: dict) -> str:
    if name == "get_order":
        return json.dumps({"note": "Order details were already provided in the conversation. Use them."})
    if name == "search_docs":
        hits = search(arguments["query"], k=2)
        return json.dumps([{"source": h["source"], "section": h["section"], "text": h["text"]} for h in hits])
    return json.dumps({"error": f"Unknown tool {name}"})


def run_agent(question: str, verbose: bool = True) -> tuple[str, list[str]]:
    """Return the final answer and the names of the tools that were called, in order."""
    tools_used: list[str] = []
    messages = [
        {"role": "system", "content": INSTRUCTIONS},
        {"role": "user", "content": question},
    ]

    # Enforced in code: every order ID in the question is looked up, whatever the model decides.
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
            return message.content or "", tools_used

        messages.append(message)
        for call in message.tool_calls:
            arguments = json.loads(call.function.arguments)
            result = run_tool(call.function.name, arguments)
            tools_used.append(call.function.name)
            if verbose:
                print(f"  step {step}: {call.function.name}({arguments}) -> {result[:80]}...")
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})

    return f"Stopped after {MAX_STEPS} steps without a final answer.", tools_used


if __name__ == "__main__":
    import sys

    question = " ".join(sys.argv[1:]) or "I was charged twice on order A-102. What do I do?"
    answer, _ = run_agent(question)
    print(answer)