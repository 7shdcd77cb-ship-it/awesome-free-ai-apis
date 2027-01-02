# LLMBridge

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🎁 Trial &nbsp;·&nbsp; **Sign-up:** 🔑 OAuth &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://llmbridge.org/en](https://llmbridge.org/en)
- **Free offer (EN):** One-time 100,000,000-token welcome gift across 36 selected models (chat, vision, audio, embeddings, reranking) with one-click Google signup and zero data storage
- **Limits & Quotas:** 100M total welcome tokens expiring 150 hours after signup; 2,000,000 tokens/day allowance (resets 00:00 UTC)
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **API Base URL:** `https://llmbridge.org/v1`

> [!NOTE]
> **Honest caveat:** Welcome gift expires 150 hours (~6.25 days) after account creation; paid wallet credit required afterwards.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://llmbridge.org/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "<model-id>", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://llmbridge.org/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="<model-id>",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
