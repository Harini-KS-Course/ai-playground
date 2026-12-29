FROM python:3.11-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.12 /uv /uvx /bin/

WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy

COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

COPY . .
RUN uv sync --locked --no-dev

RUN useradd --create-home appuser
USER appuser

CMD ["sh", "-c", "/app/.venv/bin/uvicorn ai_playground.agent_api:app --host 0.0.0.0 --port ${PORT:-8080}"]