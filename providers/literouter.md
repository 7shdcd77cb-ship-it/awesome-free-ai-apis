# LiteRouter

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🔁 Renewable &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://literouter.com/](https://literouter.com/)
- **Free offer (EN):** Permanent $0 Basic plan with unlimited daily requests across 63 zero-cost :free models plus 50 renewing daily premium credits, no card
- **Бесплатно (RU):** Постоянный тариф Basic $0: безлимитные дневные запросы к 63 бесплатным :free моделям + 50 обновляемых ежедневных премиум-кредитов, без карты
- **Limits & Quotas:** 1 concurrent free request with 7s cooldown; 50 daily premium credits (1 concurrent, 7s cooldown); 427+ models total
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** ✅ Yes (Claude Code ready)
- **API Base URL:** `https://api.literouter.com/v1`
- **Anthropic Base URL:** `https://api.literouter.com`
- **Verified sample models:** `deepseek-v4.1-flash-1214:free`, `deepseek-v4-pro-0813:free`, `glm-5.4:free`, `kimi-k3.2-flash:free`, `qwen4-35b-a3b:free`, `minimax-m3.1-flash:free`, `mistral-large-3:free`

> [!NOTE]
> **Honest caveat:** Free tier enforces 1 concurrent request and a 7-second cooldown between calls; :payg routes require prepaid credits.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://api.literouter.com/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "deepseek-v4.1-flash-1214:free", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.literouter.com/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="deepseek-v4.1-flash-1214:free",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

## Claude Code Setup (Native Anthropic Endpoint)

```bash
export ANTHROPIC_BASE_URL="https://api.literouter.com"
export ANTHROPIC_AUTH_TOKEN="YOUR_FREE_API_KEY"
export ANTHROPIC_MODEL="deepseek-v4.1-flash-1214:free"
claude
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
