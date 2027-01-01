# Vercel AI Gateway

**Category:** [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) &nbsp;·&nbsp; **Tier:** 🔁 Renewable &nbsp;·&nbsp; **Sign-up:** 🔑 OAuth &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://vercel.com/ai-gateway](https://vercel.com/ai-gateway)
- **Free offer (EN):** $5/month recurring free AI Gateway credits across OpenAI, Anthropic, Google, xAI, and open models
- **Бесплатно (RU):** $5/месяц обновляемых кредитов AI Gateway на модели OpenAI, Anthropic, Google, xAI и open-source
- **Limits & Quotas:** $5/month recurring credit on Hobby plan (stops once you buy paid AI Gateway credits)
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **OpenAI Base URL:** `https://ai-gateway.vercel.sh/v1`
- **Verified sample models:** `anthropic/claude-sonnet`, `openai/gpt-5`, `google/gemini-flash`

> [!NOTE]
> **Honest caveat:** Lower free-tier RPM than paid accounts.

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://ai-gateway.vercel.sh/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "anthropic/claude-sonnet", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://ai-gateway.vercel.sh/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="anthropic/claude-sonnet",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---

[← All Flagship Providers](README.md) · [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) · [🏠 Home](../README.md)
