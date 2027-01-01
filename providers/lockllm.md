# LockLLM

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🟢 Permanent &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://www.lockllm.com/pricing](https://www.lockllm.com/pricing)
- **Free offer (EN):** Unlimited safe prompt scanning is ALWAYS FREE (only $0.0001 per detected threat) plus free starter credits, BYOK proxy, PII stripping & free TOON compression
- **Limits & Quotas:** Unlimited free scans on clean/safe prompts; free starter credits cover initial threat flags; prompts never stored or trained on
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **API Base URL:** `https://api.lockllm.com/v1`

> [!NOTE]
> **Honest caveat:** Usage charges ($0.0001/flag) apply only when threats/policy violations are detected after free starter credits run out.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://api.lockllm.com/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "<model-id>", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.lockllm.com/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="<model-id>",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
