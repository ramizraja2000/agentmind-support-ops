from fastapi import FastAPI
from pydantic import BaseModel, Field

from support_ops.agent import run_agent
from support_ops.classify import classify_with_retry

app = FastAPI(title="AgentMind Support Ops")


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)


class AskResponse(BaseModel):
    answer: str
    tools_used: list[str]


class ClassifyResponse(BaseModel):
    category: str
    priority: str
    summary: str


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest) -> AskResponse:
    answer, tools_used = run_agent(request.question, verbose=False)
    return AskResponse(answer=answer, tools_used=tools_used)


@app.post("/classify", response_model=ClassifyResponse)
def classify(request: AskRequest) -> ClassifyResponse:
    result = classify_with_retry(request.question)
    return ClassifyResponse(**result.model_dump())