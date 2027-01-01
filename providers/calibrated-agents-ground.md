# Calibrated Agents (Ground)

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🔁 Renewable &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://calibratedagents.com/api/](https://calibratedagents.com/api/)
- **Free offer (EN):** Free daily RAG hallucination detection API returning calibrated scores, sentence/claim contradiction reasons, source passages, and fixes, no card
- **Limits & Quotas:** 1,000,000 tokens checked/day per organization (resets 00:00 UTC, shared by API & Playground); <1s latency; 3 keyless web checks/day
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **API Base URL:** `https://api.calibratedagents.com/v1`

> [!NOTE]
> **Honest caveat:** REST endpoint POST /v1/ground/basic (OpenAPI 3.1); also supports 2-minute custom calibration on ~200 labeled examples.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://api.calibratedagents.com/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "<model-id>", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.calibratedagents.com/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="<model-id>",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
