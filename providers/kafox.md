# Kafox

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🔁 Renewable &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://kafox.dev/](https://kafox.dev/)
- **Free offer (EN):** 5,000,000 free tokens/day across free models with no credit card required, supporting both OpenAI and native Anthropic /v1/messages
- **Limits & Quotas:** 5M free tokens/day on free-tier models (resets daily); pay-as-you-go in BRL/Pix optional for paid models
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** ✅ Yes (Claude Code ready)
- **API Base URL:** `https://api.kafox.dev/v1`
- **Anthropic Base URL:** `https://api.kafox.dev`

> [!NOTE]
> **Honest caveat:** Primary UI/docs are in Portuguese (English docs available at /docs); 5M daily quota applies specifically to free-tier models.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://api.kafox.dev/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "<model-id>", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.kafox.dev/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="<model-id>",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

## Claude Code Setup (Native Anthropic Endpoint)

```bash
export ANTHROPIC_BASE_URL="https://api.kafox.dev"
export ANTHROPIC_AUTH_TOKEN="YOUR_FREE_API_KEY"
export ANTHROPIC_MODEL="<model-id>"
claude
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
