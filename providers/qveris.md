# QVeris

**Category:** [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) &nbsp;·&nbsp; **Tier:** 🔁 Renewable &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://qveris.ai/](https://qveris.ai/)
- **Free offer (EN):** 1,000 free monthly credits (no card) for multi-model LLM gateway + agent tool discovery
- **Бесплатно (RU):** 1 000 бесплатных кредитов/месяц без карты на мультимодельный LLM-шлюз и каталог инструментов агентов
- **Limits & Quotas:** 1,000 credits/month recurring
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **OpenAI Base URL:** `https://api.qveris.ai/v1`
- **Verified sample models:** `claude-sonnet-5-6`, `gpt-5`, `gemini-flash`

> [!NOTE]
> **Honest caveat:** Credit burn scales with model pricing tier.

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://api.qveris.ai/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "claude-sonnet-5-6", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.qveris.ai/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="claude-sonnet-5-6",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---

[← All Flagship Providers](README.md) · [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) · [🏠 Home](../README.md)
