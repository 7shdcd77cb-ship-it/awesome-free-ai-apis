# Vivgrid (Open Source & Startup Sponsorship)

**Department:** [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) &nbsp;·&nbsp; **Tier:** 🏛️ Grant &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://vivgrid.com/docs/sponsorship](https://vivgrid.com/docs/sponsorship)
- **Free offer (EN):** $200/month in free API credits for 12 months ($2,400 total) + free Team plan for accepted open-source projects and startups
- **Бесплатно (RU):** $200/мес бесплатных API-кредитов на 12 месяцев (итого $2 400) + бесплатный тариф Team для одобренных OSS-проектов и стартапов
- **Limits & Quotas:** $200/mo for 12 months via Sponsorship; standard Free account is $0/mo PAYG with 5M TPM / 100 RPM
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** ✅ Yes (Claude Code ready)
- **API Base URL:** `https://api.vivgrid.com/v1`
- **Anthropic Base URL:** `https://api.vivgrid.com`
- **Verified sample models:** `claude-fable-5-2`, `claude-opus-5-5`, `gpt-6.3-astra`, `gemini-4-argon`, `deepseek-v4.1-flash-1214`, `glm-5.4`, `kimi-k3`

> [!NOTE]
> **Honest caveat:** Free $200/month credit grant requires application approval for an open-source project or startup; unapproved Free accounts are PAYG.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://api.vivgrid.com/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "claude-fable-5-2", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.vivgrid.com/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="claude-fable-5-2",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

## Claude Code Setup (Native Anthropic Endpoint)

```bash
export ANTHROPIC_BASE_URL="https://api.vivgrid.com"
export ANTHROPIC_AUTH_TOKEN="YOUR_FREE_API_KEY"
export ANTHROPIC_MODEL="claude-fable-5-2"
claude
```

---
[← All Flagships](README.md) · [🧠 LLM Inference & Multi-Model Gateways](../departments/01-llm-inference/README.md) · [🏠 Home](../README.md)
