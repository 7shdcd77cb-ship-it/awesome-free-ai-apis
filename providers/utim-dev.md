# UTIM.DEV

**Category:** [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) &nbsp;·&nbsp; **Tier:** 🟢 Permanent &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://utim.dev/](https://utim.dev/)
- **Free offer (EN):** 25+ free open & frontier proxy models on an OpenAI-compatible developer gateway, no card
- **Бесплатно (RU):** 25+ бесплатных открытых моделей на OpenAI-совместимом шлюзе, без карты
- **Limits & Quotas:** Fair-use RPM/RPD per free key; check `/v1/models` for live lineup
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **OpenAI Base URL:** `https://api.utim.dev/v1`
- **Verified sample models:** `deepseek-v4.1-flash`, `qwen3-coder`, `glm-5.3-flash`

> [!NOTE]
> **Honest caveat:** Model list updates frequently; auto-fetch `/v1/models`.

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://api.utim.dev/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "deepseek-v4.1-flash", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.utim.dev/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="deepseek-v4.1-flash",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---

[← All Flagship Providers](README.md) · [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) · [🏠 Home](../README.md)
