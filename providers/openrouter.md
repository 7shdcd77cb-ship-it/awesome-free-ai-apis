# OpenRouter

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🔁 Renewable &nbsp;·&nbsp; **Sign-up:** 🔑 OAuth &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://openrouter.ai/](https://openrouter.ai/)
- **Free offer (EN):** 15+ curated `:free` models behind one OpenAI + Anthropic-compatible key, no credit card
- **Бесплатно (RU):** 15+ проверенных `:free` моделей за одним ключом (OpenAI + Anthropic API), без карты
- **Limits & Quotas:** 20 RPM, 50 req/day on $0 accounts (jumps to 1,000 req/day after a one-time $10 deposit)
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** ✅ Yes (Claude Code ready)
- **API Base URL:** `https://openrouter.ai/api/v1`
- **Anthropic Base URL:** `https://openrouter.ai/api`
- **Verified sample models:** `openrouter/free`, `google/gemma-4-31b-it:free`, `nvidia/nemotron-3-super:free`

> [!NOTE]
> **Honest caveat:** Free routes may log prompts unless ZDR-only upstream is selected.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://openrouter.ai/api/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "openrouter/free", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="openrouter/free",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

## Claude Code Setup (Native Anthropic Endpoint)

```bash
export ANTHROPIC_BASE_URL="https://openrouter.ai/api"
export ANTHROPIC_AUTH_TOKEN="YOUR_FREE_API_KEY"
export ANTHROPIC_MODEL="openrouter/free"
claude
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
