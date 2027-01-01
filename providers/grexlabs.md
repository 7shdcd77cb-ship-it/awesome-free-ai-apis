# GrexLabs

**Category:** [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) &nbsp;·&nbsp; **Tier:** 🟢 Permanent &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://www.grexlabs.in/](https://www.grexlabs.in/)
- **Free offer (EN):** 30 free-marked `:free` routes out of 304 models + $5 bonus on email verification, no card
- **Бесплатно (RU):** 30 бесплатных `:free` маршрутов из 304 моделей + $5 после верификации почты, без карты
- **Limits & Quotas:** Free `sk-gl-` key unlocked on signup; `auto:free` smart router included
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **OpenAI Base URL:** `https://api.grexlabs.in/v1`
- **Verified sample models:** `auto:free`, `deepseek/deepseek-v4:free`, `moonshotai/kimi-k4:free`, `zhipu/glm-5.3:free`

> [!NOTE]
> **Honest caveat:** Datacenter IPs may hit Cloudflare 403 on keyless calls — grab a free `sk-gl-` API key or call from residential IP.

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://api.grexlabs.in/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "auto:free", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.grexlabs.in/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="auto:free",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---

[← All Flagship Providers](README.md) · [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) · [🏠 Home](../README.md)
