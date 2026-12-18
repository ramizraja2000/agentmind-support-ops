from mem0 import Memory

from support_ops.config import CHAT_MODEL, EMBED_MODEL, OLLAMA_BASE_URL

MEMORY_STORE = "mem0_store"  # local folder, kept out of git

_config = {
    "llm": {
        "provider": "ollama",
        "config": {"model": CHAT_MODEL, "ollama_base_url": OLLAMA_BASE_URL.replace("/v1", "")},
    },
    "embedder": {
        "provider": "ollama",
        "config": {"model": EMBED_MODEL, "embedding_dims": 768, "ollama_base_url": OLLAMA_BASE_URL.replace("/v1", "")},
    },
    "vector_store": {
        "provider": "qdrant",
        "config": {"collection_name": "customer_memory", "path": MEMORY_STORE, "embedding_model_dims": 768},
    },
}

_memory = Memory.from_config(_config)


def remember(customer_id: str, text: str) -> None:
    """Store a fact the customer shared, such as a contact preference."""
    _memory.add([{"role": "user", "content": text}], user_id=customer_id)


def recall(customer_id: str, query: str, limit: int = 3) -> list[str]:
    """Return remembered facts about this customer that relate to the query."""
    result = _memory.search(query, filters={"user_id": customer_id}, top_k=limit)
    items = result.get("results", result) if isinstance(result, dict) else result
    return [item["memory"] for item in items]


if __name__ == "__main__":
    remember("mark@example.com", "Prefers to be contacted by email, not phone.")
    print(recall("mark@example.com", "how should we contact this customer"))