# Fikra API (Kenya)

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🔁 Renewable &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://fikraapi.co.ke/free-llm-api](https://fikraapi.co.ke/free-llm-api)
- **Free offer (EN):** East African developer LLM platform offering permanently free DeepSeek V4.1 Flash (model ID: deepseek-v4.1-flash-free) with 2M tokens/day and no card
- **Limits & Quotas:** 200 requests/day and 2,000,000 tokens/day (resets 00:00 UTC); shared daily pool applies
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** ✅ Yes (Claude Code ready)
- **API Base URL:** `https://api.fikraapi.co.ke/v1`
- **Anthropic Base URL:** `https://api.fikraapi.co.ke`

> [!NOTE]
> **Honest caveat:** Only deepseek-v4.1-flash-free is free (all other catalog models are paid); shared daily pool pauses free usage until UTC reset if exhausted.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://api.fikraapi.co.ke/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "<model-id>", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.fikraapi.co.ke/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="<model-id>",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

## Claude Code Setup (Native Anthropic Endpoint)

```bash
export ANTHROPIC_BASE_URL="https://api.fikraapi.co.ke"
export ANTHROPIC_AUTH_TOKEN="YOUR_FREE_API_KEY"
export ANTHROPIC_MODEL="<model-id>"
claude
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
