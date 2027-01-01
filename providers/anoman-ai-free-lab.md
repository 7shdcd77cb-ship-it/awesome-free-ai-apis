# Anoman AI (Free Lab)

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🔁 Renewable &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://www.anoman.io/free-models](https://www.anoman.io/free-models)
- **Free offer (EN):** Permanent Free Lab tier with up to 2,000,000 tokens/day across 7 open-weight frontier models plus Rp 37,000 (~$2.30) Google signup credit, no card
- **Бесплатно (RU):** Постоянный тариф Free Lab: до 2 000 000 токенов/день на 7 открытых флагманских моделей + бонус Rp 37 000 (~$2.30) за вход через Google, без карты
- **Limits & Quotas:** Up to 2M tokens/day, 20 RPM, 400K TPM on Free Lab routes; includes built-in PII redaction and prompt-injection guardrails
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **API Base URL:** `https://api.anoman.io/v1`
- **Verified sample models:** `deepseek-v4-pro-260425`, `glm-5.2-260617`, `kimi-k2.7-code`, `kimi-k2.8-preview`, `minimax-m3`, `dola-seed-2.1-turbo`, `hy-mt2-pro`

> [!NOTE]
> **Honest caveat:** Requests pass through Anoman's PII/guardrail proxy; OpenAI-compatible chat endpoint only.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://api.anoman.io/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "deepseek-v4-pro-260425", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.anoman.io/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="deepseek-v4-pro-260425",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
