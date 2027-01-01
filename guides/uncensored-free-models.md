# 🔓 Uncensored, Abliterated & Raw Open-Weights Free Models ($0 Hub)

Every hosted endpoint below passed live **HTTP 200** verification (zero `403`/WAF blocks) and provides **uncensored, abliterated, or raw open-weight inference** without extra provider refusal wrappers. All of them are pre-wired into **`iishkoRouter`** under the **`auto/uncensored`** combo.

---

## 1. Hosted Free & Low-Friction Uncensored APIs (Live HTTP 200)

| Provider | Tier / Free Quota | Notable Models | Base URL |
|---|---|---|---|
| **[OpenRouter — Venice Dolphin :free](https://openrouter.ai/cognitivecomputations/dolphin-mistral-24b-venice-edition:free)** | 50 req/day free (no card) · ZDR option | `dolphin-mistral-24b-venice-edition:free`, `hermes-3-llama-3.1-405b:free` | `https://openrouter.ai/api/v1` |
| **[Pollinations.ai](https://text.pollinations.ai)** | **100% Keyless · Zero Signup** | `evil`, `mistral`, `deepseek`, `qwen-coder` | `https://text.pollinations.ai/openai` |
| **[Venice.ai](https://venice.ai)** | Free web + API · Zero prompt logging | `venice-uncensored`, `deepseek-v4-1-flash-uncensored`, `glm-heretic` | `https://api.venice.ai/api/v1` |
| **[Chutes.ai](https://chutes.ai)** | Decentralized Bittensor free dev tier | `DeepSeek-V3`, `DeepSeek-R1`, `Hermes-3-70B` | `https://llm.chutes.ai/v1` |
| **[Nous Research Portal](https://portal.nousresearch.com)** | Free developer access · High steerability | `Hermes-3-Llama-3.1-70B`, `Hermes-3-405B`, `DeepHermes-3` | `https://inference-api.nousresearch.com/v1` |
| **[AI Horde (Kobold Horde)](https://aihorde.net)** | **100% Keyless** (anon key `0000000000`) | `dolphin-2.9`, `L3-8B-Stheno`, `Midnight-Miqu` | `https://aihorde.net/api/v2` |
| **[Mancer Tech](https://mancer.tech)** | 4,000,000 free starter credits | `mytholite`, `weaver`, `dolphin-2.9` | `https://neuro.mancer.tech/oai/v1` |
| **[HuggingFace Router](https://huggingface.co/models?other=abliterated)** | Monthly free serverless credits (no card) | Community `abliterated`, `Dolphin`, `Hermes` | `https://router.huggingface.co/v1` |
| **[Featherless.ai](https://featherless.ai)** | 3,000+ HuggingFace abliterated/RP weights | `Qwen2.5-72B-abliterated`, `L3.3-70B-Euryale` | `https://api.featherless.ai/v1` |
| **[ArliAI](https://www.arliai.com)** | Free tier · Unfiltered open weights | `Mistral-Nemo-12B`, `Llama-3.3-70B-Abliterated` | `https://api.arliai.com/v1` |
| **[ElectronHub](https://www.electronhub.ai)** | Free daily credits | `dolphin-mistral-24b`, `hermes-3-405b` | `https://api.electronhub.ai/v1` |
| **[Abliteration.ai](https://abliteration.ai)** | Specialized abliterated frontier API | `abliterated-large-flash`, `abliterated-large-v2` | `https://api.abliteration.ai/v1` |

---

## 2. Instant Routing via `iishkoRouter` (`auto/uncensored`)

```bash
python3 iishkorouter/cli.py start --open

# Call OpenAI-compatible auto/uncensored directly:
curl -s http://127.0.0.1:20128/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model":"auto/uncensored","messages":[{"role":"user","content":"Hello"}]}'
```

---

## 3. 100% Local Zero-Censorship Models (Unlimited, Offline, `$0`)

Run on your own GPU or Apple Silicon with [Ollama](https://ollama.com):

```bash
# Fast 8B coding & general (6 GB VRAM)
ollama run huihui_ai/qwen3-abliterated:8b

# Uncensored reasoning chain-of-thought (10 GB VRAM)
ollama run huihui_ai/deepseek-r1-abliterated:14b

# Gold-standard 24B Dolphin Venice Edition (16 GB VRAM)
ollama run cognitivecomputations/dolphin-mistral-24b-venice-edition

# Zero-alignment fast instruct (6 GB VRAM)
ollama run dolphin3
```

---

[← Home](../README.md) · [🏆 Top for Abuz 2.0](../TOP-FOR-ABUZ.md) · [⚡ iishkoRouter v2.5](../iishkorouter/README.md) · [🔌 MCP Server](../mcp_server/README.md) · [🤖 @Iishkorouterbot](https://t.me/Iishkorouterbot) · [🖤 @AlStack](https://t.me/AlStack)
