# UnoRouter

**Category:** [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) &nbsp;·&nbsp; **Tier:** 🟢 Permanent &nbsp;·&nbsp; **Sign-up:** 🔑 OAuth &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://unorouter.com/](https://unorouter.com/)
- **Free offer (EN):** 128 `:free` models out of 261 (OpenAI + Anthropic + Gemini wire formats), GitHub/Discord/Email signup, no card
- **Бесплатно (RU):** 128 `:free` моделей из 261 (OpenAI + Anthropic + Gemini API), вход через GitHub/Discord/почту без карты
- **Limits & Quotas:** ~1 RPM per free model; multi-protocol support
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** ✅ Yes (Claude Code ready)
- **OpenAI Base URL:** `https://unorouter.com/v1`
- **Anthropic Base URL:** `https://unorouter.com`
- **Verified sample models:** `claude-haiku-5-5:free[1m]`, `gpt-6:free`, `deepseek-v4.1-flash-1214:free`, `gemini-3.6-flash:free`

> [!NOTE]
> **Honest caveat:** Strict per-model RPM (~1 RPM) on `:free` routes; pair with failover router.

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://unorouter.com/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "claude-haiku-5-5:free[1m]", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://unorouter.com/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="claude-haiku-5-5:free[1m]",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

## Claude Code Setup (Native Anthropic Endpoint)

```bash
export ANTHROPIC_BASE_URL="https://unorouter.com"
export ANTHROPIC_AUTH_TOKEN="YOUR_FREE_API_KEY"
export ANTHROPIC_MODEL="claude-haiku-5-5:free[1m]"
claude
```

---

[← All Flagship Providers](README.md) · [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) · [🏠 Home](../README.md)
