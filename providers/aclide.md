# Aclide

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🔁 Renewable &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://aclide.com/docs](https://aclide.com/docs)
- **Free offer (EN):** Zero-card, zero-billing renewable free API built specifically for Claude Code (POST /v1/messages), Codex CLI (/v1/responses), and OpenCode
- **Limits & Quotas:** Renewable free allowance per period; hard HTTP 402 stop when quota is reached until renewal, 429 on per-minute burst
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** ✅ Yes (Claude Code ready)
- **API Base URL:** `https://aclide.com/v1`
- **Anthropic Base URL:** `https://aclide.com`

> [!NOTE]
> **Honest caveat:** Uses single routed model ID 'aclide' (other model names return 403/404); tailored for coding agent harnesses.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://aclide.com/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "<model-id>", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://aclide.com/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="<model-id>",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

## Claude Code Setup (Native Anthropic Endpoint)

```bash
export ANTHROPIC_BASE_URL="https://aclide.com"
export ANTHROPIC_AUTH_TOKEN="YOUR_FREE_API_KEY"
export ANTHROPIC_MODEL="<model-id>"
claude
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
