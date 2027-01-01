# Selora

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🎁 Trial &nbsp;·&nbsp; **Sign-up:** ✈️ Telegram &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://selora.lol/](https://selora.lol/)
- **Free offer (EN):** 14-day Nova free trial with rolling credits refilling every 4 hours (tested at $5/4h, $30/week) across 12 frontier models, no credit card
- **Бесплатно (RU):** 14-дневный бесплатный триал Nova с обновляемыми каждые 4 часа кредитами (проверено $5/4ч, $30/нед) на 12 флагманских моделей, без карты
- **Limits & Quotas:** 25 RPM, 2 concurrent streams, up to 3 API keys; rolling 4-hour credit refills during 14-day Nova trial
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** ✅ Yes (Claude Code ready)
- **API Base URL:** `https://api.selora.lol/v1`
- **Anthropic Base URL:** `https://api.selora.lol`
- **Verified sample models:** `deepseek-v4-pro`, `gpt-6-astra`, `gpt-6.1-sol`, `kimi-k3.1-pro`, `glm-5.3`, `glm-5.3-flash`, `hy4`

> [!NOTE]
> **Honest caveat:** Requires Telegram sign-in and channel verification to activate Nova trial; 12 of 16 catalog models are trial_available (gpt-6.3-astra and glm-5.4 require paid plan).

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://api.selora.lol/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "deepseek-v4-pro", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.selora.lol/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="deepseek-v4-pro",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

## Claude Code Setup (Native Anthropic Endpoint)

```bash
export ANTHROPIC_BASE_URL="https://api.selora.lol"
export ANTHROPIC_AUTH_TOKEN="YOUR_FREE_API_KEY"
export ANTHROPIC_MODEL="deepseek-v4-pro"
claude
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
