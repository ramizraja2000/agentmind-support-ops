\# AgentMind Support Ops: Experiment Log



\## Setup

\- Model: llama3.2:3b, running locally with Ollama (free, no API cost)

\- Task: classify support tickets into a category and a priority

\- Labels: 30 tickets in evals/tickets.jsonl, written before running the model



\## Run 1: baseline, first 10 tickets

\- Rule: medium = "a feature is broken but there is a workaround"

\- Category accuracy: 100%

\- Priority accuracy: 80%

\- Misses: two password/invoice tickets rated low instead of medium



\## Run 2: same setup, showing misses

\- Same results as run 1. Added the printout of each miss.



\## Run 3: changed the medium rule

\- New medium rule: "a problem stops one task or gives wrong information, but the customer has a way forward or can wait"

\- Category accuracy: 90%

\- Priority accuracy: 90%

\- Misses: "How do I change my billing address?" classified as account, not billing

\- Run 3b (repeat, no changes): identical results, so the model is consistent on this set



\## Decision: billing address

\- Added "billing address and payment details" to the billing category.

\- Reason: the category definitions should cover it explicitly, not by guess.



\## Run 4: 30 tickets (10 original + 20 new), rules frozen

\- Category accuracy: 87%

\- Priority accuracy: 73%

\- Result to report. The first 10 were used for tuning, so this is the honest number.

\- Failure patterns:

&#x20; 1. Security and money-loss tickets rated medium or low (card declined, two-factor reset after theft, former employee still has access)

&#x20; 2. Routine requests rated medium (change billing address, add admin user)

&#x20; 3. Dashboard-after-login error classified as account, not technical

&#x20; 4. Off-topic and complaint tickets classified as account instead of other



\## Run 5: add security rule to high priority

\- Change: high now also covers "any security risk such as stolen credentials or unauthorized access"

\- Category accuracy: (fill in)

\- Priority accuracy: (fill in)

\- Compare with run 4: (what improved, what got worse)



\## Next

\- Write 15 holdout tickets with labels before any further changes.

\- Run the final version on the holdout set once. Report that score.

## Run 5 result: failed experiment, reverted

\- Change: high priority also covers security risks (stolen credentials, unauthorized access)

\- Category accuracy: 80% (down from 87%)

\- Priority accuracy: 63% (down from 73%)

\- The security tickets were not fixed. Two-factor reset and former-employee access still rated medium.

\- New misses: "Export to CSV is broken" classified as other; "Thanks for the great product" classified as account (correct in run 4).

\- Decision: reverted to the run 4 rule. Run 4 stays the baseline.

\- Lesson: one added line changed the output on tickets unrelated to security. Small prompt edits move the results in ways you can't predict from the wording alone.

## Run 7: final holdout test (15 tickets, unseen during tuning)

\- Labels committed before evaluation (git commit 26ea0f0)

\- Category accuracy: 93%

\- Priority accuracy: 87%

\- Misses: downgrade charge rated medium (labeled high); training question labeled account (labeled other); chart colors rated medium (labeled low)

\- Sample is small (15): one ticket is about 7 percentage points, so treat the numbers as indicative, not precise.



\## Retrieval run 1



\## Retrieval run 2: harder set (20 questions)

\- Vector: recall@1 85%, recall@3 100%

\- Hybrid: recall@1 60%, recall@3 90%

\- Finding: on harder questions, hybrid is worse. Keyword matching picked the wrong sections.

\- Decision: use vector search as the default.



\## Answer module check (2 questions)

\- "how do I get my money back": grounded answer with correct citation \[refund-policy.md > How to request a refund]

\- "what is the weather in Paris": "I don't know", no invented answer

\- Known issue: the "I don't know" reply includes a bracketed note without a real source.

## Agent run: tool selection (same question, 3 runs)

\- Question: "I was charged twice on order A-102. What do I do?"

\- Run 1: get\_order only. Answer had no policy details.

\- Run 2: search\_docs only. Answer had the right policy but never checked the order.

\- Run 3 (after instruction change to require both): search\_docs only. The instruction was ignored.

\- Finding: llama3.2:3b does not reliably follow tool-use instructions. Tool choice needs enforcing in code.





\## Agent run: order lookup enforced in code

\- Question: "I was charged twice on order A-102. What do I do?"

\- Pre-step: get\_order(A-102) runs in code, always.

\- Model step: search\_docs, then a final answer with the billing email and order number.

\- Works: correct action, correct contact.

\- Error: gives the general 5-7 day timeline, not the duplicate-charge timeline (usually two business days).

\- Decision: keep the order lookup in code, because the model skipped it in earlier runs.



\## Agent refusal check

\- Question: "Can you tell me the weather in Paris?"

\- Result: "Don't know", no invented answer, no tool calls.



\## Agent eval baseline (10 cases)

\- Tool selection: 10/10

\- Answer content: 9/10

\- Failure: order A-999 answered "Don't know" instead of reporting that the order was not found.

\- Issue: the model calls get\_order again after the code already looked it up (A-103, A-104).

\- Decision: fix both in the instructions, then re-run.

## Agent eval after instruction fixes (10 cases)

\- Tool selection: 10/10

\- Answer content: 9/10 before test fix. The A-999 answer was correct ("could not be found") but the test wanted "not found" exactly.

\- Test change: expected phrase changed to "could not be found", a meaning-level check on a case the agent already answers correctly.

\- Known issue: get\_order is called twice for A-103 and A-104. The code lookup runs first and the model repeats it. Wasted call, not a wrong answer. Left as is.



\## Agent final eval (10 cases, development set)

\- Tool selection: 10/10. Answer content: 10/10.

\- This is a development score: the instructions and expected wording were tuned on these same 10 cases.

\- Test change disclosed: the A-999 expectation was changed twice ("No order found" to "not found" to "could not be found") to match correct answers. The agent's answers were correct each time.

\- Known issue: get\_order runs twice for some orders (code lookup, then a repeat call). Not fixed.



\## Agent run 5-6: single lookup, scoped search instruction (development set)

\- Single lookup in code: get\_order now runs once per order. Fixed the duplicate call.

\- Score dropped to 7/10 on answer content after removing get\_order from the model's tools.

\- Instruction change to scope search\_docs did not help (7/10 again).

\- Causes:

&#x20; 1. Weather question still triggers search\_docs, despite the instruction. Real issue.

&#x20; 2. A-103 and A-999 answers are correct but use different wording from the expected phrase. Test wording issue.

&#x20; 3. Weather refusal is correct but says "I don't have information" instead of "Don't know". Test wording issue.

\- Decision: stop tuning on the 10 development cases. Keep the current code (single lookup, scoped instruction). Record the 7/10 honestly.

\- Next: build agent checks that are exact pass/fail, not wording-dependent, for Module 4 (approval gate).



\## Refund gate end-to-end check (3 requests, development)

\- 120 dollars, A-102: pending\_approval, customer told a person will review. Correct.

\- 20 dollars, A-103: auto\_approved. Correct.

\- 500 dollars, A-101: denied\_invalid, exact reason given. Correct.

\- Decision: customer-facing refund messages are written by code from the gate's status, not by the model.

\- Known gaps:

&#x20; 1. The "approved" message says the refund "will be processed", but no payment step exists. Claim only what the system does.

&#x20; 2. The reason can be filled in from the question text, so a weak reason is accepted. Needs a stricter reason check.

&#x20; 3. Approved refunds are recorded but no person-facing approval screen exists yet. decide() is callable only from Python.



\## Guardrail and agent check

\- Injection message blocked before model or tools. Correct.

\- Problem: the model invented a 120-dollar refund for "I was charged twice", which the customer did not state.

\- Decision: refund amounts must come from the customer, enforced in code.



\## FastAPI endpoint check

\- POST /ask with "I was charged twice on order A-102. What do I do?"

\- Response: 200, correct answer with billing@example.com, tools\_used \["get\_order", "search\_docs"].

\- Same behavior as the command-line agent, so the web layer adds no changes to answers.



\## MCP server check (MCP Inspector)

\- Server: src/support\_ops/mcp\_server.py, FastMCP from mcp 1.x (pinned with "mcp<2")

\- Tools listed: lookup\_order, search\_help\_docs

\- lookup\_order("A-102") returned order details, charged\_twice true. OK.

\- search\_help\_docs("how do I get my money back") returned two sections. Same ranking as local search, so the weak top result is the known vector-search behavior, not a new fault. OK.





\## Docker check

\- docker compose up --build: image built, container started on port 8000.

\- Ollama reached from the container via host.docker.internal (config read from OLLAMA\_BASE\_URL).

\- POST /ask from the container returned 200, correct answer, tools\_used \["get\_order", "search\_docs"]. Same result as the local run.



\## LangGraph version vs plain agent

\- Same question tests (order A-102 charged twice; weather in Paris) gave the same answers and tool calls in both versions.

\- Plain loop: one function, a for-loop with a step counter. Easy to read, harder to pause mid-run or inspect state.

\- LangGraph version: explicit nodes (guard, lookup, model, tools, finish) and edges. Each step is visible, state is typed, and an approval pause could be added as a node.

\- Trade-off: more code and a dependency on LangGraph's API. The graph version is not more accurate here.

\- Known: the graph code relies on a finish condition that is hard to read. Simplify if it changes.



\## Mem0 check (customer memory)

\- Stored and recalled preferences for a customer across separate runs. Works.

\- Mem0 rewrites facts in its own words, and stores near-duplicates.

\- Limit: recall returns several overlapping memories for one customer. Mem0 does not merge them on its own.

\- Decision: memory only shapes the wording of replies, never the refund decision.





\## Agent with memory (customer preferences)

\- Question with email mark@example.com and a weather question.

\- Stored preferences recalled and shown to the model as wording context only.

\- Reply addressed the customer by a name taken from the email address, not from memory. Noted as a limit.

\- Refund gate unchanged. No refund requested.

\- Known behavior: weather question still triggers search\_docs.



\## Multi-agent baseline (10 cases, same tests as single agent)

\- Tool selection: 5/10 (50%). Answer content: 3/10 (30%).

\- Single agent final code: 7/10 answer content.

\- Main failure: the planner routes most questions to "other", so the policy specialist never searches the documents. The model then answers from general knowledge.

\- Some answers are plausible but ungrounded (invoice steps, two-factor steps). This is the risky failure for a support system.

\- Decision: keep the single agent as the working version. Multi-agent is documented as tested and rejected for this model and scope.

\- Possible next step, if pursued: replace the LLM planner with deterministic routing in code (order IDs go to the order path, refund keywords go to the refund path, everything else goes to search\_docs). That's the same lesson as the order lookup: enforce routing in code.

