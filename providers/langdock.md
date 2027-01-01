# Langdock

**Category:** [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) &nbsp;·&nbsp; **Tier:** 🎁 Trial &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://www.langdock.com/](https://www.langdock.com/)
- **Free offer (EN):** €10 free API trial credit + 14-day workspace trial with EU-hosted Anthropic & OpenAI endpoints (incl. Claude Opus/Sonnet)
- **Бесплатно (RU):** €10 стартовых API-кредитов + 14-дневный триал с EU-эндпоинтами Anthropic и OpenAI (вкл. Claude Opus/Sonnet)
- **Limits & Quotas:** €10 one-time API balance; GDPR-compliant EU routing
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** ✅ Yes (Claude Code ready)
- **OpenAI Base URL:** `https://api.langdock.com/openai/eu/v1`
- **Anthropic Base URL:** `https://api.langdock.com/anthropic/eu`
- **Verified sample models:** `claude-opus-5-6`, `claude-sonnet-5-6`, `gpt-5`

> [!NOTE]
> **Honest caveat:** Workspace signup requires a business/custom-domain email (Gmail/public domains often rejected).

## Quickstart (OpenAI-Compatible)

### curl

```bash
curl -sS https://api.langdock.com/openai/eu/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "claude-opus-5-6", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### Python (`openai` SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.langdock.com/openai/eu/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="claude-opus-5-6",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

## Claude Code Setup (Native Anthropic Endpoint)

```bash
export ANTHROPIC_BASE_URL="https://api.langdock.com/anthropic/eu"
export ANTHROPIC_AUTH_TOKEN="YOUR_FREE_API_KEY"
export ANTHROPIC_MODEL="claude-opus-5-6"
claude
```

---

[← All Flagship Providers](README.md) · [🧠 LLM APIs & Multi-Model Gateways](../categories/01-llm-apis-and-gateways.md) · [🏠 Home](../README.md)
