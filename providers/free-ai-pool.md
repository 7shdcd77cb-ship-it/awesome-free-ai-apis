# Free AI Pool

**Category:** [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) &nbsp;·&nbsp; **Tier:** 🔁 Renewable &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://freeaipool.xyz/free-ai-api](https://freeaipool.xyz/free-ai-api)
- **Free offer (EN):** 100M free DeepSeek tokens/month, no credit card; speaks OpenAI, Anthropic `/v1/messages`, and Responses API
- **Бесплатно (RU):** 100M бесплатных токенов DeepSeek в месяц без карты; поддержка OpenAI, Anthropic `/v1/messages` и Responses API
- **Limits & Quotas:** 100M tokens/month, 128K context window
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** ✅ Yes (Claude Code ready)
- **OpenAI Base URL:** `https://freeaipool.xyz/v1`
- **Anthropic Base URL:** `https://freeaipool.xyz`
- **Verified sample models:** `deepseek-chat`, `deepseek-reasoner`

> [!NOTE]
> **Honest caveat:** Focused on DeepSeek endpoints; works natively with Claude Code via Anthropic base URL.

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://freeaipool.xyz/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "deepseek-chat", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://freeaipool.xyz/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="deepseek-chat",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

## Claude Code Setup (Native Anthropic Endpoint)

```bash
export ANTHROPIC_BASE_URL="https://freeaipool.xyz"
export ANTHROPIC_AUTH_TOKEN="YOUR_FREE_API_KEY"
export ANTHROPIC_MODEL="deepseek-chat"
claude
```

---

[← All Flagship Providers](README.md) · [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) · [🏠 Home](../README.md)
