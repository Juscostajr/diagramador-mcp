FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MPLCONFIGDIR=/tmp/mplconfig \
    MCP_TRANSPORT=streamable-http \
    MCP_STATELESS_HTTP=true \
    MCP_JSON_RESPONSE=true \
    HOST=0.0.0.0 \
    PORT=8080

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir . \
    && useradd -m -u 1000 appuser \
    && mkdir -p /tmp/mplconfig /tmp/diagramador_assets \
    && chown -R appuser:appuser /tmp/mplconfig /tmp/diagramador_assets

USER appuser

EXPOSE 8080
CMD ["diagramador-mcp"]
