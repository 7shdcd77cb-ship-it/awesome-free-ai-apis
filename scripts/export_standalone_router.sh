#!/usr/bin/env bash
# Package iishkoRouter as a clean, self-contained ~1.4 MB standalone Git repository
# (decoupled from the 4,491-link catalog, marketing media, and giant docs).
set -euo pipefail

SRC_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT_DIR="${1:-/home/antigravity/iishkorouter-standalone}"

echo "[export] Packaging standalone iishkoRouter into: ${OUT_DIR}"
rm -rf "${OUT_DIR}"
mkdir -p "${OUT_DIR}/iishkorouter" "${OUT_DIR}/.github/workflows" "${OUT_DIR}/assets"

# Copy clean Python package (exclude local state DB, caches, keys)
for f in \
  __init__.py __main__.py cli.py dashboard.html engine.py features.py \
  mcp_server.py presets.json requirements.txt security.py server.py \
  test_router.py token_compactor.py translator.py v34_tools.py v36_tools.py \
  version.py FORENSIC_CALIBRATION.md; do
  if [[ -f "${SRC_ROOT}/iishkorouter/${f}" ]]; then
    cp "${SRC_ROOT}/iishkorouter/${f}" "${OUT_DIR}/iishkorouter/${f}"
  fi
done

# Copy root-level runtime, packaging, license & current 24h status snapshot
cp "${SRC_ROOT}/LICENSE" "${OUT_DIR}/LICENSE"
cp "${SRC_ROOT}/iishkorouter/README.md" "${OUT_DIR}/README.md"
cp "${SRC_ROOT}/iishkorouter/requirements.txt" "${OUT_DIR}/requirements.txt"
cp "${SRC_ROOT}/iishkorouter/iishkorouter.service" "${OUT_DIR}/iishkorouter.service"
cp "${SRC_ROOT}/iishkorouter/start.bat" "${OUT_DIR}/start.bat"
cp "${SRC_ROOT}/iishkorouter/install.sh" "${OUT_DIR}/install.sh"
chmod +x "${OUT_DIR}/install.sh"
if [[ -f "${SRC_ROOT}/docs/status.json" ]]; then
  cp "${SRC_ROOT}/docs/status.json" "${OUT_DIR}/iishkorouter/status.json"
fi
if [[ -f "${SRC_ROOT}/assets/iishkorouter-dashboard.png" ]]; then
  cp "${SRC_ROOT}/assets/iishkorouter-dashboard.png" "${OUT_DIR}/assets/dashboard.png"
fi

# Standalone pyproject.toml (package lives in ./iishkorouter/)
sed 's|iishkorouter = "\."|iishkorouter = "iishkorouter"|' "${SRC_ROOT}/iishkorouter/pyproject.toml" > "${OUT_DIR}/pyproject.toml"

# Standalone Dockerfile & docker-compose.yml (no monorepo data/catalog.json dependency)
cat > "${OUT_DIR}/Dockerfile" <<'EOF'
FROM python:3.12-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1

COPY requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY iishkorouter/ ./iishkorouter/
RUN mkdir -p /app/iishkorouter/state
ENV IISHKO_DB_PATH=/app/iishkorouter/state/iishko_state.db IISHKO_HOST=0.0.0.0 IISHKO_PORT=20128

EXPOSE 20128
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:20128/health', timeout=3)" || exit 1

CMD ["python3", "iishkorouter/server.py", "--host", "0.0.0.0", "--port", "20128"]
EOF

cat > "${OUT_DIR}/docker-compose.yml" <<'EOF'
services:
  iishkorouter:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: iishkorouter
    restart: unless-stopped
    ports:
      - "127.0.0.1:20128:20128"
    volumes:
      - iishko_state:/app/iishkorouter/state
    environment:
      - IISHKO_HOST=0.0.0.0
      - IISHKO_PORT=20128
      - IISHKO_DB_PATH=/app/iishkorouter/state/iishko_state.db

volumes:
  iishko_state:
EOF

cat > "${OUT_DIR}/.gitignore" <<'EOF'
__pycache__/
*.py[cod]
*.db
*.db-wal
*.db-shm
.iishko_vault.key
.iishko_admin.token
.env
.venv/
dist/
build/
*.egg-info/
EOF

cat > "${OUT_DIR}/.github/workflows/ci.yml" <<'EOF'
name: iishkoRouter CI

on:
  push:
    branches: [main]
  pull_request:

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - name: Install dependencies
        run: pip install -q -r requirements.txt
      - name: Syntax check
        run: python3 -m py_compile iishkorouter/*.py
      - name: Run offline protocol, security & reliability tests
        run: python3 -m unittest iishkorouter/test_router.py -v
EOF

cd "${OUT_DIR}"
git init -q -b main
git add -A
git commit -q -m "release(v4.1.0): standalone iishkoRouter Hardened Studio"

echo "[export] Running standalone CI test suite..."
python3 -m py_compile iishkorouter/*.py
python3 -m unittest iishkorouter/test_router.py -v
echo "[export] Done! Standalone size:"
du -sh "${OUT_DIR}" "${OUT_DIR}/.git"
