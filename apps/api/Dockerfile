# Runtime dependencies and application code shared by every image.
FROM python:3.12-slim AS base

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY pyproject.toml README.md ./
COPY app ./app
COPY alembic ./alembic
COPY alembic.ini ./

RUN pip install --no-cache-dir -e .

EXPOSE 8000

CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]

# Local Compose image (`target: dev`): adds tests, pytest, mypy, and ruff.
FROM base AS dev
RUN pip install --no-cache-dir -e ".[dev]"
COPY tests ./tests

# Keep this stage last. Render cannot select a target, so it builds the final stage.
FROM base AS production
