#!/usr/bin/env bash
# iishkoRouter v2.0 — 1-Command Installer & Launcher (Linux / macOS)
# Usage:
#   curl -fsSL https://raw.githubusercontent.com/7shdcd77cb-ship-it/awesome-free-ai-apis/main/iishkorouter/install.sh | bash
set -euo pipefail

REPO_URL="https://github.com/7shdcd77cb-ship-it/awesome-free-ai-apis.git"
INSTALL_DIR="${IISHKO_DIR:-$HOME/.iishkorouter}"

echo ""
echo "  ┌──────────────────────────────────────────────────────────┐"
echo "  │  iishkoRouter v2.0 · Self-Hosted \$0 AI Gateway (@AlStack) │"
echo "  └──────────────────────────────────────────────────────────┘"
echo ""

if ! command -v python3 >/dev/null 2>&1; then
  echo "[!] python3 (3.10+) is required. Please install Python 3 first."
  exit 1
fi

if [ -d "$INSTALL_DIR/.git" ]; then
  echo "[*] Updating existing installation in $INSTALL_DIR ..."
  git -C "$INSTALL_DIR" pull --ff-only --quiet || true
else
  echo "[*] Cloning awesome-free-ai-apis into $INSTALL_DIR ..."
  git clone --depth 1 --quiet "$REPO_URL" "$INSTALL_DIR"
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
echo "  [OK] Installed! Quick commands:"
echo ""
echo "    1. Start gateway + Obsidian Mission Control UI (127.0.0.1:20128):"
echo "       $HOME/.local/bin/iishkorouter start"
echo ""
echo "    2. Connect Claude Code / OpenCode / Codex in 1 command:"
echo "       $HOME/.local/bin/iishkorouter setup claude"
echo "       $HOME/.local/bin/iishkorouter setup opencode --write"
echo ""
echo "    3. Add any free API key (optional — 17+ keyless \$0 routes work right away!):"
echo "       $HOME/.local/bin/iishkorouter keys add groq gsk_YOUR_KEY"
echo ""
echo "    4. Inspect Top for Abuz 2.0 or live-test the router:"
echo "       $HOME/.local/bin/iishkorouter top"
echo "       $HOME/.local/bin/iishkorouter test"
echo ""
echo "  Tip: add ~/.local/bin to your PATH if not already present."
echo "  Bot: https://t.me/Iishkorouterbot  |  Channel: https://t.me/AlStack"
echo ""
