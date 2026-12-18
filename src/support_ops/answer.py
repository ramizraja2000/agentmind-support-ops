import sys

from openai import OpenAI

from support_ops.config import CHAT_MODEL, OLLAMA_BASE_URL
from support_ops.search import search

client = OpenAI(base_url=OLLAMA_BASE_URL, api_key="ollama")
MODEL = CHAT_MODEL

INSTRUCTIONS = """You answer customer questions using only the excerpts provided.
Rules:
- Use only information in the excerpts. If they do not answer the question, say you don't know.
- Keep the answer short: one to three sentences.
- End the answer with the source in brackets, using the file name and section, for example [refund-policy.md > Eligibility]."""


def answer(question: str, k: int = 3) -> str:
    hits = search(question, k=k)
    excerpts = "\n\n".join(
        f"[{h['source']} > {h['section']}]\n{h['text']}" for h in hits
    )
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": INSTRUCTIONS},
            {"role": "user", "content": f"Excerpts:\n{excerpts}\n\nQuestion: {question}"},
        ],
        temperature=0,
    )
    return response.choices[0].message.content or ""


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "how do I get my money back"
    print(answer(question))