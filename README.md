# AgentMind Support Ops

A support-ticket classifier that assigns each ticket a category (billing, technical, account, other) and a priority (low, medium, high). It runs on a free local model through Ollama, with structured JSON output validated by Pydantic.

## Results

| Set | Tickets | Category | Priority | Purpose |
|---|---|---|---|---|
| Development | 30 | 87% | 73% | Used to find failure patterns |
| Holdout (test) | 15 | 93% | 87% | Labels committed before the run; rules frozen |

The holdout set is small. One ticket changes the score by about 7 points, so treat these numbers as indicative, not precise.

## Failure patterns (from the development set)

1. Security and money-loss tickets are sometimes rated medium or low, despite the "high" definition.
2. Routine requests (billing address changes, adding an admin) are sometimes rated medium.
3. A login error that shows a blank page is sometimes classified as account, not technical.
4. Off-topic questions and complaints are sometimes classified as account instead of other.

## Experiment log

See [NOTES.md](NOTES.md) for every run, including the failed one. A rule change to add security risks to "high" made results worse (63% priority) and was reverted.

## Setup

1. Install Ollama and pull the model:
ollama pull llama3.2:3b

2. Install dependencies:

uv sync

3. Run the tests (no model needed):

uv run pytest

4. Run the evaluation:

uv run python -m evals.run_eval # development set
uv run python -m evals.run_eval evals/tickets_holdout.jsonl # holdout set


## Design decisions

- **Local model:** free to run, and tickets stay on your machine. The trade-off is lower accuracy than a hosted model.
- **Labels fixed before testing:** the holdout labels were committed before any run, so the test set wasn't tuned on.
- **Rule changes reverted when they hurt:** one edit to the "high" rule lowered priority accuracy from 73% to 63%, so it was undone.

## Known limitations

- Small datasets (30 and 15 tickets).
- One typo in the development set ("Do you have a office in Germany?") was left as is, so the data reflects real input.
- Results depend on the model and prompt. A different model may change them.

## Next steps

- Retrieval over company documents with citations (Qdrant, BM25, hybrid search)
- A larger local model, tested on the same holdout set
- More labeled tickets, especially for the security and "other" categories