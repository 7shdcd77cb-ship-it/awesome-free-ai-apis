# System Duo (vLLM Semantic Router)

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🟢 Permanent &nbsp;·&nbsp; **Sign-up:** 🔓 No account &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://app.vllm-sr.ai/](https://app.vllm-sr.ai/)
- **Free offer (EN):** Free one-click API key (no account, no card) for vLLM Semantic Router auto-routing (vllm-sr/auto) and Mobius-1 Flash on AMD Instinct
- **Limits & Quotas:** 20 RPM, 60K TPM, 756K RPD (research/developer use)
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **API Base URL:** `https://app.vllm-sr.ai/v1`

> [!NOTE]
> **Honest caveat:** Intended for research/dev workloads; System One decision endpoints use /v1/systemone or /v1/decisions.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://app.vllm-sr.ai/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer free" \
  -d '{"model": "<model-id>", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://app.vllm-sr.ai/v1", api_key="free")
resp = client.chat.completions.create(
    model="<model-id>",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
