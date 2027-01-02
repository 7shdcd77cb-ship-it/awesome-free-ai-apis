FROM python:3.12-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1

COPY iishkorouter/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY iishkorouter/ ./iishkorouter/
COPY mcp_server/ ./mcp_server/
COPY data/catalog.json data/models_index.json ./data/
COPY docs/status.json ./docs/status.json
RUN mkdir -p /app/iishkorouter/state
ENV IISHKO_DB_PATH=/app/iishkorouter/state/iishko_state.db IISHKO_HOST=0.0.0.0 IISHKO_PORT=20128 IISHKO_IN_CONTAINER=1

EXPOSE 20128
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:20128/health', timeout=3)" || exit 1

CMD ["python3", "iishkorouter/server.py", "--host", "0.0.0.0", "--port", "20128"]
