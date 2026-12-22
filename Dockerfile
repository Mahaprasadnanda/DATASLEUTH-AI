FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt pyproject.toml README.md ./
RUN python -m pip install --upgrade pip \
    && python -m pip install -r requirements.txt

COPY api.py config.py ./
COPY datasleuth ./datasleuth
RUN python -m pip install --no-deps .

RUN useradd --create-home --uid 10001 appuser \
    && mkdir -p /app/data/demo /app/.cache/fastembed \
    && chown -R appuser:appuser /app

USER appuser

# Render supplies PORT (default 10000). Local Docker Compose overrides it to 8000.
EXPOSE 10000
CMD ["sh", "-c", "uvicorn api:app --host 0.0.0.0 --port ${PORT:-10000}"]
