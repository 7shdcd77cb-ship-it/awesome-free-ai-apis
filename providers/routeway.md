# Routeway

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🟢 Permanent &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://routeway.ai/](https://routeway.ai/)
- **Free offer (EN):** Permanent `:free` model routing tier (no card)
- **Бесплатно (RU):** Постоянный бесплатный тариф с `:free` моделями без карты
- **Limits & Quotas:** 5 RPM, 200 req/day on `:free` models
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **API Base URL:** `https://api.routeway.ai/v1`
- **Verified sample models:** `open-free-models`

> [!NOTE]
> **Honest caveat:** 5 RPM cap.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://api.routeway.ai/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "open-free-models", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.routeway.ai/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="open-free-models",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
