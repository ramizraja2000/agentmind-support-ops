import json

from support_ops.agent import INSTRUCTIONS, MODEL, client, run_tool
from support_ops.guardrails import BLOCKED_REPLIES, check_message
from support_ops.tools import get_order
from support_ops.agent import ORDER_ID

PLANNER_PROMPT = """You route customer support questions to one specialist.
Reply with exactly one word:
- policy: questions about refunds, account security, plans, or billing rules
- refund: the customer is asking for a refund
- other: anything else, such as order status or off-topic questions"""


def plan(question: str) -> str:
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": PLANNER_PROMPT},
            {"role": "user", "content": question},
        ],
        temperature=0,
    )
    choice = (response.choices[0].message.content or "").strip().lower()
    return choice if choice in {"policy", "refund", "other"} else "other"


def run_multi_agent(question: str, verbose: bool = True) -> tuple[str, list[str]]:
    blocked_reason = check_message(question)
    if blocked_reason:
        return BLOCKED_REPLIES[blocked_reason], []

    tools_used: list[str] = []
    route = plan(question)
    if verbose:
        print(f"  planner route: {route}")

    order_ids = sorted({m.group(0).upper() for m in ORDER_ID.finditer(question)})
    order_facts = []
    for order_id in order_ids:
        order_facts.append({"order_id": order_id, **get_order(order_id)})
        tools_used.append("get_order")

    if route == "refund":
        # The refund specialist goes through the same gate as the single agent.
        messages = [
            {"role": "system", "content": INSTRUCTIONS},
            {"role": "user", "content": question + "\nOrder details: " + json.dumps(order_facts)},
        ]
        return _single_turn(messages, tools_used, verbose)

    if route == "policy":
        excerpt = run_tool("search_docs", {"query": question})[0]
        tools_used.append("search_docs")
        messages = [
            {"role": "system", "content": "Answer only from the excerpts. If they do not answer, say you don't know."},
            {"role": "user", "content": f"Excerpts: {excerpt}\n\nQuestion: {question}"},
        ]
        return _single_turn(messages, tools_used, verbose, tools=None)

    messages = [
        {"role": "system", "content": "Answer briefly. If you don't know, say so. Do not invent facts."},
        {"role": "user", "content": question + ("\nOrder details: " + json.dumps(order_facts) if order_facts else "")},
    ]
    return _single_turn(messages, tools_used, verbose, tools=None)


def _single_turn(messages, tools_used, verbose, tools="default") -> tuple[str, list[str]]:
    from support_ops.agent import TOOLS

    kwargs = {"tools": TOOLS} if tools == "default" else {}
    response = client.chat.completions.create(model=MODEL, messages=messages, temperature=0, **kwargs)
    message = response.choices[0].message

    if message.tool_calls:
        messages.append(message)
        outcome = None
        for call in message.tool_calls:
            arguments = json.loads(call.function.arguments)
            result, decided = run_tool(call.function.name, arguments)
            tools_used.append(call.function.name)
            if decided:
                outcome = decided
            if verbose:
                print(f"  specialist tool: {call.function.name}({arguments})")
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
        if outcome:
            return outcome, tools_used
        response = client.chat.completions.create(model=MODEL, messages=messages, temperature=0)
        message = response.choices[0].message

    return message.content or "", tools_used


if __name__ == "__main__":
    import sys

    question = " ".join(sys.argv[1:]) or "I was charged twice on order A-102. What do I do?"
    answer, tools = run_multi_agent(question)
    print(answer)
    print(f"tools used: {tools}")