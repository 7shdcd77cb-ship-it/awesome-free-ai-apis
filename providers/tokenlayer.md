# TokenLayer

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🎁 Trial &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://tokenlayer.net/](https://tokenlayer.net/)
- **Free offer (EN):** $5 free starter credits on instant signup (no credit card, no email verification required) for Claude and GPT models
- **Бесплатно (RU):** $5 бесплатных стартовых кредитов при быстрой регистрации (без карты и без подтверждения почты) на модели Claude и GPT
- **Limits & Quotas:** $5 one-time starter balance across 11 frontier routes; OpenAI /v1 and native Anthropic /v1/messages
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** ✅ Yes (Claude Code ready)
- **API Base URL:** `https://api.tokenlayer.net/v1`
- **Anthropic Base URL:** `https://api.tokenlayer.net`
- **Verified sample models:** `gpt-6-astra`, `claude-fable-5-1`, `claude-opus-4-8`, `gpt-5.6-sol`, `gpt-5.6-terra`, `gpt-5.6-luna`

> [!NOTE]
> **Honest caveat:** One-time $5 starter balance; compact 11-model catalog on NewAPI backend.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://api.tokenlayer.net/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "gpt-6-astra", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.tokenlayer.net/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="gpt-6-astra",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

## Claude Code Setup (Native Anthropic Endpoint)

```bash
export ANTHROPIC_BASE_URL="https://api.tokenlayer.net"
export ANTHROPIC_AUTH_TOKEN="YOUR_FREE_API_KEY"
export ANTHROPIC_MODEL="gpt-6-astra"
claude
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
