#!/usr/bin/env bash
# Package iishkoRouter as a clean, self-contained ~1.4 MB standalone Git repository
# (decoupled from the 4,491-link catalog, marketing media, and giant docs).
set -euo pipefail

SRC_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ $# -ne 1 ]]; then
  echo "usage: $0 <new folder>" >&2
  exit 1
fi
OUT_DIR="$1"
if [[ -e "${OUT_DIR}" && ! ( -d "${OUT_DIR}" && -z "$(ls -A "${OUT_DIR}")" ) ]]; then
  echo "[export] ${OUT_DIR} already exists and is not an empty folder. Nothing was changed, choose another one." >&2
  exit 1
fi

echo "[export] Packaging standalone iishkoRouter into: ${OUT_DIR}"
mkdir -p "${OUT_DIR}/iishkorouter" "${OUT_DIR}/.github/workflows" "${OUT_DIR}/assets"

# Copy clean Python package (exclude local state DB, caches, keys)
for f in \
  __init__.py __main__.py cli.py config_patch.py cookie_adapters.py dashboard.html engine.py features.py \
  mcp_server.py presets.json requirements.txt routing_extras.py security.py server.py \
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

# The same Dockerfile & docker-compose.yml, only without the monorepo paths and the catalog
sed -e 's|^COPY iishkorouter/requirements.txt|COPY requirements.txt|' -e '/^COPY mcp_server/d' -e '/^COPY data/d' -e '/^COPY docs/d' \
  "${SRC_ROOT}/iishkorouter/Dockerfile" > "${OUT_DIR}/Dockerfile"
sed -e 's|context: \.\.|context: .|' -e 's|dockerfile: iishkorouter/Dockerfile|dockerfile: Dockerfile|' \
  "${SRC_ROOT}/iishkorouter/docker-compose.yml" > "${OUT_DIR}/docker-compose.yml"

cat > "${OUT_DIR}/.gitignore" <<'EOF'
__pycache__/
*.py[cod]
*.db
*.db-wal
*.db-shm
.iishko_vault.key
.iishko_admin_token
providers.json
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
