# Voyage AI

**Category:** [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) &nbsp;·&nbsp; **Tier:** 🎁 Trial &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://www.voyageai.com/](https://www.voyageai.com/)
- **Free offer (EN):** First 200,000,000 tokens free per embedding/reranker model (voyage-4 family, rerank-2.5), no card
- **Бесплатно (RU):** Первые 200 000 000 токенов бесплатно на каждую модель эмбеддингов и реранкеров (voyage-4, rerank-2.5) без карты
- **Limits & Quotas:** 200M free tokens per model (50M on some legacy/multimodal); low RPM until card added
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **OpenAI Base URL:** `https://api.voyageai.com/v1`
- **Verified sample models:** `voyage-4-large`, `voyage-code-3`, `rerank-2.5`

> [!NOTE]
> **Honest caveat:** Adding a card raises rate limits to 2,000 RPM without losing the 200M free tokens.

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://api.voyageai.com/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "voyage-4-large", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.voyageai.com/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="voyage-4-large",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---

[← All Flagship Providers](README.md) · [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) · [🏠 Home](../README.md)
