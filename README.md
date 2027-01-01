<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.png">
  <img alt="Awesome Free AI APIs by иишко (@AlStack): 1,409 live-verified free AI APIs, gateways, coding agents, sandboxes, and cloud grants" src="assets/banner-light.png" width="100%">
</picture>

<br/>

[![Awesome](https://awesome.re/badge-flat2.svg)](#)
[![Verified Free](https://img.shields.io/badge/verified_free-1,409-10B981?style=flat-square)](categories/01-llm-apis-and-gateways.md)
[![No Card](https://img.shields.io/badge/no_credit_card-1,367-10B981?style=flat-square)](providers/no-card.md)
[![Keyless](https://img.shields.io/badge/keyless_$0-78-06B6D4?style=flat-square)](providers/keyless.md)
[![Claude Code](https://img.shields.io/badge/Claude_Code_ready-41-D97757?style=flat-square)](providers/anthropic-compatible.md)
[![Last Verified](https://img.shields.io/badge/last_verified-2027--01--01-0F766E?style=flat-square)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/license-MIT-1E293B?style=flat-square)](LICENSE)

[![Telegram @AlStack](https://img.shields.io/badge/Telegram-@AlStack_(иишко)-26A5E4?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/AlStack)
[![Free API @iishkoai](https://img.shields.io/badge/Free_AI_Bot-@iishkoai-10B981?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/iishkoai)
[![Русская версия](https://img.shields.io/badge/🇷🇺_Читать_на_русском-README.ru.md-1E293B?style=for-the-badge)](README.ru.md)

**[🔑 Flagship Providers](providers/README.md)** &nbsp;·&nbsp;
**[📂 All 14 Categories](#-full-directory-14-categories)** &nbsp;·&nbsp;
**[🔓 Keyless ($0)](providers/keyless.md)** &nbsp;·&nbsp;
**[🤖 Claude Code](guides/claude-code-with-free-models.md)** &nbsp;·&nbsp;
**[🚀 Quickstart](guides/quickstart.md)** &nbsp;·&nbsp;
**[🔁 Failover](guides/failover-and-rate-limits.md)** &nbsp;·&nbsp;
**[💻 Local & OSS](local/README.md)** &nbsp;·&nbsp;
**[🪦 Graveyard](changelog/graveyard.md)**

<sub>⭐ Star this repository if it saves you money on API bills. Maintained daily by <a href="https://t.me/AlStack"><b>иишко (@AlStack)</b></a> — live-checked free AI APIs, credits &amp; developer tools with zero fluff.</sub>

</div>

---

## ⚡ What is this?

The largest **live HTTP-verified** directory of free AI APIs, keyless inference gateways, coding agents, sandboxes, search/OCR parsers, media APIs, free VPS/GPU cloud tiers, and open-source/startup grants — built with clean machine-readable JSON/CSV exports, `llms.txt`, and runnable failover code.

- 🔑 **`1,409` live-verified free services** across **14 categories** — **`1,367` require NO credit card** and **`78` work keyless / zero sign-up**.
- ⭐ **`65` hand-audited Flagship guides** with exact Base URLs, model IDs, real limits, curl, Python, and Claude Code configs.
- 🤖 **`41` native Anthropic-compatible providers** that plug straight into **Claude Code** (`ANTHROPIC_BASE_URL`).
- 🔁 **Failover-ready:** runnable Python + LiteLLM routers in [`examples/`](examples/README.md) that rotate automatically on HTTP `429` or `5xx`.
- 🧹 **Zero trash, zero dead links, zero QQ/Linux.do traps:** every entry was live-checked on `2027-01-01`. Affiliate links, pay-as-you-go bluffs, silent email-whitelist relays, and dead freebies are purged or documented honestly in [`changelog/graveyard.md`](changelog/graveyard.md).
- 🤖 **Agent-ready data:** query [`data/catalog.json`](data/catalog.json), [`data/catalog.csv`](data/catalog.csv), or [`llms.txt`](llms.txt) directly from Claude Code, Cursor, OpenCode, or scripts.

> [!TIP]
> **Fastest 10-second test (zero signup):** run `bash examples/curl/keyless.sh` using [`api.free.ai`](providers/free-ai-api.md) or grab free no-card keys from [Google AI Studio](providers/google-ai-studio-gemini-api.md), [Groq](providers/groq.md), [OpenRouter](providers/openrouter.md), and [WowRouter](providers/wowrouter.md) (244 `:free` models), then run [`examples/python/failover_router.py`](examples/python/failover_router.py).

---

## 🧭 Pick your path

| I want… | Start here | Next step |
|---|---|---|
| 🚀 **A working free API call in 2 minutes** | [Quickstart](guides/quickstart.md) | [Decision matrix](guides/choosing-a-provider.md) |
| 🔓 **Zero sign-up / keyless endpoints right now** | [Keyless providers (78)](providers/keyless.md) | [`examples/curl/keyless.sh`](examples/curl/keyless.sh) |
| 🤖 **Free models inside Claude Code** | [Claude Code guide](guides/claude-code-with-free-models.md) | [Anthropic-compatible (41)](providers/anthropic-compatible.md) |
| 🛠️ **Cursor / OpenCode / Cline / Roo Code / Aider** | [Coding tools config](guides/coding-tools.md) | [All 91 Coding Agents](categories/02-coding-agents-and-ides.md) |
| 🔁 **Never hit HTTP 429 rate limits** | [Failover guide](guides/failover-and-rate-limits.md) | [`examples/python/failover_router.py`](examples/python/failover_router.py) |
| 🔎 **AI Web Search, Scraping & PDF/OCR ($0–$150)** | [Scrapers, Search & OCR (158)](categories/05-scrapers-search-and-mcp.md) | [Keenable (100K/mo)](providers/keenable-search-api.md) · [Unstructured ($150)](providers/unstructured-api.md) |
| 🎁 **Big No-Card Credit Bundles & OSS Grants** | [No-card trials (49)](categories/03-no-card-trials-and-credits.md) | [OSS & Startup Grants (22)](categories/04-startup-and-cloud-grants.md) |
| 💻 **100% Private & Unlimited Offline** | [Local & Self-Hosted](local/README.md) | [50 OSS Gateways & Routers](categories/14-oss-routers-and-local.md) |

---

## 🏆 Best Picks by Need

| Need | Top Verified Pick | Sign-up | Highlight |
|---|---|---|---|
| **Most `:free` models behind 1 key** | [WowRouter](providers/wowrouter.md) · [UnoRouter](providers/unorouter.md) | No card | 244 `:free` models (1,000 RPM) · 128 `:free` (OpenAI+Anthropic+Gemini) |
| **Best all-rounder (1M ctx, vision, audio)** | [Google AI Studio](providers/google-ai-studio-gemini-api.md) | No card | Gemini Flash & Flash-Lite permanently free |
| **Fastest tokens/sec** | [Groq](providers/groq.md) · [Inception Labs](providers/inception-labs-mercury.md) | No card | LPU GPT-OSS 120B / Llama 70B · 100M free Mercury diffusion tokens |
| **Zero-signup / keyless right now** | [Free.ai](providers/free-ai-api.md) · [BlockRun](providers/blockrun.md) · [Kilo](providers/kilo-ai-gateway.md) | No account | Instant `/v1/chat/completions` with zero key |
| **Claude Code native `/v1/messages`** | [Z.AI](providers/z-ai-glm-api.md) · [Free AI Pool](providers/free-ai-pool.md) · [OpenRouter](providers/openrouter.md) | No card | GLM Flash forever · 100M DeepSeek/mo · OpenRouter `:free` |
| **Weekly renewable frontier credits** | [SponsoredTokens](providers/sponsoredtokens.md) · [Vercel AI Gateway](providers/vercel-ai-gateway.md) | No card | $5–$130/wk (incl. Tier-1 Opus/Astra/Neon via refs) · $5/mo Vercel |
| **EU hosting / GDPR** | [OVHcloud AI](providers/ovhcloud-ai-endpoints.md) · [Scaleway](providers/scaleway-generative-apis.md) · [Regolo](providers/regolo-ai.md) | No card | 25+ EU models · 1M free tokens · 1M tokens/day for 30 days |
| **AI Search & PDF/OCR for RAG** | [Keenable](providers/keenable-search-api.md) · [Unstructured](providers/unstructured-api.md) · [Reducto](providers/reducto.md) | No card | 100K searches/mo · $150 OCR/PDF · $150 table/chart extraction |
| **Free Embeddings & Rerankers** | [Voyage AI](providers/voyage-ai.md) · [Cohere](providers/cohere.md) · [Jina AI](providers/jina-ai-embeddings-reader.md) | No card | 200M free tokens/model · 1,000 calls/mo · Reader + Embeddings |
| **Biggest No-Card GPU & Cloud Bundles** | [AceCloud](providers/acecloud-gpu-cloud-trial.md) · [Nebius Builders](providers/nebius-ai-builder-program.md) · [Anyscale](providers/anyscale.md) | No card | ~$200 (30d GPU) · $125+ bundle · $100 Ray compute |

---

## 🟢 Flagship Keyless & Permanent Free LLM APIs (22)

Ongoing free tiers and keyless endpoints that reset automatically. Every link opens a full page with Base URL, model IDs, and copy-paste snippets.

| Provider | What's Free | Limits | Sign-up | OpenAI | Anthropic | Sample Models |
|---|---|---|---|---|---|---|
| **[AetherAPI](providers/aetherapi.md)** | 16 dedicated `-free` open-weight flagship routes out of 167 models, no credit card | Free-tier fair-use RPM; OpenAI-compatible `/v1/chat/completions` | ✉️ Email | ✅ | — | `kimi-k3.1-pro-free, qwen4-35b-a3b-free, glm-5.3-f…` |
| **[BlockRun](providers/blockrun.md)** | Open-weight models free with zero account, zero key, and zero wallet required | Fair-use keyless inference; optional x402 micropayments for paid frontier… | 🔓 No account | ✅ | — | `open-weight-free-tier` |
| **[Cloudflare Workers AI](providers/cloudflare-workers-ai.md)** | 10,000 free Neurons/day across 50+ text, vision, embedding, speech, and image models (no card) | 10,000 Neurons/day resetting at 00:00 UTC | ✉️ Email | ✅ | — | `@cf/openai/gpt-oss-120b, @cf/qwen/qwen3-30b-a3b,…` |
| **[Free.ai API](providers/free-ai-api.md)** | Zero-signup, keyless OpenAI-compatible `/v1/chat/completions` endpoint with 12 free open-model aliases (32K contex… | 32K context, instant keyless POST (~350ms latency); fair-use IP rate limits | 🔓 No account | ✅ | — | `auto, qwen4-35b, qwen7b` |
| **[FreeInference](providers/freeinference.md)** | Permanent free OpenAI + native Anthropic endpoint for open models (no card) | No published hard daily cap; fair-use concurrency | ✉️ Email | ✅ | ✅ | `glm-5.3-flash, qwen3-coder` |
| **[FreeLLMs](providers/freellms.md)** | Keyless community OpenAI-compatible chat endpoint + 14 keyless MCP SSE tools | Shared community rate limits per IP | 🔓 No account | ✅ | — | `free-community-models` |
| **[GitHub Models](providers/github-models.md)** | Free OpenAI-compatible inference using any GitHub PAT (no credit card): GPT, DeepSeek, Llama, Grok, Mistral | 50–150 req/day depending on model tier (Low/High); Copilot tier raises caps | 🔑 OAuth | ✅ | — | `openai/gpt-5-mini, deepseek/deepseek-r1, meta/lla…` |
| **[Google AI Studio (Gemini API)](providers/google-ai-studio-gemini-api.md)** | Permanent free Gemini API tier (no credit card): Gemini Flash & Flash-Lite models + 1M context + multimodal vision… | Per-model RPM/RPD shown live in AI Studio console (typically 5–15 RPM, 100… | 🔑 OAuth | ✅ | — | `gemini-3.8-flash, gemini-3-flash-preview, gemini-…` |
| **[GrexLabs](providers/grexlabs.md)** | 30 free-marked `:free` routes out of 304 models + $5 bonus on email verification, no card | Free `sk-gl-` key unlocked on signup; `auto:free` smart router included | ✉️ Email | ✅ | — | `auto:free, deepseek/deepseek-v4:free, moonshotai/…` |
| **[Groq](providers/groq.md)** | Ultra-fast LPU permanent free tier (no card): GPT-OSS 120B, Qwen, Llama 3.3 70B, Whisper STT | 30 RPM, 6K–12K TPM, 1,000–14,400 RPD depending on model | 🔑 OAuth | ✅ | — | `openai/gpt-oss-120b, llama-3.3-70b-versatile, whi…` |
| **[Kilo AI Gateway](providers/kilo-ai-gateway.md)** | 11+ free open models with anonymous IP access (no account required) or free Kilo account | Up to 200 req/hour per IP on free models | 🔓 No account | ✅ | — | `nemotron-3.5-super-vl, nemotron-3-ultra-550b-a55b…` |
| **[ModelScope API-Inference (Alibaba)](providers/modelscope-api-inference-alibaba.md)** | 20+ permanent free open-weight frontier models (Qwen, DeepSeek, GLM) hosted by Alibaba | Daily free call quota (2,000 calls/day across models); dynamic concurrency | 📱 Phone | ✅ | — | `Qwen/Qwen3-235B, deepseek-ai/DeepSeek-V3, ZhipuAI…` |
| **[NVIDIA NIM (build.nvidia.com)](providers/nvidia-nim-build-nvidia-com.md)** | Free developer API access to 100+ flagship open-weight LLMs, VLMs, Nemotron, GLM, DeepSeek, MiniMax | ~40 RPM per key (varies by model); prototyping/dev tier | 📱 Phone | ✅ | — | `z-ai/glm-5.3-flash, minimaxai/minimax-m3.1, nvidi…` |
| **[OVHcloud AI Endpoints](providers/ovhcloud-ai-endpoints.md)** | 25+ EU-hosted GDPR-compliant open models free with anonymous access or free OVH key (no card) | 2 RPM/IP/model anonymous; higher limits with free token | ✉️ Email | ✅ | — | `gpt-oss-120b, qwen3-coder, gemma-4-26b` |
| **[Puter.js AI API](providers/puter-js-ai-api.md)** | User-Pays SDK (`puter.ai.chat()`) giving zero-API-key browser/JS access to Claude Opus/Sonnet, GPT, Gemini, and De… | End-user free quota per Puter account; free for developers to integrate | ✉️ Email | — | — | `claude-opus-5-6, claude-sonnet-5-6, gpt-5` |
| **[SiliconFlow](providers/siliconflow.md)** | Permanent $0 open-weight models + starter credit on signup | Fixed per-model free RPM/TPM visible in console | ✉️ Email | ✅ | — | `Qwen/Qwen3-8B, THUDM/GLM-4-9B, BAAI/bge-m3` |
| **[UnoRouter](providers/unorouter.md)** | 128 `:free` models out of 261 (OpenAI + Anthropic + Gemini wire formats), GitHub/Discord/Email signup, no card | ~1 RPM per free model; multi-protocol support | 🔑 OAuth | ✅ | ✅ | `claude-haiku-5-5:free[1m], gpt-6:free, deepseek-v…` |
| **[UTIM.DEV](providers/utim-dev.md)** | 25+ free open & frontier proxy models on an OpenAI-compatible developer gateway, no card | Fair-use RPM/RPD per free key; check `/v1/models` for live lineup | ✉️ Email | ✅ | — | `deepseek-v4.1-flash, qwen3-coder, glm-5.3-flash` |
| **[WowRouter](providers/wowrouter.md)** | 244 permanent `:free` models out of 1,592 catalog models, no credit card, no daily request cap | Up to 1,000 RPM on `:free` routes; no published daily cap | ✉️ Email | ✅ | — | `moonshotai/kimi-k3.1-pro:free, deepseek/deepseek-…` |
| **[Z.AI (GLM API)](providers/z-ai-glm-api.md)** | Permanent free GLM Flash text & vision models with native Anthropic endpoint for Claude Code | ~1 req/sec, ~1,000 req/day on Flash models | ✉️ Email | ✅ | ✅ | `glm-4.7-flash, glm-4.6v-flash, glm-4.5-flash` |
| **[Cohere](providers/cohere.md)** | Permanent free Trial API key (no card): Command A/R+, Embed v4, and industry-leading Rerank 3.5 | 20 RPM, 1,000 API calls/month | ✉️ Email | ✅ | — | `command-a-03-2025, embed-v4.0, rerank-v3.5` |
| **[Routeway](providers/routeway.md)** | Permanent `:free` model routing tier (no card) | 5 RPM, 200 req/day on `:free` models | ✉️ Email | ✅ | — | `open-free-models` |

<sub>See all **370** verified LLM APIs & gateways in [`categories/01-llm-apis-and-gateways.md`](categories/01-llm-apis-and-gateways.md).</sub>

## 🔁 Flagship Renewable Credits & Trial Gateways (23)

| Provider | What's Free | Limits | Sign-up | OpenAI | Anthropic | Sample Models |
|---|---|---|---|---|---|---|
| **[1min.AI](providers/1min-ai.md)** | 15,000 free daily check-in credits (450K/month) across Claude, GPT, Gemini, image, audio & video tools, no card | 15,000 credits/day check-in; custom REST API available | ✉️ Email | — | — | `claude-opus-5-6, claude-sonnet-5-6, gpt-5` |
| **[AIHubMix](providers/aihubmix.md)** | 8+ `-free` model routes (no card) with OpenAI & Anthropic API compatibility | 5 RPM, 100 req/day and 1M tokens/day across `-free` routes | ✉️ Email | ✅ | ✅ | `glm-4.7-flash-free, qwen3-free, deepseek-free` |
| **[AMD Radeon Cloud (Token Factory)](providers/amd-radeon-cloud-token-factory.md)** | Free developer inference endpoints on AMD Instinct GPUs across 7+ open-weight LLMs (no card) | 20 RPM/account, 8 concurrent requests | 📱 Phone | ✅ | — | `qwen3, llama-3.3-70b, deepseek` |
| **[BazaarLink](providers/bazaarlink.md)** | 4+ free models with daily renewing weighted units, no card | 10 RPM, 2 concurrent, 60 weighted units/day | ✉️ Email | ✅ | — | `free-open-models` |
| **[ChatX](providers/chatx.md)** | Multi-model AI web workspace with free daily/starter messages across frontier models (no card) | Free web quota (web UI only; no public API key) | ✉️ Email | — | — | `claude-sonnet, gpt-5, deepseek` |
| **[EasyCodeAPI](providers/easycodeapi.md)** | Russian-friendly OpenAI + Anthropic-compatible gateway with starter trial credits (no card) | Starter trial balance after Telegram account link | ✈️ Telegram | ✅ | ✅ | `claude-opus-5-6, claude-sonnet-5-6, gpt-5` |
| **[Inception Labs (Mercury)](providers/inception-labs-mercury.md)** | 100,000,000 free tokens on ultra-fast diffusion LLMs (Mercury / Mercury Coder), no card | 1,000 RPM, 1M input TPM, 100K output TPM (one-time 100M token grant) | ✉️ Email | ✅ | — | `mercury, mercury-coder-small` |
| **[MegaNova AI](providers/meganova-ai.md)** | 10+ free open-weight models on Tier 1 free account (no card) | 20–200 RPM, 50–500 free req/day depending on model | ✉️ Email | ✅ | — | `deepseek-v4.1-flash, qwen3, llama-3.3-70b` |
| **[Netlify AI Gateway](providers/netlify-ai-gateway.md)** | 300 monthly credits on Netlify Free plan (no card) with zero-key access to Anthropic (incl. Claude Opus/Sonnet), O… | 300 Netlify credits/month shared across Functions, builds, and AI Gateway | 🔑 OAuth | ✅ | ✅ | `claude-opus-5-6, claude-sonnet-5-6, gpt-5` |
| **[OpenRouter](providers/openrouter.md)** | 15+ curated `:free` models behind one OpenAI + Anthropic-compatible key, no credit card | 20 RPM, 50 req/day on $0 accounts (jumps to 1,000 req/day after a one-time… | 🔑 OAuth | ✅ | ✅ | `openrouter/free, google/gemma-4-31b-it:free, nvid…` |
| **[OrcaRouter](providers/orcarouter.md)** | 5+ free models on no-card account with instant OpenAI-compatible key | 10 RPM, 50 req/day without top-up | ✉️ Email | ✅ | — | `free-open-models` |
| **[QVeris](providers/qveris.md)** | 1,000 free monthly credits (no card) for multi-model LLM gateway + agent tool discovery | 1,000 credits/month recurring | ✉️ Email | ✅ | — | `claude-sonnet-5-6, gpt-5, gemini-flash` |
| **[Regolo.ai](providers/regolo-ai.md)** | 30-day EU green-energy trial: 1,000,000 tokens/day across 6 open models, no credit card | 1M tokens/day for 30 days (up to 30M tokens total) | ✉️ Email | ✅ | — | `llama-3.3-70b, qwen3, mistral` |
| **[Requesty](providers/requesty.md)** | 8+ free routed models with built-in caching, analytics, and fallback (no card) | 20 RPM, 200 req/day on free orgs | 🔑 OAuth | ✅ | — | `open-free-models` |
| **[SponsoredTokens](providers/sponsoredtokens.md)** | $5/week permanently across 231 Tier-0 models (incl. GLM-5.4 1M); 2 referrals unlock $15/week + Tier-1 frontier mod… | $5/wk base -> $15/wk (2 refs) -> $130/wk (25 refs); CLI wrapper for Claude… | ✉️ Email | ✅ | ✅ | `glm-5.4, claude-opus-5-6 (Tier 1), gpt-6.3-astra…` |
| **[Sumus](providers/sumus.md)** | Multi-model AI research & team chat workspace with free tier (no card) | Free workspace tier; web interface | ✉️ Email | — | — | `claude-sonnet, gpt-5, gemini` |
| **[Token Harbor](providers/token-harbor.md)** | High-RPM free tier (60 RPM / 1,800 RPH) with OpenAI + native Anthropic compatibility, no credit card | 60 RPM, 1,800 req/hour per account (100 RPM / 3,000 RPH per IP) | ✉️ Email | ✅ | ✅ | `open-free-routes` |
| **[Vercel AI Gateway](providers/vercel-ai-gateway.md)** | $5/month recurring free AI Gateway credits across OpenAI, Anthropic, Google, xAI, and open models | $5/month recurring credit on Hobby plan (stops once you buy paid AI Gatewa… | 🔑 OAuth | ✅ | — | `anthropic/claude-sonnet, openai/gpt-5, google/gem…` |
| **[Voyage AI](providers/voyage-ai.md)** | First 200,000,000 tokens free per embedding/reranker model (voyage-4 family, rerank-2.5), no card | 200M free tokens per model (50M on some legacy/multimodal); low RPM until… | ✉️ Email | ✅ | — | `voyage-4-large, voyage-code-3, rerank-2.5` |
| **[Cerebras Inference](providers/cerebras-inference.md)** | $5 free starter credit (~2,000+ tok/s wafer-scale inference) after verified payment method | Expires after 30 days; free-tier rate limits apply | 💳 Card | ✅ | — | `llama-3.3-70b, qwen-3-32b, gpt-oss-120b` |
| **[Free AI Pool](providers/free-ai-pool.md)** | 100M free DeepSeek tokens/month, no credit card; speaks OpenAI, Anthropic `/v1/messages`, and Responses API | 100M tokens/month, 128K context window | ✉️ Email | ✅ | ✅ | `deepseek-chat, deepseek-reasoner` |
| **[Langdock](providers/langdock.md)** | €10 free API trial credit + 14-day workspace trial with EU-hosted Anthropic & OpenAI endpoints (incl. Claude Opus/… | €10 one-time API balance; GDPR-compliant EU routing | ✉️ Email | ✅ | ✅ | `claude-opus-5-6, claude-sonnet-5-6, gpt-5` |
| **[Scaleway Generative APIs](providers/scaleway-generative-apis.md)** | 1,000,000 free serverless tokens + 60 min Whisper audio transcription across 19 EU-hosted models | 1M free tokens across all serverless endpoints; Paris/EU GDPR hosting | ✉️ Email | ✅ | — | `qwen3-235b, llama-3.3-70b-instruct, mistral-small` |

---

## 📂 Full Directory (14 Categories · 1,409 Live-Verified Entries)

Every single category file below is generated from [`data/catalog.json`](data/catalog.json) with live HTTP verification as of `2027-01-01`.

| Category | Live Entries | No Card | What's Inside |
|---|---:|---:|---|
| **[🧠 LLM APIs & Multi-Model Gateways](categories/01-llm-apis-and-gateways.md)** | **370** | 358 | OpenAI/Anthropic-compatible inference APIs, keyless endpoints, `:free` routers, and permanent free LLM tiers. |
| **[💻 Coding Agents, CLIs & AI IDEs](categories/02-coding-agents-and-ides.md)** | **91** | 79 | AI code editors, autonomous terminal coding agents, PR reviewers, and full-stack vibe-coding platforms with free tiers. |
| **[🎁 No-Card Cloud Trials & Credit Bundles](categories/03-no-card-trials-and-credits.md)** | **49** | 49 | Generous $25–$400+ cloud, GPU, and AI API starter credit bundles requiring zero credit card. |
| **[🏛️ Startup, OSS & Research Grants ($1K–$150K)](categories/04-startup-and-cloud-grants.md)** | **22** | 19 | Official cloud, compute, and Anthropic/Azure/OVH/GCP grant programs for open-source maintainers, researchers, and startups. |
| **[🔎 Scrapers, AI Search, OCR & MCP](categories/05-scrapers-search-and-mcp.md)** | **158** | 157 | Web search APIs, headless crawlers, PDF/OCR document parsers for RAG, and MCP tool registries. |
| **[🎙️ Audio, TTS, Voice Agents & STT](categories/06-audio-tts-and-stt.md)** | **140** | 139 | Speech-to-text (Whisper/Nova), expressive text-to-speech, voice cloning, music generation, and real-time voice APIs. |
| **[🎨 Image Generation, Upscalers & Vision](categories/07-image-generation.md)** | **75** | 75 | FLUX, SDXL, design studios, background removal, upscalers, and vision-language APIs with free quotas. |
| **[🎬 Video Generation, Avatars & Motion](categories/08-video-generation.md)** | **64** | 64 | Text-to-video, image-to-video, lip-sync, motion control, and video editing APIs with free credits. |
| **[📦 Sandboxes, MicroVMs & Cloud Browsers](categories/09-sandboxes-and-microvms.md)** | **76** | 71 | Isolated Firecracker/Docker code execution sandboxes, browser automation clouds, and computer-use VMs for AI agents. |
| **[🖥️ Free VPS, Serverless & GPU Cloud](categories/10-free-vps-and-gpu-cloud.md)** | **58** | 54 | Always-free cloud VMs, Docker PaaS hosting, edge functions, and recurring serverless GPU compute. |
| **[🌐 Free Proxies, Tunnels & Networking](categories/11-proxies-and-networking.md)** | **37** | 33 | Free proxy tiers, trial residential/DC pools, secure tunnels, and edge networking tools. |
| **[🛠️ Dev Utils, Vector DBs, Auth & Email APIs](categories/12-dev-utils-databases-and-mail.md)** | **173** | 173 | Serverless Postgres/SQLite/Redis, vector databases, observability, memory layers, auth, and transactional email APIs. |
| **[📚 Public Datasets, Academic APIs & Directories](categories/13-datasets-and-directories.md)** | **46** | 46 | Permanent keyless scientific/government/open data APIs, preprint archives, and curated free-API directories. |
| **[🔓 Self-Hosted OSS Gateways, Routers & Monitors](categories/14-oss-routers-and-local.md)** | **50** | 50 | Open-source self-hosted LLM proxies, credential vaults, status pages, and local multi-provider routing tools. |

---

## 🤖 Free Models in Claude Code

Claude Code talks directly to the Anthropic Messages API. Point it at any verified native Anthropic endpoint below:

```bash
export ANTHROPIC_BASE_URL="https://api.z.ai/api/anthropic"
export ANTHROPIC_AUTH_TOKEN="your-free-key"
export ANTHROPIC_MODEL="glm-4.7-flash"
claude
```

| Provider | `ANTHROPIC_BASE_URL` | Free Allowance |
|---|---|---|
| [AIHubMix](providers/aihubmix.md) | `https://aihubmix.com` | 5 RPM, 100 req/day and 1M tokens/day across `-free` routes |
| [Anthropic AI for Science](providers/anthropic-ai-for-science.md) | `https://api.anthropic.com` | Up to $20,000 API credits over 6 months |
| [Claude for Open Source (Anthropic)](providers/claude-for-open-source-anthropic.md) | `https://api.anthropic.com` | 6 months of Claude Max 20x ($1,200 value); requires active qualifying GitHub OSS repo |
| [EasyCodeAPI](providers/easycodeapi.md) | `https://easycodeapi.ru` | Starter trial balance after Telegram account link |
| [FreeInference](providers/freeinference.md) | `https://freeinference.org/anthropic` | No published hard daily cap; fair-use concurrency |
| [OpenRouter](providers/openrouter.md) | `https://openrouter.ai/api` | 20 RPM, 50 req/day on $0 accounts (jumps to 1,000 req/day after a one-time $10 deposit) |
| [SponsoredTokens](providers/sponsoredtokens.md) | `https://api.sponsoredtokens.com` | $5/wk base -> $15/wk (2 refs) -> $130/wk (25 refs); CLI wrapper for Claude Code, Codex, O… |
| [Token Harbor](providers/token-harbor.md) | `https://tokenharbor.ai` | 60 RPM, 1,800 req/hour per account (100 RPM / 3,000 RPH per IP) |
| [UnoRouter](providers/unorouter.md) | `https://unorouter.com` | ~1 RPM per free model; multi-protocol support |
| [Z.AI (GLM API)](providers/z-ai-glm-api.md) | `https://api.z.ai/api/anthropic` | ~1 req/sec, ~1,000 req/day on Flash models |

Need OpenAI-only providers (Groq, WowRouter, Google AI Studio) or local Ollama inside Claude Code? Follow [`guides/claude-code-with-free-models.md`](guides/claude-code-with-free-models.md) or browse [all 41 Anthropic-compatible providers →](providers/anthropic-compatible.md).

---

## 📚 Guides & Runnable Code

| Guide / Example | Description |
|---|---|
| [🚀 Quickstart](guides/quickstart.md) | Working free API call in 2 minutes (curl, Python, Node.js) |
| [🤖 Claude Code with Free Models](guides/claude-code-with-free-models.md) | Native Anthropic endpoints, LiteLLM bridge, OSS grants, offline mode |
| [🛠️ Coding Tools Setup](guides/coding-tools.md) | Ready configs for OpenCode, Cline, Roo Code, Cursor, Codex CLI, Aider |
| [🔁 Failover & Rate Limits](guides/failover-and-rate-limits.md) | 4-layer zero-downtime free stack + HTTP 429 rotation strategy |
| [🧭 Choosing a Provider](guides/choosing-a-provider.md) | Decision matrix by speed, context, EU/GDPR, search, RAG, and grants |
| [🔒 Privacy & Commercial Use](guides/privacy-and-commercial-use.md) | Prompt logging, ZDR switches, and commercial rules |
| [💻 Local & Self-Hosted](local/README.md) | Ollama, LM Studio, llama.cpp, vLLM + 50 OSS gateways & key vaults |
| [🧪 Examples](examples/README.md) | Copy-paste `failover_router.py`, `streaming.py`, `basic.mjs`, `keyless.sh`, LiteLLM YAML |
| [❓ FAQ](guides/faq.md) | Verification rules, 429/403 troubleshooting, and `llms.txt` agent usage |

---

## 🪦 The Graveyard (19 Confirmed Ended / Blocked)

Free tiers die fast — we track dead offers honestly instead of leaving stale links in the main catalog. Recently retired or purged: **Hetzner Inference API**, **Mistral 1B/mo**, **Cerebras Keyless 1M/day**, **Atlassian Rovo Dev CLI**, **Chutes Free**, **Eden AI Free Credits**, **HollowAPI**, plus silent email-whitelist and QQ/Linux.do-locked relays.

👉 **[Read the full Graveyard & working replacements →](changelog/graveyard.md)**

---

## 🌐 Built & Maintained by иишко (@AlStack)

| Project | What You Get |
|---|---|
| **[иишко (@AlStack)](https://t.me/AlStack)** | Daily hand-verified free AI APIs, fresh credit drops, sandboxes, and zero-card cloud loopholes |
| **[@iishkoai](https://t.me/iishkoai)** | Unified AI bot & free-access aggregator for top frontier models |
| **[Community Chat](https://t.me/+h3Su0z0zl-M3NWNi)** | Live feedback, new gateway discoveries, and bug reports from real builders |

---

## 🙌 Contribute & License

Found a new free AI API, changed rate limit, or dead link? Edit [`data/catalog.json`](data/catalog.json), run `python3 scripts/build.py && python3 scripts/validate.py`, and open a PR — see [CONTRIBUTING.md](CONTRIBUTING.md).

Licensed under **[MIT](LICENSE)**. See [DISCLAIMER.md](DISCLAIMER.md) before sending production or sensitive data to any third-party free tier.

<div align="center">

**[🏠 Home](README.md)** · **[🇷🇺 Русская версия](README.ru.md)** · **[🔑 Flagships](providers/README.md)** · **[📂 Categories](#-full-directory-14-categories)** · **[🤖 Claude Code](guides/claude-code-with-free-models.md)** · **[💻 Local](local/README.md)** · **[🪦 Graveyard](changelog/graveyard.md)**

<sub>Maintained by <a href="https://t.me/AlStack">иишко (@AlStack)</a> · Last live verification: <code>2027-01-01</code> · Machine-readable: <a href="data/catalog.json">catalog.json</a> · <a href="data/catalog.csv">catalog.csv</a> · <a href="llms.txt">llms.txt</a></sub>

</div>
