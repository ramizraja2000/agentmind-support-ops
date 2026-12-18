\# AgentMind Support Ops



A support assistant that answers customer questions from company documents, looks up orders, requests refunds under an approval rule, and blocks unsafe messages. It runs on a free local model (Ollama, llama3.2:3b), so no API costs and no customer data leaves the machine.



\## What it does



\- \*\*Classifies tickets\*\* by category and priority, with validated JSON output (Module 1).

\- \*\*Answers from documents\*\* with citations to the source file and section, and says "I don't know" when the documents don't cover the question (Module 2).

\- \*\*Runs an agent\*\* that searches the documents and requests refunds, with a step limit and an order lookup enforced in code (Module 3).

\- \*\*Gates refunds\*\* with rules in Python, not in the prompt: refunds up to 100 dollars are approved automatically, larger ones wait for a person, and invalid amounts are denied (Module 4).

\- \*\*Blocks unsafe messages\*\* before any model call: prompt injection and card numbers or passwords (Module 4).



\## Results



All numbers come from logged runs in `results/`. Each one is labeled as a development score (used while tuning) or a test score (untouched).



| Area | Set | Result | Type |

|---|---|---|---|

| Ticket classification | 30 tickets | 87% category, 73% priority | Development |

| Ticket classification | 15 held-out tickets | 93% category, 87% priority | Test (labels committed before the run) |

| Retrieval, vector search | 20 questions | 85% correct at top 1, 100% in top 3 | Development |

| Retrieval, hybrid search | 20 questions | 60% correct at top 1, 90% in top 3 | Development, rejected |

| Agent tool use | 10 cases | 10 of 10 tools correct, 10 of 10 answers correct | Development only (tuned on these cases, not a test score) |

| Agent with single lookup | 10 cases | 7 of 10 answers correct | Development, after removing repeat lookups |

| Refund gate | 3 requests | 3 of 3 outcomes correct | Manual check |

| Guardrails | 5 unit tests | All pass | Unit tests |



The agent's 10 of 10 result came after instruction changes made while looking at these same cases, so it is not a test score. The 7 of 10 result, on the final code with repeat lookups removed, is the honest figure for the current version.



\## What we learned



\- \*\*Hybrid search was worse here.\*\* Keyword matching on common words like "monthly" and "back" put the wrong sections first. Vector search was chosen as the default.

\- \*\*Small models ignore tool-use rules.\*\* The 3B model skipped the order lookup and repeated it, and it sometimes ignored instructions about when to search. The fix that worked was enforcing the order lookup in code.

\- \*\*Rules that matter go in code.\*\* The refund limit, the order lookup, and the guardrails are Python checks, because the prompt alone didn't hold.

\- \*\*Changing a rule can make other results worse.\*\* Adding a security line to the high-priority definition lowered priority accuracy from 73% to 63%, so it was reverted and logged.

\- \*\*Test wording can be too strict.\*\* Two agent test failures were correct answers phrased differently. The tests were adjusted to check meaning, and that change is disclosed.



\## Known limitations



\- The approved refund message says the request was approved. No payment step exists in this project, so no money moves.

\- A refund reason can be taken from the question text, so a weak reason is accepted.

\- Test sets are small: 30, 15, 20, and 10 items. One item changes a score by 5 to 10 points.

\- The agent's answers can be worded differently from the expected text. Tests check for meaning, not exact phrases.

\- Some agent answers have small factual errors, such as a general refund timeline given for a duplicate charge.

\- The model is small and runs locally. A larger model may score higher on the same tests.

\- Approval is a Python function. There is no approval screen or user interface yet.



\## Setup



1\. Install \[Ollama](https://ollama.com) and pull the models:



ollama pull llama3.2:3b

ollama pull nomic-embed-text



2\. Install dependencies with \[uv](https://docs.astral.sh/uv/):



uv sync



3\. Build the document index:



uv run python -m support\_ops.ingest



4\. Run the tests (no model needed):



uv run pytest



5\. Try the agent:



uv run python -m support\_ops.agent "I was charged twice on order A-102. What do I do?"





\## Project layout



\- `src/support\_ops/` the code: classification, chunking, ingestion, search, hybrid search, answers, tools, approval, guardrails, and the agent

\- `evals/` labeled test sets and runners

\- `results/` saved output of every run

\- `data/` sample documents and fake orders

\- `tests/` unit tests for schemas, approval, and guardrails

\- `NOTES.md` experiment log, including failed runs



\## Next steps



\- Use a larger local model and rerun the same tests

\- Write a held-out agent test set and run it once

\- Add a payment step, or keep refunds as requests only

\- Stricter refund reasons, taken from the customer rather than the question

\- An approval screen for a person to review pending refunds

