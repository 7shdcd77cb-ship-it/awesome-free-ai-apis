# SilvR AI

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🔁 Renewable &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://silvrai.net/free](https://silvrai.net/free)
- **Free offer (EN):** Permanent recurring $3.50/day free credit allowance spendable on any model (~1.9M chat output tokens/day or ~120M embedding tokens/day), no card, no expiry
- **Limits & Quotas:** $3.50/day shared across all models (chat, embeddings, image, video, speech); resets daily
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** ✅ Yes (Claude Code ready)
- **API Base URL:** `https://api.silvrai.net/v1`
- **Anthropic Base URL:** `https://api.silvrai.net`

> [!NOTE]
> **Honest caveat:** Daily $3.50 allowance is shared across the entire catalog and does not roll over; requests behind Cloudflare may need standard headers.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://api.silvrai.net/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "<model-id>", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.silvrai.net/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="<model-id>",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

## Claude Code Setup (Native Anthropic Endpoint)

```bash
export ANTHROPIC_BASE_URL="https://api.silvrai.net"
export ANTHROPIC_AUTH_TOKEN="YOUR_FREE_API_KEY"
export ANTHROPIC_MODEL="<model-id>"
claude
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
