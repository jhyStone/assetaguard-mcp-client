FROM python:3.12-slim

RUN useradd --create-home --shell /usr/sbin/nologin appuser

WORKDIR /app

COPY pyproject.toml README.md LICENSE ./
COPY src ./src

RUN pip install --no-cache-dir . && chown -R appuser:appuser /app

USER appuser

ENTRYPOINT ["assetaguard-mcp"]
