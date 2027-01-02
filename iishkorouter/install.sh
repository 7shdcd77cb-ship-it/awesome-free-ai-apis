#!/usr/bin/env bash
# iishkoRouter v4.1 — Ultra-Fast Sparse 1-Command Installer & Launcher (Linux / macOS)
# Usage:
#   curl -fsSL https://raw.githubusercontent.com/7shdcd77cb-ship-it/awesome-free-ai-apis/main/iishkorouter/install.sh | bash
set -euo pipefail

REPO_URL="https://github.com/7shdcd77cb-ship-it/awesome-free-ai-apis.git"
INSTALL_DIR="${IISHKO_DIR:-$HOME/.iishkorouter}"

echo ""
echo "  ┌───────────────────────────────────────────────────────────┐"
echo "  │  iishkoRouter v4.1 · Hardened 1-Click Studio & \$0 Gateway │"
echo "  └───────────────────────────────────────────────────────────┘"
echo ""

if ! command -v python3 >/dev/null 2>&1; then
  echo "[!] python3 (3.10+) is required. Please install Python 3 first."
  exit 1
fi

# Besides the router: the catalog and the models for the dashboard and the MCP tools, the 24h status for the ranking
SPARSE_PATHS=(iishkorouter/ mcp_server/ data/catalog.json data/models_index.json docs/status.json)

if [ -d "$INSTALL_DIR/.git" ]; then
  echo "[*] Updating existing installation in $INSTALL_DIR ..."
  if [ "$(git -C "$INSTALL_DIR" config --bool core.sparseCheckout || true)" = "true" ]; then
    git -C "$INSTALL_DIR" sparse-checkout set --no-cone "${SPARSE_PATHS[@]}" || true
  fi
  git -C "$INSTALL_DIR" pull --ff-only --quiet || echo "[!] Could not update, keeping the installed version. To see why: git -C $INSTALL_DIR pull"
else
  echo "[*] Sparse-fetching iishkoRouter + catalog into $INSTALL_DIR ..."
  if git clone --depth 1 --filter=blob:none --sparse --quiet "$REPO_URL" "$INSTALL_DIR" 2>/dev/null; then
    git -C "$INSTALL_DIR" sparse-checkout set --no-cone "${SPARSE_PATHS[@]}" 2>/dev/null || true
  else
    git clone --depth 1 --quiet "$REPO_URL" "$INSTALL_DIR"
  fi
fi

echo "[*] Creating isolated virtualenv & installing dependencies ..."
python3 -m venv "$INSTALL_DIR/.venv"
"$INSTALL_DIR/.venv/bin/pip" install --quiet --upgrade pip
"$INSTALL_DIR/.venv/bin/pip" install --quiet -r "$INSTALL_DIR/iishkorouter/requirements.txt"

mkdir -p "$HOME/.local/bin"
cat > "$HOME/.local/bin/iishkorouter" <<EOF
#!/usr/bin/env bash
exec "$INSTALL_DIR/.venv/bin/python" "$INSTALL_DIR/iishkorouter/cli.py" "\$@"
EOF
chmod +x "$HOME/.local/bin/iishkorouter"

echo ""
echo "  [OK] Installed iishkoRouter v4.1! Quick commands:"
echo ""
echo "    1. Start hardened gateway + Glyph-Dark Studio UI (127.0.0.1:20128):"
echo "       $HOME/.local/bin/iishkorouter start --open"
echo ""
echo "    2. Auto-configure all detected IDEs & CLIs (16 targets, .iishko.bak backup):"
echo "       $HOME/.local/bin/iishkorouter setup --all"
echo ""
echo "    3. Run 7-Layer Forensic Authenticity Check (OpenAI + Anthropic):"
echo "       $HOME/.local/bin/iishkorouter verify https://api.kilo.ai/api/gateway kilo-auto/free"
echo ""
echo "    4. Live smoke test (works immediately via verified 200 OK keyless \$0 pool):"
echo "       $HOME/.local/bin/iishkorouter test --model auto/keyless"
echo ""
echo "  Admin token (for remote/Tunnel/Docker control-plane): $INSTALL_DIR/iishkorouter/.iishko_admin_token"
echo "  Bot: https://t.me/Iishkorouterbot  |  Free Models: https://t.me/iishkoai  |  Channel: https://t.me/AlStack"
echo ""
