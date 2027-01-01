# unrestricted.gg

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🔁 Renewable &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://unrestricted.gg/](https://unrestricted.gg/)
- **Free offer (EN):** Permanent $0/month Free plan with 3,500 credits/day (up to 10,000 credits/month) usable on any model plus 5h/month cloud computer, no card
- **Бесплатно (RU):** Постоянный бесплатный тариф $0/мес: 3 500 кредитов в день (до 10 000/мес) на любые модели + 5 ч/мес облачного компьютера, без карты
- **Limits & Quotas:** 3,500 credits/day, 10,000 credits/month cap; open signup with OpenAI Chat/Responses and native Anthropic /v1/messages
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** ✅ Yes (Claude Code ready)
- **API Base URL:** `https://unrestricted.gg/v1`
- **Anthropic Base URL:** `https://unrestricted.gg`
- **Verified sample models:** `gpt-6.3`

> [!NOTE]
> **Honest caveat:** Monthly free usage is capped at 10,000 credits despite the 3,500/day allowance; Claude Code and Codex CLI supported directly.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://unrestricted.gg/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "gpt-6.3", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://unrestricted.gg/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="gpt-6.3",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

## Claude Code Setup (Native Anthropic Endpoint)

```bash
export ANTHROPIC_BASE_URL="https://unrestricted.gg"
export ANTHROPIC_AUTH_TOKEN="YOUR_FREE_API_KEY"
export ANTHROPIC_MODEL="gpt-6.3"
claude
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
