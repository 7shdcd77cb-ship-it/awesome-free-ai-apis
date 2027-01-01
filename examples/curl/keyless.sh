#!/usr/bin/env bash
# Zero-signup, zero-key test against keyless OpenAI-compatible endpoints.
# Usage: bash examples/curl/keyless.sh "Say hello in 5 words"
set -euo pipefail

PROMPT="${1:-Say hello in five words.}"
BASE_URL="${BASE_URL:-https://api.free.ai/v1}"
MODEL="${MODEL:-auto}"

echo "Calling ${BASE_URL}/chat/completions (model=${MODEL})..."
curl -sS "${BASE_URL}/chat/completions" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer free" \
  -d "$(python3 -c 'import json,sys; print(json.dumps({"model":sys.argv[1],"messages":[{"role":"user","content":sys.argv[2]}],"max_tokens":128}))' "$MODEL" "$PROMPT")"
echo
