# WowRouter

**Category:** [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) &nbsp;·&nbsp; **Tier:** 🟢 Permanent &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://wowrouter.org/](https://wowrouter.org/)
- **Free offer (EN):** 244 permanent `:free` models out of 1,592 catalog models, no credit card, no daily request cap
- **Бесплатно (RU):** 244 постоянных `:free` модели из 1 592 в каталоге, без карты и без суточного потолка запросов
- **Limits & Quotas:** Up to 1,000 RPM on `:free` routes; no published daily cap
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **OpenAI Base URL:** `https://wowrouter.org/api/v1`
- **Verified sample models:** `moonshotai/kimi-k3.1-pro:free`, `deepseek/deepseek-v4.1-flash:free`, `z-ai/glm-5.3:free`, `nvidia/nemotron-3-ultra-550b-a55b:free`

> [!NOTE]
> **Honest caveat:** Community gateway — do not send private/sensitive production secrets.

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://wowrouter.org/api/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "moonshotai/kimi-k3.1-pro:free", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://wowrouter.org/api/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="moonshotai/kimi-k3.1-pro:free",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---

[← All Flagship Providers](README.md) · [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) · [🏠 Home](../README.md)
