# FLOPMesh

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🔓 Keyless &nbsp;·&nbsp; **Sign-up:** 🔓 No account &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://flopmesh.com/broker](https://flopmesh.com/broker)
- **Free offer (EN):** Anonymous zero-signup OpenAI-compatible inference across calibrated GPUs on the decentralized FLOP testnet
- **Limits & Quotas:** Mint up to 3 free keys/24h per IP via POST /v1/free/keys; 30 RPM and 4 concurrent requests per key
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **API Base URL:** `https://api.flopmesh.com/v1`

> [!NOTE]
> **Honest caveat:** Model roster fluctuates with live testnet GPU capacity (check GET /v1/models); intended for testing and development.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://api.flopmesh.com/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer free" \
  -d '{"model": "<model-id>", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.flopmesh.com/v1", api_key="free")
resp = client.chat.completions.create(
    model="<model-id>",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
