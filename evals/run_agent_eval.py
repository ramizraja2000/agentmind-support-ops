import json
import sys
from pathlib import Path

from support_ops.agent import run_agent

DATASET = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "agent_cases.jsonl"


def main() -> None:
    cases = [json.loads(line) for line in DATASET.read_text(encoding="utf-8").splitlines() if line.strip()]
    tools_ok = 0
    answers_ok = 0
    misses = []

    for case in cases:
        print(f"\nQ: {case['question']}")
        answer, tools_used = run_agent(case["question"], verbose=False)

        tools_pass = set(case["must_call"]) <= set(tools_used)
        answer_pass = case["must_contain"].lower() in answer.lower()
        tools_ok += tools_pass
        answers_ok += answer_pass

        status = "PASS" if tools_pass and answer_pass else "FAIL"
        print(f"  {status}  tools used: {tools_used}  expected: {case['must_call']}")
        if not answer_pass:
            print(f"        answer missing '{case['must_contain']}': {answer[:120]!r}")
        if not (tools_pass and answer_pass):
            misses.append(case["question"])

    total = len(cases)
    print(f"\nTool selection:  {tools_ok}/{total} ({tools_ok / total:.0%})")
    print(f"Answer content:  {answers_ok}/{total} ({answers_ok / total:.0%})")
    if misses:
        print("\nFailed cases:")
        for question in misses:
            print(f"  - {question}")


if __name__ == "__main__":
    main()