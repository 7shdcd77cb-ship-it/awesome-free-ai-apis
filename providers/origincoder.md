# OriginCoder

**Department:** [💻 Coding Agents, AI Coworkers, CLIs & IDEs](../departments/03-coding-agents-ide/README.md) &nbsp;·&nbsp; **Tier:** 🟢 Permanent &nbsp;·&nbsp; **Sign-up:** ✉️ Email &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://origincoder.com/](https://origincoder.com/)
- **Free offer (EN):** Multi-protocol AI coding gateway built for Claude Code, Codex & Antigravity (OpenAI, native Anthropic `/v1/messages`, Gemini) offering `deepseek-v4.1-flash` at $0 input/output with no card or top-up.
- **Бесплатно (RU):** Мультипротокольный кодинг-шлюз для Claude Code, Codex и Antigravity (OpenAI, нативный Anthropic `/v1/messages`, Gemini) с бесплатным $0 доступом к `deepseek-v4.1-flash` без карты и пополнения.
- **Limits & Quotas:** $0/token on `deepseek-v4.1-flash`; dynamic fair-use rate limits published on live pricing page
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** ✅ Yes (Claude Code ready)
- **API Base URL:** `https://origincoder.com/v1`
- **Anthropic Base URL:** `https://origincoder.com`
- **Verified sample models:** `deepseek-v4.1-flash`

> [!NOTE]
> **Honest caveat:** Only `deepseek-v4.1-flash` is permanently $0; Claude/GPT/Gemini routes on the same gateway require prepaid credit.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://origincoder.com/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FREE_API_KEY" \
  -d '{"model": "deepseek-v4.1-flash", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://origincoder.com/v1", api_key="YOUR_FREE_API_KEY")
resp = client.chat.completions.create(
    model="deepseek-v4.1-flash",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

## Claude Code Setup (Native Anthropic Endpoint)

```bash
export ANTHROPIC_BASE_URL="https://origincoder.com"
export ANTHROPIC_AUTH_TOKEN="YOUR_FREE_API_KEY"
export ANTHROPIC_MODEL="deepseek-v4.1-flash"
claude
```

---
[← All Flagships](README.md) · [💻 Coding Agents, AI Coworkers, CLIs & IDEs](../departments/03-coding-agents-ide/README.md) · [🏠 Home](../README.md)
