# mcpguard-suite MCP server (stdio) for Glama
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Only the package and its vendored stdlib code. No billing keys, workspace or archive.
COPY suite/ /app/suite/

RUN pip install --no-cache-dir /app/suite \
    && useradd --create-home --shell /usr/sbin/nologin mcpguard \
    && chown -R mcpguard:mcpguard /app

USER mcpguard

# No CMD: mcpguard-mcp reads newline-delimited JSON-RPC 2.0 from stdin and ignores args.
ENTRYPOINT ["mcpguard-mcp"]