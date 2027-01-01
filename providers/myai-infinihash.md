# MyAI

**Department:** [🎨 Multimodal Media (Audio, Image, Video & 3D)](../departments/04-multimodal-media/README.md) &nbsp;·&nbsp; **Tier:** 🎁 Trial &nbsp;·&nbsp; **Sign-up:** 🔓 No account &nbsp;·&nbsp; **Last verified:** `2027-01-01`

## Overview

- **Official URL:** [https://myaitoken.io/](https://myaitoken.io/)
- **Free offer (EN):** $5.00 free non-expiring credit auto-issued via keyless POST /v1/keys/auto-issue (no card, no signup) — ~50 hours of Whisper STT at $0.10/hr
- **Бесплатно (RU):** $5.00 free non-expiring credit auto-issued via keyless POST /v1/keys/auto-issue (no card, no signup) — ~50 hours of Whisper STT at $0.10/hr
- **Limits & Quotas:** Long-audio Whisper STT up to 4 hrs/file with speaker diarization & SRT/VTT/TXT/JSON outputs ($0.10/hr, $0.01 min), plus flat-rate OpenAI-compatible LLM inference; failed jobs $0 · REST / OpenAI-Compatible / MCP
- **Credit card required:** No
- **OpenAI-compatible API:** ✅ Yes
- **Native Anthropic API:** —
- **API Base URL:** `https://api.myaitoken.io/v1`
- **Verified sample models:** `whisper`

> [!NOTE]
> **Honest caveat:** Limited to 1 trial key/day per IP ($0.76 eval credit on subsequent keys); runs on a founder/community GPU fleet (check live nodes at GET /v1/status). Verified live Jan 2027.

## Quickstart (OpenAI-Compatible)

```bash
curl -sS https://api.myaitoken.io/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer free" \
  -d '{"model": "whisper", "messages": [{"role": "user", "content": "Hello!"}]}'
```

```python
from openai import OpenAI

client = OpenAI(base_url="https://api.myaitoken.io/v1", api_key="free")
resp = client.chat.completions.create(
    model="whisper",
    messages=[{"role": "user", "content": "Hello!"}],
)
print(resp.choices[0].message.content)
```

---
[← All Flagships](README.md) · [🎨 Multimodal Media (Audio, Image, Video & 3D)](../departments/04-multimodal-media/README.md) · [🏠 Home](../README.md)
