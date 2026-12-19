import json
import sys
from pathlib import Path

from support_ops.hybrid import hybrid_search
from support_ops.search import search as vector_search

DATASET = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "retrieval_questions.jsonl"


def hit_at(results: list[dict], row: dict, k: int) -> bool:
    return any(
        r["source"] == row["source"] and r["section"] == row["section"]
        for r in results[:k]
    )


def evaluate(method_name: str, method, rows: list[dict]) -> None:
    top1 = sum(hit_at(method(row["question"], k=3), row, 1) for row in rows)
    top3 = sum(hit_at(method(row["question"], k=3), row, 3) for row in rows)
    total = len(rows)
    print(f"{method_name:<12} recall@1: {top1}/{total} ({top1 / total:.0%})   recall@3: {top3}/{total} ({top3 / total:.0%})")


def main() -> None:
    rows = [json.loads(line) for line in DATASET.read_text(encoding="utf-8").splitlines() if line.strip()]
    evaluate("vector", vector_search, rows)
    evaluate("hybrid", hybrid_search, rows)

    print("\nMisses (vector, top 1):")
    for row in rows:
        results = vector_search(row["question"], k=3)
        if not hit_at(results, row, 1):
            print(f"  - {row['question']} -> expected {row['section']}, got {results[0]['section']}")

    print("\nMisses (hybrid, top 3):")
    for row in rows:
        results = hybrid_search(row["question"], k=3)
        if not hit_at(results, row, 3):
            print(f"  - {row['question']} -> expected {row['section']}, got {results[0]['section']}")


if __name__ == "__main__":
    main()