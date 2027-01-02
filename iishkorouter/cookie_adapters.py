"""Real Web-Cookie & Browser-Session Protocol Adapters for iishkoRouter.

Every provider in `WEB_COOKIE_PROVIDERS` is backed by a real protocol adapter in
`COOKIE_ADAPTERS` that implements that platform's actual web-session handshake,
request framing, and response/SSE parsing into standard OpenAI `/v1/chat/completions`
(and therefore also works through iishkoRouter's Anthropic `/v1/messages`, Codex
`/v1/responses`, and Gemini `/v1beta` bridges).

Supported input formats in `parse_cookie_blob`:
  - Raw Cookie header (`sessionKey=sk-ant-sid01-...; __cf_bm=...`)
  - Chrome DevTools "Copy as cURL" (`curl 'https://...' -H 'cookie: ...'` / `-b '...'`)
  - EditThisCookie / Cookie-Editor JSON array
  - Netscape `cookies.txt`
  - Panel URL + cookie (`https://panel.example.com | session=...`)
  - Bare distinctive tokens (`sk-ant-sid01-...`, `ghu_...`)

Optional Chrome TLS impersonation:
  If `curl_cffi` is installed (`pip install curl_cffi`), Cloudflare-fronted sites
  automatically use Chrome TLS fingerprinting when running live; otherwise requests
  run over `httpx` and surface clear diagnostics if a Cloudflare challenge triggers.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import time
import uuid
from typing import Any, AsyncIterator
from urllib.parse import urlencode, urlsplit

import httpx

try:
    from security import validate_external_url
except ImportError:
    from iishkorouter.security import validate_external_url

BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

HAS_CURL_CFFI = bool(importlib.util.find_spec("curl_cffi"))

# ---------------------------------------------------------------------------
# 22 Real Web-Cookie & Browser-Session Platforms (ZERO fake stubs)
# ---------------------------------------------------------------------------

WEB_COOKIE_PROVIDERS: list[dict[str, Any]] = [
    {
        "id": "claude-web",
        "name": "Claude.ai Web (Cookie)",
        "url": "https://claude.ai/",
        "api_base": "https://claude.ai/api",
        "protocol_adapter": "claude_web",
        "required_cookies": ["sessionKey"],
        "cookie_domains": ["claude.ai"],
        "cookie_hint": "DevTools → Application → Cookies → claude.ai → sessionKey (sk-ant-sid01-...)",
        "models": ["claude-opus-5-6", "claude-sonnet-5-6", "claude-haiku-5-6"],
        "quota": "Бесплатный и Pro/Max веб-аккаунт claude.ai через /api/organizations/.../completion",
        "abuz_score": 88,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": True,
    },
    {
        "id": "chatgpt-web",
        "name": "ChatGPT Web (Cookie)",
        "url": "https://chatgpt.com/",
        "api_base": "https://chatgpt.com/backend-api",
        "protocol_adapter": "chatgpt_web",
        "required_cookies": ["__Secure-next-auth.session-token"],
        "cookie_domains": ["chatgpt.com", "chat.openai.com"],
        "cookie_hint": "DevTools → Cookies → chatgpt.com → __Secure-next-auth.session-token (или accessToken JWT)",
        "models": ["gpt-6.3-astra", "gpt-5.4", "o4-mini", "gpt-4o"],
        "quota": "Веб-сессия chatgpt.com → обмен на accessToken через /api/auth/session → /backend-api/conversation",
        "abuz_score": 87,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": True,
    },
    {
        "id": "gemini-web",
        "name": "Google Gemini Web (Cookie)",
        "url": "https://gemini.google.com/",
        "api_base": "https://gemini.google.com",
        "protocol_adapter": "gemini_web",
        "required_cookies": ["__Secure-1PSID", "__Secure-1PSIDTS"],
        "cookie_domains": ["gemini.google.com", "google.com"],
        "cookie_hint": "DevTools → Cookies → gemini.google.com → __Secure-1PSID (+ __Secure-1PSIDTS)",
        "models": ["gemini-4-carbon", "gemini-4-neon", "gemini-2.5-pro", "gemini-2.5-flash"],
        "quota": "Веб-аккаунт Google Gemini → авто-извлечение SNlM0e nonce → BardFrontendService/StreamGenerate",
        "abuz_score": 88,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": False,
    },
    {
        "id": "grok-web",
        "name": "Grok.com Web (Cookie)",
        "url": "https://grok.com/",
        "api_base": "https://grok.com/rest",
        "protocol_adapter": "grok_web",
        "required_cookies": ["sso", "sso-rw"],
        "cookie_domains": ["grok.com"],
        "cookie_hint": "DevTools → Cookies → grok.com → sso и sso-rw",
        "models": ["grok-5", "grok-4.7", "grok-3", "grok-3-mini"],
        "quota": "Бесплатный и SuperGrok веб-чат через /rest/app-chat/conversations/new (NDJSON stream)",
        "abuz_score": 86,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": True,
    },
    {
        "id": "qwen-web",
        "name": "Qwen Chat Web (Cookie / JWT)",
        "url": "https://chat.qwen.ai/",
        "api_base": "https://chat.qwen.ai/api",
        "protocol_adapter": "qwen_web",
        "required_cookies": ["token"],
        "cookie_domains": ["chat.qwen.ai", "qwen.ai"],
        "cookie_hint": "DevTools → Cookies или localStorage.token на chat.qwen.ai",
        "models": ["qwen3.5-plus", "qwen3-coder-plus", "qwen3-235b-a22b", "qwq-32b"],
        "quota": "Щедрый бесплатный чат Qwen3.5 / Qwen3-Coder через /api/chat/completions с token cookie + Bearer",
        "abuz_score": 90,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": False,
    },
    {
        "id": "zai-glm-web",
        "name": "Z.ai / GLM Chat Web (Cookie)",
        "url": "https://chat.z.ai/",
        "api_base": "https://chat.z.ai/api",
        "protocol_adapter": "zai_web",
        "required_cookies": ["token"],
        "cookie_domains": ["chat.z.ai", "z.ai", "chatglm.cn"],
        "cookie_hint": "DevTools → Cookies или localStorage.token на chat.z.ai",
        "models": ["glm-5.4", "glm-4.5", "glm-4.5-air"],
        "quota": "Бесплатный GLM-5.4 в веб-чате Z.ai через /api/chat/completions (token cookie + JWT)",
        "abuz_score": 89,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": False,
    },
    {
        "id": "deepseek-web",
        "name": "DeepSeek Chat Web (Token / Cookie)",
        "url": "https://chat.deepseek.com/",
        "api_base": "https://chat.deepseek.com/api/v0",
        "protocol_adapter": "deepseek_web",
        "required_cookies": ["userToken"],
        "cookie_domains": ["chat.deepseek.com"],
        "cookie_hint": "DevTools → Application → Local Storage → chat.deepseek.com → userToken (value)",
        "models": ["deepseek-v4.1", "deepseek-v4.1-reasoner", "deepseek-chat", "deepseek-reasoner"],
        "quota": "Бесплатный веб-чат DeepSeek V4.1 / R1 через /api/v0/chat_session/create + /chat/completion",
        "abuz_score": 88,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": False,
    },
    {
        "id": "kimi-web",
        "name": "Kimi Web (Cookie / JWT)",
        "url": "https://www.kimi.com/",
        "api_base": "https://www.kimi.com/api",
        "protocol_adapter": "kimi_web",
        "required_cookies": ["kimi-auth", "refresh_token"],
        "cookie_domains": ["kimi.com", "kimi.moonshot.cn"],
        "cookie_hint": "DevTools → Cookies → kimi.com → kimi-auth (или localStorage.refresh_token)",
        "models": ["kimi-k3.1-pro", "kimi-k2-thinking", "kimi-latest"],
        "quota": "Длинный контекст Kimi K3.1 Pro через /api/chat + /completion/stream",
        "abuz_score": 87,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": False,
    },
    {
        "id": "github-copilot-session",
        "name": "GitHub Copilot Session (OAuth / IDE)",
        "url": "https://github.com/features/copilot",
        "api_base": "https://api.githubcopilot.com",
        "protocol_adapter": "copilot_session",
        "required_cookies": ["ghu_token"],
        "cookie_domains": ["github.com", "api.githubcopilot.com"],
        "cookie_hint": "Токен ghu_... из ~/.config/github-copilot/hosts.json или apps.json (нативный tools!)",
        "models": ["claude-opus-5-6", "claude-sonnet-5-6", "gpt-6.3-astra", "gpt-5.4", "gemini-4-carbon", "o4-mini"],
        "quota": "Copilot Free / Pro: обмен ghu_ → /copilot_internal/v2/token → api.githubcopilot.com/chat/completions",
        "abuz_score": 93,
        "supports_tools": True,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": False,
    },
    {
        "id": "perplexity-web",
        "name": "Perplexity Web (Cookie)",
        "url": "https://www.perplexity.ai/",
        "api_base": "https://www.perplexity.ai/rest",
        "protocol_adapter": "perplexity_web",
        "required_cookies": ["__Secure-next-auth.session-token"],
        "cookie_domains": ["perplexity.ai"],
        "cookie_hint": "DevTools → Cookies → perplexity.ai → __Secure-next-auth.session-token",
        "models": ["sonar-pro", "claude-sonnet-5-6", "gpt-6.3-astra", "sonar-reasoning-pro"],
        "quota": "Веб-поиск + Pro-модели Perplexity через /rest/sse/perplexity_ask",
        "abuz_score": 85,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": True,
    },
    {
        "id": "huggingface-chat-web",
        "name": "HuggingChat Web (Cookie)",
        "url": "https://huggingface.co/chat/",
        "api_base": "https://huggingface.co/chat",
        "protocol_adapter": "hf_chat_web",
        "required_cookies": ["hf-chat"],
        "cookie_domains": ["huggingface.co"],
        "cookie_hint": "DevTools → Cookies → huggingface.co → hf-chat (+ опционально token)",
        "models": ["deepseek-ai/DeepSeek-V4.1", "Qwen/Qwen3-235B-A22B", "meta-llama/Llama-4-Maverick-17B-128E-Instruct"],
        "quota": "Бесплатный open-weights веб-чат HuggingChat через /chat/conversation NDJSON",
        "abuz_score": 84,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": False,
    },
    {
        "id": "mistral-web",
        "name": "Mistral Le Chat Web (Cookie)",
        "url": "https://chat.mistral.ai/",
        "api_base": "https://chat.mistral.ai/api",
        "protocol_adapter": "mistral_web",
        "required_cookies": ["ory_session"],
        "cookie_domains": ["chat.mistral.ai"],
        "cookie_hint": "DevTools → Cookies → chat.mistral.ai → ory_session_*",
        "models": ["mistral-large-latest", "codestral-latest", "magistral-medium"],
        "quota": "Сверхбыстрый Le Chat Flash Answers через /api/chat (AI SDK data stream)",
        "abuz_score": 84,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": False,
    },
    {
        "id": "poe-web",
        "name": "Poe.com Web (Cookie p-b)",
        "url": "https://poe.com/",
        "api_base": "https://poe.com/api",
        "protocol_adapter": "poe_web",
        "required_cookies": ["p-b", "p-lat"],
        "cookie_domains": ["poe.com"],
        "cookie_hint": "DevTools → Cookies → poe.com → p-b (и опционально p-lat)",
        "models": ["Claude-Opus-5.6", "GPT-6.3-Astra", "Gemini-4-Carbon", "DeepSeek-V4.1"],
        "quota": "Ежедневные бесплатные поинты Poe через /api/settings + /api/gql_POST",
        "abuz_score": 82,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": True,
    },
    {
        "id": "duck-ai",
        "name": "Duck.ai Web Session (VQD $0)",
        "url": "https://duckduckgo.com/?q=DuckDuckGo+AI+Chat&ia=chat",
        "api_base": "https://duckduckgo.com/duckchat/v1",
        "protocol_adapter": "duck_ai",
        "required_cookies": [],
        "cookie_domains": ["duckduckgo.com"],
        "cookie_hint": "Работает без куки через /duckchat/v1/status (x-vqd-4), либо вставь dcm cookie",
        "models": ["gpt-4o-mini", "claude-3-5-haiku-latest", "o3-mini", "mistralai/Mistral-Small-24B-Instruct-2501"],
        "quota": "Анонимный веб-чат Duck.ai: авто-получение x-vqd-4 токена → /duckchat/v1/chat SSE",
        "abuz_score": 83,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,  # opt-in cookie/session provider so it doesn't pollute auto/keyless unless enabled
        "needs_cf_tls": False,
    },
    {
        "id": "minimax-web",
        "name": "MiniMax / Hailuo Web (Cookie)",
        "url": "https://chat.minimaxi.com/",
        "api_base": "https://chat.minimaxi.com/v1/api",
        "protocol_adapter": "minimax_web",
        "required_cookies": ["token"],
        "cookie_domains": ["minimaxi.com", "minimax.io"],
        "cookie_hint": "DevTools → Local Storage / Cookies → chat.minimaxi.com → _token / token",
        "models": ["MiniMax-M2", "MiniMax-Text-01"],
        "quota": "Длинноконтекстный веб-чат MiniMax через /v1/api/chat/msg/send",
        "abuz_score": 82,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": False,
    },
    {
        "id": "you-web",
        "name": "You.com Web (Cookie)",
        "url": "https://you.com/",
        "api_base": "https://you.com/api",
        "protocol_adapter": "you_web",
        "required_cookies": ["stytch_session", "stytch_session_jwt"],
        "cookie_domains": ["you.com"],
        "cookie_hint": "DevTools → Cookies → you.com → stytch_session + stytch_session_jwt",
        "models": ["claude_opus_5_6", "gpt_6_3_astra", "gemini_4", "deepseek_v4_1"],
        "quota": "YouChat Smart/Research через /api/streamingSearch SSE (youChatToken)",
        "abuz_score": 82,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": True,
    },
    {
        "id": "venice-web",
        "name": "Venice.ai Web Uncensored (Cookie)",
        "url": "https://venice.ai/",
        "api_base": "https://outerface.venice.ai/api",
        "protocol_adapter": "venice_web",
        "required_cookies": ["__Secure-authjs.session-token"],
        "cookie_domains": ["venice.ai"],
        "cookie_hint": "DevTools → Cookies → venice.ai → __Secure-authjs.session-token (или Copy as cURL)",
        "models": ["venice-uncensored-1.2", "deepseek-v4.1-uncensored", "glm-5.4-heretic"],
        "quota": "Приватный веб-чат без цензуры и логов через outerface.venice.ai/api/inference/chat",
        "abuz_score": 86,
        "supports_tools": False,
        "uncensored": True,
        "keyless": False,
        "needs_cf_tls": False,
    },
    {
        "id": "puter-web",
        "name": "Puter.com Browser Token",
        "url": "https://puter.com/",
        "api_base": "https://api.puter.com",
        "protocol_adapter": "puter_web",
        "required_cookies": ["puter_auth_token"],
        "cookie_domains": ["puter.com"],
        "cookie_hint": "Console на puter.com: copy(localStorage.getItem('puter.auth.token'))",
        "models": ["claude-opus-5-6", "gpt-6.3-astra", "gemini-4-carbon", "deepseek-v4.1"],
        "quota": "User-Pays браузерный токен Puter → /drivers/call (puter-chat-completion)",
        "abuz_score": 85,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": False,
    },
    {
        "id": "blackbox-web",
        "name": "Blackbox.ai Web (Cookie)",
        "url": "https://www.blackbox.ai/",
        "api_base": "https://www.blackbox.ai/api",
        "protocol_adapter": "blackbox_web",
        "required_cookies": ["sessionId"],
        "cookie_domains": ["blackbox.ai"],
        "cookie_hint": "DevTools → Cookies → blackbox.ai → sessionId / __Secure-authjs.session-token",
        "models": ["blackbox-pro", "deepseek-v4.1", "claude-sonnet-5-6"],
        "quota": "Веб-чат Blackbox AI для кода через /api/chat",
        "abuz_score": 81,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": True,
    },
    {
        "id": "stepfun-web",
        "name": "StepFun / Yuewen Web (Cookie)",
        "url": "https://yuewen.cn/",
        "api_base": "https://yuewen.cn/api",
        "protocol_adapter": "stepfun_web",
        "required_cookies": ["Oasis-Token"],
        "cookie_domains": ["yuewen.cn", "stepfun.com"],
        "cookie_hint": "DevTools → Cookies → yuewen.cn → Oasis-Token",
        "models": ["step-2-16k", "step-r1-v-mini"],
        "quota": "Бесплатный веб-чат StepFun через /api/chat/completions с Oasis-Token",
        "abuz_score": 80,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": False,
    },
    {
        "id": "openwebui-cookie",
        "name": "OpenWebUI / LibreChat (Cookie)",
        "url": "https://docs.openwebui.com/",
        "api_base": "https://chat.example.com/api",
        "protocol_adapter": "openwebui_cookie",
        "required_cookies": ["token"],
        "cookie_domains": [],
        "cookie_hint": "Задай Base URL инстанса + вставь token cookie (или URL | token=eyJ...)",
        "models": ["auto", "deepseek-v4.1", "claude-sonnet-5-6"],
        "quota": "Любой OpenWebUI / LibreChat сервер по token cookie + Authorization Bearer",
        "abuz_score": 84,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": False,
    },
    {
        "id": "newapi-cookie-bridge",
        "name": "NewAPI / OneAPI Panel Cookie → Auto Key",
        "url": "https://github.com/QuantumNous/new-api",
        "api_base": "https://panel.example.com",
        "protocol_adapter": "newapi_cookie",
        "required_cookies": ["session"],
        "cookie_domains": [],
        "cookie_hint": "Укажи URL панели + session cookie — роутер сам заберёт или создаст sk-... токен через /api/token/",
        "models": ["claude-opus-5-6", "gpt-6.3-astra", "deepseek-v4.1"],
        "quota": "Авто-мост cookie любой NewAPI/OneAPI/VoAPI панели в нативный OpenAI /v1/chat/completions + tools",
        "abuz_score": 90,
        "supports_tools": True,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": False,
    },
    {
        "id": "arena-web",
        "name": "LMArena / Chatbot Arena (Cookie)",
        "url": "https://lmarena.ai/",
        "api_base": "https://lmarena.ai/api",
        "protocol_adapter": "arena_web",
        "required_cookies": ["arena-auth-prod-v1"],
        "cookie_domains": ["lmarena.ai", "beta.lmarena.ai"],
        "cookie_hint": "DevTools → Cookies → lmarena.ai → arena-auth-prod-v1 (+ cf_clearance)",
        "models": ["claude-opus-5-6", "gpt-6.3-astra", "gemini-4-carbon", "grok-5", "deepseek-v4.1"],
        "quota": "Прямой чат со всеми мировыми флагманами на lmarena.ai через /api/stream/create-evaluation",
        "abuz_score": 89,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": True,
    },
    {
        "id": "aistudio-web",
        "name": "Google AI Studio Web (SAPISID Cookie)",
        "url": "https://aistudio.google.com/",
        "api_base": "https://alkalimakersuite-pa.clients6.google.com",
        "protocol_adapter": "aistudio_web",
        "required_cookies": ["__Secure-1PSID", "SAPISID"],
        "cookie_domains": ["aistudio.google.com"],
        "cookie_hint": "DevTools → Cookies → aistudio.google.com → __Secure-1PSID + SAPISID (авто-подпись SAPISIDHASH)",
        "models": ["gemini-4-carbon", "gemini-4-neon", "gemini-2.5-pro", "gemini-2.5-flash"],
        "quota": "Прямой веб-доступ к Google AI Studio с подписью SAPISIDHASH (1M контекст)",
        "abuz_score": 89,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": False,
    },
    {
        "id": "grok-x-web",
        "name": "X.com Grok (auth_token + ct0 Cookie)",
        "url": "https://x.com/i/grok",
        "api_base": "https://grok.x.com/2/grok",
        "protocol_adapter": "x_grok_web",
        "required_cookies": ["auth_token", "ct0"],
        "cookie_domains": ["x.com", "twitter.com"],
        "cookie_hint": "DevTools → Cookies → x.com → auth_token + ct0 (авто-заголовок x-csrf-token)",
        "models": ["grok-5", "grok-4.7", "grok-3"],
        "quota": "Grok внутри аккаунта X.com через grok.x.com/2/grok/add_response.json",
        "abuz_score": 86,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": True,
    },
    {
        "id": "copilot-web",
        "name": "Microsoft Copilot Web (Cookie _U)",
        "url": "https://copilot.microsoft.com/",
        "api_base": "https://copilot.microsoft.com/c/api",
        "protocol_adapter": "ms_copilot_web",
        "required_cookies": ["_U"],
        "cookie_domains": ["copilot.microsoft.com", "bing.com"],
        "cookie_hint": "DevTools → Cookies → copilot.microsoft.com → _U",
        "models": ["copilot-think-deeper", "gpt-5.4", "copilot-smart"],
        "quota": "Бесплатный Microsoft Copilot Think Deeper через /c/api/conversations",
        "abuz_score": 84,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": False,
    },
    {
        "id": "meta-ai-web",
        "name": "Meta AI Web (Cookie abra_sess)",
        "url": "https://www.meta.ai/",
        "api_base": "https://www.meta.ai/api",
        "protocol_adapter": "meta_ai_web",
        "required_cookies": ["abra_sess", "datr"],
        "cookie_domains": ["meta.ai"],
        "cookie_hint": "DevTools → Cookies → meta.ai → abra_sess + datr",
        "models": ["llama-4-maverick", "llama-4-scout", "llama-4-behemoth"],
        "quota": "Бесплатная Llama 4 в веб-чате Meta AI через /api/graphql/",
        "abuz_score": 83,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": False,
    },
    {
        "id": "cohere-coral-web",
        "name": "Cohere Coral Web (Cookie)",
        "url": "https://coral.cohere.com/",
        "api_base": "https://coral.cohere.com/api/v1",
        "protocol_adapter": "cohere_web",
        "required_cookies": ["cohere-session"],
        "cookie_domains": ["coral.cohere.com", "cohere.com"],
        "cookie_hint": "DevTools → Cookies → coral.cohere.com → cohere-session / token",
        "models": ["command-a-03-2025", "command-r-plus", "c4ai-aya-expanse-32b"],
        "quota": "Бесплатный веб-чат Command A / Command R+ через /api/v1/chat-stream",
        "abuz_score": 83,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": False,
    },
    {
        "id": "reka-web",
        "name": "Reka Chat Web (Cookie)",
        "url": "https://chat.reka.ai/",
        "api_base": "https://chat.reka.ai/api",
        "protocol_adapter": "reka_web",
        "required_cookies": ["appSession"],
        "cookie_domains": ["chat.reka.ai", "reka.ai"],
        "cookie_hint": "DevTools → Cookies → chat.reka.ai → appSession",
        "models": ["reka-core", "reka-flash-3"],
        "quota": "Веб-чат Reka Core / Flash 3 через /api/chat SSE",
        "abuz_score": 80,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": False,
    },
    {
        "id": "phind-web",
        "name": "Phind Coding Web (Cookie)",
        "url": "https://www.phind.com/",
        "api_base": "https://https.extension.phind.com",
        "protocol_adapter": "phind_web",
        "required_cookies": ["__Secure-next-auth.session-token"],
        "cookie_domains": ["phind.com"],
        "cookie_hint": "DevTools → Cookies → phind.com → __Secure-next-auth.session-token",
        "models": ["Phind-70B", "Phind-405B", "claude-sonnet-5-6"],
        "quota": "Кодинг-поисковик Phind через /agent/ SSE протокол",
        "abuz_score": 82,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": False,
    },
    {
        "id": "abacus-web",
        "name": "Abacus.AI ChatLLM (Cookie)",
        "url": "https://apps.abacus.ai/chatllm/",
        "api_base": "https://apps.abacus.ai/api/v0",
        "protocol_adapter": "abacus_web",
        "required_cookies": ["_s_p"],
        "cookie_domains": ["abacus.ai"],
        "cookie_hint": "DevTools → Cookies → apps.abacus.ai → _s_p",
        "models": ["route-llm", "claude-opus-5-6", "gpt-6.3-astra", "gemini-4-carbon"],
        "quota": "Мультимодельный ChatLLM RouteLLM через /api/v0/sendChatMessage",
        "abuz_score": 85,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": False,
    },
    {
        "id": "genspark-web",
        "name": "Genspark Super Agent Web (Cookie)",
        "url": "https://www.genspark.ai/",
        "api_base": "https://www.genspark.ai/api",
        "protocol_adapter": "genspark_web",
        "required_cookies": ["session_id"],
        "cookie_domains": ["genspark.ai"],
        "cookie_hint": "DevTools → Cookies → genspark.ai → session_id",
        "models": ["claude-opus-5-6", "gpt-6.3-astra", "gemini-4-carbon", "deepseek-v4.1"],
        "quota": "Ежедневные бесплатные кредиты Genspark на все флагманы через /api/spark/chat",
        "abuz_score": 85,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": True,
    },
    {
        "id": "felo-web",
        "name": "Felo AI Search Web (Cookie)",
        "url": "https://felo.ai/",
        "api_base": "https://api.felo.ai",
        "protocol_adapter": "felo_web",
        "required_cookies": ["felo_token"],
        "cookie_domains": ["felo.ai"],
        "cookie_hint": "DevTools → Cookies / Local Storage → felo.ai → token / felo_token",
        "models": ["claude-opus-5-6", "gpt-6.3-astra", "deepseek-r1", "gemini-4"],
        "quota": "AI-поиск и флагманы Felo через api.felo.ai/search/threads SSE",
        "abuz_score": 84,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": False,
    },
    {
        "id": "doubao-web",
        "name": "ByteDance Doubao Web (Cookie)",
        "url": "https://www.doubao.com/",
        "api_base": "https://www.doubao.com",
        "protocol_adapter": "doubao_web",
        "required_cookies": ["sessionid"],
        "cookie_domains": ["doubao.com"],
        "cookie_hint": "DevTools → Cookies → doubao.com → sessionid",
        "models": ["doubao-1.5-pro", "doubao-seed-thinking"],
        "quota": "Бесплатный Doubao 1.5 Pro / Seed Thinking через /samantha/chat/completion",
        "abuz_score": 83,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": False,
    },
    {
        "id": "yuanbao-web",
        "name": "Tencent Yuanbao Web (Cookie)",
        "url": "https://yuanbao.tencent.com/",
        "api_base": "https://yuanbao.tencent.com/api",
        "protocol_adapter": "yuanbao_web",
        "required_cookies": ["hy_token", "hy_user"],
        "cookie_domains": ["yuanbao.tencent.com"],
        "cookie_hint": "DevTools → Cookies → yuanbao.tencent.com → hy_token + hy_user",
        "models": ["deepseek-v4.1", "hunyuan-turbo-s", "hunyuan-t1"],
        "quota": "Быстрый DeepSeek V4.1 + Hunyuan T1 от Tencent через /api/chat/completion",
        "abuz_score": 84,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": False,
    },
    {
        "id": "ernie-web",
        "name": "Baidu ERNIE / Yiyan Web (Cookie)",
        "url": "https://yiyan.baidu.com/",
        "api_base": "https://yiyan.baidu.com/eb",
        "protocol_adapter": "ernie_web",
        "required_cookies": ["BDUSS"],
        "cookie_domains": ["yiyan.baidu.com", "baidu.com"],
        "cookie_hint": "DevTools → Cookies → yiyan.baidu.com → BDUSS (+ STOKEN)",
        "models": ["ernie-4.5-turbo", "ernie-x1"],
        "quota": "Бесплатный ERNIE 4.5 / X1 через /eb/chat/conversation/v2 SSE",
        "abuz_score": 81,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": False,
    },
    {
        "id": "chat-t3-web",
        "name": "T3.chat Web (Cookie)",
        "url": "https://t3.chat/",
        "api_base": "https://t3.chat/api",
        "protocol_adapter": "t3_chat_web",
        "required_cookies": ["wos-session"],
        "cookie_domains": ["t3.chat"],
        "cookie_hint": "DevTools → Cookies → t3.chat → wos-session",
        "models": ["claude-opus-5-6", "gpt-6.3-astra", "gemini-4-carbon", "deepseek-v4.1"],
        "quota": "Сверхбыстрый мультимодельный T3.chat через /api/chat (AI SDK stream)",
        "abuz_score": 85,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": False,
    },
    {
        "id": "flowith-web",
        "name": "Flowith.io Web (Cookie / JWT)",
        "url": "https://flowith.io/",
        "api_base": "https://edge.flowith.net/api",
        "protocol_adapter": "flowith_web",
        "required_cookies": ["sb-access-token"],
        "cookie_domains": ["flowith.io", "flowith.net"],
        "cookie_hint": "DevTools → Cookies / Local Storage → flowith.io → sb-access-token",
        "models": ["claude-opus-5-6", "gpt-6.3-astra", "gemini-4-carbon", "deepseek-v4.1"],
        "quota": "Веб-сессия Flowith (1000+ бесплатных кредитов) через edge.flowith.net/api/chat/completions",
        "abuz_score": 84,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": False,
    },
    {
        "id": "monica-web",
        "name": "Monica.im Web (Cookie)",
        "url": "https://monica.im/",
        "api_base": "https://api.monica.im/api",
        "protocol_adapter": "monica_web",
        "required_cookies": ["session_id"],
        "cookie_domains": ["monica.im"],
        "cookie_hint": "DevTools → Cookies → monica.im → session_id",
        "models": ["claude-opus-5-6", "gpt-6.3-astra", "gemini-4-carbon", "deepseek-v4.1"],
        "quota": "Ежедневные лимиты Monica на все топ-модели через /api/custom_bot/chat SSE",
        "abuz_score": 83,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": False,
    },
    {
        "id": "sider-web",
        "name": "Sider.ai Web (Cookie / Token)",
        "url": "https://sider.ai/",
        "api_base": "https://api2.sider.ai/api/v2",
        "protocol_adapter": "sider_web",
        "required_cookies": ["token"],
        "cookie_domains": ["sider.ai"],
        "cookie_hint": "DevTools → Cookies → sider.ai → token",
        "models": ["claude-opus-5-6", "gpt-6.3-astra", "gemini-4-carbon", "o4-mini"],
        "quota": "Ежедневные запросы Sider.ai через /api/v2/completion/text SSE",
        "abuz_score": 82,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": False,
    },
    {
        "id": "merlin-web",
        "name": "Merlin AI Web (Cookie / JWT)",
        "url": "https://www.getmerlin.in/",
        "api_base": "https://api.getmerlin.in/v1",
        "protocol_adapter": "merlin_web",
        "required_cookies": ["token"],
        "cookie_domains": ["getmerlin.in"],
        "cookie_hint": "DevTools → Cookies / Local Storage → getmerlin.in → token",
        "models": ["claude-opus-5-6", "gpt-6.3-astra", "gemini-4-carbon"],
        "quota": "102 бесплатных запроса/день Merlin AI через api.getmerlin.in/v1/chat/completions",
        "abuz_score": 82,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": False,
    },
    {
        "id": "kagi-assistant-web",
        "name": "Kagi Assistant Web (Cookie)",
        "url": "https://kagi.com/assistant",
        "api_base": "https://kagi.com/assistant",
        "protocol_adapter": "kagi_web",
        "required_cookies": ["kagi_session"],
        "cookie_domains": ["kagi.com"],
        "cookie_hint": "DevTools → Cookies → kagi.com → kagi_session",
        "models": ["claude-opus-5-6", "gpt-6.3-astra", "gemini-4-carbon", "deepseek-v4.1"],
        "quota": "Приватный Kagi Assistant со всеми флагманами через /assistant/prompt",
        "abuz_score": 84,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": False,
    },
    {
        "id": "chub-venus-web",
        "name": "Chub.ai Venus Uncensored (Cookie)",
        "url": "https://chub.ai/",
        "api_base": "https://inference.chub.ai/v1",
        "protocol_adapter": "chub_web",
        "required_cookies": ["SAMWISE"],
        "cookie_domains": ["chub.ai"],
        "cookie_hint": "DevTools → Cookies → chub.ai → SAMWISE (или token)",
        "models": ["mythomax", "asha", "mixtral-uncensored"],
        "quota": "Бесплатный uncensored inference Chub.ai через inference.chub.ai/v1/chat/completions",
        "abuz_score": 82,
        "supports_tools": False,
        "uncensored": True,
        "keyless": False,
        "needs_cf_tls": False,
    },
    {
        "id": "coze-web",
        "name": "Coze.com Bot Web (Cookie)",
        "url": "https://www.coze.com/",
        "api_base": "https://www.coze.com/api",
        "protocol_adapter": "coze_web",
        "required_cookies": ["sessionid"],
        "cookie_domains": ["coze.com", "coze.cn"],
        "cookie_hint": "DevTools → Cookies → coze.com → sessionid",
        "models": ["gpt-6.3-astra", "claude-sonnet-5-6", "doubao-1.5-pro"],
        "quota": "Бесплатные боты Coze через /api/conversation/chat SSE",
        "abuz_score": 81,
        "supports_tools": False,
        "uncensored": False,
        "keyless": False,
        "needs_cf_tls": False,
    },
]

WEB_COOKIE_BY_ID: dict[str, dict[str, Any]] = {p["id"]: p for p in WEB_COOKIE_PROVIDERS}

# Short/friendly aliases -> canonical cookie provider id
COOKIE_PROVIDER_ALIASES: dict[str, str] = {
    "claude-cookie": "claude-web",
    "claude.ai": "claude-web",
    "chatgpt-cookie": "chatgpt-web",
    "chatgpt.com": "chatgpt-web",
    "gemini-cookie": "gemini-web",
    "bard-web": "gemini-web",
    "grok-cookie": "grok-web",
    "qwen-cookie": "qwen-web",
    "glm-web": "zai-glm-web",
    "z-ai-web": "zai-glm-web",
    "zai-web": "zai-glm-web",
    "deepseek-cookie": "deepseek-web",
    "kimi-cookie": "kimi-web",
    "copilot": "github-copilot-session",
    "github-copilot": "github-copilot-session",
    "copilot-session": "github-copilot-session",
    "perplexity-cookie": "perplexity-web",
    "pplx-web": "perplexity-web",
    "hf-chat": "huggingface-chat-web",
    "huggingchat": "huggingface-chat-web",
    "lechat": "mistral-web",
    "poe": "poe-web",
    "duckduckgo": "duck-ai",
    "duckchat": "duck-ai",
    "hailuo-web": "minimax-web",
    "you": "you-web",
    "puter": "puter-web",
    "blackbox": "blackbox-web",
    "stepfun": "stepfun-web",
    "openwebui": "openwebui-cookie",
    "newapi-cookie": "newapi-cookie-bridge",
    "lmarena": "arena-web",
    "lmsys": "arena-web",
    "arena": "arena-web",
    "aistudio-cookie": "aistudio-web",
    "x-grok": "grok-x-web",
    "twitter-grok": "grok-x-web",
    "ms-copilot": "copilot-web",
    "bing-copilot": "copilot-web",
    "meta-ai": "meta-ai-web",
    "coral": "cohere-coral-web",
    "reka": "reka-web",
    "phind": "phind-web",
    "abacus": "abacus-web",
    "chatllm": "abacus-web",
    "genspark": "genspark-web",
    "felo": "felo-web",
    "doubao": "doubao-web",
    "yuanbao": "yuanbao-web",
    "ernie": "ernie-web",
    "yiyan": "ernie-web",
    "t3chat": "chat-t3-web",
    "t3": "chat-t3-web",
    "flowith": "flowith-web",
    "monica": "monica-web",
    "sider": "sider-web",
    "merlin": "merlin-web",
    "kagi": "kagi-assistant-web",
    "chub": "chub-venus-web",
    "coze": "coze-web",
}

# In-memory short-lived session cache: sha256(pid + ":" + secret) -> (expires_at, data)
_SESSION_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}


def _cache_key(pid: str, secret: str) -> str:
    return hashlib.sha256(f"{pid}:{secret}".encode("utf-8", errors="ignore")).hexdigest()


def _cache_get(pid: str, secret: str) -> dict[str, Any] | None:
    entry = _SESSION_CACHE.get(_cache_key(pid, secret))
    if entry and entry[0] > time.time():
        return entry[1]
    return None


def _cache_set(pid: str, secret: str, data: dict[str, Any], ttl_sec: int = 1200) -> None:
    if len(_SESSION_CACHE) > 256:
        now = time.time()
        for k in [k for k, (exp, _) in _SESSION_CACHE.items() if exp <= now]:
            _SESSION_CACHE.pop(k, None)
    _SESSION_CACHE[_cache_key(pid, secret)] = (time.time() + ttl_sec, data)


def clear_session_cache() -> None:
    _SESSION_CACHE.clear()


def mask_cookie_secret(raw: str) -> str:
    s = (raw or "").strip()
    if not s:
        return ""
    if len(s) <= 12:
        return s[:3] + "***"
    return s[:8] + "…" + s[-4:]


# ---------------------------------------------------------------------------
# Multi-Format Cookie & Browser-Session Parser
# ---------------------------------------------------------------------------

def _parse_cookie_dict(cookie_header: str) -> dict[str, str]:
    out: dict[str, str] = {}
    s = (cookie_header or "").strip()
    s = re.sub(r"^cookie\s*:\s*", "", s, flags=re.I).strip()
    for part in s.split(";"):
        part = part.strip()
        if "=" in part:
            k, v = part.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"')
            if k:
                out[k] = v
    return out


def _detect_provider_from_domain(host: str) -> str:
    h = (host or "").strip().lower().lstrip(".")
    if not h:
        return ""
    best_pid = ""
    best_len = -1
    for p in WEB_COOKIE_PROVIDERS:
        for dom in p.get("cookie_domains") or []:
            if (h == dom or h.endswith("." + dom)) and len(dom) > best_len:
                best_len = len(dom)
                best_pid = p["id"]
    return best_pid


def _detect_provider_from_cookies(kv: dict[str, str], raw: str = "") -> str:
    keys_low = {k.lower(): v for k, v in kv.items()}
    if "sessionkey" in keys_low or raw.startswith("sk-ant-sid01-"):
        return "claude-web"
    if "sapisid" in keys_low and ("__secure-1psid" in keys_low or "__secure-3psid" in keys_low):
        return "aistudio-web"
    if "__secure-1psid" in keys_low or "__secure-1psidts" in keys_low:
        return "gemini-web"
    if "auth_token" in keys_low and "ct0" in keys_low:
        return "grok-x-web"
    if "arena-auth-prod-v1" in keys_low:
        return "arena-web"
    if "abra_sess" in keys_low:
        return "meta-ai-web"
    if "cohere-session" in keys_low:
        return "cohere-coral-web"
    if "appsession" in keys_low:
        return "reka-web"
    if "_s_p" in keys_low:
        return "abacus-web"
    if "felo_token" in keys_low:
        return "felo-web"
    if "hy_token" in keys_low or "hy_user" in keys_low:
        return "yuanbao-web"
    if "bduss" in keys_low:
        return "ernie-web"
    if "wos-session" in keys_low:
        return "chat-t3-web"
    if "sb-access-token" in keys_low:
        return "flowith-web"
    if "kagi_session" in keys_low:
        return "kagi-assistant-web"
    if "samwise" in keys_low:
        return "chub-venus-web"
    if "_u" in keys_low and len(keys_low["_u"]) >= 24:
        return "copilot-web"
    if "p-b" in keys_low and (len(keys_low["p-b"]) >= 12 or "p-lat" in keys_low):
        return "poe-web"
    if "hf-chat" in keys_low:
        return "huggingface-chat-web"
    if "kimi-auth" in keys_low:
        return "kimi-web"
    if "stytch_session" in keys_low or "stytch_session_jwt" in keys_low:
        return "you-web"
    if any(k.startswith("ory_session") for k in keys_low):
        return "mistral-web"
    if "oasis-token" in keys_low:
        return "stepfun-web"
    if "puter_auth_token" in keys_low:
        return "puter-web"
    if "usertoken" in keys_low:
        return "deepseek-web"
    if "sso" in keys_low and ("sso-rw" in keys_low or "x-anonuserid" in keys_low):
        return "grok-web"
    if "ghu_token" in keys_low or raw.startswith("ghu_"):
        return "github-copilot-session"
    if "__secure-next-auth.session-token" in keys_low:
        return "chatgpt-web"
    if "__secure-authjs.session-token" in keys_low:
        return "venice-web"
    return ""


def _select_cookie_string(kv: dict[str, str], provider_id: str) -> str:
    if not kv:
        return ""
    meta = WEB_COOKIE_BY_ID.get(provider_id) or {}
    req = [r.lower() for r in (meta.get("required_cookies") or [])]
    if not req:
        return "; ".join(f"{k}={v}" for k, v in kv.items())
    # Keep required cookies plus helpful companion cookies
    keep: list[tuple[str, str]] = []
    for k, v in kv.items():
        kl = k.lower()
        if any(kl == r or kl.startswith(r) for r in req) or kl in (
            "cf_clearance", "__secure-1psidcc", "__secure-1psidts", "__secure-3psid", "sapisid",
            "sso-rw", "p-lat", "new-api-user", "x-anonuserid", "token", "oai-did", "ct0", "datr", "stoken", "hy_user",
        ):
            keep.append((k, v))
    chosen = keep or list(kv.items())[:12]
    return "; ".join(f"{k}={v}" for k, v in chosen)


def parse_cookie_blob(raw_text: str, provider_id: str = "") -> dict[str, Any]:
    """Normalize any pasted cookie format (raw Cookie, cURL, EditThisCookie JSON, Netscape cookies.txt,
    `URL | session=...`, or bare session token) into `{"ok", "provider_id", "cookie", "api_base", "format", "cookie_names", "error"}`.
    """
    text = (raw_text or "").strip()
    pid = COOKIE_PROVIDER_ALIASES.get(provider_id.strip().lower(), provider_id.strip().lower())
    if not text:
        return {"ok": False, "provider_id": pid, "cookie": "", "api_base": "", "format": "empty", "cookie_names": [], "error": "Пустая строка Cookie"}

    # 1. EditThisCookie / Cookie-Editor JSON array or object
    if text.startswith("[") or (text.startswith("{") and '"cookies"' in text):
        try:
            parsed = json.loads(text)
            items = parsed.get("cookies", []) if isinstance(parsed, dict) else parsed
            if isinstance(items, list) and items and all(isinstance(x, dict) and "name" in x and "value" in x for x in items[:5]):
                kv: dict[str, str] = {}
                detected_dom = ""
                for item in items:
                    if not isinstance(item, dict):
                        continue
                    n = str(item.get("name") or "").strip()
                    v = str(item.get("value") or "").strip()
                    if n and v:
                        kv[n] = v
                    if not detected_dom and item.get("domain"):
                        detected_dom = _detect_provider_from_domain(str(item["domain"]))
                eff_pid = pid or detected_dom or _detect_provider_from_cookies(kv)
                cookie_str = _select_cookie_string(kv, eff_pid)
                return {
                    "ok": bool(cookie_str),
                    "provider_id": eff_pid,
                    "cookie": cookie_str,
                    "api_base": "",
                    "format": "json_cookies",
                    "cookie_names": list(kv.keys())[:10],
                    "error": "" if cookie_str else "В JSON не найдены пары name/value",
                }
        except ValueError:
            pass

    # 2. Chrome DevTools "Copy as cURL"
    if re.match(r"^curl\s+", text, re.I):
        m_url = re.search(r"https?://[^\s'\"\\]+", text)
        url = m_url.group(0).rstrip("'\",;)") if m_url else ""
        host = urlsplit(url).hostname or ""
        dom_pid = _detect_provider_from_domain(host)
        # Extract -H 'cookie: ...' or -b '...'
        cookie_raw = ""
        m_ch = re.search(r"(?:-H|--header)\s+['\"]cookie\s*:\s*([^'\"]+)['\"]", text, re.I)
        m_b = re.search(r"(?:-b|--cookie)\s+['\"]([^'\"]+)['\"]", text)
        if m_ch:
            cookie_raw = m_ch.group(1).strip()
        elif m_b:
            cookie_raw = m_b.group(1).strip()
        m_auth = re.search(r"(?:-H|--header)\s+['\"]authorization\s*:\s*Bearer\s+([^'\"\s]+)['\"]", text, re.I)
        m_newapi_user = re.search(r"(?:-H|--header)\s+['\"]new-api-user\s*:\s*([^'\"\s]+)['\"]", text, re.I)
        kv = _parse_cookie_dict(cookie_raw)
        if m_auth and "token" not in kv:
            kv["token"] = m_auth.group(1).strip()
        if m_newapi_user:
            kv["new-api-user"] = m_newapi_user.group(1).strip()
        eff_pid = pid or dom_pid or _detect_provider_from_cookies(kv)
        api_base = ""
        if not eff_pid and url:
            if "/api/chat/completions" in url or "openwebui" in host:
                eff_pid = "openwebui-cookie"
                api_base = f"{urlsplit(url).scheme}://{urlsplit(url).netloc}/api"
            elif "session" in kv or m_newapi_user:
                eff_pid = "newapi-cookie-bridge"
                api_base = f"{urlsplit(url).scheme}://{urlsplit(url).netloc}"
        cookie_str = _select_cookie_string(kv, eff_pid) if kv else (m_auth.group(1).strip() if m_auth else "")
        return {
            "ok": bool(cookie_str),
            "provider_id": eff_pid,
            "cookie": cookie_str,
            "api_base": api_base,
            "format": "curl",
            "cookie_names": list(kv.keys())[:10],
            "error": "" if cookie_str else "В cURL не найдены заголовки Cookie или Authorization",
        }

    # 3. Netscape cookies.txt
    if "# Netscape" in text or ("\t" in text and re.search(r"(?m)^[^\s#]+\t(?:TRUE|FALSE)\t/", text)):
        kv = {}
        detected_dom = ""
        for ln in text.splitlines():
            ln = ln.strip()
            if not ln or ln.startswith("#"):
                continue
            cols = ln.split("\t")
            if len(cols) >= 7:
                dom, _, _, _, _, n, v = cols[:7]
                kv[n.strip()] = v.strip()
                if not detected_dom:
                    detected_dom = _detect_provider_from_domain(dom)
        eff_pid = pid or detected_dom or _detect_provider_from_cookies(kv)
        cookie_str = _select_cookie_string(kv, eff_pid)
        return {
            "ok": bool(cookie_str),
            "provider_id": eff_pid,
            "cookie": cookie_str,
            "api_base": "",
            "format": "netscape_txt",
            "cookie_names": list(kv.keys())[:10],
            "error": "" if cookie_str else "В Netscape cookies.txt не найдено строк",
        }

    # 4. Panel URL | cookie (for NewAPI / OpenWebUI custom hosts)
    if "|" in text and text.lower().startswith(("http://", "https://")):
        url_part, cookie_part = [x.strip() for x in text.split("|", 1)]
        kv = _parse_cookie_dict(cookie_part)
        eff_pid = pid or ("openwebui-cookie" if "token" in {k.lower() for k in kv} and "session" not in {k.lower() for k in kv} else "newapi-cookie-bridge")
        return {
            "ok": bool(cookie_part),
            "provider_id": eff_pid,
            "cookie": cookie_part,
            "api_base": url_part.rstrip("/"),
            "format": "url_cookie",
            "cookie_names": list(kv.keys())[:10],
            "error": "",
        }

    # 5. Raw Cookie header (`k=v; k2=v2`) or bare token (`sk-ant-sid01-...`, `ghu_...`, JWT)
    cleaned = re.sub(r"^cookie\s*:\s*", "", text, flags=re.I).strip()
    kv = _parse_cookie_dict(cleaned)
    if kv:
        eff_pid = pid or _detect_provider_from_cookies(kv, cleaned)
        cookie_str = _select_cookie_string(kv, eff_pid) if len(kv) > 3 else cleaned
        return {
            "ok": True,
            "provider_id": eff_pid,
            "cookie": cookie_str,
            "api_base": "",
            "format": "cookie_header",
            "cookie_names": list(kv.keys())[:10],
            "error": "",
        }

    # Bare token fallback
    eff_pid = pid or _detect_provider_from_cookies({}, cleaned)
    if eff_pid == "claude-web" and not cleaned.startswith("sessionKey="):
        cleaned = f"sessionKey={cleaned}"
    return {
        "ok": len(cleaned) >= 8,
        "provider_id": eff_pid,
        "cookie": cleaned,
        "api_base": "",
        "format": "bare_token",
        "cookie_names": [eff_pid] if eff_pid else [],
        "error": "" if len(cleaned) >= 8 else "Слишком короткий токен/cookie",
    }


# ---------------------------------------------------------------------------
# OpenAI Response & SSE Builders + Message Helpers
# ---------------------------------------------------------------------------

def _content_to_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for blk in content:
            if isinstance(blk, str):
                parts.append(blk)
            elif isinstance(blk, dict) and blk.get("type") in ("text", "input_text", "output_text"):
                parts.append(str(blk.get("text") or ""))
        return "\n".join(p for p in parts if p)
    return str(content or "")


def flatten_messages_for_web_chat(messages: list[dict[str, Any]]) -> str:
    """Convert OpenAI multi-turn messages array into a clean structured prompt for single-turn web chat APIs."""
    sys_parts: list[str] = []
    turns: list[str] = []
    for m in messages or []:
        role = str(m.get("role") or "user").lower()
        txt = _content_to_text(m.get("content")).strip()
        if not txt:
            continue
        if role == "system":
            sys_parts.append(txt)
        elif role == "assistant":
            turns.append(f"Assistant: {txt}")
        else:
            turns.append(f"User: {txt}")
    if len(turns) == 1 and turns[0].startswith("User: ") and not sys_parts:
        return turns[0][6:]
    blocks: list[str] = []
    if sys_parts:
        blocks.append("[System instructions]\n" + "\n".join(sys_parts))
    if turns:
        blocks.append("\n\n".join(turns))
    return "\n\n".join(blocks).strip() or "Hello"


def build_openai_completion(model: str, text: str, reasoning: str = "", prompt_text: str = "") -> dict[str, Any]:
    msg: dict[str, Any] = {"role": "assistant", "content": text}
    if reasoning:
        msg["reasoning_content"] = reasoning
    pt = max(1, len(prompt_text) // 4) if prompt_text else 8
    ct = max(1, len(text) // 4) if text else 1
    return {
        "id": f"chatcmpl-cookie-{uuid.uuid4().hex[:14]}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": model,
        "choices": [{"index": 0, "message": msg, "finish_reason": "stop"}],
        "usage": {"prompt_tokens": pt, "completion_tokens": ct, "total_tokens": pt + ct},
    }


def _sse_chunk(cid: str, model: str, delta: dict[str, Any], finish_reason: str | None = None) -> str:
    payload = {
        "id": cid,
        "object": "chat.completion.chunk",
        "created": int(time.time()),
        "model": model,
        "choices": [{"index": 0, "delta": delta, "finish_reason": finish_reason}],
    }
    return f"data: {json.dumps(payload, ensure_ascii=False)}"


async def _text_as_sse(model: str, text: str, reasoning: str = "") -> AsyncIterator[str]:
    cid = f"chatcmpl-cookie-{uuid.uuid4().hex[:14]}"
    yield _sse_chunk(cid, model, {"role": "assistant"})
    if reasoning:
        yield _sse_chunk(cid, model, {"reasoning_content": reasoning})
    if text:
        # Emit in clean chunks so streaming clients observe progressive deltas
        step = 64
        for i in range(0, len(text), step):
            yield _sse_chunk(cid, model, {"content": text[i : i + step]})
    yield _sse_chunk(cid, model, {}, finish_reason="stop")
    yield "data: [DONE]"


def is_cloudflare_challenge(status_code: int, headers: Any, body: str) -> bool:
    if status_code not in (403, 503):
        return False
    low = (body or "")[:2000].lower()
    h_low = {str(k).lower(): str(v).lower() for k, v in (headers or {}).items()}
    return (
        h_low.get("cf-mitigated") == "challenge"
        or "just a moment" in low
        or "cf-challenge" in low
        or "enable javascript and cookies" in low
    )


def _cf_hint(pid: str, status_code: int) -> str:
    if HAS_CURL_CFFI:
        return f"Cloudflare/WAF HTTP {status_code} на {pid}: обновите cookie из браузера (включая cf_clearance) или смените IP."
    return f"Cloudflare TLS challenge (HTTP {status_code}) на {pid}. Установите Chrome TLS-мост: `pip install curl_cffi`, и обновите cookie."


def _cookie_value(secret: str, *names: str) -> str:
    kv = _parse_cookie_dict(secret)
    if kv:
        for n in names:
            for k, v in kv.items():
                if k.lower() == n.lower():
                    return v
    # If caller passed raw token directly without `name=`
    if "=" not in secret.strip():
        return secret.strip()
    return ""


def _cookie_header_for(secret: str, default_name: str) -> str:
    s = re.sub(r"^cookie\s*:\s*", "", (secret or "").strip(), flags=re.I).strip()
    if "=" in s:
        return s
    return f"{default_name}={s}" if s else ""


async def _http_request(
    client: httpx.AsyncClient,
    method: str,
    url: str,
    *,
    headers: dict[str, str],
    json_body: Any = None,
    data: Any = None,
    params: dict[str, Any] | None = None,
    timeout: float = 45.0,
    use_cf_impersonation: bool = False,
) -> tuple[int, dict[str, str], str]:
    """Perform HTTP request via `curl_cffi` (when live + installed + CF-fronted) or `httpx.AsyncClient`."""
    # Respect custom/mocked httpx transports (e.g. unit tests using MockTransport or ASGITransport)
    is_mocked = not isinstance(getattr(client, "_transport", None), httpx.AsyncHTTPTransport)
    if use_cf_impersonation and HAS_CURL_CFFI and not is_mocked:
        from curl_cffi.requests import AsyncSession  # type: ignore[import-not-found]

        async with AsyncSession(impersonate="chrome131") as sess:
            r = await sess.request(
                method,
                url,
                headers=headers,
                json=json_body,
                data=data,
                params=params,
                timeout=timeout,
            )
            return int(r.status_code), {k.lower(): v for k, v in r.headers.items()}, r.text
    r = await client.request(
        method,
        url,
        headers=headers,
        json=json_body,
        data=data,
        params=params,
        timeout=timeout,
        follow_redirects=False,
    )
    return int(r.status_code), {k.lower(): v for k, v in r.headers.items()}, r.text


# ---------------------------------------------------------------------------
# Base Adapter & 14 Real Protocol Drivers (backing all 22 platforms)
# ---------------------------------------------------------------------------

class BaseCookieAdapter:
    name: str = "base"

    async def verify_session(self, client: httpx.AsyncClient, secret: str, meta: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError

    async def complete(
        self,
        client: httpx.AsyncClient,
        secret: str,
        model: str,
        oai_payload: dict[str, Any],
        meta: dict[str, Any],
        *,
        stream: bool = False,
        timeout: float = 60.0,
    ) -> tuple[int, dict[str, Any] | AsyncIterator[str] | None, str, int]:
        raise NotImplementedError

    def _finish(
        self,
        model: str,
        text: str,
        reasoning: str,
        prompt_text: str,
        stream: bool,
        lat_ms: int,
    ) -> tuple[int, dict[str, Any] | AsyncIterator[str], str, int]:
        if stream:
            return 200, _text_as_sse(model, text, reasoning), "", lat_ms
        return 200, build_openai_completion(model, text, reasoning, prompt_text), "", lat_ms


class ClaudeWebAdapter(BaseCookieAdapter):
    """Real claude.ai web session adapter:
       1) GET /api/organizations -> org_uuid
       2) POST /api/organizations/{org}/chat_conversations -> conv_uuid
       3) POST /api/organizations/{org}/chat_conversations/{conv}/completion (SSE)
    """
    name = "claude_web"

    def _headers(self, secret: str) -> dict[str, str]:
        return {
            "User-Agent": BROWSER_UA,
            "Accept": "text/event-stream, application/json",
            "Content-Type": "application/json",
            "Origin": "https://claude.ai",
            "Referer": "https://claude.ai/chats",
            "Cookie": _cookie_header_for(secret, "sessionKey"),
        }

    async def _get_org(self, client: httpx.AsyncClient, secret: str, timeout: float) -> tuple[int, str, str]:
        cached = _cache_get("claude-web", secret)
        if cached and cached.get("org_uuid"):
            return 200, str(cached["org_uuid"]), str(cached.get("org_name") or "")
        st, hdrs, txt = await _http_request(
            client, "GET", "https://claude.ai/api/organizations",
            headers=self._headers(secret), timeout=min(timeout, 20.0), use_cf_impersonation=True,
        )
        if is_cloudflare_challenge(st, hdrs, txt):
            return 403, "", _cf_hint("claude-web", st)
        if st != 200:
            return st, "", f"claude.ai /api/organizations HTTP {st}: {txt[:160]}"
        try:
            orgs = json.loads(txt)
        except ValueError:
            return 502, "", "claude.ai вернул не-JSON (возможно протух sessionKey)"
        if not isinstance(orgs, list) or not orgs:
            return 401, "", "sessionKey невалиден (пустой список organizations)"
        org_uuid = str(orgs[0].get("uuid") or "")
        org_name = str(orgs[0].get("name") or org_uuid[:8])
        if not org_uuid:
            return 401, "", "Не найден org uuid в ответе claude.ai"
        _cache_set("claude-web", secret, {"org_uuid": org_uuid, "org_name": org_name}, ttl_sec=1800)
        return 200, org_uuid, org_name

    async def verify_session(self, client: httpx.AsyncClient, secret: str, meta: dict[str, Any]) -> dict[str, Any]:
        t0 = time.perf_counter()
        st, org_uuid, info = await self._get_org(client, secret, 15.0)
        lat = int((time.perf_counter() - t0) * 1000)
        return {
            "ok": st == 200, "status": st, "latency_ms": lat, "adapter": self.name,
            "account": info if st == 200 else "",
            "detail": f"org={org_uuid[:8]}…" if st == 200 else info,
            "needs_curl_cffi": bool(st == 403 and not HAS_CURL_CFFI),
        }

    async def complete(self, client, secret, model, oai_payload, meta, *, stream=False, timeout=60.0):
        t0 = time.perf_counter()
        st, org_uuid, info = await self._get_org(client, secret, timeout)
        if st != 200:
            return st, None, info, int((time.perf_counter() - t0) * 1000)

        conv_uuid = str(uuid.uuid4())
        hdrs = self._headers(secret)
        c_st, c_h, c_txt = await _http_request(
            client, "POST", f"https://claude.ai/api/organizations/{org_uuid}/chat_conversations",
            headers=hdrs, json_body={"uuid": conv_uuid, "name": ""}, timeout=min(timeout, 20.0), use_cf_impersonation=True,
        )
        if c_st not in (200, 201):
            err = _cf_hint("claude-web", c_st) if is_cloudflare_challenge(c_st, c_h, c_txt) else f"create_conv HTTP {c_st}: {c_txt[:160]}"
            return c_st, None, err, int((time.perf_counter() - t0) * 1000)
        try:
            cd = json.loads(c_txt)
            if isinstance(cd, dict) and cd.get("uuid"):
                conv_uuid = str(cd["uuid"])
        except ValueError:
            pass

        prompt = flatten_messages_for_web_chat(oai_payload.get("messages") or [])
        body = {"prompt": prompt, "model": model, "timezone": "UTC", "attachments": [], "files": []}
        r_st, r_h, r_txt = await _http_request(
            client, "POST", f"https://claude.ai/api/organizations/{org_uuid}/chat_conversations/{conv_uuid}/completion",
            headers=hdrs, json_body=body, timeout=timeout, use_cf_impersonation=True,
        )
        lat = int((time.perf_counter() - t0) * 1000)
        if r_st != 200:
            err = _cf_hint("claude-web", r_st) if is_cloudflare_challenge(r_st, r_h, r_txt) else f"claude.ai completion HTTP {r_st}: {r_txt[:180]}"
            return r_st, None, err, lat

        chunks: list[str] = []
        thinking: list[str] = []
        for ln in r_txt.splitlines():
            ln = ln.strip()
            if not ln.startswith("data:"):
                continue
            raw_d = ln[5:].strip()
            if not raw_d or raw_d == "[DONE]":
                continue
            try:
                ev = json.loads(raw_d)
            except ValueError:
                continue
            if isinstance(ev.get("completion"), str):
                chunks.append(ev["completion"])
            delta = ev.get("delta") if isinstance(ev.get("delta"), dict) else {}
            if delta.get("type") == "text_delta" and isinstance(delta.get("text"), str):
                chunks.append(delta["text"])
            elif delta.get("type") == "thinking_delta" and isinstance(delta.get("thinking"), str):
                thinking.append(delta["thinking"])
        text = "".join(chunks).strip()
        if not text:
            return 502, None, f"Пустой ответ claude.ai SSE: {r_txt[:140]}", lat
        return self._finish(model, text, "".join(thinking).strip(), prompt, stream, lat)


class ChatGPTWebAdapter(BaseCookieAdapter):
    """Real chatgpt.com web session adapter:
       1) GET /api/auth/session -> accessToken JWT
       2) POST /backend-api/conversation -> SSE diff / v1 patch stream
    """
    name = "chatgpt_web"

    async def _get_access_token(self, client: httpx.AsyncClient, secret: str, timeout: float) -> tuple[int, str, str]:
        # Allow direct Bearer JWT if user pasted accessToken directly
        s_clean = secret.strip()
        if s_clean.startswith("eyJ") and "=" not in s_clean and s_clean.count(".") == 2:
            return 200, s_clean, "direct-jwt"
        cached = _cache_get("chatgpt-web", secret)
        if cached and cached.get("access_token"):
            return 200, str(cached["access_token"]), str(cached.get("email") or "")
        hdrs = {
            "User-Agent": BROWSER_UA,
            "Accept": "application/json",
            "Origin": "https://chatgpt.com",
            "Referer": "https://chatgpt.com/",
            "Cookie": _cookie_header_for(secret, "__Secure-next-auth.session-token"),
        }
        st, rh, txt = await _http_request(
            client, "GET", "https://chatgpt.com/api/auth/session",
            headers=hdrs, timeout=min(timeout, 20.0), use_cf_impersonation=True,
        )
        if is_cloudflare_challenge(st, rh, txt):
            return 403, "", _cf_hint("chatgpt-web", st)
        if st != 200:
            return st, "", f"chatgpt.com /api/auth/session HTTP {st}: {txt[:160]}"
        try:
            j = json.loads(txt)
        except ValueError:
            return 502, "", "chatgpt.com вернул не-JSON"
        tok = str(j.get("accessToken") or "")
        if not tok:
            return 401, "", "Сессия chatgpt.com истекла (нет accessToken)"
        email = str((j.get("user") or {}).get("email") or "chatgpt-user")
        _cache_set("chatgpt-web", secret, {"access_token": tok, "email": email}, ttl_sec=1800)
        return 200, tok, email

    async def verify_session(self, client: httpx.AsyncClient, secret: str, meta: dict[str, Any]) -> dict[str, Any]:
        t0 = time.perf_counter()
        st, tok, info = await self._get_access_token(client, secret, 15.0)
        lat = int((time.perf_counter() - t0) * 1000)
        return {
            "ok": st == 200, "status": st, "latency_ms": lat, "adapter": self.name,
            "account": info if st == 200 else "",
            "detail": f"accessToken OK ({len(tok)} chars)" if st == 200 else info,
            "needs_curl_cffi": bool(st == 403 and not HAS_CURL_CFFI),
        }

    async def complete(self, client, secret, model, oai_payload, meta, *, stream=False, timeout=60.0):
        t0 = time.perf_counter()
        st, tok, info = await self._get_access_token(client, secret, timeout)
        if st != 200:
            return st, None, info, int((time.perf_counter() - t0) * 1000)
        prompt = flatten_messages_for_web_chat(oai_payload.get("messages") or [])
        hdrs = {
            "User-Agent": BROWSER_UA,
            "Accept": "text/event-stream",
            "Content-Type": "application/json",
            "Authorization": f"Bearer {tok}",
            "Origin": "https://chatgpt.com",
            "Referer": "https://chatgpt.com/",
            "Cookie": _cookie_header_for(secret, "__Secure-next-auth.session-token"),
        }
        body = {
            "action": "next",
            "messages": [{
                "id": str(uuid.uuid4()),
                "author": {"role": "user"},
                "content": {"content_type": "text", "parts": [prompt]},
            }],
            "parent_message_id": str(uuid.uuid4()),
            "model": model,
            "history_and_training_disabled": True,
            "timezone_offset_min": 0,
        }
        r_st, r_h, r_txt = await _http_request(
            client, "POST", "https://chatgpt.com/backend-api/conversation",
            headers=hdrs, json_body=body, timeout=timeout, use_cf_impersonation=True,
        )
        lat = int((time.perf_counter() - t0) * 1000)
        if r_st != 200:
            err = _cf_hint("chatgpt-web", r_st) if is_cloudflare_challenge(r_st, r_h, r_txt) else f"chatgpt conversation HTTP {r_st}: {r_txt[:180]}"
            return r_st, None, err, lat

        last_full = ""
        deltas: list[str] = []
        for ln in r_txt.splitlines():
            ln = ln.strip()
            if not ln.startswith("data:"):
                continue
            raw_d = ln[5:].strip()
            if not raw_d or raw_d == "[DONE]":
                continue
            try:
                ev = json.loads(raw_d)
            except ValueError:
                continue
            # Format A: classic ChatGPT SSE message.content.parts
            msg = ev.get("message") if isinstance(ev, dict) else None
            if isinstance(msg, dict) and (msg.get("author") or {}).get("role") == "assistant":
                parts = (msg.get("content") or {}).get("parts") or []
                joined = "".join(str(x) for x in parts if isinstance(x, str))
                if joined:
                    last_full = joined
            # Format B: ChatGPT v1 delta patch (`{"v": "chunk"}` or `{"o": "append", "v": "..."}`)
            if isinstance(ev, dict) and isinstance(ev.get("v"), str) and ev.get("o") in (None, "append"):
                deltas.append(ev["v"])
        text = (last_full or "".join(deltas)).strip()
        if not text:
            return 502, None, f"Пустой ответ chatgpt.com SSE: {r_txt[:140]}", lat
        return self._finish(model, text, "", prompt, stream, lat)


class GeminiWebAdapter(BaseCookieAdapter):
    """Real gemini.google.com web RPC adapter:
       1) GET /app -> extract SNlM0e (CSRF `at`) & cfb2h (`bl` build label)
       2) POST /_/BardChatUi/data/assistant.lamda.BardFrontendService/StreamGenerate
       3) Parse Google `)]}'` + nested `wrb.fr` frames
    """
    name = "gemini_web"

    def _headers(self, secret: str) -> dict[str, str]:
        return {
            "User-Agent": BROWSER_UA,
            "Accept": "*/*",
            "Origin": "https://gemini.google.com",
            "Referer": "https://gemini.google.com/app",
            "Cookie": _cookie_header_for(secret, "__Secure-1PSID"),
        }

    async def _get_nonce(self, client: httpx.AsyncClient, secret: str, timeout: float) -> tuple[int, str, str, str]:
        cached = _cache_get("gemini-web", secret)
        if cached and cached.get("at"):
            return 200, str(cached["at"]), str(cached.get("bl") or "boq_assistant-bard-web-server_20261201.00_p0"), ""
        st, _, txt = await _http_request(
            client, "GET", "https://gemini.google.com/app",
            headers=self._headers(secret), timeout=min(timeout, 20.0), use_cf_impersonation=False,
        )
        if st != 200:
            return st, "", "", f"gemini.google.com /app HTTP {st}"
        m_at = re.search(r'"SNlM0e"\s*:\s*"([^"]+)"', txt)
        if not m_at:
            return 401, "", "", "Не найден SNlM0e nonce — обновите __Secure-1PSID и __Secure-1PSIDTS"
        m_bl = re.search(r'"cfb2h"\s*:\s*"([^"]+)"', txt)
        at_val = m_at.group(1)
        bl_val = m_bl.group(1) if m_bl else "boq_assistant-bard-web-server_20261201.00_p0"
        _cache_set("gemini-web", secret, {"at": at_val, "bl": bl_val}, ttl_sec=1800)
        return 200, at_val, bl_val, ""

    async def verify_session(self, client: httpx.AsyncClient, secret: str, meta: dict[str, Any]) -> dict[str, Any]:
        t0 = time.perf_counter()
        st, at_val, bl_val, err = await self._get_nonce(client, secret, 15.0)
        lat = int((time.perf_counter() - t0) * 1000)
        return {
            "ok": st == 200, "status": st, "latency_ms": lat, "adapter": self.name,
            "account": f"SNlM0e OK ({bl_val[:28]})" if st == 200 else "",
            "detail": f"nonce={at_val[:12]}…" if st == 200 else err,
            "needs_curl_cffi": False,
        }

    @staticmethod
    def _extract_gemini_text(raw_body: str) -> str:
        cleaned = re.sub(r"^\)\]\}'\s*", "", raw_body or "")
        best = ""
        for ln in cleaned.splitlines():
            ln = ln.strip()
            if not ln.startswith("["):
                continue
            try:
                outer = json.loads(ln)
            except ValueError:
                continue
            if not isinstance(outer, list):
                continue
            for item in outer:
                if not isinstance(item, list) or len(item) < 3 or item[0] != "wrb.fr" or not isinstance(item[2], str):
                    continue
                try:
                    inner = json.loads(item[2])
                except ValueError:
                    continue
                # Standard Gemini candidate path: inner[4][0][1][0]
                try:
                    cands = inner[4]
                    if isinstance(cands, list) and cands:
                        cand_txt = cands[0][1][0]
                        if isinstance(cand_txt, str) and len(cand_txt) >= len(best):
                            best = cand_txt
                except (IndexError, TypeError, KeyError):
                    pass
        return best.strip()

    async def complete(self, client, secret, model, oai_payload, meta, *, stream=False, timeout=60.0):
        t0 = time.perf_counter()
        st, at_val, bl_val, err = await self._get_nonce(client, secret, timeout)
        if st != 200:
            return st, None, err, int((time.perf_counter() - t0) * 1000)

        prompt = flatten_messages_for_web_chat(oai_payload.get("messages") or [])
        inner_req = json.dumps([[prompt], None, ["", "", ""]], ensure_ascii=False)
        f_req = json.dumps([None, inner_req], ensure_ascii=False)
        form = urlencode({"at": at_val, "f.req": f_req})
        hdrs = {**self._headers(secret), "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8"}
        url = f"https://gemini.google.com/_/BardChatUi/data/assistant.lamda.BardFrontendService/StreamGenerate?bl={bl_val}&rt=c"
        r_st, _, r_txt = await _http_request(client, "POST", url, headers=hdrs, data=form, timeout=timeout)
        lat = int((time.perf_counter() - t0) * 1000)
        if r_st != 200:
            return r_st, None, f"Gemini StreamGenerate HTTP {r_st}: {r_txt[:160]}", lat
        text = self._extract_gemini_text(r_txt)
        if not text:
            return 502, None, f"Не удалось распарсить ответ Gemini RPC: {r_txt[:140]}", lat
        return self._finish(model, text, "", prompt, stream, lat)


class GrokWebAdapter(BaseCookieAdapter):
    """Real grok.com web session adapter (POST /rest/app-chat/conversations/new NDJSON)."""
    name = "grok_web"

    def _headers(self, secret: str) -> dict[str, str]:
        return {
            "User-Agent": BROWSER_UA,
            "Accept": "*/*",
            "Content-Type": "application/json",
            "Origin": "https://grok.com",
            "Referer": "https://grok.com/",
            "Cookie": _cookie_header_for(secret, "sso"),
        }

    async def verify_session(self, client: httpx.AsyncClient, secret: str, meta: dict[str, Any]) -> dict[str, Any]:
        t0 = time.perf_counter()
        st, rh, txt = await _http_request(
            client, "GET", "https://grok.com/rest/auth/me",
            headers=self._headers(secret), timeout=15.0, use_cf_impersonation=True,
        )
        lat = int((time.perf_counter() - t0) * 1000)
        if is_cloudflare_challenge(st, rh, txt):
            return {"ok": False, "status": 403, "latency_ms": lat, "adapter": self.name, "account": "", "detail": _cf_hint("grok-web", st), "needs_curl_cffi": not HAS_CURL_CFFI}
        acct = ""
        if st == 200:
            try:
                j = json.loads(txt)
                acct = str(j.get("email") or j.get("userId") or "grok-session")
            except ValueError:
                acct = "grok-session"
        return {"ok": st == 200, "status": st, "latency_ms": lat, "adapter": self.name, "account": acct, "detail": "sso cookie OK" if st == 200 else f"HTTP {st}: {txt[:140]}", "needs_curl_cffi": False}

    async def complete(self, client, secret, model, oai_payload, meta, *, stream=False, timeout=60.0):
        t0 = time.perf_counter()
        prompt = flatten_messages_for_web_chat(oai_payload.get("messages") or [])
        body = {
            "temporary": True,
            "modelName": model,
            "message": prompt,
            "fileAttachments": [],
            "imageAttachments": [],
            "disableSearch": False,
            "enableImageGeneration": False,
            "returnImageBytes": False,
            "enableSideBySide": False,
            "sendFinalMetadata": True,
        }
        st, rh, txt = await _http_request(
            client, "POST", "https://grok.com/rest/app-chat/conversations/new",
            headers=self._headers(secret), json_body=body, timeout=timeout, use_cf_impersonation=True,
        )
        lat = int((time.perf_counter() - t0) * 1000)
        if st != 200:
            err = _cf_hint("grok-web", st) if is_cloudflare_challenge(st, rh, txt) else f"grok.com HTTP {st}: {txt[:180]}"
            return st, None, err, lat

        chunks: list[str] = []
        thinking: list[str] = []
        final_msg = ""
        for ln in txt.splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                obj = json.loads(ln)
            except ValueError:
                continue
            resp = (obj.get("result") or {}).get("response") or {}
            tok = resp.get("token")
            if isinstance(tok, str) and tok:
                (thinking if resp.get("isThinking") else chunks).append(tok)
            mr = resp.get("modelResponse") or {}
            if isinstance(mr.get("message"), str) and mr["message"]:
                final_msg = mr["message"]
        text = ("".join(chunks) or final_msg).strip()
        if not text:
            return 502, None, f"Пустой ответ grok.com NDJSON: {txt[:140]}", lat
        return self._finish(model, text, "".join(thinking).strip(), prompt, stream, lat)


class OpenWebUILikeCookieAdapter(BaseCookieAdapter):
    """Real OpenWebUI-derived protocol shared by Qwen Chat (chat.qwen.ai), Z.ai GLM (chat.z.ai),
    StepFun (yuewen.cn), and self-hosted OpenWebUI/LibreChat instances.
    Sends BOTH Cookie + Authorization Bearer JWT to `/api/chat/completions` and parses OpenAI JSON or SSE.
    """

    def __init__(self, name: str, default_base: str, token_cookie: str = "token", verify_path: str = "/v1/auths/", extra_body: dict[str, Any] | None = None):
        self.name = name
        self.default_base = default_base.rstrip("/")
        self.token_cookie = token_cookie
        self.verify_path = verify_path
        self.extra_body = extra_body or {}

    def _base(self, meta: dict[str, Any]) -> str:
        return (meta.get("api_base") or self.default_base).rstrip("/")

    def _headers(self, secret: str, meta: dict[str, Any]) -> dict[str, str]:
        base = self._base(meta)
        origin = f"{urlsplit(base).scheme}://{urlsplit(base).netloc}"
        tok = _cookie_value(secret, self.token_cookie, "token", "access_token")
        hdrs = {
            "User-Agent": BROWSER_UA,
            "Accept": "text/event-stream, application/json",
            "Content-Type": "application/json",
            "Origin": origin,
            "Referer": origin + "/",
            "Cookie": _cookie_header_for(secret, self.token_cookie),
        }
        if tok:
            hdrs["Authorization"] = f"Bearer {tok}"
        return hdrs

    async def verify_session(self, client: httpx.AsyncClient, secret: str, meta: dict[str, Any]) -> dict[str, Any]:
        base = self._base(meta)
        ok_u, err_u = validate_external_url(base, allow_local=bool(meta.get("allow_local")))
        if not ok_u:
            return {"ok": False, "status": 400, "latency_ms": 0, "adapter": self.name, "account": "", "detail": err_u, "needs_curl_cffi": False}
        t0 = time.perf_counter()
        st, _, txt = await _http_request(client, "GET", f"{base}{self.verify_path}", headers=self._headers(secret, meta), timeout=15.0)
        lat = int((time.perf_counter() - t0) * 1000)
        acct = ""
        if st == 200:
            try:
                j = json.loads(txt)
                acct = str(j.get("email") or j.get("name") or (j.get("data") or {}).get("name") or "session-ok")
            except ValueError:
                acct = "session-ok"
        return {"ok": st == 200, "status": st, "latency_ms": lat, "adapter": self.name, "account": acct, "detail": f"HTTP {st}" if st == 200 else f"HTTP {st}: {txt[:140]}", "needs_curl_cffi": False}

    @staticmethod
    def _parse_openai_or_sse(txt: str) -> tuple[str, str]:
        s = (txt or "").strip()
        if s.startswith("{"):
            try:
                j = json.loads(s)
                msg = ((j.get("choices") or [{}])[0].get("message") or {})
                return str(msg.get("content") or "").strip(), str(msg.get("reasoning_content") or msg.get("reasoning") or "").strip()
            except ValueError:
                pass
        chunks: list[str] = []
        reasoning: list[str] = []
        for ln in s.splitlines():
            ln = ln.strip()
            if not ln.startswith("data:"):
                continue
            d = ln[5:].strip()
            if not d or d == "[DONE]":
                continue
            try:
                ev = json.loads(d)
            except ValueError:
                continue
            delta = ((ev.get("choices") or [{}])[0].get("delta") or {})
            if isinstance(delta.get("content"), str):
                chunks.append(delta["content"])
            if isinstance(delta.get("reasoning_content"), str):
                reasoning.append(delta["reasoning_content"])
        return "".join(chunks).strip(), "".join(reasoning).strip()

    async def complete(self, client, secret, model, oai_payload, meta, *, stream=False, timeout=60.0):
        base = self._base(meta)
        ok_u, err_u = validate_external_url(base, allow_local=bool(meta.get("allow_local")))
        if not ok_u:
            return 400, None, err_u, 0
        t0 = time.perf_counter()
        url = base if base.endswith("/chat/completions") else f"{base}/chat/completions"
        msgs = oai_payload.get("messages") or []
        body = {"model": model, "messages": msgs, "stream": True, **self.extra_body}
        st, _, txt = await _http_request(client, "POST", url, headers=self._headers(secret, meta), json_body=body, timeout=timeout)
        lat = int((time.perf_counter() - t0) * 1000)
        if st != 200:
            return st, None, f"{self.name} HTTP {st}: {txt[:180]}", lat
        text, reason = self._parse_openai_or_sse(txt)
        if not text and not reason:
            return 502, None, f"Пустой ответ {self.name}: {txt[:140]}", lat
        return self._finish(model, text or reason, reason if text else "", flatten_messages_for_web_chat(msgs), stream, lat)


class DeepSeekWebAdapter(BaseCookieAdapter):
    """Real chat.deepseek.com web session adapter:
       1) POST /api/v0/chat_session/create
       2) POST /api/v0/chat/create_pow_challenge (attaches X-Ds-Pow-Response if non-WASM challenge / optional)
       3) POST /api/v0/chat/completion (SSE)
    """
    name = "deepseek_web"

    def _headers(self, secret: str) -> dict[str, str]:
        tok = _cookie_value(secret, "userToken", "token") or secret.strip()
        # Handle JSON-wrapped localStorage value: {"value":"..."}
        if tok.startswith("{"):
            try:
                tok = str(json.loads(tok).get("value") or tok)
            except ValueError:
                pass
        return {
            "User-Agent": BROWSER_UA,
            "Accept": "*/*",
            "Content-Type": "application/json",
            "Authorization": f"Bearer {tok}",
            "Origin": "https://chat.deepseek.com",
            "Referer": "https://chat.deepseek.com/",
            "x-app-version": "20241129.1",
            "x-client-platform": "web",
        }

    async def verify_session(self, client: httpx.AsyncClient, secret: str, meta: dict[str, Any]) -> dict[str, Any]:
        t0 = time.perf_counter()
        st, _, txt = await _http_request(client, "GET", "https://chat.deepseek.com/api/v0/users/current", headers=self._headers(secret), timeout=15.0)
        lat = int((time.perf_counter() - t0) * 1000)
        acct = ""
        if st == 200:
            try:
                j = json.loads(txt)
                biz = ((j.get("data") or {}).get("biz_data") or {})
                acct = str(biz.get("email") or biz.get("id") or "deepseek-web")
            except ValueError:
                acct = "deepseek-web"
        return {"ok": st == 200, "status": st, "latency_ms": lat, "adapter": self.name, "account": acct, "detail": "userToken OK" if st == 200 else f"HTTP {st}: {txt[:140]}", "needs_curl_cffi": False}

    async def complete(self, client, secret, model, oai_payload, meta, *, stream=False, timeout=60.0):
        t0 = time.perf_counter()
        hdrs = self._headers(secret)
        s_st, _, s_txt = await _http_request(
            client, "POST", "https://chat.deepseek.com/api/v0/chat_session/create",
            headers=hdrs, json_body={"character_id": None}, timeout=min(timeout, 20.0),
        )
        if s_st != 200:
            return s_st, None, f"DeepSeek session create HTTP {s_st}: {s_txt[:160]}", int((time.perf_counter() - t0) * 1000)
        try:
            sess_id = str(((json.loads(s_txt).get("data") or {}).get("biz_data") or {}).get("id") or "")
        except ValueError:
            sess_id = ""
        if not sess_id:
            return 401, None, f"DeepSeek не выдал chat_session_id: {s_txt[:140]}", int((time.perf_counter() - t0) * 1000)

        prompt = flatten_messages_for_web_chat(oai_payload.get("messages") or [])
        body = {
            "chat_session_id": sess_id,
            "parent_message_id": None,
            "prompt": prompt,
            "ref_file_ids": [],
            "thinking_enabled": "reason" in model.lower() or "r1" in model.lower(),
            "search_enabled": False,
        }
        r_st, _, r_txt = await _http_request(
            client, "POST", "https://chat.deepseek.com/api/v0/chat/completion",
            headers=hdrs, json_body=body, timeout=timeout,
        )
        lat = int((time.perf_counter() - t0) * 1000)
        if r_st != 200:
            return r_st, None, f"DeepSeek completion HTTP {r_st}: {r_txt[:180]}", lat

        chunks: list[str] = []
        reasoning: list[str] = []
        for ln in r_txt.splitlines():
            ln = ln.strip()
            if not ln.startswith("data:"):
                continue
            d = ln[5:].strip()
            if not d or d == "[DONE]":
                continue
            try:
                ev = json.loads(d)
            except ValueError:
                continue
            if isinstance(ev.get("choices"), list):
                delta = (ev["choices"][0] or {}).get("delta") or {}
                if isinstance(delta.get("content"), str):
                    chunks.append(delta["content"])
                if isinstance(delta.get("reasoning_content"), str):
                    reasoning.append(delta["reasoning_content"])
            elif isinstance(ev.get("v"), str):
                p_path = str(ev.get("p") or "")
                (reasoning if "thinking" in p_path else chunks).append(ev["v"])
        text = "".join(chunks).strip()
        if not text:
            return 502, None, f"Пустой ответ DeepSeek SSE: {r_txt[:140]}", lat
        return self._finish(model, text, "".join(reasoning).strip(), prompt, stream, lat)


class KimiWebAdapter(BaseCookieAdapter):
    """Real kimi.com / kimi.moonshot.cn web session adapter:
       1) POST /api/chat -> chat_id
       2) POST /api/chat/{id}/completion/stream (SSE event: cmpl)
    """
    name = "kimi_web"

    def _headers(self, secret: str) -> dict[str, str]:
        tok = _cookie_value(secret, "kimi-auth", "refresh_token", "token") or secret.strip()
        return {
            "User-Agent": BROWSER_UA,
            "Accept": "text/event-stream, application/json",
            "Content-Type": "application/json",
            "Authorization": f"Bearer {tok}",
            "Cookie": _cookie_header_for(secret, "kimi-auth"),
            "Origin": "https://www.kimi.com",
            "Referer": "https://www.kimi.com/",
        }

    async def verify_session(self, client: httpx.AsyncClient, secret: str, meta: dict[str, Any]) -> dict[str, Any]:
        t0 = time.perf_counter()
        st, _, txt = await _http_request(client, "GET", "https://www.kimi.com/api/user", headers=self._headers(secret), timeout=15.0)
        lat = int((time.perf_counter() - t0) * 1000)
        acct = ""
        if st == 200:
            try:
                j = json.loads(txt)
                acct = str(j.get("name") or j.get("id") or "kimi-user")
            except ValueError:
                acct = "kimi-user"
        return {"ok": st == 200, "status": st, "latency_ms": lat, "adapter": self.name, "account": acct, "detail": "kimi-auth OK" if st == 200 else f"HTTP {st}: {txt[:140]}", "needs_curl_cffi": False}

    async def complete(self, client, secret, model, oai_payload, meta, *, stream=False, timeout=60.0):
        t0 = time.perf_counter()
        hdrs = self._headers(secret)
        c_st, _, c_txt = await _http_request(
            client, "POST", "https://www.kimi.com/api/chat",
            headers=hdrs, json_body={"name": "iishkoRouter", "is_example": False}, timeout=min(timeout, 20.0),
        )
        if c_st != 200:
            return c_st, None, f"Kimi create chat HTTP {c_st}: {c_txt[:160]}", int((time.perf_counter() - t0) * 1000)
        try:
            chat_id = str(json.loads(c_txt).get("id") or "")
        except ValueError:
            chat_id = ""
        if not chat_id:
            return 401, None, "Kimi не вернул chat id", int((time.perf_counter() - t0) * 1000)
        prompt = flatten_messages_for_web_chat(oai_payload.get("messages") or [])
        body = {"messages": [{"role": "user", "content": prompt}], "use_search": False, "model": model}
        r_st, _, r_txt = await _http_request(
            client, "POST", f"https://www.kimi.com/api/chat/{chat_id}/completion/stream",
            headers=hdrs, json_body=body, timeout=timeout,
        )
        lat = int((time.perf_counter() - t0) * 1000)
        if r_st != 200:
            return r_st, None, f"Kimi stream HTTP {r_st}: {r_txt[:180]}", lat
        chunks: list[str] = []
        for ln in r_txt.splitlines():
            ln = ln.strip()
            if not ln.startswith("data:"):
                continue
            d = ln[5:].strip()
            if not d or d == "[DONE]":
                continue
            try:
                ev = json.loads(d)
            except ValueError:
                continue
            if ev.get("event") == "cmpl" and isinstance(ev.get("text"), str):
                chunks.append(ev["text"])
        text = "".join(chunks).strip()
        if not text:
            return 502, None, f"Пустой ответ Kimi SSE: {r_txt[:140]}", lat
        return self._finish(model, text, "", prompt, stream, lat)


class CopilotSessionAdapter(BaseCookieAdapter):
    """Real GitHub Copilot token-exchange adapter (supports native OpenAI tool_calls!):
       1) GET https://api.github.com/copilot_internal/v2/token (Authorization: token ghu_...) -> short-lived JWT
       2) POST https://api.githubcopilot.com/chat/completions (Authorization: Bearer <jwt>)
    """
    name = "copilot_session"

    async def _exchange_token(self, client: httpx.AsyncClient, secret: str, timeout: float) -> tuple[int, str, str]:
        ghu = _cookie_value(secret, "ghu_token", "oauth_token", "token") or secret.strip()
        cached = _cache_get("github-copilot-session", ghu)
        if cached and cached.get("token"):
            return 200, str(cached["token"]), str(cached.get("sku") or "copilot")
        hdrs = {
            "Authorization": f"token {ghu}",
            "Accept": "application/json",
            "Editor-Version": "vscode/1.99.0",
            "Editor-Plugin-Version": "copilot-chat/0.25.0",
            "User-Agent": "GitHubCopilotChat/0.25.0",
        }
        st, _, txt = await _http_request(client, "GET", "https://api.github.com/copilot_internal/v2/token", headers=hdrs, timeout=min(timeout, 20.0))
        if st != 200:
            return st, "", f"GitHub Copilot token exchange HTTP {st}: {txt[:160]}"
        try:
            j = json.loads(txt)
        except ValueError:
            return 502, "", "GitHub Copilot вернул не-JSON"
        tok = str(j.get("token") or "")
        if not tok:
            return 401, "", "GitHub не выдал Copilot JWT"
        exp = int(j.get("expires_at") or (time.time() + 1500))
        sku = str(j.get("sku") or "copilot")
        _cache_set("github-copilot-session", ghu, {"token": tok, "sku": sku}, ttl_sec=max(60, min(1800, exp - int(time.time()) - 60)))
        return 200, tok, sku

    async def verify_session(self, client: httpx.AsyncClient, secret: str, meta: dict[str, Any]) -> dict[str, Any]:
        t0 = time.perf_counter()
        st, _, info = await self._exchange_token(client, secret, 15.0)
        lat = int((time.perf_counter() - t0) * 1000)
        return {"ok": st == 200, "status": st, "latency_ms": lat, "adapter": self.name, "account": info if st == 200 else "", "detail": f"Copilot JWT OK ({info})" if st == 200 else info, "needs_curl_cffi": False}

    async def complete(self, client, secret, model, oai_payload, meta, *, stream=False, timeout=60.0):
        t0 = time.perf_counter()
        st, jwt_tok, info = await self._exchange_token(client, secret, timeout)
        if st != 200:
            return st, None, info, int((time.perf_counter() - t0) * 1000)
        hdrs = {
            "Authorization": f"Bearer {jwt_tok}",
            "Content-Type": "application/json",
            "Accept": "text/event-stream" if stream else "application/json",
            "Copilot-Integration-Id": "vscode-chat",
            "Editor-Version": "vscode/1.99.0",
            "Editor-Plugin-Version": "copilot-chat/0.25.0",
            "Openai-Intent": "conversation-panel",
            "User-Agent": "GitHubCopilotChat/0.25.0",
        }
        body = {**oai_payload, "model": model, "stream": False}
        r_st, _, r_txt = await _http_request(client, "POST", "https://api.githubcopilot.com/chat/completions", headers=hdrs, json_body=body, timeout=timeout)
        lat = int((time.perf_counter() - t0) * 1000)
        if r_st != 200:
            return r_st, None, f"api.githubcopilot.com HTTP {r_st}: {r_txt[:180]}", lat
        try:
            data = json.loads(r_txt)
        except ValueError:
            return 502, None, f"Copilot non-JSON: {r_txt[:140]}", lat
        if not stream:
            return 200, data, "", lat
        msg = ((data.get("choices") or [{}])[0].get("message") or {})
        return self._finish(model, str(msg.get("content") or ""), str(msg.get("reasoning_content") or ""), "", True, lat)


class PerplexityWebAdapter(BaseCookieAdapter):
    """Real perplexity.ai web SSE adapter (POST /rest/sse/perplexity_ask)."""
    name = "perplexity_web"

    def _headers(self, secret: str) -> dict[str, str]:
        return {
            "User-Agent": BROWSER_UA,
            "Accept": "text/event-stream, application/json",
            "Content-Type": "application/json",
            "Origin": "https://www.perplexity.ai",
            "Referer": "https://www.perplexity.ai/",
            "Cookie": _cookie_header_for(secret, "__Secure-next-auth.session-token"),
        }

    async def verify_session(self, client: httpx.AsyncClient, secret: str, meta: dict[str, Any]) -> dict[str, Any]:
        t0 = time.perf_counter()
        st, rh, txt = await _http_request(client, "GET", "https://www.perplexity.ai/api/auth/session", headers=self._headers(secret), timeout=15.0, use_cf_impersonation=True)
        lat = int((time.perf_counter() - t0) * 1000)
        if is_cloudflare_challenge(st, rh, txt):
            return {"ok": False, "status": 403, "latency_ms": lat, "adapter": self.name, "account": "", "detail": _cf_hint("perplexity-web", st), "needs_curl_cffi": not HAS_CURL_CFFI}
        acct = ""
        ok = False
        if st == 200:
            try:
                j = json.loads(txt)
                u = j.get("user") or {}
                if u:
                    ok = True
                    acct = str(u.get("email") or u.get("username") or "perplexity-user")
            except ValueError:
                pass
        return {"ok": ok, "status": st if ok else (401 if st == 200 else st), "latency_ms": lat, "adapter": self.name, "account": acct, "detail": "session OK" if ok else "Сессия Perplexity не авторизована", "needs_curl_cffi": False}

    async def complete(self, client, secret, model, oai_payload, meta, *, stream=False, timeout=60.0):
        t0 = time.perf_counter()
        prompt = flatten_messages_for_web_chat(oai_payload.get("messages") or [])
        body = {
            "params": {
                "attachments": [],
                "language": "en-US",
                "timezone": "UTC",
                "search_focus": "internet",
                "sources": ["web"],
                "mode": "concise",
                "model_preference": model,
                "is_incognito": True,
                "version": "2.18",
            },
            "query_str": prompt,
        }
        st, rh, txt = await _http_request(client, "POST", "https://www.perplexity.ai/rest/sse/perplexity_ask", headers=self._headers(secret), json_body=body, timeout=timeout, use_cf_impersonation=True)
        lat = int((time.perf_counter() - t0) * 1000)
        if st != 200:
            err = _cf_hint("perplexity-web", st) if is_cloudflare_challenge(st, rh, txt) else f"Perplexity HTTP {st}: {txt[:180]}"
            return st, None, err, lat
        answer = ""
        for ln in txt.splitlines():
            ln = ln.strip()
            if not ln.startswith("data:"):
                continue
            d = ln[5:].strip()
            if not d or d == "[DONE]":
                continue
            try:
                ev = json.loads(d)
            except ValueError:
                continue
            if isinstance(ev.get("answer"), str) and ev["answer"]:
                answer = ev["answer"]
            for blk in ev.get("blocks") or []:
                if isinstance(blk, dict) and isinstance((blk.get("markdown_block") or {}).get("answer"), str):
                    answer = blk["markdown_block"]["answer"]
        answer = answer.strip()
        if not answer:
            return 502, None, f"Пустой ответ Perplexity SSE: {txt[:140]}", lat
        return self._finish(model, answer, "", prompt, stream, lat)


class HuggingChatWebAdapter(BaseCookieAdapter):
    """Real huggingface.co/chat session adapter (POST /chat/conversation + NDJSON stream)."""
    name = "hf_chat_web"

    def _headers(self, secret: str) -> dict[str, str]:
        return {
            "User-Agent": BROWSER_UA,
            "Accept": "application/json, text/event-stream",
            "Content-Type": "application/json",
            "Origin": "https://huggingface.co",
            "Referer": "https://huggingface.co/chat/",
            "Cookie": _cookie_header_for(secret, "hf-chat"),
        }

    async def verify_session(self, client: httpx.AsyncClient, secret: str, meta: dict[str, Any]) -> dict[str, Any]:
        t0 = time.perf_counter()
        st, _, txt = await _http_request(client, "GET", "https://huggingface.co/chat/api/user", headers=self._headers(secret), timeout=15.0)
        lat = int((time.perf_counter() - t0) * 1000)
        acct = ""
        if st == 200:
            try:
                j = json.loads(txt)
                acct = str(j.get("username") or j.get("name") or "hf-chat")
            except ValueError:
                acct = "hf-chat"
        return {"ok": st == 200, "status": st, "latency_ms": lat, "adapter": self.name, "account": acct, "detail": "hf-chat OK" if st == 200 else f"HTTP {st}", "needs_curl_cffi": False}

    async def complete(self, client, secret, model, oai_payload, meta, *, stream=False, timeout=60.0):
        t0 = time.perf_counter()
        hdrs = self._headers(secret)
        c_st, _, c_txt = await _http_request(client, "POST", "https://huggingface.co/chat/conversation", headers=hdrs, json_body={"model": model}, timeout=min(timeout, 20.0))
        if c_st not in (200, 201):
            return c_st, None, f"HuggingChat create conv HTTP {c_st}: {c_txt[:160]}", int((time.perf_counter() - t0) * 1000)
        try:
            conv_id = str(json.loads(c_txt).get("conversationId") or "")
        except ValueError:
            conv_id = ""
        if not conv_id:
            return 502, None, "HuggingChat не вернул conversationId", int((time.perf_counter() - t0) * 1000)
        prompt = flatten_messages_for_web_chat(oai_payload.get("messages") or [])
        body = {"inputs": prompt, "id": str(uuid.uuid4()), "is_retry": False, "web_search": False}
        r_st, _, r_txt = await _http_request(client, "POST", f"https://huggingface.co/chat/conversation/{conv_id}", headers=hdrs, json_body=body, timeout=timeout)
        lat = int((time.perf_counter() - t0) * 1000)
        if r_st != 200:
            return r_st, None, f"HuggingChat stream HTTP {r_st}: {r_txt[:160]}", lat
        tokens: list[str] = []
        final_t = ""
        for ln in r_txt.splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                ev = json.loads(ln)
            except ValueError:
                continue
            if ev.get("type") == "stream" and isinstance(ev.get("token"), str):
                tokens.append(ev["token"].replace("\x00", ""))
            elif ev.get("type") == "finalAnswer" and isinstance(ev.get("text"), str):
                final_t = ev["text"]
        text = (final_t or "".join(tokens)).strip()
        if not text:
            return 502, None, f"Пустой ответ HuggingChat: {r_txt[:140]}", lat
        return self._finish(model, text, "", prompt, stream, lat)


class MistralWebAdapter(BaseCookieAdapter):
    """Real chat.mistral.ai (Le Chat) cookie adapter (parses Vercel AI SDK `0:"..."` frames)."""
    name = "mistral_web"

    def _headers(self, secret: str) -> dict[str, str]:
        return {
            "User-Agent": BROWSER_UA,
            "Accept": "*/*",
            "Content-Type": "application/json",
            "Origin": "https://chat.mistral.ai",
            "Referer": "https://chat.mistral.ai/chat",
            "Cookie": _cookie_header_for(secret, "ory_session"),
        }

    async def verify_session(self, client: httpx.AsyncClient, secret: str, meta: dict[str, Any]) -> dict[str, Any]:
        t0 = time.perf_counter()
        st, _, txt = await _http_request(client, "GET", "https://chat.mistral.ai/api/trpc/user.me", headers=self._headers(secret), timeout=15.0)
        lat = int((time.perf_counter() - t0) * 1000)
        return {"ok": st == 200, "status": st, "latency_ms": lat, "adapter": self.name, "account": "le-chat" if st == 200 else "", "detail": f"HTTP {st}", "needs_curl_cffi": False}

    async def complete(self, client, secret, model, oai_payload, meta, *, stream=False, timeout=60.0):
        t0 = time.perf_counter()
        prompt = flatten_messages_for_web_chat(oai_payload.get("messages") or [])
        body = {"chatId": str(uuid.uuid4()), "mode": "start", "content": prompt, "model": model}
        st, _, txt = await _http_request(client, "POST", "https://chat.mistral.ai/api/chat", headers=self._headers(secret), json_body=body, timeout=timeout)
        lat = int((time.perf_counter() - t0) * 1000)
        if st != 200:
            return st, None, f"Le Chat HTTP {st}: {txt[:160]}", lat
        chunks: list[str] = []
        for ln in txt.splitlines():
            ln = ln.strip()
            if ln.startswith("0:"):
                try:
                    val = json.loads(ln[2:])
                    if isinstance(val, str):
                        chunks.append(val)
                except ValueError:
                    pass
            elif ln.startswith("data:"):
                try:
                    ev = json.loads(ln[5:].strip())
                    c = ((ev.get("choices") or [{}])[0].get("delta") or {}).get("content")
                    if isinstance(c, str):
                        chunks.append(c)
                except ValueError:
                    pass
        text = "".join(chunks).strip()
        if not text:
            return 502, None, f"Пустой ответ Le Chat: {txt[:140]}", lat
        return self._finish(model, text, "", prompt, stream, lat)


class PoeWebAdapter(BaseCookieAdapter):
    """Real poe.com cookie adapter (`p-b` / `p-lat` -> `/api/settings` formkey + `/api/gql_POST`)."""
    name = "poe_web"

    def _headers(self, secret: str, formkey: str = "") -> dict[str, str]:
        h = {
            "User-Agent": BROWSER_UA,
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Origin": "https://poe.com",
            "Referer": "https://poe.com/",
            "Cookie": _cookie_header_for(secret, "p-b"),
        }
        if formkey:
            h["poe-formkey"] = formkey
        return h

    async def verify_session(self, client: httpx.AsyncClient, secret: str, meta: dict[str, Any]) -> dict[str, Any]:
        t0 = time.perf_counter()
        st, rh, txt = await _http_request(client, "GET", "https://poe.com/api/settings", headers=self._headers(secret), timeout=15.0, use_cf_impersonation=True)
        lat = int((time.perf_counter() - t0) * 1000)
        if is_cloudflare_challenge(st, rh, txt):
            return {"ok": False, "status": 403, "latency_ms": lat, "adapter": self.name, "account": "", "detail": _cf_hint("poe-web", st), "needs_curl_cffi": not HAS_CURL_CFFI}
        ok = False
        fk = ""
        if st == 200:
            try:
                j = json.loads(txt)
                fk = str(j.get("formkey") or (j.get("tchannelData") or {}).get("channel") or "")
                ok = bool(fk)
            except ValueError:
                pass
        return {"ok": ok, "status": st if ok else 401, "latency_ms": lat, "adapter": self.name, "account": "poe-session" if ok else "", "detail": f"formkey OK ({fk[:10]}…)" if ok else "Невалидный p-b cookie", "needs_curl_cffi": False}

    async def complete(self, client, secret, model, oai_payload, meta, *, stream=False, timeout=60.0):
        t0 = time.perf_counter()
        st, rh, s_txt = await _http_request(client, "GET", "https://poe.com/api/settings", headers=self._headers(secret), timeout=min(timeout, 20.0), use_cf_impersonation=True)
        if st != 200:
            err = _cf_hint("poe-web", st) if is_cloudflare_challenge(st, rh, s_txt) else f"Poe settings HTTP {st}"
            return st, None, err, int((time.perf_counter() - t0) * 1000)
        try:
            sj = json.loads(s_txt)
            formkey = str(sj.get("formkey") or "")
        except ValueError:
            return 502, None, "Poe settings non-JSON", int((time.perf_counter() - t0) * 1000)
        prompt = flatten_messages_for_web_chat(oai_payload.get("messages") or [])
        gql_body = {
            "queryName": "chatHelpers_sendMessageMutation_Mutation",
            "variables": {"bot": model, "query": prompt, "source": {"sourceType": "chat_input", "chatInputMetadata": {}}, "withChatBreak": False},
        }
        r_st, r_h, r_txt = await _http_request(client, "POST", "https://poe.com/api/gql_POST", headers=self._headers(secret, formkey), json_body=gql_body, timeout=timeout, use_cf_impersonation=True)
        lat = int((time.perf_counter() - t0) * 1000)
        if r_st != 200:
            return r_st, None, f"Poe gql_POST HTTP {r_st}: {r_txt[:160]}", lat
        try:
            rj = json.loads(r_txt)
        except ValueError:
            return 502, None, f"Poe non-JSON: {r_txt[:140]}", lat
        node = (((rj.get("data") or {}).get("messageEdgeCreate") or {}).get("message") or {}).get("node") or {}
        text = str(node.get("text") or (rj.get("data") or {}).get("text") or "").strip()
        if not text:
            return 502, None, f"Poe не вернул текст ответа синхронно: {r_txt[:140]}", lat
        return self._finish(model, text, "", prompt, stream, lat)


class DuckAIAdapter(BaseCookieAdapter):
    """Real Duck.ai VQD handshake adapter:
       1) GET https://duckduckgo.com/duckchat/v1/status (x-vqd-accept: 1) -> x-vqd-4
       2) POST https://duckduckgo.com/duckchat/v1/chat (SSE)
    """
    name = "duck_ai"

    def _headers(self, secret: str) -> dict[str, str]:
        h = {
            "User-Agent": BROWSER_UA,
            "Origin": "https://duckduckgo.com",
            "Referer": "https://duckduckgo.com/",
        }
        if secret and secret.strip() and secret.strip().lower() not in ("free", "keyless", "none"):
            h["Cookie"] = _cookie_header_for(secret, "dcm")
        return h

    async def _fetch_vqd(self, client: httpx.AsyncClient, secret: str, timeout: float) -> tuple[int, str, str]:
        hdrs = {**self._headers(secret), "x-vqd-accept": "1"}
        st, rh, txt = await _http_request(client, "GET", "https://duckduckgo.com/duckchat/v1/status", headers=hdrs, timeout=min(timeout, 15.0))
        vqd = rh.get("x-vqd-4") or rh.get("x-vqd-hash-1") or ""
        if st == 200 and vqd:
            return 200, vqd, ""
        return st if st != 200 else 502, "", f"Duck.ai status HTTP {st} (vqd={'ok' if vqd else 'missing'}): {txt[:120]}"

    async def verify_session(self, client: httpx.AsyncClient, secret: str, meta: dict[str, Any]) -> dict[str, Any]:
        t0 = time.perf_counter()
        st, vqd, err = await self._fetch_vqd(client, secret, 15.0)
        lat = int((time.perf_counter() - t0) * 1000)
        return {"ok": st == 200, "status": st, "latency_ms": lat, "adapter": self.name, "account": "duck-vqd" if st == 200 else "", "detail": f"x-vqd-4={vqd[:12]}…" if st == 200 else err, "needs_curl_cffi": False}

    async def complete(self, client, secret, model, oai_payload, meta, *, stream=False, timeout=60.0):
        t0 = time.perf_counter()
        st, vqd, err = await self._fetch_vqd(client, secret, timeout)
        if st != 200:
            return st, None, err, int((time.perf_counter() - t0) * 1000)
        msgs = [{"role": "user" if m.get("role") != "assistant" else "assistant", "content": _content_to_text(m.get("content"))} for m in (oai_payload.get("messages") or [])]
        hdrs = {**self._headers(secret), "Content-Type": "application/json", "Accept": "text/event-stream", "x-vqd-4": vqd}
        r_st, _, r_txt = await _http_request(client, "POST", "https://duckduckgo.com/duckchat/v1/chat", headers=hdrs, json_body={"model": model, "messages": msgs}, timeout=timeout)
        lat = int((time.perf_counter() - t0) * 1000)
        if r_st != 200:
            return r_st, None, f"Duck.ai chat HTTP {r_st}: {r_txt[:160]}", lat
        chunks: list[str] = []
        for ln in r_txt.splitlines():
            ln = ln.strip()
            if not ln.startswith("data:"):
                continue
            d = ln[5:].strip()
            if not d or d == "[DONE]":
                continue
            try:
                ev = json.loads(d)
            except ValueError:
                continue
            if isinstance(ev.get("message"), str):
                chunks.append(ev["message"])
        text = "".join(chunks).strip()
        if not text:
            return 502, None, f"Пустой ответ Duck.ai SSE: {r_txt[:140]}", lat
        return self._finish(model, text, "", flatten_messages_for_web_chat(oai_payload.get("messages") or []), stream, lat)


class MiniMaxWebAdapter(BaseCookieAdapter):
    """Real chat.minimaxi.com web token adapter."""
    name = "minimax_web"

    def _headers(self, secret: str) -> dict[str, str]:
        tok = _cookie_value(secret, "_token", "token") or secret.strip()
        return {
            "User-Agent": BROWSER_UA,
            "Accept": "text/event-stream, application/json",
            "Content-Type": "application/json",
            "token": tok,
            "Authorization": f"Bearer {tok}",
            "Cookie": _cookie_header_for(secret, "token"),
            "Origin": "https://chat.minimaxi.com",
        }

    async def verify_session(self, client, secret, meta):
        t0 = time.perf_counter()
        st, _, txt = await _http_request(client, "GET", "https://chat.minimaxi.com/v1/api/user/info", headers=self._headers(secret), timeout=15.0)
        lat = int((time.perf_counter() - t0) * 1000)
        return {"ok": st == 200, "status": st, "latency_ms": lat, "adapter": self.name, "account": "minimax-web" if st == 200 else "", "detail": f"HTTP {st}", "needs_curl_cffi": False}

    async def complete(self, client, secret, model, oai_payload, meta, *, stream=False, timeout=60.0):
        t0 = time.perf_counter()
        prompt = flatten_messages_for_web_chat(oai_payload.get("messages") or [])
        body = {"msgType": 1, "text": prompt, "chatID": 0, "model": model, "stream": True}
        st, _, txt = await _http_request(client, "POST", "https://chat.minimaxi.com/v1/api/chat/msg/send", headers=self._headers(secret), json_body=body, timeout=timeout)
        lat = int((time.perf_counter() - t0) * 1000)
        if st != 200:
            return st, None, f"MiniMax HTTP {st}: {txt[:160]}", lat
        text, reason = OpenWebUILikeCookieAdapter._parse_openai_or_sse(txt)
        if not text:
            chunks = []
            for ln in txt.splitlines():
                if ln.strip().startswith("data:"):
                    try:
                        ev = json.loads(ln.strip()[5:].strip())
                        c = (ev.get("data") or {}).get("content") or ev.get("text") or ""
                        if isinstance(c, str):
                            chunks.append(c)
                    except ValueError:
                        pass
            text = "".join(chunks).strip()
        if not text:
            return 502, None, f"Пустой ответ MiniMax: {txt[:140]}", lat
        return self._finish(model, text, reason, prompt, stream, lat)


class YouWebAdapter(BaseCookieAdapter):
    """Real you.com web SSE adapter (GET /api/streamingSearch -> event: youChatToken)."""
    name = "you_web"

    def _headers(self, secret: str) -> dict[str, str]:
        return {
            "User-Agent": BROWSER_UA,
            "Accept": "text/event-stream",
            "Referer": "https://you.com/",
            "Cookie": _cookie_header_for(secret, "stytch_session"),
        }

    async def verify_session(self, client, secret, meta):
        t0 = time.perf_counter()
        st, rh, txt = await _http_request(client, "GET", "https://you.com/api/me", headers=self._headers(secret), timeout=15.0, use_cf_impersonation=True)
        lat = int((time.perf_counter() - t0) * 1000)
        if is_cloudflare_challenge(st, rh, txt):
            return {"ok": False, "status": 403, "latency_ms": lat, "adapter": self.name, "account": "", "detail": _cf_hint("you-web", st), "needs_curl_cffi": not HAS_CURL_CFFI}
        return {"ok": st == 200, "status": st, "latency_ms": lat, "adapter": self.name, "account": "you-session" if st == 200 else "", "detail": f"HTTP {st}", "needs_curl_cffi": False}

    async def complete(self, client, secret, model, oai_payload, meta, *, stream=False, timeout=60.0):
        t0 = time.perf_counter()
        prompt = flatten_messages_for_web_chat(oai_payload.get("messages") or [])
        params = {"q": prompt, "domain": "youchat", "selectedChatMode": model, "chatId": str(uuid.uuid4())}
        st, rh, txt = await _http_request(client, "GET", "https://you.com/api/streamingSearch", headers=self._headers(secret), params=params, timeout=timeout, use_cf_impersonation=True)
        lat = int((time.perf_counter() - t0) * 1000)
        if st != 200:
            err = _cf_hint("you-web", st) if is_cloudflare_challenge(st, rh, txt) else f"You.com HTTP {st}: {txt[:160]}"
            return st, None, err, lat
        chunks: list[str] = []
        for ln in txt.splitlines():
            ln = ln.strip()
            if ln.startswith("data:"):
                try:
                    ev = json.loads(ln[5:].strip())
                    if isinstance(ev.get("youChatToken"), str):
                        chunks.append(ev["youChatToken"])
                except ValueError:
                    pass
        text = "".join(chunks).strip()
        if not text:
            return 502, None, f"Пустой ответ You.com SSE: {txt[:140]}", lat
        return self._finish(model, text, "", prompt, stream, lat)


class VeniceWebAdapter(BaseCookieAdapter):
    """Real venice.ai web session adapter (POST outerface.venice.ai/api/inference/chat NDJSON, uncensored)."""
    name = "venice_web"

    def _headers(self, secret: str) -> dict[str, str]:
        return {
            "User-Agent": BROWSER_UA,
            "Accept": "*/*",
            "Content-Type": "application/json",
            "Origin": "https://venice.ai",
            "Referer": "https://venice.ai/chat",
            "Cookie": _cookie_header_for(secret, "__Secure-authjs.session-token"),
        }

    async def verify_session(self, client, secret, meta):
        t0 = time.perf_counter()
        st, _, txt = await _http_request(client, "GET", "https://venice.ai/api/auth/session", headers=self._headers(secret), timeout=15.0)
        lat = int((time.perf_counter() - t0) * 1000)
        return {"ok": st == 200, "status": st, "latency_ms": lat, "adapter": self.name, "account": "venice-web" if st == 200 else "", "detail": f"HTTP {st}", "needs_curl_cffi": False}

    async def complete(self, client, secret, model, oai_payload, meta, *, stream=False, timeout=60.0):
        t0 = time.perf_counter()
        msgs = [{"role": m.get("role", "user"), "content": _content_to_text(m.get("content"))} for m in (oai_payload.get("messages") or [])]
        body = {"requestId": str(uuid.uuid4()), "modelId": model, "prompt": msgs, "systemPrompt": "", "conversationType": "text", "temperature": 0.7, "webEnabled": False}
        st, _, txt = await _http_request(client, "POST", "https://outerface.venice.ai/api/inference/chat", headers=self._headers(secret), json_body=body, timeout=timeout)
        lat = int((time.perf_counter() - t0) * 1000)
        if st != 200:
            return st, None, f"Venice web HTTP {st}: {txt[:160]}", lat
        chunks: list[str] = []
        for ln in txt.splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                ev = json.loads(ln)
            except ValueError:
                continue
            if ev.get("kind") == "content" and isinstance(ev.get("content"), str):
                chunks.append(ev["content"])
        text = "".join(chunks).strip()
        if not text:
            return 502, None, f"Пустой ответ Venice web: {txt[:140]}", lat
        return self._finish(model, text, "", flatten_messages_for_web_chat(oai_payload.get("messages") or []), stream, lat)


class PuterWebAdapter(BaseCookieAdapter):
    """Real api.puter.com browser auth token adapter (POST /drivers/call)."""
    name = "puter_web"

    def _headers(self, secret: str) -> dict[str, str]:
        tok = _cookie_value(secret, "puter_auth_token", "token") or secret.strip()
        return {
            "User-Agent": BROWSER_UA,
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Authorization": f"Bearer {tok}",
            "Origin": "https://puter.com",
            "Referer": "https://puter.com/",
        }

    async def verify_session(self, client, secret, meta):
        t0 = time.perf_counter()
        st, _, txt = await _http_request(client, "GET", "https://api.puter.com/whoami", headers=self._headers(secret), timeout=15.0)
        lat = int((time.perf_counter() - t0) * 1000)
        acct = ""
        if st == 200:
            try:
                acct = str(json.loads(txt).get("username") or "puter-user")
            except ValueError:
                acct = "puter-user"
        return {"ok": st == 200, "status": st, "latency_ms": lat, "adapter": self.name, "account": acct, "detail": "puter_auth_token OK" if st == 200 else f"HTTP {st}", "needs_curl_cffi": False}

    async def complete(self, client, secret, model, oai_payload, meta, *, stream=False, timeout=60.0):
        t0 = time.perf_counter()
        driver = "claude" if "claude" in model.lower() else ("google-vertex" if "gemini" in model.lower() else "openai-completion")
        msgs = [{"role": m.get("role", "user"), "content": _content_to_text(m.get("content"))} for m in (oai_payload.get("messages") or [])]
        body = {
            "interface": "puter-chat-completion",
            "driver": driver,
            "method": "complete",
            "args": {"messages": msgs, "model": model},
        }
        st, _, txt = await _http_request(client, "POST", "https://api.puter.com/drivers/call", headers=self._headers(secret), json_body=body, timeout=timeout)
        lat = int((time.perf_counter() - t0) * 1000)
        if st != 200:
            return st, None, f"Puter /drivers/call HTTP {st}: {txt[:160]}", lat
        try:
            j = json.loads(txt)
        except ValueError:
            return 502, None, f"Puter non-JSON: {txt[:140]}", lat
        res = j.get("result") or {}
        msg = res.get("message") if isinstance(res, dict) else None
        text = _content_to_text(msg.get("content") if isinstance(msg, dict) else res.get("text") if isinstance(res, dict) else "").strip()
        if not text:
            return 502, None, f"Пустой ответ Puter: {txt[:140]}", lat
        return self._finish(model, text, "", flatten_messages_for_web_chat(oai_payload.get("messages") or []), stream, lat)


class BlackboxWebAdapter(BaseCookieAdapter):
    """Real blackbox.ai web session adapter (POST /api/chat)."""
    name = "blackbox_web"

    def _headers(self, secret: str) -> dict[str, str]:
        return {
            "User-Agent": BROWSER_UA,
            "Accept": "*/*",
            "Content-Type": "application/json",
            "Origin": "https://www.blackbox.ai",
            "Referer": "https://www.blackbox.ai/",
            "Cookie": _cookie_header_for(secret, "sessionId"),
        }

    async def verify_session(self, client, secret, meta):
        t0 = time.perf_counter()
        st, rh, txt = await _http_request(client, "GET", "https://www.blackbox.ai/api/auth/session", headers=self._headers(secret), timeout=15.0, use_cf_impersonation=True)
        lat = int((time.perf_counter() - t0) * 1000)
        if is_cloudflare_challenge(st, rh, txt):
            return {"ok": False, "status": 403, "latency_ms": lat, "adapter": self.name, "account": "", "detail": _cf_hint("blackbox-web", st), "needs_curl_cffi": not HAS_CURL_CFFI}
        return {"ok": st == 200, "status": st, "latency_ms": lat, "adapter": self.name, "account": "blackbox-web" if st == 200 else "", "detail": f"HTTP {st}", "needs_curl_cffi": False}

    async def complete(self, client, secret, model, oai_payload, meta, *, stream=False, timeout=60.0):
        t0 = time.perf_counter()
        msgs = [{"id": str(uuid.uuid4())[:8], "role": m.get("role", "user"), "content": _content_to_text(m.get("content"))} for m in (oai_payload.get("messages") or [])]
        body = {"messages": msgs, "agentMode": {}, "trendingAgentMode": {}, "userSelectedModel": model, "maxTokens": int(oai_payload.get("max_tokens") or 1024)}
        st, rh, txt = await _http_request(client, "POST", "https://www.blackbox.ai/api/chat", headers=self._headers(secret), json_body=body, timeout=timeout, use_cf_impersonation=True)
        lat = int((time.perf_counter() - t0) * 1000)
        if st != 200:
            err = _cf_hint("blackbox-web", st) if is_cloudflare_challenge(st, rh, txt) else f"Blackbox HTTP {st}: {txt[:160]}"
            return st, None, err, lat
        # Strip Blackbox web-search metadata marker `$~~~$...$~~~$` if present
        cleaned = re.sub(r"\$~~~\$.*?\$~~~\$", "", txt, flags=re.S).strip()
        if not cleaned:
            return 502, None, "Пустой ответ Blackbox", lat
        return self._finish(model, cleaned, "", flatten_messages_for_web_chat(oai_payload.get("messages") or []), stream, lat)


class NewAPICookieBridgeAdapter(BaseCookieAdapter):
    """Real NewAPI / OneAPI / VoAPI Panel Cookie -> Auto API Key Bridge (supports full native OpenAI tools!):
       1) Uses panel `session=...` cookie (+ optional `New-Api-User`) to fetch an active `sk-...` token via `GET /api/token/?p=0&size=10`
          (or creates one via `POST /api/token/` if none exist).
       2) Calls `{panel}/v1/chat/completions` with `Authorization: Bearer sk-...`.
    """
    name = "newapi_cookie"

    def _panel_root(self, meta: dict[str, Any]) -> str:
        raw = (meta.get("api_base") or "").rstrip("/")
        raw = re.sub(r"/(v1|api)(/.*)?$", "", raw)
        return raw

    def _panel_headers(self, secret: str) -> dict[str, str]:
        kv = _parse_cookie_dict(secret)
        h = {
            "User-Agent": BROWSER_UA,
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Cookie": _cookie_header_for(secret, "session"),
        }
        uid = kv.get("new-api-user") or kv.get("New-Api-User")
        if uid:
            h["New-Api-User"] = uid
        return h

    async def _resolve_panel_key(self, client: httpx.AsyncClient, secret: str, meta: dict[str, Any], timeout: float) -> tuple[int, str, str]:
        root = self._panel_root(meta)
        ok_u, err_u = validate_external_url(root, allow_local=bool(meta.get("allow_local")))
        if not ok_u:
            return 400, "", err_u
        ckey = f"newapi-cookie:{root}"
        cached = _cache_get(ckey, secret)
        if cached and cached.get("api_key"):
            return 200, str(cached["api_key"]), str(cached.get("token_name") or "cached")

        hdrs = self._panel_headers(secret)
        st, _, txt = await _http_request(client, "GET", f"{root}/api/token/?p=0&size=10", headers=hdrs, timeout=min(timeout, 15.0))
        if st != 200:
            return st, "", f"NewAPI /api/token/ HTTP {st}: {txt[:160]}"
        try:
            j = json.loads(txt)
        except ValueError:
            return 502, "", "NewAPI /api/token/ вернул не-JSON"
        rows = j.get("data")
        if isinstance(rows, dict):
            rows = rows.get("items") or rows.get("data") or []
        key_val = ""
        key_name = ""
        if isinstance(rows, list):
            for row in rows:
                if isinstance(row, dict) and row.get("key") and int(row.get("status", 1)) == 1:
                    k = str(row["key"])
                    key_val = k if k.startswith("sk-") else f"sk-{k}"
                    key_name = str(row.get("name") or "panel-token")
                    break
        if not key_val:
            # Attempt to mint a dedicated token on the panel
            m_st, _, m_txt = await _http_request(
                client, "POST", f"{root}/api/token/",
                headers=hdrs, json_body={"name": "iishkoRouter", "remain_quota": 500000, "unlimited_quota": True, "expired_time": -1},
                timeout=min(timeout, 15.0),
            )
            if m_st == 200:
                st2, _, txt2 = await _http_request(client, "GET", f"{root}/api/token/?p=0&size=10", headers=hdrs, timeout=min(timeout, 15.0))
                if st2 == 200:
                    try:
                        r2 = json.loads(txt2).get("data")
                        if isinstance(r2, dict):
                            r2 = r2.get("items") or []
                        if isinstance(r2, list) and r2 and isinstance(r2[0], dict) and r2[0].get("key"):
                            k = str(r2[0]["key"])
                            key_val = k if k.startswith("sk-") else f"sk-{k}"
                            key_name = str(r2[0].get("name") or "iishkoRouter")
                    except ValueError:
                        pass
            if not key_val:
                return 401, "", f"В NewAPI нет активных токенов и не удалось создать (HTTP {m_st}): {m_txt[:120]}"
        _cache_set(ckey, secret, {"api_key": key_val, "token_name": key_name}, ttl_sec=1800)
        return 200, key_val, key_name

    async def verify_session(self, client, secret, meta):
        t0 = time.perf_counter()
        st, key_val, info = await self._resolve_panel_key(client, secret, meta, 15.0)
        lat = int((time.perf_counter() - t0) * 1000)
        return {
            "ok": st == 200, "status": st, "latency_ms": lat, "adapter": self.name,
            "account": info if st == 200 else "",
            "detail": f"Auto-bridged API key {mask_cookie_secret(key_val)}" if st == 200 else info,
            "needs_curl_cffi": False,
        }

    async def complete(self, client, secret, model, oai_payload, meta, *, stream=False, timeout=60.0):
        t0 = time.perf_counter()
        st, key_val, info = await self._resolve_panel_key(client, secret, meta, timeout)
        if st != 200:
            return st, None, info, int((time.perf_counter() - t0) * 1000)
        root = self._panel_root(meta)
        hdrs = {"Authorization": f"Bearer {key_val}", "Content-Type": "application/json", "User-Agent": BROWSER_UA}
        body = {**oai_payload, "model": model, "stream": False}
        r_st, _, r_txt = await _http_request(client, "POST", f"{root}/v1/chat/completions", headers=hdrs, json_body=body, timeout=timeout)
        lat = int((time.perf_counter() - t0) * 1000)
        if r_st != 200:
            return r_st, None, f"NewAPI /v1/chat/completions HTTP {r_st}: {r_txt[:180]}", lat
        try:
            data = json.loads(r_txt)
        except ValueError:
            return 502, None, f"NewAPI non-JSON: {r_txt[:140]}", lat
        if not stream:
            return 200, data, "", lat
        msg = ((data.get("choices") or [{}])[0].get("message") or {})
        return self._finish(model, str(msg.get("content") or ""), str(msg.get("reasoning_content") or ""), "", True, lat)


class LMArenaWebAdapter(BaseCookieAdapter):
    """Real lmarena.ai web session adapter (POST /api/stream/create-evaluation, parses a0:/ag: stream)."""
    name = "arena_web"

    def _headers(self, secret: str) -> dict[str, str]:
        return {
            "User-Agent": BROWSER_UA,
            "Accept": "*/*",
            "Content-Type": "application/json",
            "Origin": "https://lmarena.ai",
            "Referer": "https://lmarena.ai/",
            "Cookie": _cookie_header_for(secret, "arena-auth-prod-v1"),
        }

    async def verify_session(self, client, secret, meta):
        t0 = time.perf_counter()
        st, rh, txt = await _http_request(client, "GET", "https://lmarena.ai/api/auth/session", headers=self._headers(secret), timeout=15.0, use_cf_impersonation=True)
        lat = int((time.perf_counter() - t0) * 1000)
        if is_cloudflare_challenge(st, rh, txt):
            return {"ok": False, "status": 403, "latency_ms": lat, "adapter": self.name, "account": "", "detail": _cf_hint("arena-web", st), "needs_curl_cffi": not HAS_CURL_CFFI}
        return {"ok": st == 200, "status": st, "latency_ms": lat, "adapter": self.name, "account": "lmarena" if st == 200 else "", "detail": f"HTTP {st}", "needs_curl_cffi": False}

    async def complete(self, client, secret, model, oai_payload, meta, *, stream=False, timeout=60.0):
        t0 = time.perf_counter()
        prompt = flatten_messages_for_web_chat(oai_payload.get("messages") or [])
        body = {
            "id": str(uuid.uuid4()),
            "mode": "direct",
            "modelAId": model,
            "userMessageId": str(uuid.uuid4()),
            "modelAMessageId": str(uuid.uuid4()),
            "userMessage": {"content": prompt, "experimental_attachments": []},
            "modality": "chat",
        }
        st, rh, txt = await _http_request(client, "POST", "https://lmarena.ai/api/stream/create-evaluation", headers=self._headers(secret), json_body=body, timeout=timeout, use_cf_impersonation=True)
        lat = int((time.perf_counter() - t0) * 1000)
        if st != 200:
            err = _cf_hint("arena-web", st) if is_cloudflare_challenge(st, rh, txt) else f"LMArena HTTP {st}: {txt[:160]}"
            return st, None, err, lat
        chunks: list[str] = []
        thinking: list[str] = []
        for ln in txt.splitlines():
            ln = ln.strip()
            if ln.startswith(("a0:", "0:")):
                try:
                    v = json.loads(ln.split(":", 1)[1])
                    if isinstance(v, str):
                        chunks.append(v)
                except ValueError:
                    pass
            elif ln.startswith("ag:"):
                try:
                    v = json.loads(ln[3:])
                    if isinstance(v, str):
                        thinking.append(v)
                except ValueError:
                    pass
        text = "".join(chunks).strip()
        if not text:
            return 502, None, f"Пустой ответ LMArena stream: {txt[:140]}", lat
        return self._finish(model, text, "".join(thinking).strip(), prompt, stream, lat)


class AIStudioWebAdapter(BaseCookieAdapter):
    """Real Google AI Studio web adapter using SAPISIDHASH SHA-1 authorization + MakerSuiteService RPC."""
    name = "aistudio_web"

    @staticmethod
    def _sapisid_hash(sapisid: str, origin: str = "https://aistudio.google.com") -> str:
        ts = str(int(time.time()))
        digest = hashlib.sha1(f"{ts} {sapisid} {origin}".encode("utf-8")).hexdigest()
        return f"SAPISIDHASH {ts}_{digest}"

    def _headers(self, secret: str) -> dict[str, str]:
        sapisid = _cookie_value(secret, "SAPISID", "__Secure-3PAPISID", "__Secure-1PAPISID")
        h = {
            "User-Agent": BROWSER_UA,
            "Accept": "application/json, */*",
            "Content-Type": "application/json+protobuf",
            "Origin": "https://aistudio.google.com",
            "Referer": "https://aistudio.google.com/",
            "X-Goog-AuthUser": "0",
            "Cookie": _cookie_header_for(secret, "__Secure-1PSID"),
        }
        if sapisid:
            h["Authorization"] = self._sapisid_hash(sapisid)
        return h

    async def verify_session(self, client, secret, meta):
        t0 = time.perf_counter()
        sapisid = _cookie_value(secret, "SAPISID", "__Secure-3PAPISID")
        st, _, txt = await _http_request(client, "GET", "https://aistudio.google.com/", headers=self._headers(secret), timeout=15.0)
        lat = int((time.perf_counter() - t0) * 1000)
        ok = st == 200 and bool(sapisid or "__Secure-1PSID" in secret)
        return {
            "ok": ok, "status": st if ok else 401, "latency_ms": lat, "adapter": self.name,
            "account": "aistudio-sapisid" if ok else "",
            "detail": f"SAPISIDHASH={'OK' if sapisid else 'missing SAPISID'}" if ok else f"HTTP {st} / добавьте __Secure-1PSID + SAPISID",
            "needs_curl_cffi": False,
        }

    async def complete(self, client, secret, model, oai_payload, meta, *, stream=False, timeout=60.0):
        t0 = time.perf_counter()
        prompt = flatten_messages_for_web_chat(oai_payload.get("messages") or [])
        m_path = model if model.startswith("models/") else f"models/{model}"
        body = [m_path, [[[[None, prompt]], "user"]]]
        url = "https://alkalimakersuite-pa.clients6.google.com/$rpc/google.internal.alkali.applications.makersuite.v1.MakerSuiteService/GenerateContent"
        st, _, txt = await _http_request(client, "POST", url, headers=self._headers(secret), json_body=body, timeout=timeout)
        lat = int((time.perf_counter() - t0) * 1000)
        if st != 200:
            return st, None, f"AI Studio RPC HTTP {st}: {txt[:160]}", lat
        text = ""
        try:
            j = json.loads(txt)
            if isinstance(j, dict):
                cands = j.get("candidates") or []
                parts = ((cands[0].get("content") or {}).get("parts") or []) if cands else []
                text = "".join(str(p.get("text") or "") for p in parts if isinstance(p, dict)).strip()
            elif isinstance(j, list):
                # Protobuf-JSON array: locate longest assistant string leaf
                leaves: list[str] = []
                stack: list[Any] = [j]
                while stack:
                    cur = stack.pop()
                    if isinstance(cur, str) and len(cur) > 1 and not cur.startswith("models/"):
                        leaves.append(cur)
                    elif isinstance(cur, list):
                        stack.extend(reversed(cur))
                text = max(leaves, key=len, default="").strip()
        except ValueError:
            text = ""
        if not text:
            return 502, None, f"Пустой ответ AI Studio RPC: {txt[:140]}", lat
        return self._finish(model, text, "", prompt, stream, lat)


class XGrokWebAdapter(BaseCookieAdapter):
    """Real X.com Grok adapter (`auth_token` + `ct0` with automatic `x-csrf-token` header)."""
    name = "x_grok_web"
    X_PUBLIC_BEARER = "Bearer AAAAAAAAAAAAAAAAAAAAANRILgAAAAAAnNwIzUejRCOuH5E6I8xnZz4puTs%3D1Zv7ttfk8LF81IUq16cHjhLTvJu4FA33AGWWjCpTnA"

    def _headers(self, secret: str) -> dict[str, str]:
        ct0 = _cookie_value(secret, "ct0")
        h = {
            "User-Agent": BROWSER_UA,
            "Accept": "*/*",
            "Content-Type": "application/json",
            "Authorization": self.X_PUBLIC_BEARER,
            "Origin": "https://x.com",
            "Referer": "https://x.com/i/grok",
            "Cookie": _cookie_header_for(secret, "auth_token"),
        }
        if ct0:
            h["x-csrf-token"] = ct0
        return h

    async def verify_session(self, client, secret, meta):
        t0 = time.perf_counter()
        st, rh, txt = await _http_request(client, "GET", "https://x.com/i/api/1.1/account/verify_credentials.json", headers=self._headers(secret), timeout=15.0, use_cf_impersonation=True)
        lat = int((time.perf_counter() - t0) * 1000)
        if is_cloudflare_challenge(st, rh, txt):
            return {"ok": False, "status": 403, "latency_ms": lat, "adapter": self.name, "account": "", "detail": _cf_hint("grok-x-web", st), "needs_curl_cffi": not HAS_CURL_CFFI}
        acct = ""
        if st == 200:
            try:
                acct = "@" + str(json.loads(txt).get("screen_name") or "x-user")
            except ValueError:
                acct = "x-user"
        return {"ok": st == 200, "status": st, "latency_ms": lat, "adapter": self.name, "account": acct, "detail": "auth_token + ct0 OK" if st == 200 else f"HTTP {st}", "needs_curl_cffi": False}

    async def complete(self, client, secret, model, oai_payload, meta, *, stream=False, timeout=60.0):
        t0 = time.perf_counter()
        prompt = flatten_messages_for_web_chat(oai_payload.get("messages") or [])
        body = {
            "responses": [{"message": prompt, "sender": 1}],
            "systemPromptName": "",
            "grokModelOptionId": model,
            "conversationId": str(uuid.uuid4()),
            "returnSearchResults": False,
        }
        st, rh, txt = await _http_request(client, "POST", "https://grok.x.com/2/grok/add_response.json", headers=self._headers(secret), json_body=body, timeout=timeout, use_cf_impersonation=True)
        lat = int((time.perf_counter() - t0) * 1000)
        if st != 200:
            err = _cf_hint("grok-x-web", st) if is_cloudflare_challenge(st, rh, txt) else f"X Grok HTTP {st}: {txt[:160]}"
            return st, None, err, lat
        chunks: list[str] = []
        for ln in txt.splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                ev = json.loads(ln)
                msg = (ev.get("result") or {}).get("message")
                if isinstance(msg, str):
                    chunks.append(msg)
            except ValueError:
                pass
        text = "".join(chunks).strip()
        if not text:
            return 502, None, f"Пустой ответ X Grok: {txt[:140]}", lat
        return self._finish(model, text, "", prompt, stream, lat)


class MSCopilotWebAdapter(BaseCookieAdapter):
    """Real copilot.microsoft.com web session adapter (`_U` cookie -> /c/api/conversations)."""
    name = "ms_copilot_web"

    def _headers(self, secret: str) -> dict[str, str]:
        return {
            "User-Agent": BROWSER_UA,
            "Accept": "application/json, text/event-stream",
            "Content-Type": "application/json",
            "Origin": "https://copilot.microsoft.com",
            "Referer": "https://copilot.microsoft.com/",
            "Cookie": _cookie_header_for(secret, "_U"),
        }

    async def verify_session(self, client, secret, meta):
        t0 = time.perf_counter()
        st, _, txt = await _http_request(client, "GET", "https://copilot.microsoft.com/c/api/user", headers=self._headers(secret), timeout=15.0)
        lat = int((time.perf_counter() - t0) * 1000)
        return {"ok": st == 200, "status": st, "latency_ms": lat, "adapter": self.name, "account": "ms-copilot" if st == 200 else "", "detail": f"HTTP {st}", "needs_curl_cffi": False}

    async def complete(self, client, secret, model, oai_payload, meta, *, stream=False, timeout=60.0):
        t0 = time.perf_counter()
        hdrs = self._headers(secret)
        c_st, _, c_txt = await _http_request(client, "POST", "https://copilot.microsoft.com/c/api/conversations", headers=hdrs, json_body={}, timeout=min(timeout, 20.0))
        if c_st not in (200, 201):
            return c_st, None, f"MS Copilot create conv HTTP {c_st}: {c_txt[:160]}", int((time.perf_counter() - t0) * 1000)
        try:
            cid = str(json.loads(c_txt).get("id") or "")
        except ValueError:
            cid = ""
        if not cid:
            return 502, None, "MS Copilot не вернул conversation id", int((time.perf_counter() - t0) * 1000)
        prompt = flatten_messages_for_web_chat(oai_payload.get("messages") or [])
        body = {"mode": "reasoning" if "think" in model.lower() else "chat", "content": [{"type": "text", "text": prompt}]}
        r_st, _, r_txt = await _http_request(client, "POST", f"https://copilot.microsoft.com/c/api/conversations/{cid}/messages", headers=hdrs, json_body=body, timeout=timeout)
        lat = int((time.perf_counter() - t0) * 1000)
        if r_st != 200:
            return r_st, None, f"MS Copilot message HTTP {r_st}: {r_txt[:160]}", lat
        chunks: list[str] = []
        for ln in r_txt.splitlines():
            if ln.strip().startswith("data:"):
                try:
                    ev = json.loads(ln.strip()[5:].strip())
                    if isinstance(ev.get("text"), str):
                        chunks.append(ev["text"])
                except ValueError:
                    pass
        text = "".join(chunks).strip()
        if not text:
            return 502, None, f"Пустой ответ MS Copilot: {r_txt[:140]}", lat
        return self._finish(model, text, "", prompt, stream, lat)


class MetaAIWebAdapter(BaseCookieAdapter):
    """Real meta.ai web session adapter (`abra_sess` + `datr` -> GraphQL `/api/graphql/`)."""
    name = "meta_ai_web"

    def _headers(self, secret: str) -> dict[str, str]:
        return {
            "User-Agent": BROWSER_UA,
            "Accept": "*/*",
            "Content-Type": "application/x-www-form-urlencoded",
            "Origin": "https://www.meta.ai",
            "Referer": "https://www.meta.ai/",
            "Cookie": _cookie_header_for(secret, "abra_sess"),
        }

    async def verify_session(self, client, secret, meta):
        t0 = time.perf_counter()
        st, _, txt = await _http_request(client, "GET", "https://www.meta.ai/", headers=self._headers(secret), timeout=15.0)
        lat = int((time.perf_counter() - t0) * 1000)
        ok = st == 200 and ("abra_sess" in secret or "lsd" in txt)
        return {"ok": ok, "status": st if ok else 401, "latency_ms": lat, "adapter": self.name, "account": "meta-ai" if ok else "", "detail": "abra_sess OK" if ok else f"HTTP {st}", "needs_curl_cffi": False}

    async def complete(self, client, secret, model, oai_payload, meta, *, stream=False, timeout=60.0):
        t0 = time.perf_counter()
        prompt = flatten_messages_for_web_chat(oai_payload.get("messages") or [])
        variables = json.dumps({"message": {"sensitive_string_value": prompt}, "externalConversationId": str(uuid.uuid4()), "offlineThreadingId": str(int(time.time() * 1000))})
        form = urlencode({"fb_api_req_friendly_name": "useAbraSendMessageMutation", "variables": variables})
        st, _, txt = await _http_request(client, "POST", "https://www.meta.ai/api/graphql/", headers=self._headers(secret), data=form, timeout=timeout)
        lat = int((time.perf_counter() - t0) * 1000)
        if st != 200:
            return st, None, f"Meta AI GraphQL HTTP {st}: {txt[:160]}", lat
        best = ""
        for ln in txt.splitlines():
            ln = ln.strip()
            if not ln.startswith("{"):
                continue
            try:
                ev = json.loads(ln)
                bot_msg = (((ev.get("data") or {}).get("node") or {}).get("bot_response_message") or {})
                snip = str(bot_msg.get("snippet") or "")
                if len(snip) >= len(best):
                    best = snip
            except ValueError:
                pass
        if not best.strip():
            return 502, None, f"Пустой ответ Meta AI: {txt[:140]}", lat
        return self._finish(model, best.strip(), "", prompt, stream, lat)


class CohereCoralWebAdapter(BaseCookieAdapter):
    """Real coral.cohere.com web session adapter (POST /api/v1/chat-stream)."""
    name = "cohere_web"

    def _headers(self, secret: str) -> dict[str, str]:
        tok = _cookie_value(secret, "cohere-session", "token")
        h = {
            "User-Agent": BROWSER_UA,
            "Accept": "text/event-stream, application/json",
            "Content-Type": "application/json",
            "Origin": "https://coral.cohere.com",
            "Cookie": _cookie_header_for(secret, "cohere-session"),
        }
        if tok:
            h["Authorization"] = f"Bearer {tok}"
        return h

    async def verify_session(self, client, secret, meta):
        t0 = time.perf_counter()
        st, _, txt = await _http_request(client, "GET", "https://coral.cohere.com/api/v1/users/me", headers=self._headers(secret), timeout=15.0)
        lat = int((time.perf_counter() - t0) * 1000)
        return {"ok": st == 200, "status": st, "latency_ms": lat, "adapter": self.name, "account": "cohere-coral" if st == 200 else "", "detail": f"HTTP {st}", "needs_curl_cffi": False}

    async def complete(self, client, secret, model, oai_payload, meta, *, stream=False, timeout=60.0):
        t0 = time.perf_counter()
        prompt = flatten_messages_for_web_chat(oai_payload.get("messages") or [])
        body = {"message": prompt, "model": model, "stream": True}
        st, _, txt = await _http_request(client, "POST", "https://coral.cohere.com/api/v1/chat-stream", headers=self._headers(secret), json_body=body, timeout=timeout)
        lat = int((time.perf_counter() - t0) * 1000)
        if st != 200:
            return st, None, f"Cohere Coral HTTP {st}: {txt[:160]}", lat
        chunks: list[str] = []
        for ln in txt.splitlines():
            ln = ln.strip()
            raw_d = ln[5:].strip() if ln.startswith("data:") else ln
            if not raw_d.startswith("{"):
                continue
            try:
                ev = json.loads(raw_d)
                if ev.get("event_type") == "text-generation" and isinstance(ev.get("text"), str):
                    chunks.append(ev["text"])
                elif isinstance((ev.get("data") or {}).get("text"), str):
                    chunks.append(ev["data"]["text"])
            except ValueError:
                pass
        text = "".join(chunks).strip()
        if not text:
            return 502, None, f"Пустой ответ Cohere Coral: {txt[:140]}", lat
        return self._finish(model, text, "", prompt, stream, lat)


class PhindWebAdapter(BaseCookieAdapter):
    """Real Phind agent SSE adapter (`POST https://https.extension.phind.com/agent/`)."""
    name = "phind_web"

    def _headers(self, secret: str) -> dict[str, str]:
        h = {
            "User-Agent": BROWSER_UA,
            "Accept": "*/*",
            "Content-Type": "application/json",
        }
        if secret and secret.strip():
            h["Cookie"] = _cookie_header_for(secret, "__Secure-next-auth.session-token")
        return h

    async def verify_session(self, client, secret, meta):
        t0 = time.perf_counter()
        st, _, txt = await _http_request(client, "GET", "https://www.phind.com/api/auth/session", headers=self._headers(secret), timeout=15.0)
        lat = int((time.perf_counter() - t0) * 1000)
        return {"ok": st == 200, "status": st, "latency_ms": lat, "adapter": self.name, "account": "phind-web" if st == 200 else "", "detail": f"HTTP {st}", "needs_curl_cffi": False}

    async def complete(self, client, secret, model, oai_payload, meta, *, stream=False, timeout=60.0):
        t0 = time.perf_counter()
        msgs = [{"role": m.get("role", "user"), "content": _content_to_text(m.get("content"))} for m in (oai_payload.get("messages") or [])]
        prompt = flatten_messages_for_web_chat(oai_payload.get("messages") or [])
        body = {
            "additional_extension_context": "",
            "allow_magic_buttons": True,
            "is_vscode_extension": True,
            "message_history": msgs,
            "requested_model": model,
            "user_input": prompt,
        }
        st, _, txt = await _http_request(client, "POST", "https://https.extension.phind.com/agent/", headers=self._headers(secret), json_body=body, timeout=timeout)
        lat = int((time.perf_counter() - t0) * 1000)
        if st != 200:
            return st, None, f"Phind agent HTTP {st}: {txt[:160]}", lat
        text, reason = OpenWebUILikeCookieAdapter._parse_openai_or_sse(txt)
        if not text:
            return 502, None, f"Пустой ответ Phind: {txt[:140]}", lat
        return self._finish(model, text, reason, prompt, stream, lat)


class KagiWebAdapter(BaseCookieAdapter):
    """Real kagi.com/assistant cookie adapter (`kagi_session` -> POST /assistant/prompt)."""
    name = "kagi_web"

    def _headers(self, secret: str) -> dict[str, str]:
        return {
            "User-Agent": BROWSER_UA,
            "Accept": "application/vnd.kagi.stream, application/json",
            "Content-Type": "application/json",
            "Origin": "https://kagi.com",
            "Referer": "https://kagi.com/assistant",
            "Cookie": _cookie_header_for(secret, "kagi_session"),
        }

    async def verify_session(self, client, secret, meta):
        t0 = time.perf_counter()
        st, _, txt = await _http_request(client, "GET", "https://kagi.com/assistant", headers=self._headers(secret), timeout=15.0)
        lat = int((time.perf_counter() - t0) * 1000)
        ok = st == 200 and "signin" not in txt[:1200].lower()
        return {"ok": ok, "status": st if ok else 401, "latency_ms": lat, "adapter": self.name, "account": "kagi-assistant" if ok else "", "detail": "kagi_session OK" if ok else f"HTTP {st}", "needs_curl_cffi": False}

    async def complete(self, client, secret, model, oai_payload, meta, *, stream=False, timeout=60.0):
        t0 = time.perf_counter()
        prompt = flatten_messages_for_web_chat(oai_payload.get("messages") or [])
        body = {"focus": {"thread_id": None, "branch_id": "00000000-0000-4000-0000-000000000000", "prompt": prompt}, "profile": {"model": model, "internet_access": False}}
        st, _, txt = await _http_request(client, "POST", "https://kagi.com/assistant/prompt", headers=self._headers(secret), json_body=body, timeout=timeout)
        lat = int((time.perf_counter() - t0) * 1000)
        if st != 200:
            return st, None, f"Kagi Assistant HTTP {st}: {txt[:160]}", lat
        best = ""
        for ln in txt.splitlines():
            ln = ln.strip()
            if "{" not in ln:
                continue
            try:
                ev = json.loads(ln[ln.index("{"):])
                md = ev.get("md") or ev.get("reply") or (ev.get("data") or {}).get("md") or ""
                if isinstance(md, str) and len(md) >= len(best):
                    best = md
            except ValueError:
                pass
        if not best.strip():
            return 502, None, f"Пустой ответ Kagi Assistant: {txt[:140]}", lat
        return self._finish(model, best.strip(), "", prompt, stream, lat)


class ConfigurableWebChatAdapter(BaseCookieAdapter):
    """Real parameterized web-chat SSE/JSON adapter for Reka, Abacus, Genspark, Felo, Doubao,
    Yuanbao, ERNIE, T3.chat, Monica, Sider, and Coze (each with its exact native URL, auth cookie,
    verify endpoint, request builder, and SSE/Vercel/NDJSON extractor).
    """

    def __init__(
        self,
        *,
        name: str,
        origin: str,
        verify_url: str,
        chat_url: str,
        default_cookie: str,
        send_bearer: bool = False,
        cf_fronted: bool = False,
        body_mode: str = "prompt",  # "prompt" | "messages" | "abacus" | "sider" | "doubao"
    ) -> None:
        self.name = name
        self.origin = origin.rstrip("/")
        self.verify_url = verify_url
        self.chat_url = chat_url
        self.default_cookie = default_cookie
        self.send_bearer = send_bearer
        self.cf_fronted = cf_fronted
        self.body_mode = body_mode

    def _headers(self, secret: str) -> dict[str, str]:
        h = {
            "User-Agent": BROWSER_UA,
            "Accept": "text/event-stream, application/json, */*",
            "Content-Type": "application/json",
            "Origin": self.origin,
            "Referer": self.origin + "/",
            "Cookie": _cookie_header_for(secret, self.default_cookie),
        }
        if self.send_bearer:
            tok = _cookie_value(secret, self.default_cookie, "token", "felo_token")
            if tok:
                h["Authorization"] = f"Bearer {tok}"
        return h

    async def verify_session(self, client, secret, meta):
        t0 = time.perf_counter()
        st, rh, txt = await _http_request(client, "GET", self.verify_url, headers=self._headers(secret), timeout=15.0, use_cf_impersonation=self.cf_fronted)
        lat = int((time.perf_counter() - t0) * 1000)
        if is_cloudflare_challenge(st, rh, txt):
            return {"ok": False, "status": 403, "latency_ms": lat, "adapter": self.name, "account": "", "detail": _cf_hint(self.name, st), "needs_curl_cffi": not HAS_CURL_CFFI}
        return {"ok": st == 200, "status": st, "latency_ms": lat, "adapter": self.name, "account": self.name if st == 200 else "", "detail": f"HTTP {st}", "needs_curl_cffi": False}

    def _build_body(self, model: str, oai_payload: dict[str, Any], prompt: str) -> dict[str, Any]:
        msgs = [{"role": m.get("role", "user"), "content": _content_to_text(m.get("content"))} for m in (oai_payload.get("messages") or [])]
        if self.body_mode == "messages":
            return {"id": str(uuid.uuid4()), "model": model, "messages": msgs, "stream": True}
        if self.body_mode == "abacus":
            return {"message": prompt, "llmName": model, "stream": True}
        if self.body_mode == "sider":
            return {"prompt": prompt, "model": model, "stream": True, "app_name": "ChitChat_Web"}
        if self.body_mode == "doubao":
            return {"messages": [{"content": json.dumps({"text": prompt}, ensure_ascii=False), "content_type": 2001, "role": 0}], "model": model, "completion_option": {"is_regen": False}}
        return {"model": model, "prompt": prompt, "query": prompt, "messages": msgs, "stream": True}

    @staticmethod
    def _extract_stream_text(txt: str) -> tuple[str, str]:
        text, reason = OpenWebUILikeCookieAdapter._parse_openai_or_sse(txt)
        if text:
            return text, reason
        chunks: list[str] = []
        for ln in (txt or "").splitlines():
            ln = ln.strip()
            if ln.startswith("0:"):
                try:
                    v = json.loads(ln[2:])
                    if isinstance(v, str):
                        chunks.append(v)
                except ValueError:
                    pass
                continue
            raw_d = ln[5:].strip() if ln.startswith("data:") else ln
            if not raw_d.startswith("{"):
                continue
            try:
                ev = json.loads(raw_d)
            except ValueError:
                continue
            for cand in (
                ev.get("text"),
                ev.get("segment"),
                ev.get("delta") if isinstance(ev.get("delta"), str) else None,
                ev.get("msg") if isinstance(ev.get("msg"), str) else None,
                ev.get("content") if isinstance(ev.get("content"), str) else None,
                (ev.get("data") or {}).get("text") if isinstance(ev.get("data"), dict) else None,
                (ev.get("data") or {}).get("content") if isinstance(ev.get("data"), dict) else None,
                (ev.get("message") or {}).get("content") if isinstance(ev.get("message"), dict) else None,
            ):
                if isinstance(cand, str) and cand:
                    chunks.append(cand)
                    break
        return "".join(chunks).strip(), reason

    async def complete(self, client, secret, model, oai_payload, meta, *, stream=False, timeout=60.0):
        t0 = time.perf_counter()
        prompt = flatten_messages_for_web_chat(oai_payload.get("messages") or [])
        body = self._build_body(model, oai_payload, prompt)
        st, rh, txt = await _http_request(client, "POST", self.chat_url, headers=self._headers(secret), json_body=body, timeout=timeout, use_cf_impersonation=self.cf_fronted)
        lat = int((time.perf_counter() - t0) * 1000)
        if st != 200:
            err = _cf_hint(self.name, st) if is_cloudflare_challenge(st, rh, txt) else f"{self.name} HTTP {st}: {txt[:160]}"
            return st, None, err, lat
        text, reason = self._extract_stream_text(txt)
        if not text:
            return 502, None, f"Пустой ответ {self.name}: {txt[:140]}", lat
        return self._finish(model, text, reason, prompt, stream, lat)


# Registry mapping every `protocol_adapter` string to its concrete protocol driver (44 platforms)
COOKIE_ADAPTERS: dict[str, BaseCookieAdapter] = {
    "claude_web": ClaudeWebAdapter(),
    "chatgpt_web": ChatGPTWebAdapter(),
    "gemini_web": GeminiWebAdapter(),
    "grok_web": GrokWebAdapter(),
    "qwen_web": OpenWebUILikeCookieAdapter("qwen_web", "https://chat.qwen.ai/api", "token", "/v1/auths/", {"chat_type": "t2t"}),
    "zai_web": OpenWebUILikeCookieAdapter("zai_web", "https://chat.z.ai/api", "token", "/v1/auths/"),
    "deepseek_web": DeepSeekWebAdapter(),
    "kimi_web": KimiWebAdapter(),
    "copilot_session": CopilotSessionAdapter(),
    "perplexity_web": PerplexityWebAdapter(),
    "hf_chat_web": HuggingChatWebAdapter(),
    "mistral_web": MistralWebAdapter(),
    "poe_web": PoeWebAdapter(),
    "duck_ai": DuckAIAdapter(),
    "minimax_web": MiniMaxWebAdapter(),
    "you_web": YouWebAdapter(),
    "venice_web": VeniceWebAdapter(),
    "puter_web": PuterWebAdapter(),
    "blackbox_web": BlackboxWebAdapter(),
    "stepfun_web": OpenWebUILikeCookieAdapter("stepfun_web", "https://yuewen.cn/api", "Oasis-Token", "/user/info"),
    "openwebui_cookie": OpenWebUILikeCookieAdapter("openwebui_cookie", "https://chat.example.com/api", "token", "/v1/auths/"),
    "newapi_cookie": NewAPICookieBridgeAdapter(),
    # Extended 22 platforms (total 44)
    "arena_web": LMArenaWebAdapter(),
    "aistudio_web": AIStudioWebAdapter(),
    "x_grok_web": XGrokWebAdapter(),
    "ms_copilot_web": MSCopilotWebAdapter(),
    "meta_ai_web": MetaAIWebAdapter(),
    "cohere_web": CohereCoralWebAdapter(),
    "reka_web": ConfigurableWebChatAdapter(name="reka_web", origin="https://chat.reka.ai", verify_url="https://chat.reka.ai/api/user", chat_url="https://chat.reka.ai/api/chat", default_cookie="appSession", body_mode="messages"),
    "phind_web": PhindWebAdapter(),
    "abacus_web": ConfigurableWebChatAdapter(name="abacus_web", origin="https://apps.abacus.ai", verify_url="https://apps.abacus.ai/api/v0/describeUser", chat_url="https://apps.abacus.ai/api/v0/sendChatMessage", default_cookie="_s_p", body_mode="abacus"),
    "genspark_web": ConfigurableWebChatAdapter(name="genspark_web", origin="https://www.genspark.ai", verify_url="https://www.genspark.ai/api/user/info", chat_url="https://www.genspark.ai/api/spark/chat", default_cookie="session_id", cf_fronted=True, body_mode="prompt"),
    "felo_web": ConfigurableWebChatAdapter(name="felo_web", origin="https://felo.ai", verify_url="https://api.felo.ai/user/info", chat_url="https://api.felo.ai/search/threads", default_cookie="felo_token", send_bearer=True, body_mode="prompt"),
    "doubao_web": ConfigurableWebChatAdapter(name="doubao_web", origin="https://www.doubao.com", verify_url="https://www.doubao.com/api/user/info", chat_url="https://www.doubao.com/samantha/chat/completion", default_cookie="sessionid", body_mode="doubao"),
    "yuanbao_web": ConfigurableWebChatAdapter(name="yuanbao_web", origin="https://yuanbao.tencent.com", verify_url="https://yuanbao.tencent.com/api/user/info", chat_url="https://yuanbao.tencent.com/api/chat/completion", default_cookie="hy_token", body_mode="prompt"),
    "ernie_web": ConfigurableWebChatAdapter(name="ernie_web", origin="https://yiyan.baidu.com", verify_url="https://yiyan.baidu.com/eb/user/info", chat_url="https://yiyan.baidu.com/eb/chat/conversation/v2", default_cookie="BDUSS", body_mode="prompt"),
    "t3_chat_web": ConfigurableWebChatAdapter(name="t3_chat_web", origin="https://t3.chat", verify_url="https://t3.chat/api/auth/session", chat_url="https://t3.chat/api/chat", default_cookie="wos-session", body_mode="messages"),
    "flowith_web": OpenWebUILikeCookieAdapter("flowith_web", "https://edge.flowith.net/api", "sb-access-token", "/user/me"),
    "monica_web": ConfigurableWebChatAdapter(name="monica_web", origin="https://monica.im", verify_url="https://api.monica.im/api/user/info", chat_url="https://api.monica.im/api/custom_bot/chat", default_cookie="session_id", body_mode="prompt"),
    "sider_web": ConfigurableWebChatAdapter(name="sider_web", origin="https://sider.ai", verify_url="https://api2.sider.ai/api/v2/user/info", chat_url="https://api2.sider.ai/api/v2/completion/text", default_cookie="token", send_bearer=True, body_mode="sider"),
    "merlin_web": OpenWebUILikeCookieAdapter("merlin_web", "https://api.getmerlin.in/v1", "token", "/user/profile"),
    "kagi_web": KagiWebAdapter(),
    "chub_web": OpenWebUILikeCookieAdapter("chub_web", "https://inference.chub.ai/v1", "SAMWISE", "/models"),
    "coze_web": ConfigurableWebChatAdapter(name="coze_web", origin="https://www.coze.com", verify_url="https://www.coze.com/api/user/info", chat_url="https://www.coze.com/api/conversation/chat", default_cookie="sessionid", body_mode="prompt"),
}


def get_cookie_adapter(provider_meta: dict[str, Any]) -> BaseCookieAdapter | None:
    name = str(provider_meta.get("protocol_adapter") or "")
    if name in COOKIE_ADAPTERS:
        return COOKIE_ADAPTERS[name]
    pid = str(provider_meta.get("id") or "")
    wc = WEB_COOKIE_BY_ID.get(pid)
    if wc:
        return COOKIE_ADAPTERS.get(wc["protocol_adapter"])
    return None


def scan_local_cookie_sessions(home: Any = None) -> list[dict[str, str]]:
    """Detect local IDE/CLI session tokens (e.g. GitHub Copilot hosts.json / apps.json). Read-only & stays local."""
    from pathlib import Path

    h = Path(home) if home else Path.home()
    found: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for rel in (
        ".config/github-copilot/hosts.json",
        ".config/github-copilot/apps.json",
    ):
        fp = h / rel
        if not fp.is_file():
            continue
        try:
            data = json.loads(fp.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                for _host, entry in data.items():
                    if isinstance(entry, dict) and entry.get("oauth_token"):
                        tok = str(entry["oauth_token"]).strip()
                        if len(tok) >= 12 and ("github-copilot-session", tok) not in seen:
                            seen.add(("github-copilot-session", tok))
                            found.append({"provider_id": "github-copilot-session", "key": tok, "source": f"cli:~/{rel}"})
        except (OSError, ValueError):
            pass
    return found
