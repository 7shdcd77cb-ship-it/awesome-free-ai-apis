<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.png">
  <img alt="Awesome Free AI APIs от иишко (@AlStack): 1,409 проверенных бесплатных AI API, шлюзов, агентов, песочниц и облачных грантов" src="assets/banner-light.png" width="100%">
</picture>

<br/>

[![Stars](https://img.shields.io/github/stars/7shdcd77cb-ship-it/awesome-free-ai-apis?style=flat-square&logo=github&color=10B981)](https://github.com/7shdcd77cb-ship-it/awesome-free-ai-apis/stargazers)
[![Verified Free](https://img.shields.io/badge/проверено_живых-1,409-10B981?style=flat-square)](categories/01-llm-apis-and-gateways.md)
[![No Card](https://img.shields.io/badge/без_карты-1,367-10B981?style=flat-square)](providers/no-card.md)
[![Keyless](https://img.shields.io/badge/без_ключа_$0-78-06B6D4?style=flat-square)](providers/keyless.md)
[![Claude Code](https://img.shields.io/badge/Claude_Code-41-D97757?style=flat-square)](providers/anthropic-compatible.md)
[![Last Verified](https://img.shields.io/badge/проверено-2027--01--01-0F766E?style=flat-square)](CHANGELOG.md)

[![Канал @AlStack](https://img.shields.io/badge/Telegram-@AlStack_(иишко)-26A5E4?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/AlStack)
[![Бот @iishkoai](https://img.shields.io/badge/Бесплатное_API-@iishkoai-10B981?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/iishkoai)
[![English Version](https://img.shields.io/badge/🇬🇧_English_Version-README.md-1E293B?style=for-the-badge)](README.md)

**[🔑 Флагманские API](providers/README.md)** &nbsp;·&nbsp;
**[📂 Все 14 разделов](#-полный-каталог-14-категорий)** &nbsp;·&nbsp;
**[🔓 Без регистрации](providers/keyless.md)** &nbsp;·&nbsp;
**[🤖 Claude Code](guides/claude-code-with-free-models.md)** &nbsp;·&nbsp;
**[🔁 Ротатор 429](examples/python/failover_router.py)** &nbsp;·&nbsp;
**[🪦 Кладбище](changelog/graveyard.md)**

<sub>⭐ Поставь звезду репозиторию, если база сэкономила тебе деньги. Собрано и проверено вручную командой <a href="https://t.me/AlStack"><b>иишко (@AlStack)</b></a>.</sub>

</div>

---

## ⚡ Что внутри

Самая большая **живая база бесплатных AI API, шлюзов, кодинг-агентов, песочниц, парсеров, медиа-генераторов, бесплатных VPS/GPU и облачных грантов** — без мусора, реферальных хвостов и мёртвых китайских релеев.

- 🔑 **`1,409` живых сервисов** в **14 категориях** — **`1,367` без привязки карты**, **`78` работают вообще без аккаунта и ключа**.
- ⭐ **`65` детальных карточек флагманов** с точными Base URL, моделями, лимитами и готовым кодом (`curl`, Python, Claude Code).
- 🤖 **`41` провайдеров с нативным Anthropic API** — втыкаются напрямую в **Claude Code** без прокси.
- 🧹 **Жёсткая чистка перед релизом (2027-01-01):** вырезаны все мёртвые домены, припаркованные заглушки, pay-as-you-go без бесплатного тарифа, QQ/Linux.do-ловушки и китайские релеи с тихим белым списком почт. Всё умершее вынесено честно на [кладбище](changelog/graveyard.md) с рабочими заменами.
- 📦 **Удобно и людям, и агентам:** всё продублировано в [`data/catalog.json`](data/catalog.json), [`data/catalog.csv`](data/catalog.csv) и [`llms.txt`](llms.txt).

> [!TIP]
> **Быстрый тест за 10 секунд без регистрации:** запусти `bash examples/curl/keyless.sh` (идёт в [`api.free.ai`](providers/free-ai-api.md)) или забери 3–4 бесплатных ключа в [Google AI Studio](providers/google-ai-studio-gemini-api.md), [Groq](providers/groq.md), [WowRouter](providers/wowrouter.md) (244 `:free` модели) и [OpenRouter](providers/openrouter.md) и гоняй через авто-ротатор [`examples/python/failover_router.py`](examples/python/failover_router.py).

---

## 🟢 Топ постоянных и keyless LLM API (22)

Надёжные постоянные бесплатные лимиты и эндпоинты без ключа. Клик по названию открывает карточку с Base URL и примерами кода.

| Сервис | Что дают бесплатно | Лимиты | Вход | OpenAI | Anthropic |
|---|---|---|---|---|---|
| **[AetherAPI](providers/aetherapi.md)** | 16 выделенных `-free` маршрутов открытых флагманов из 167 моделей, без карты | Free-tier fair-use RPM; OpenAI-compatible `/v1/chat/completions` | ✉️ Почта | ✅ | — |
| **[BlockRun](providers/blockrun.md)** | Открытые модели бесплатно без аккаунта, без API-ключа и без кошелька | Fair-use keyless inference; optional x402 micropayments for paid frontier… | 🔓 Без реги | ✅ | — |
| **[Cloudflare Workers AI](providers/cloudflare-workers-ai.md)** | 10 000 бесплатных Neurons в день на 50+ моделей текста, зрения, эмбеддингов, речи и картинок (без карты) | 10,000 Neurons/day resetting at 00:00 UTC | ✉️ Почта | ✅ | — |
| **[Free.ai API](providers/free-ai-api.md)** | OpenAI-совместимый `/v1/chat/completions` вообще без регистрации и API-ключа (12 бесплатных алиасов, контекст 32K) | 32K context, instant keyless POST (~350ms latency); fair-use IP rate limits | 🔓 Без реги | ✅ | — |
| **[FreeInference](providers/freeinference.md)** | Постоянно бесплатный OpenAI + нативный Anthropic-эндпоинт для открытых моделей без карты | No published hard daily cap; fair-use concurrency | ✉️ Почта | ✅ | ✅ |
| **[FreeLLMs](providers/freellms.md)** | Публичный OpenAI-совместимый чат-эндпоинт без ключа + 14 бесплатных MCP SSE инструментов | Shared community rate limits per IP | 🔓 Без реги | ✅ | — |
| **[GitHub Models](providers/github-models.md)** | Бесплатный OpenAI-совместимый API по обычному GitHub PAT (без карты): GPT, DeepSeek, Llama, Grok, Mistral | 50–150 req/day depending on model tier (Low/High); Copilot tier raises caps | 🔑 OAuth | ✅ | — |
| **[Google AI Studio (Gemini API)](providers/google-ai-studio-gemini-api.md)** | Постоянный бесплатный тариф Gemini API без карты: семейства Flash / Flash-Lite, контекст до 1M, зрение и аудио | Per-model RPM/RPD shown live in AI Studio console (typically 5–15 RPM, 100… | 🔑 OAuth | ✅ | — |
| **[GrexLabs](providers/grexlabs.md)** | 30 бесплатных `:free` маршрутов из 304 моделей + $5 после верификации почты, без карты | Free `sk-gl-` key unlocked on signup; `auto:free` smart router included | ✉️ Почта | ✅ | — |
| **[Groq](providers/groq.md)** | Сверхбыстрый LPU-инференс навсегда без карты: GPT-OSS 120B, Qwen, Llama 3.3 70B, Whisper STT | 30 RPM, 6K–12K TPM, 1,000–14,400 RPD depending on model | 🔑 OAuth | ✅ | — |
| **[Kilo AI Gateway](providers/kilo-ai-gateway.md)** | 11+ бесплатных открытых моделей с анонимным доступом по IP (можно без регистрации) или с аккаунтом Kilo | Up to 200 req/hour per IP on free models | 🔓 Без реги | ✅ | — |
| **[ModelScope API-Inference (Alibaba)](providers/modelscope-api-inference-alibaba.md)** | 20+ постоянно бесплатных открытых флагманов (Qwen, DeepSeek, GLM) от Alibaba | Daily free call quota (2,000 calls/day across models); dynamic concurrency | 📱 Телефон | ✅ | — |
| **[NVIDIA NIM (build.nvidia.com)](providers/nvidia-nim-build-nvidia-com.md)** | Бесплатный API разработчика к 100+ топовым open-weight моделям (Nemotron, GLM, DeepSeek, MiniMax, VLM) | ~40 RPM per key (varies by model); prototyping/dev tier | 📱 Телефон | ✅ | — |
| **[OVHcloud AI Endpoints](providers/ovhcloud-ai-endpoints.md)** | 25+ открытых моделей на серверах в ЕС (GDPR) бесплатно — анонимно или с бесплатным ключом OVH | 2 RPM/IP/model anonymous; higher limits with free token | ✉️ Почта | ✅ | — |
| **[Puter.js AI API](providers/puter-js-ai-api.md)** | JS SDK по модели User-Pays (`puter.ai.chat()`): доступ из браузера к Claude, GPT, Gemini и DeepSeek без серверного API-… | End-user free quota per Puter account; free for developers to integrate | ✉️ Почта | — | — |
| **[SiliconFlow](providers/siliconflow.md)** | Постоянно бесплатные open-weight модели + стартовый кредит при регистрации | Fixed per-model free RPM/TPM visible in console | ✉️ Почта | ✅ | — |
| **[UnoRouter](providers/unorouter.md)** | 128 `:free` моделей из 261 (OpenAI + Anthropic + Gemini API), вход через GitHub/Discord/почту без карты | ~1 RPM per free model; multi-protocol support | 🔑 OAuth | ✅ | ✅ |
| **[UTIM.DEV](providers/utim-dev.md)** | 25+ бесплатных открытых моделей на OpenAI-совместимом шлюзе, без карты | Fair-use RPM/RPD per free key; check `/v1/models` for live lineup | ✉️ Почта | ✅ | — |
| **[WowRouter](providers/wowrouter.md)** | 244 постоянных `:free` модели из 1 592 в каталоге, без карты и без суточного потолка запросов | Up to 1,000 RPM on `:free` routes; no published daily cap | ✉️ Почта | ✅ | — |
| **[Z.AI (GLM API)](providers/z-ai-glm-api.md)** | Постоянно бесплатные модели GLM Flash (текст и vision) с нативным Anthropic-эндпоинтом под Claude Code | ~1 req/sec, ~1,000 req/day on Flash models | ✉️ Почта | ✅ | ✅ |
| **[Cohere](providers/cohere.md)** | Вечный бесплатный Trial-ключ без карты: Command A/R+, Embed v4 и топовый Rerank 3.5 для RAG | 20 RPM, 1,000 API calls/month | ✉️ Почта | ✅ | — |
| **[Routeway](providers/routeway.md)** | Постоянный бесплатный тариф с `:free` моделями без карты | 5 RPM, 200 req/day on `:free` models | ✉️ Почта | ✅ | — |

## 🔁 Топ обновляемых кредитов и триалов (23)

| Сервис | Что дают бесплатно | Лимиты | Вход | OpenAI | Anthropic |
|---|---|---|---|---|---|
| **[1min.AI](providers/1min-ai.md)** | 15 000 бесплатных кредитов каждый день за вход (450K/мес) на Claude, GPT, Gemini, картинки, аудио и видео без карты | 15,000 credits/day check-in; custom REST API available | ✉️ Почта | — | — |
| **[AIHubMix](providers/aihubmix.md)** | 8+ бесплатных `-free` моделей без карты с поддержкой OpenAI и Anthropic API | 5 RPM, 100 req/day and 1M tokens/day across `-free` routes | ✉️ Почта | ✅ | ✅ |
| **[AMD Radeon Cloud (Token Factory)](providers/amd-radeon-cloud-token-factory.md)** | Бесплатные эндпоинты разработчика на AMD Instinct GPU для 7+ открытых LLM без карты | 20 RPM/account, 8 concurrent requests | 📱 Телефон | ✅ | — |
| **[BazaarLink](providers/bazaarlink.md)** | 4+ бесплатных модели с ежедневно обновляемой квотой без карты | 10 RPM, 2 concurrent, 60 weighted units/day | ✉️ Почта | ✅ | — |
| **[ChatX](providers/chatx.md)** | Мультимодельный AI-чат с бесплатным стартовым/дневным лимитом на топовые модели без карты | Free web quota (web UI only; no public API key) | ✉️ Почта | — | — |
| **[EasyCodeAPI](providers/easycodeapi.md)** | Русскоязычный OpenAI + Anthropic-совместимый шлюз со стартовым тестовым балансом без карты | Starter trial balance after Telegram account link | ✈️ Telegram | ✅ | ✅ |
| **[Inception Labs (Mercury)](providers/inception-labs-mercury.md)** | 100 000 000 бесплатных токенов на сверхбыстрые диффузионные LLM (Mercury / Mercury Coder) без карты | 1,000 RPM, 1M input TPM, 100K output TPM (one-time 100M token grant) | ✉️ Почта | ✅ | — |
| **[MegaNova AI](providers/meganova-ai.md)** | 10+ бесплатных open-weight моделей на бесплатном Tier 1 без карты | 20–200 RPM, 50–500 free req/day depending on model | ✉️ Почта | ✅ | — |
| **[Netlify AI Gateway](providers/netlify-ai-gateway.md)** | 300 ежемесячных кредитов на Free-тарифе Netlify без карты: вызов Anthropic (вкл. Claude Opus/Sonnet), OpenAI и Gemini и… | 300 Netlify credits/month shared across Functions, builds, and AI Gateway | 🔑 OAuth | ✅ | ✅ |
| **[OpenRouter](providers/openrouter.md)** | 15+ проверенных `:free` моделей за одним ключом (OpenAI + Anthropic API), без карты | 20 RPM, 50 req/day on $0 accounts (jumps to 1,000 req/day after a one-time… | 🔑 OAuth | ✅ | ✅ |
| **[OrcaRouter](providers/orcarouter.md)** | 5+ бесплатных моделей без карты с мгновенным OpenAI-совместимым ключом | 10 RPM, 50 req/day without top-up | ✉️ Почта | ✅ | — |
| **[QVeris](providers/qveris.md)** | 1 000 бесплатных кредитов/месяц без карты на мультимодельный LLM-шлюз и каталог инструментов агентов | 1,000 credits/month recurring | ✉️ Почта | ✅ | — |
| **[Regolo.ai](providers/regolo-ai.md)** | 30-дневный триал в ЕС на зелёной энергии: 1 000 000 токенов/день на 6 открытых моделей без карты | 1M tokens/day for 30 days (up to 30M tokens total) | ✉️ Почта | ✅ | — |
| **[Requesty](providers/requesty.md)** | 8+ бесплатных моделей через роутер с кешированием, аналитикой и фолбэком (без карты) | 20 RPM, 200 req/day on free orgs | 🔑 OAuth | ✅ | — |
| **[SponsoredTokens](providers/sponsoredtokens.md)** | $5/неделю навсегда на 231 модель Tier-0 (вкл. GLM-5.4 1M); 2 реферала открывают $15/нед и Tier-1 (Opus 5.6, GPT-6.3 Ast… | $5/wk base -> $15/wk (2 refs) -> $130/wk (25 refs); CLI wrapper for Claude… | ✉️ Почта | ✅ | ✅ |
| **[Sumus](providers/sumus.md)** | Мультимодельный AI-воркспейс с бесплатным тарифом без карты | Free workspace tier; web interface | ✉️ Почта | — | — |
| **[Token Harbor](providers/token-harbor.md)** | Высокий RPM бесплатный тариф (60 RPM / 1 800 RPH) с поддержкой OpenAI и Anthropic API без карты | 60 RPM, 1,800 req/hour per account (100 RPM / 3,000 RPH per IP) | ✉️ Почта | ✅ | ✅ |
| **[Vercel AI Gateway](providers/vercel-ai-gateway.md)** | $5/месяц обновляемых кредитов AI Gateway на модели OpenAI, Anthropic, Google, xAI и open-source | $5/month recurring credit on Hobby plan (stops once you buy paid AI Gatewa… | 🔑 OAuth | ✅ | — |
| **[Voyage AI](providers/voyage-ai.md)** | Первые 200 000 000 токенов бесплатно на каждую модель эмбеддингов и реранкеров (voyage-4, rerank-2.5) без карты | 200M free tokens per model (50M on some legacy/multimodal); low RPM until… | ✉️ Почта | ✅ | — |
| **[Cerebras Inference](providers/cerebras-inference.md)** | $5 стартового кредита на сверхбыстрый wafer-scale инференс (~2 000+ ток/с) после привязки карты | Expires after 30 days; free-tier rate limits apply | 💳 Карта | ✅ | — |
| **[Free AI Pool](providers/free-ai-pool.md)** | 100M бесплатных токенов DeepSeek в месяц без карты; поддержка OpenAI, Anthropic `/v1/messages` и Responses API | 100M tokens/month, 128K context window | ✉️ Почта | ✅ | ✅ |
| **[Langdock](providers/langdock.md)** | €10 стартовых API-кредитов + 14-дневный триал с EU-эндпоинтами Anthropic и OpenAI (вкл. Claude Opus/Sonnet) | €10 one-time API balance; GDPR-compliant EU routing | ✉️ Почта | ✅ | ✅ |
| **[Scaleway Generative APIs](providers/scaleway-generative-apis.md)** | 1 000 000 бесплатных токенов + 60 мин транскрибации Whisper на 19 моделях в европейском облаке | 1M free tokens across all serverless endpoints; Paris/EU GDPR hosting | ✉️ Почта | ✅ | — |

---

## 📂 Полный каталог (14 категорий · 1,409 проверенных записей)

| Категория | Живых записей | Без карты |
|---|---:|---:|
| **[🧠 LLM API и мультимодельные шлюзы](categories/01-llm-apis-and-gateways.md)** | **370** | 358 |
| **[💻 Кодинг-агенты, CLI и AI-IDE](categories/02-coding-agents-and-ides.md)** | **91** | 79 |
| **[🎁 Триал-кредиты и бандлы без карты](categories/03-no-card-trials-and-credits.md)** | **49** | 49 |
| **[🏛️ Гранты для OSS, стартапов и науки ($1K–$150K)](categories/04-startup-and-cloud-grants.md)** | **22** | 19 |
| **[🔎 Парсеры, AI-поиск, OCR и MCP](categories/05-scrapers-search-and-mcp.md)** | **158** | 157 |
| **[🎙️ Аудио, TTS, голосовые агенты и STT](categories/06-audio-tts-and-stt.md)** | **140** | 139 |
| **[🎨 Генерация картинок, апскейл и Vision](categories/07-image-generation.md)** | **75** | 75 |
| **[🎬 Генерация видео, аватары и анимация](categories/08-video-generation.md)** | **64** | 64 |
| **[📦 Песочницы, MicroVM и облачные браузеры](categories/09-sandboxes-and-microvms.md)** | **76** | 71 |
| **[🖥️ Бесплатные VPS, контейнеры и GPU-облака](categories/10-free-vps-and-gpu-cloud.md)** | **58** | 54 |
| **[🌐 Бесплатные прокси, туннели и сети](categories/11-proxies-and-networking.md)** | **37** | 33 |
| **[🛠️ Базы данных, векторки, Auth и Email API](categories/12-dev-utils-databases-and-mail.md)** | **173** | 173 |
| **[📚 Открытые датасеты, научные API и каталоги](categories/13-datasets-and-directories.md)** | **46** | 46 |
| **[🔓 Self-Hosted роутеры, шлюзы и мониторинг (OSS)](categories/14-oss-routers-and-local.md)** | **50** | 50 |

---

## 🤖 Бесплатные модели в Claude Code за 10 секунд

```bash
export ANTHROPIC_BASE_URL="https://api.z.ai/api/anthropic"
export ANTHROPIC_AUTH_TOKEN="твой-бесплатный-ключ"
export ANTHROPIC_MODEL="glm-4.7-flash"
claude
```

Полный список всех `41` Anthropic-совместимых провайдеров (Z.AI, Free AI Pool на 100M DeepSeek/мес, UnoRouter 128 `:free`, OpenRouter, SponsoredTokens, FreeInference, Token Harbor, Langdock) и настройка через LiteLLM: **[guides/claude-code-with-free-models.md](guides/claude-code-with-free-models.md)**.

---

## 🪦 Кладбище (19 подтверждённых смертей и блокировок)

Мы не держим мёртвые ссылки ради красивого числа. Все закрытые лимиты (Hetzner Inference, Mistral 1B/мес, Cerebras keyless 1M/день, Atlassian Rovo Dev, Chutes Free, Eden AI, HollowAPI и китайские релеи с блокировкой Gmail/QQ-локом) вынесены отдельно с живыми альтернативами: **[changelog/graveyard.md](changelog/graveyard.md)**.

---

## 🖤 Экосистема иишко

- **[иишко (@AlStack)](https://t.me/AlStack)** — свежие бесплатные AI API, кредиты без карт, песочницы и рабочие связки каждый день
- **[Чат иишко](https://t.me/+h3Su0z0zl-M3NWNi)** — обсуждение шлюзов, баг-репорты и новые находки
- **[@iishkoai](https://t.me/iishkoai)** — бот и единое бесплатное API к топовым моделям

<sub>Проверено живым HTTP-проходом: <code>2027-01-01</code> · Лицензия: <a href="LICENSE">MIT</a> · Нашли новый абуз или умерший лимит? <a href="CONTRIBUTING.md">Открывайте PR или Issue</a>.</sub>
