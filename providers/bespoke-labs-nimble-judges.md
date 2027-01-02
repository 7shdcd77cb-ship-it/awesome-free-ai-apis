# Bespoke Labs Nimble & Judges

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🎁 Trial &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://docs.bespokelabs.ai/nimble/pricing.md](https://docs.bespokelabs.ai/nimble/pricing.md)
- **Free offer (EN):** $1 free credit on email verification (25,000,000 input tokens at $0.04/M input, $0 output tokens) for Nimble classification/routing/moderation & rubric Judges
- **Limits & Quotas:** $1 per verified email (+$1 per teammate joining org + referral credits); shared context billed once per multi-question request
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **API Base URL:** `https://api.bespokelabs.ai/v1/systemone`

> [!NOTE]
> **Honest caveat:** Uses SystemOne typed-decision JSON endpoint (and TypeSafe Python SDK) rather than OpenAI chat completions.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://api.bespokelabs.ai/v1/systemone/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "<model-id>", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.bespokelabs.ai/v1/systemone", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="<model-id>",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
