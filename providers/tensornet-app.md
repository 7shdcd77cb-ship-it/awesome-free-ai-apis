# TensorNet App

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🔓 Keyless &nbsp;·&nbsp; **Sign-up:** 🔓 No account &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://api.tensornet.app/](https://api.tensornet.app/)
- **Free offer (EN):** Keyless free Qwen3 14B OpenAI-compatible inference API with no signup, no key, and no card
- **Limits & Quotas:** 6 RPM, 2 concurrent requests, 200 requests/day per user (3,000/day shared global pool; resets 00:00 UTC)
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **API Base URL:** `https://api.tensornet.app/v1`

> [!NOTE]
> **Honest caveat:** Single model (qwen/qwen3-14b) backed by a shared 3,000/day community pool; pass any placeholder string as Bearer key.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://api.tensornet.app/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer free" \
  -d '{"model": "<model-id>", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.tensornet.app/v1", api_key="free")
resp = client.chat.completions.create(
    model="<model-id>",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
