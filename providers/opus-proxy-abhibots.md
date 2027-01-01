# Opus Proxy (AbhiBots)

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🔁 Renewable &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://opus.abhibots.com/](https://opus.abhibots.com/)
- **Free offer (EN):** Renewable free tier with 5-hour rolling limits (tested at ~300K tokens/day) across 24 Claude 5.6/5.5 and GPT models, no card
- **Бесплатно (RU):** Возобновляемый бесплатный тариф с 5-часовым скользящим окном (~300K токенов/день) на 24 модели Claude 5.6/5.5 и GPT, без карты
- **Limits & Quotas:** 5-hour rolling free quota (~300K tokens/day); 1M context window; native OpenAI /v1 and Anthropic /v1/messages
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** ✅ Yes (Claude Code ready)
- **API Base URL:** `https://opus.abhibots.com/v1`
- **Anthropic Base URL:** `https://opus.abhibots.com`
- **Verified sample models:** `claude-opus-5-6`, `claude-sonnet-5-6`, `claude-fable-5-2`, `claude-opus-5-5`, `claude-haiku-5-5`

> [!NOTE]
> **Honest caveat:** Requires linking a Telegram account on the dashboard (or via @AbhiClaude_Bot) to unlock the free quota; community relay uptime can fluctuate.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://opus.abhibots.com/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "claude-opus-5-6", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://opus.abhibots.com/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="claude-opus-5-6",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

## Claude Code Setup (Native Anthropic Endpoint)

```bash
export ANTHROPIC_BASE_URL="https://opus.abhibots.com"
export ANTHROPIC_AUTH_TOKEN="YOUR_FREE_API_KEY"
export ANTHROPIC_MODEL="claude-opus-5-6"
claude
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
