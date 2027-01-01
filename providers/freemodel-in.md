# FreeModel.in

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🔁 Renewable &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://freemodel.in/pricing](https://freemodel.in/pricing)
- **Free offer (EN):** Permanent $0 Free plan with 1M tokens per 30 days covering GPT-6.2 Astra, GPT-6 Luna, Grok 4.7, Claude Haiku 5.5, GLM-5.3 Flash, and DeepSeek V4.1 Flash
- **Limits & Quotas:** 1,000,000 tokens per 30 days, 30 RPM; hard HTTP 402 stop on quota exhaustion (zero surprise charges)
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** ✅ Yes (Claude Code ready)
- **API Base URL:** `https://freemodel.in/v1`
- **Anthropic Base URL:** `https://freemodel.in`

> [!NOTE]
> **Honest caveat:** Native OpenAI Chat/Responses, Anthropic /v1/messages (Claude Code ready), and Gemini formats; model multipliers vary by tier.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://freemodel.in/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "<model-id>", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://freemodel.in/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="<model-id>",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

## Claude Code Setup (Native Anthropic Endpoint)

```bash
export ANTHROPIC_BASE_URL="https://freemodel.in"
export ANTHROPIC_AUTH_TOKEN="YOUR_FREE_API_KEY"
export ANTHROPIC_MODEL="<model-id>"
claude
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
