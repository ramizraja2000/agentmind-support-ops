# AgentMind Support Ops

A support assistant that answers customer questions from company documents, looks up orders, requests refunds under an approval rule, remembers customer preferences, and blocks unsafe messages. It runs on a free local model (Ollama, llama3.2:3b), so there are no API costs and no customer data leaves the machine.

It is exposed three ways: as a command-line agent, as a web API (FastAPI), and as a tool server (MCP). It runs in Docker with one command.

## What it does

- Classifies tickets by category and priority, with validated JSON output.
- Answers from documents with citations to the source file and section, and says "I don't know" when the documents don't cover the question.
- Runs an agent that searches the documents and requests refunds, with a step limit and an order lookup enforced in code. A LangGraph version does the same job as an explicit graph.
- Gates refunds with rules in Python, not in the prompt: refunds up to 100 dollars are approved automatically, larger ones wait for a person, and invalid amounts are denied. Refunds require the customer to state the amount.
- Blocks unsafe messages before any model call: prompt injection, card numbers, and passwords.
- Remembers customer preferences with Mem0. Preferences only shape the wording of replies; they never change a refund decision.
- Serves the agent through a FastAPI web API with /ask, /classify, and /health.
- Exposes tools through an MCP server with lookup_order and search_help_docs.
- Runs in Docker with a Dockerfile and compose file.

## Results

All numbers come from logged runs in `results/`. Each is labeled as a development score (used while tuning) or a test score (untouched).

| Area | Set | Result | Type |
|---|---|---|---|
| Ticket classification | 30 tickets | 87% category, 73% priority | Development |
| Ticket classification | 15 held-out tickets | 93% category, 87% priority | Test (labels committed before the run) |
| Retrieval, vector search | 20 questions | 85% correct at top 1, 100% in top 3 | Development |
| Retrieval, hybrid search | 20 questions | 60% correct at top 1, 90% in top 3 | Development, rejected |
| Retrieval, vector search | 17 held-out questions | 94% correct at top 1 | Test (labels committed before the run) |
| Retrieval, hybrid search | 17 held-out questions | 65% correct at top 1 | Test, rejected |
| Retrieval, vector search | 34 questions | 97% correct at top 1, 100% in top 3 | Test, written after reading the docs |
| Retrieval, hybrid search | 34 questions | 94% correct at top 1, 97% in top 3 | Test, written after reading the docs |
| Agent, single version | 10 cases | 7 of 10 answers correct | Development, final code |
| Agent, earlier tuned version | 10 cases | 10 of 10 tools and answers | Development only; tuned on these cases, not a test score |
| Multi-agent (LLM planner) | 10 cases | 5 of 10 tools, 3 of 10 answers | Development, rejected |
| Refund gate | 3 requests | 3 of 3 outcomes correct | Manual check |
| Guardrails | 5 unit tests | All pass | Unit tests |
| MCP tools | 2 tools | Both return correct results | Manual check in MCP Inspector |
| FastAPI endpoint | /ask | Correct answer, same locally and in Docker | Manual check |

The 10 of 10 agent result came after instruction changes made while looking at these same cases. The 7 of 10 result is the honest figure for the current single agent.

## What we learned

- Hybrid search was worse here. Keyword matching on common words put the wrong sections first. Vector search is the default.
- Small models ignore tool-use rules. The 3B model skipped lookups and repeated them. Enforcing the order lookup in code fixed the problem.
- Rules that matter go in code. Refund limits, order lookup, routing, and guardrails are Python checks, because the prompt alone didn't hold.
- An LLM planner failed for multi-agent. With a small model, the planner sent most questions to the wrong specialist, and answers became plausible but ungrounded. The single agent stayed as the working version.
- Changing a rule can make other results worse. A security line added to the high-priority rule lowered priority accuracy from 73% to 63%, so it was reverted.
- Test wording can be too strict. Some agent failures were correct answers phrased differently. Tests were changed to check meaning, and the change is disclosed.

## Known limitations

- Approved refunds are recorded but no payment is made.
- A refund reason can be taken from the question text.
- Test sets are small: 30, 15, 17, 20, 34, and 10 items. One item changes a score by 3 to 7 points.
- The 34-question retrieval set was written after reading the help docs, so its labels are checked but its questions are not independent of the docs.
- Some answers have small factual errors, such as a general refund timeline given for a duplicate charge.
- The weather question still triggers a document search, though the answer is a correct refusal.
- Mem0 stores near-duplicate preferences and does not merge them.
- The customer's name in a reply can come from the email address, not from memory.
- The model is small and local. A larger model may score higher.
- There is no approval screen; approval is a Python function.
- The OpenAI API is never called. The code is OpenAI-compatible and runs on Ollama.

## Setup

### Option 1: run on your PC

Install [Ollama](https://ollama.com/) and pull the models:

```powershell
ollama pull llama3.2:3b
ollama pull nomic-embed-text
```

Install dependencies with [uv](https://docs.astral.sh/uv/):

```powershell
uv sync
```

Build the document index:

```powershell
uv run python -m support_ops.ingest
```

Run the tests (no model needed):

```powershell
uv run pytest
```

Try the agent:

```powershell
uv run python -m support_ops.agent "I was charged twice on order A-102. What do I do?"
```

Start the web API, then open http://127.0.0.1:8000/docs:

```powershell
uv run uvicorn support_ops.api:app --reload
```

Start the MCP server (tools only, for an MCP client or the MCP Inspector):

```powershell
uv run python -m support_ops.mcp_server
```

### Option 2: run in Docker

Keep Ollama running on your PC with the models pulled, then:

```powershell
docker compose up --build
```

Open http://localhost:8000/docs.

## Project layout

- `src/support_ops/`: the code (classification, chunking, ingestion, search, hybrid search, answers, tools, approval, guardrails, the agent, the LangGraph agent, memory, the multi-agent version, the API, the MCP server, and shared config)
- `evals/`: labeled test sets and runners
- `results/`: saved output of every run
- `data/`: sample documents and fake orders
- `tests/`: unit tests for schemas, approval, and guardrails
- `NOTES.md`: experiment log, including failed runs
- `PROGRESS.md`: project summary
- `Dockerfile` and `docker-compose.yml`: container setup

## Next steps

- Test a larger local model on the same test cases
- Add a payment step, or keep refunds as requests only
- Stricter refund reasons, taken from the customer rather than the question
- An approval screen for a person to review pending refunds
- Deterministic routing in code, if multi-agent is pursued again