# TokenForge

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🎁 Trial &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://tokenforge.ai.studio/](https://tokenforge.ai.studio/)
- **Free offer (EN):** $10 introductory PAYG credit upon initial account verification across 11 frontier Claude, GPT-6, GLM-5.3, Kimi K3, and DeepSeek models, no card
- **Бесплатно (RU):** $10 стартовых PAYG-кредитов после первичной верификации на 11 флагманских моделей Claude, GPT-6, GLM-5.3, Kimi K3 и DeepSeek, без карты
- **Limits & Quotas:** $10 introductory PAYG credit (credits do not expire); native Anthropic /v1/messages and OpenAI /v1/models
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** ✅ Yes (Claude Code ready)
- **API Base URL:** `https://tokenforge.ai.studio/v1`
- **Anthropic Base URL:** `https://tokenforge.ai.studio`
- **Verified sample models:** `claude-opus-5.5`, `claude-fable-5.1`, `claude-sonnet-5.5`, `gpt-6-astra`, `gpt-6-sol`, `glm-5.3`, `deepseek-v4-pro`, `kimi-k3`, `qwen3.8-max`

> [!NOTE]
> **Honest caveat:** Requires initial account verification (including Discord/email verification flow) to release the $10 introductory credit; community-run gateway.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://tokenforge.ai.studio/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "claude-opus-5.5", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://tokenforge.ai.studio/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="claude-opus-5.5",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

## Claude Code Setup (Native Anthropic Endpoint)

```bash
export ANTHROPIC_BASE_URL="https://tokenforge.ai.studio"
export ANTHROPIC_AUTH_TOKEN="YOUR_FREE_API_KEY"
export ANTHROPIC_MODEL="claude-opus-5.5"
claude
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
