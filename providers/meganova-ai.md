# MegaNova AI

**Category:** [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) &nbsp;·&nbsp; **Tier:** 🔁 Renewable &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://meganova.ai/](https://meganova.ai/)
- **Free offer (EN):** 10+ free open-weight models on Tier 1 free account (no card)
- **Бесплатно (RU):** 10+ бесплатных open-weight моделей на бесплатном Tier 1 без карты
- **Limits & Quotas:** 20–200 RPM, 50–500 free req/day depending on model
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **OpenAI Base URL:** `https://api.meganova.ai/v1`
- **Verified sample models:** `deepseek-v4.1-flash`, `qwen3`, `llama-3.3-70b`

> [!NOTE]
> **Honest caveat:** Free quota varies per model.

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://api.meganova.ai/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "deepseek-v4.1-flash", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.meganova.ai/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="deepseek-v4.1-flash",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---

[← All Flagship Providers](README.md) · [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) · [🏠 Home](../README.md)
