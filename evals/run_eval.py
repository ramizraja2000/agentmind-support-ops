import json
import sys
from collections import defaultdict
from pathlib import Path


from support_ops.classify import classify_with_retry

# DATASET = Path(__file__).parent / "tickets.jsonl"
DATASET = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "tickets.jsonl"


def main() -> None:
    rows = [json.loads(line) for line in DATASET.read_text(encoding="utf-8").splitlines() if line.strip()]
    category_hits = 0
    priority_hits = 0
    per_category = defaultdict(lambda: [0, 0])  # category -> [correct, total]
    failures = []

    for row in rows:
        per_category[row["category"]][1] += 1
        try:
            result = classify_with_retry(row["ticket"])
        except RuntimeError as error:
            failures.append((row["ticket"], str(error)))
            continue

        if result.category == row["category"]:
            category_hits += 1
            per_category[row["category"]][0] += 1
        else:
            failures.append((row["ticket"], f"category: expected {row['category']}, got {result.category}"))

        if result.priority == row["priority"]:
            priority_hits += 1
        else:
            failures.append((row["ticket"], f"priority: expected {row['priority']}, got {result.priority}"))

    total = len(rows)
    print(f"Tickets evaluated:   {total}")
    print(f"Category accuracy:   {category_hits / total:.0%}")
    print(f"Priority accuracy:   {priority_hits / total:.0%}")
    print("\nPer category (correct/total):")
    for category, (correct, count) in sorted(per_category.items()):
        print(f"  {category:<10} {correct}/{count}")
    if failures:
        print("\nMisses:")
        for ticket, reason in failures:
            print(f"  - {ticket[:70]}... -> {reason}")


if __name__ == "__main__":
    main()