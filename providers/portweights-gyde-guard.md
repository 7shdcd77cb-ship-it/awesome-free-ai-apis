# Portweights Gyde Guard

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🔁 Renewable &nbsp;·&nbsp; **Sign-up:** 🔑 OAuth &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://portweights.com/guard](https://portweights.com/guard)
- **Free offer (EN):** Free forever OpenAI-compatible AI guardrails API (jailbreaks, prompt injection, safety checks) with Google or GitHub sign-in and no card
- **Limits & Quotas:** 10,000 guardrail checks/day, 20 requests/minute, ~750,000 output tokens/day per key (1 key per account)
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **API Base URL:** `https://api.portweights.com/v1`

> [!NOTE]
> **Honest caveat:** One free API key per account; also supports chat MCP integration and LoRA adapter hosting.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://api.portweights.com/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "<model-id>", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.portweights.com/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="<model-id>",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
