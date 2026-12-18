import re
import sys

from qdrant_client import QdrantClient
from rank_bm25 import BM25Okapi

from support_ops.ingest import COLLECTION, STORE_DIR, embed

RRF_K = 60  # standard constant for reciprocal rank fusion
WORD = re.compile(r"\w+")


def tokenize(text: str) -> list[str]:
    return WORD.findall(text.lower())


def hybrid_search(query: str, k: int = 3, candidates: int = 10) -> list[dict]:
    """Combine keyword (BM25) and vector rankings with reciprocal rank fusion."""
    client = QdrantClient(path=str(STORE_DIR))
    try:
        # Load every chunk so BM25 can score them all.
        points = []
        offset = None
        while True:
            batch, offset = client.scroll(COLLECTION, limit=256, offset=offset, with_payload=True)
            points.extend(batch)
            if offset is None:
                break

        payloads = [p.payload for p in points]
        bm25 = BM25Okapi([tokenize(p["text"]) for p in payloads])
        keyword_scores = bm25.get_scores(tokenize(query))
        keyword_rank = sorted(range(len(points)), key=lambda i: keyword_scores[i], reverse=True)
        keyword_rank = [i for i in keyword_rank[:candidates] if keyword_scores[i] > 0]

        vector = embed([query])[0]
        result = client.query_points(COLLECTION, query=vector, limit=candidates)
        vector_rank = [next(i for i, p in enumerate(points) if p.id == hit.id) for hit in result.points]
    finally:
        client.close()

    fused: dict[int, float] = {}
    for ranking in (keyword_rank, vector_rank):
        for rank, index in enumerate(ranking, start=1):
            fused[index] = fused.get(index, 0.0) + 1.0 / (RRF_K + rank)

    top = sorted(fused.items(), key=lambda item: item[1], reverse=True)[:k]
    return [{"score": round(score, 4), **payloads[i]} for i, score in top]


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "how do I get my money back"
    for hit in hybrid_search(question):
        print(f"[{hit['score']}] {hit['source']} > {hit['section']}")
        print(f"    {hit['text'][:100]}")