# Meldport

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🔁 Renewable &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://meldport.com/free-models](https://meldport.com/free-models)
- **Free offer (EN):** Permanent 3,000,000 free tokens/month shared across eligible :free models (gpt-5.6-luna:free, gpt-6-luna:free, deepseek-v4.1-flash-1017:free, mistral-medium-3.5:free)
- **Limits & Quotas:** 3M combined input+output tokens/account/month; resets 1st of each calendar month at 00:00 UTC (no rollover)
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **API Base URL:** `https://api.meldport.com/v1`

> [!NOTE]
> **Honest caveat:** 3M pool is shared across all keys and free models on the account; use explicit :free model IDs.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://api.meldport.com/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "<model-id>", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.meldport.com/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="<model-id>",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
