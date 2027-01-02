# One AI API Key

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🔁 Renewable &nbsp;·&nbsp; **Sign-up:** 🔑 OAuth &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://oneaiapikey.com/models/free](https://oneaiapikey.com/models/free)
- **Free offer (EN):** $10 one-time signup credit plus 19 `:free` model IDs sharing 100 API requests/day and 5M tokens/day (resets 00:00 UTC), Google OAuth / email signup, no credit card.
- **Бесплатно (RU):** $10 стартового бонуса при регистрации плюс 19 бесплатных `:free` моделей с общей квотой 100 API-запросов и 5 млн токенов/день (сброс в 00:00 UTC), вход через Google или email без карты.
- **Limits & Quotas:** 100 API req/day & 5M tokens/day across 19 `:free` models (resets 00:00 UTC) + $10 signup credit
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** ✅ Yes (Claude Code ready)
- **API Base URL:** `https://api.oneaiapikey.com/v1`
- **Anthropic Base URL:** `https://api.oneaiapikey.com`
- **Verified sample models:** `deepseek-v4.1-flash-1214:free`, `gpt-6-luna:free`, `nemotron-3-ultra-550b-a55b-3:free`, `glm-5.3-flash-uncensored:free`, `agnes-3.0-flash:free`, `nemotron-3-5-lightning-1:free`

> [!NOTE]
> **Honest caveat:** Third-party NewAPI reseller gateway; `:free` model roster is promotional and subject to rotation.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://api.oneaiapikey.com/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "deepseek-v4.1-flash-1214:free", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.oneaiapikey.com/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="deepseek-v4.1-flash-1214:free",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

## Claude Code Setup (Native Anthropic Endpoint)

```bash
export ANTHROPIC_BASE_URL="https://api.oneaiapikey.com"
export ANTHROPIC_AUTH_TOKEN="YOUR_FREE_API_KEY"
export ANTHROPIC_MODEL="deepseek-v4.1-flash-1214:free"
claude
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
