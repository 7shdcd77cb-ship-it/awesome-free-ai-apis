# Ramp Router

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🏛️ Grant &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://router.com/](https://router.com/)
- **Free offer (EN):** Enterprise/startup LLM gateway offering $500 in free model credits per company to get started, routing models at list price via OpenAI Responses API & native Anthropic `/v1/messages`.
- **Бесплатно (RU):** LLM-шлюз для стартапов и компаний: $500 бесплатных кредитов на модели на компанию при старте, роутинг по базовым ценам через OpenAI Responses API и нативный Anthropic `/v1/messages`.
- **Limits & Quotas:** $500 starter model credits per eligible company; 2% fee on BYOK routing after free promo
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** ✅ Yes (Claude Code ready)
- **API Base URL:** `https://api.router.com/v1`
- **Anthropic Base URL:** `https://api.router.com`
- **Verified sample models:** `claude-sonnet-5`, `gpt-6-astra`, `gemini-4-hydrogen`

> [!NOTE]
> **Honest caveat:** Supports OpenAI Responses API and Anthropic Messages (not legacy Chat Completions); $500 grant subject to company eligibility terms.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://api.router.com/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "claude-sonnet-5", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.router.com/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="claude-sonnet-5",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

## Claude Code Setup (Native Anthropic Endpoint)

```bash
export ANTHROPIC_BASE_URL="https://api.router.com"
export ANTHROPIC_AUTH_TOKEN="YOUR_FREE_API_KEY"
export ANTHROPIC_MODEL="claude-sonnet-5"
claude
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
