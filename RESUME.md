\# Resume: AgentMind Support Ops



\*\*AgentMind Support Ops\*\*

Python, FastAPI, Ollama (OpenAI-compatible API), LangGraph, Mem0, Qdrant, Pydantic, MCP, Docker, pytest

github.com/ramizraja2000/agentmind-support-ops



\- Built an AI support assistant that answers customer questions from company documents with source citations, looks up orders through tools, and requests refunds under an approval rule enforced in Python rather than in the prompt.

\- Implemented retrieval over documents with a local vector index in Qdrant; measured vector search at 85% top-result accuracy on 20 questions and rejected hybrid BM25 search after it scored 60% on the same set.

\- Evaluated ticket classification with validated structured output: 93% category and 87% priority accuracy on a 15-ticket holdout set with labels committed before testing.

\- Designed a tool-using agent with a step limit and code-enforced order lookup, rebuilt as a LangGraph state graph with matching behavior; documented the trade-offs.

\- Added prompt-injection and personal-data guardrails and a refund approval gate with 15 passing unit tests.

\- Integrated Mem0 for customer preferences that shape reply wording only, keeping them out of refund decisions.

\- Exposed the agent through a FastAPI web API and the order and document tools through an MCP server, tested in the MCP Inspector.

\- Containerized the application with Docker Compose and verified it end to end with a live request.

\- Built a multi-agent version and measured it against the single agent; it scored lower (5 of 10 tools, 3 of 10 answers), so the single agent remains the working version.



Notes:

\- The model runs locally through Ollama, which speaks the OpenAI API format. Describe it as "OpenAI-compatible API," not as calls to OpenAI.

\- Interviewers may ask about the development-versus-test distinction. The 10-of-10 agent result was tuned on the same cases, so the resume uses the 7-of-10 figure.

