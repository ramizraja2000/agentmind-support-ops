from mcp.server.fastmcp import FastMCP

from support_ops.search import search
from support_ops.tools import get_order

mcp = FastMCP("agentmind-support-ops")


@mcp.tool()
def lookup_order(order_id: str) -> dict:
    """Look up an order by ID, such as A-102. Returns status, total, and whether it was charged twice."""
    return get_order(order_id)


@mcp.tool()
def search_help_docs(query: str) -> list[dict]:
    """Search the help documents about refunds, account security, plans, and billing."""
    hits = search(query, k=2)
    return [{"source": h["source"], "section": h["section"], "text": h["text"]} for h in hits]


if __name__ == "__main__":
    mcp.run()