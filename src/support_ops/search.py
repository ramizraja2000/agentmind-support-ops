import sys

from qdrant_client import QdrantClient

from support_ops.ingest import COLLECTION, STORE_DIR, embed


def search(query: str, k: int = 3) -> list[dict]:
    """Return the k most similar chunks, with their source file and section."""
    client = QdrantClient(path=str(STORE_DIR))
    try:
        vector = embed([query])[0]
        result = client.query_points(COLLECTION, query=vector, limit=k)
        return [{"score": round(p.score, 3), **p.payload} for p in result.points]
    finally:
        client.close()


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "how do I get my money back"
    for hit in search(question):
        print(f"[{hit['score']}] {hit['source']} > {hit['section']}")
        print(f"    {hit['text'][:100]}")