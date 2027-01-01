# Cohere

**Category:** [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) &nbsp;·&nbsp; **Tier:** 🟢 Permanent &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://dashboard.cohere.com/](https://dashboard.cohere.com/)
- **Free offer (EN):** Permanent free Trial API key (no card): Command A/R+, Embed v4, and industry-leading Rerank 3.5
- **Бесплатно (RU):** Вечный бесплатный Trial-ключ без карты: Command A/R+, Embed v4 и топовый Rerank 3.5 для RAG
- **Limits & Quotas:** 20 RPM, 1,000 API calls/month
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **OpenAI Base URL:** `https://api.cohere.ai/compatibility/v1`
- **Verified sample models:** `command-a-03-2025`, `embed-v4.0`, `rerank-v3.5`

> [!NOTE]
> **Honest caveat:** Trial keys are non-commercial only.

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://api.cohere.ai/compatibility/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "command-a-03-2025", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.cohere.ai/compatibility/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="command-a-03-2025",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---

[← All Flagship Providers](README.md) · [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) · [🏠 Home](../README.md)
