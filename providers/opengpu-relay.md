# OpenGPU Relay

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🎁 Trial &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://opengpu.network/](https://opengpu.network/)
- **Free offer (EN):** $10 free credit to start across 80+ frontier and open-weight models via one OpenAI-compatible Relay API key
- **Бесплатно (RU):** $10 бесплатных стартовых кредитов на 80+ флагманских и открытых моделей через единый OpenAI-совместимый Relay API
- **Limits & Quotas:** $10 starter credit; $0 monthly fee, $0 minimum spend; 100+ live models on relaygpu.com/explore
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **API Base URL:** `https://relaygpu.com/v2/openai/v1`
- **Verified sample models:** `claude-fable-5-2`, `claude-haiku-5-5`, `GPT-6.3`, `DeepSeek-V4.1-Flash`, `DeepSeek-V4-Pro`, `Qwen4-Max`, `MiniMax-M4`

> [!NOTE]
> **Honest caveat:** OpenAI-compatible surface only (POST /v2/openai/v1/chat/completions; /v1/messages returns 404); prepaid top-ups via Stripe after starter credit.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://relaygpu.com/v2/openai/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "claude-fable-5-2", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://relaygpu.com/v2/openai/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="claude-fable-5-2",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
