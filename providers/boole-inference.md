# Boole Inference

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🎁 Trial &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://docs.booleinference.com/concepts/pricing](https://docs.booleinference.com/concepts/pricing)
- **Free offer (EN):** $20 in automatic free signup credits for nightly-compiled open-weight LLM inference (from $0.08/MTok), no card required
- **Limits & Quotas:** $20 one-time credit (~1M tokens on Llama 3.3 70B or up to 250M tokens on cheapest models); no subscription or minimum spend
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **API Base URL:** `https://api.boole.dev/v1`

> [!NOTE]
> **Honest caveat:** One-time signup credits; add a payment method only after the $20 balance is exhausted.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://api.boole.dev/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "<model-id>", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.boole.dev/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="<model-id>",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
