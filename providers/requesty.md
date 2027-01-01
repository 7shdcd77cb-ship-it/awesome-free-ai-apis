# Requesty

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🔁 Renewable &nbsp;·&nbsp; **Sign-up:** 🔑 OAuth &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://www.requesty.ai/](https://www.requesty.ai/)
- **Free offer (EN):** 8+ free routed models with built-in caching, analytics, and fallback (no card)
- **Бесплатно (RU):** 8+ бесплатных моделей через роутер с кешированием, аналитикой и фолбэком (без карты)
- **Limits & Quotas:** 20 RPM, 200 req/day on free orgs
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **API Base URL:** `https://router.requesty.ai/v1`
- **Verified sample models:** `open-free-models`

> [!NOTE]
> **Honest caveat:** Daily cap applies across all free models combined.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://router.requesty.ai/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "open-free-models", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://router.requesty.ai/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="open-free-models",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
