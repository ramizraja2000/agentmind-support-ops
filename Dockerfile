FROM python:3.12-slim

WORKDIR /app

# uv is the same package manager used on your PC
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

COPY pyproject.toml uv.lock README.md ./
COPY src ./src
COPY data ./data
COPY evals ./evals

RUN uv sync --frozen --no-dev

ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONUNBUFFERED=1

EXPOSE 8000

CMD ["uvicorn", "support_ops.api:app", "--host", "0.0.0.0", "--port", "8000"]