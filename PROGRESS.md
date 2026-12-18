\# AgentMind Support Ops: Progress Summary



\## Status

All four planned modules are built, tested, logged, committed, and pushed to

https://github.com/ramizraja2000/agentmind-support-ops



\## Module 1: Structured output and evaluation

\- Ticket classifier returning validated JSON (category, priority, summary), using a local model (llama3.2:3b via Ollama).

\- Development set: 30 tickets, 87% category, 73% priority.

\- Test set: 15 held-out tickets, 93% category, 87% priority. Labels committed before the run.

\- A rule change for security risks lowered results and was reverted (logged).



\## Module 2: Retrieval and cited answers

\- Document chunking by section, stored in a local Qdrant index with embeddings (nomic-embed-text).

\- Vector search: 85% correct at top 1, 100% in top 3 on 20 questions (development).

\- Hybrid search (BM25 plus vectors): 60% at top 1. Tested and rejected for this data.

\- Answers include citations to source file and section, and say "I don't know" for off-topic questions.



\## Module 3: Tool-using agent

\- Agent searches policy documents and looks up orders.

\- Order lookup is enforced in code, since the model skipped it in early runs.

\- Step limit of 5 stops runaway loops.

\- Development result: 7 of 10 on final code. Earlier 10 of 10 came from instruction changes tuned on the same cases.



\## Module 4: Approval and guardrails

\- Refund gate in Python: up to 100 dollars approved automatically, larger amounts wait for a person, invalid amounts denied.

\- Customer-facing refund messages are written by code from the gate's decision.

\- Guardrails block prompt injection and card numbers or passwords before any model call.

\- Refunds require the customer to state the amount, enforced in code.

\- 15 unit tests pass.



\## Known limitations

\- No payment step: approved refunds are not paid out.

\- Refund reasons can come from the question text.

\- Small test sets (30, 15, 20, 10).

\- Small local model; a larger model is untested.

\- No approval screen; approval is a Python function.



\## Commits (main branch)

Structured classifier and eval; retrieval module; cited answers; agent; code-enforced lookup; guardrails; refund gate; README.

