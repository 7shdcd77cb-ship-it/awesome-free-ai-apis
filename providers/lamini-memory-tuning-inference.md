# Lamini Memory Tuning & Inference

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🎁 Trial &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://docs.lamini.ai/](https://docs.lamini.ai/)
- **Free offer (EN):** $300 in free developer credits for Memory Tuning (Mixture-of-Memory-Experts / LoRA fine-tuning), Memory RAG, and mini-LLM inference
- **Limits & Quotas:** $300 introductory credit balance for fine-tuning and inference workloads via Python SDK and REST API
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **API Base URL:** `https://api.lamini.ai/v1`

> [!NOTE]
> **Honest caveat:** One-time developer trial credits; specialized for domain-tuned small/mini LLMs and factual Memory RAG.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://api.lamini.ai/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "<model-id>", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.lamini.ai/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="<model-id>",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
