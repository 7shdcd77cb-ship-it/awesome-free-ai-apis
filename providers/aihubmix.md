# AIHubMix

**Category:** [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) &nbsp;·&nbsp; **Tier:** 🔁 Renewable &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://aihubmix.com/](https://aihubmix.com/)
- **Free offer (EN):** 8+ `-free` model routes (no card) with OpenAI & Anthropic API compatibility
- **Бесплатно (RU):** 8+ бесплатных `-free` моделей без карты с поддержкой OpenAI и Anthropic API
- **Limits & Quotas:** 5 RPM, 100 req/day and 1M tokens/day across `-free` routes
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** ✅ Yes (Claude Code ready)
- **OpenAI Base URL:** `https://aihubmix.com/v1`
- **Anthropic Base URL:** `https://aihubmix.com`
- **Verified sample models:** `glm-4.7-flash-free`, `qwen3-free`, `deepseek-free`

> [!NOTE]
> **Honest caveat:** Paid frontier models require balance; stick to `-free` suffixes for $0 usage.

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://aihubmix.com/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "glm-4.7-flash-free", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://aihubmix.com/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="glm-4.7-flash-free",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

## Claude Code Setup (Native Anthropic Endpoint)

```bash
export ANTHROPIC_BASE_URL="https://aihubmix.com"
export ANTHROPIC_AUTH_TOKEN="YOUR_FREE_API_KEY"
export ANTHROPIC_MODEL="glm-4.7-flash-free"
claude
```

---

[← All Flagship Providers](README.md) · [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) · [🏠 Home](../README.md)
