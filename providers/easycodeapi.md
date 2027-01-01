# EasyCodeAPI

**Category:** [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) &nbsp;·&nbsp; **Tier:** 🎁 Trial &nbsp;·&nbsp; **Sign-up:** ✈️ Telegram &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://easycodeapi.ru/](https://easycodeapi.ru/)
- **Free offer (EN):** Russian-friendly OpenAI + Anthropic-compatible gateway with starter trial credits (no card)
- **Бесплатно (RU):** Русскоязычный OpenAI + Anthropic-совместимый шлюз со стартовым тестовым балансом без карты
- **Limits & Quotas:** Starter trial balance after Telegram account link
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** ✅ Yes (Claude Code ready)
- **OpenAI Base URL:** `https://easycodeapi.ru/v1`
- **Anthropic Base URL:** `https://easycodeapi.ru`
- **Verified sample models:** `claude-opus-5-6`, `claude-sonnet-5-6`, `gpt-5`

> [!NOTE]
> **Honest caveat:** Requires linking Telegram + subscribing to their official channel to claim trial.

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://easycodeapi.ru/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "claude-opus-5-6", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://easycodeapi.ru/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="claude-opus-5-6",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

## Claude Code Setup (Native Anthropic Endpoint)

```bash
export ANTHROPIC_BASE_URL="https://easycodeapi.ru"
export ANTHROPIC_AUTH_TOKEN="YOUR_FREE_API_KEY"
export ANTHROPIC_MODEL="claude-opus-5-6"
claude
```

---

[← All Flagship Providers](README.md) · [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) · [🏠 Home](../README.md)
