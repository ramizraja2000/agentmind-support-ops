import json
from typing import Any, TypedDict

from langgraph.graph import END, StateGraph

from support_ops.agent import INSTRUCTIONS, MAX_STEPS, MODEL, ORDER_ID, TOOLS, client, run_tool
from support_ops.guardrails import BLOCKED_REPLIES, check_message
from support_ops.tools import get_order


class AgentState(TypedDict):
    question: str
    messages: list[Any]
    tools_used: list[str]
    outcome_message: str | None
    model_text: str | None
    pending_calls: list[Any]
    answer: str | None
    steps: int


def guard(state: AgentState) -> dict:
    reason = check_message(state["question"])
    if reason:
        return {"answer": BLOCKED_REPLIES[reason]}
    return {
        "messages": [
            {"role": "system", "content": INSTRUCTIONS},
            {"role": "user", "content": state["question"]},
        ],
    }


def lookup(state: AgentState) -> dict:
    messages = list(state["messages"])
    tools_used = list(state["tools_used"])
    for order_id in sorted({m.group(0).upper() for m in ORDER_ID.finditer(state["question"])}):
        details = get_order(order_id)
        tools_used.append("get_order")
        messages.append({
            "role": "user",
            "content": f"Order {order_id} details from our system: {json.dumps(details)}",
        })
    return {"messages": messages, "tools_used": tools_used}


def model_step(state: AgentState) -> dict:
    response = client.chat.completions.create(
        model=MODEL, messages=state["messages"], tools=TOOLS, temperature=0
    )
    message = response.choices[0].message
    return {
        "messages": list(state["messages"]) + [message],
        "pending_calls": list(message.tool_calls or []),
        "model_text": message.content or "",
        "steps": state["steps"] + 1,
    }


def tool_step(state: AgentState) -> dict:
    messages = list(state["messages"])
    tools_used = list(state["tools_used"])
    outcome = state["outcome_message"]
    for call in state["pending_calls"]:
        arguments = json.loads(call.function.arguments)
        result, decided = run_tool(call.function.name, arguments)
        tools_used.append(call.function.name)
        if decided:
            outcome = decided
        messages.append({"role": "tool", "tool_call_id": call.id, "content": result})
    return {
        "messages": messages,
        "tools_used": tools_used,
        "outcome_message": outcome,
        "pending_calls": [],
    }


def finish(state: AgentState) -> dict:
    if state.get("answer"):
        return {}
    if state.get("outcome_message"):
        return {"answer": state["outcome_message"]}
    if state["steps"] >= MAX_STEPS and state.get("pending_calls") is not None and state.get("model_text") in (None, ""):
        return {"answer": f"Stopped after {MAX_STEPS} steps without a final answer."}
    return {"answer": state.get("model_text") or ""}


def route_after_guard(state: AgentState) -> str:
    return "finish" if state.get("answer") else "lookup"


def route_after_model(state: AgentState) -> str:
    return "tools" if state["pending_calls"] else "finish"


def route_after_tools(state: AgentState) -> str:
    return "model" if state["steps"] < MAX_STEPS else "finish"


def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("guard", guard)
    graph.add_node("lookup", lookup)
    graph.add_node("model", model_step)
    graph.add_node("tools", tool_step)
    graph.add_node("finish", finish)
    graph.set_entry_point("guard")
    graph.add_conditional_edges("guard", route_after_guard, {"lookup": "lookup", "finish": "finish"})
    graph.add_edge("lookup", "model")
    graph.add_conditional_edges("model", route_after_model, {"tools": "tools", "finish": "finish"})
    graph.add_conditional_edges("tools", route_after_tools, {"model": "model", "finish": "finish"})
    graph.add_edge("finish", END)
    return graph.compile()


def run_graph(question: str) -> tuple[str, list[str]]:
    app = build_graph()
    result = app.invoke({
        "question": question,
        "messages": [],
        "tools_used": [],
        "outcome_message": None,
        "model_text": None,
        "pending_calls": [],
        "answer": None,
        "steps": 0,
    })
    return result["answer"] or "", result["tools_used"]


if __name__ == "__main__":
    import sys

    question = " ".join(sys.argv[1:]) or "I was charged twice on order A-102. What do I do?"
    answer, tools = run_graph(question)
    print(answer)
    print(f"tools used: {tools}")