import json
import sys
from pathlib import Path

from support_ops.multi_agent import run_multi_agent

DATASET = Path(__file__).parent / "agent_cases.jsonl"


def main() -> None:
    cases = [json.loads(line) for line in DATASET.read_text(encoding="utf-8").splitlines() if line.strip()]
    tools_ok = 0
    answers_ok = 0
    for case in cases:
        print(f"\nQ: {case['question']}")
        answer, tools_used = run_multi_agent(case["question"], verbose=False)
        tools_pass = set(case["must_call"]) <= set(tools_used)
        answer_pass = case["must_contain"].lower() in answer.lower()
        tools_ok += tools_pass
        answers_ok += answer_pass
        status = "PASS" if tools_pass and answer_pass else "FAIL"
        print(f"  {status}  tools used: {tools_used}  expected: {case['must_call']}")
        if not answer_pass:
            print(f"        answer missing '{case['must_contain']}': {answer[:120]!r}")
    total = len(cases)
    print(f"\nTool selection:  {tools_ok}/{total} ({tools_ok / total:.0%})")
    print(f"Answer content:  {answers_ok}/{total} ({answers_ok / total:.0%})")


if __name__ == "__main__":
    main()