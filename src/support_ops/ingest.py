from pathlib import Path

from openai import OpenAI
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from support_ops.chunking import chunk_document
from support_ops.config import EMBED_MODEL, OLLAMA_BASE_URL

DOCS_DIR = Path("data/docs")
STORE_DIR = Path("qdrant_store")  # local Qdrant database, kept on disk
COLLECTION = "support_docs"
VECTOR_SIZE = 768  # matches nomic-embed-text

_embedder = OpenAI(base_url=OLLAMA_BASE_URL, api_key="ollama")


def embed(texts: list[str]) -> list[list[float]]:
    response = _embedder.embeddings.create(model=EMBED_MODEL, input=texts)
    return [item.embedding for item in response.data]


def build_index() -> int:
    chunks = [c for path in sorted(DOCS_DIR.glob("*.md")) for c in chunk_document(path)]
    vectors = embed([c.text for c in chunks])

    client = QdrantClient(path=str(STORE_DIR))
    if client.collection_exists(COLLECTION):
        client.delete_collection(COLLECTION)
    client.create_collection(
        COLLECTION,
        vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE),
    )
    client.upsert(
        COLLECTION,
        points=[
            PointStruct(id=i, vector=vector, payload=chunk.model_dump())
            for i, (chunk, vector) in enumerate(zip(chunks, vectors))
        ],
    )
    client.close()
    return len(chunks)


if __name__ == "__main__":
    count = build_index()
    print(f"Indexed {count} chunks into '{COLLECTION}' at {STORE_DIR}/")