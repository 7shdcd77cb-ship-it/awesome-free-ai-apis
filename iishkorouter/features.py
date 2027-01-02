"""iishkoRouter control plane extensions:
  - Work Starter Pack Generator (5-minute signup & key-setup packs by role)
  - Dedicated Uncensored / Abliterated / Raw Open-Weights Hub
  - Web-Cookie & Browser-Session Protocol Adapters (22 platforms, real per-site drivers)
  - 1-Click Quick-Add (auto-detect key prefix, .env bulk import, URL|key, cookies/cURL/JSON/Netscape)
  - 1-Click Local Auto-Import & 1-Click CLI Tool Config Writer (+ backup restore)
  - Cloudflare Quick Tunnel / Tailscale Manager & Cross-Device Sync
  - Smart Routing Telemetry, Hierarchical Swarm Run Store & Combo Budgets (SQLite WAL)
"""
from __future__ import annotations

import contextlib
import json
import os
import re
import secrets
import shutil
import sqlite3
import subprocess
import threading
import time
from collections import deque
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from routing_extras import split_variants
from token_compactor import scrub_secrets
try:
    import config_patch as cfgp
    from cookie_adapters import (
        COOKIE_ADAPTERS,
        COOKIE_PROVIDER_ALIASES,
        HAS_CURL_CFFI,
        WEB_COOKIE_PROVIDERS,
        parse_cookie_blob,
        scan_local_cookie_sessions,
    )
    from security import db_conn
except ImportError:
    from iishkorouter import config_patch as cfgp
    from iishkorouter.cookie_adapters import (
        COOKIE_ADAPTERS,
        COOKIE_PROVIDER_ALIASES,
        HAS_CURL_CFFI,
        WEB_COOKIE_PROVIDERS,
        parse_cookie_blob,
        scan_local_cookie_sessions,
    )
    from iishkorouter.security import db_conn

DEFAULT_SETTINGS: dict[str, Any] = {
    "token_saver": True,
    "terse_mode": False,
    "yagni_mode": False,
    "secret_scrub": True,
    "cache_enabled": True,
    "json_unwrap": True,
    "smart_exclude_cookies_on_tools": True,
    "enable_request_logs": True,
    "require_api_key": False,
    "max_output_tokens": 0,
    "max_concurrency_per_key": 6,
    "routing_policy": {},
    "spoof_quarantine": [],
    "authenticity_history": [],
    "prompt_library": [],
    "webhooks": [],
    "guardrails": {},
    "routing_rules": None,
    "prompt_policy": {},
}

# Limits of an access key, 0 means no limit. `expires_at` is a Unix time.
KEY_LIMITS = ("max_calls_min", "max_calls_day", "max_tokens_day", "expires_at")


def _today() -> str:
    """Limits start again at 00:00 UTC."""
    return time.strftime("%Y-%m-%d", time.gmtime())


DEFAULT_ROUTING_POLICY: dict[str, Any] = {
    "rotation_mode": "combo-default",
    "key_rotation_mode": "round-robin",
    "max_fallback_hops": 6,
    "request_timeout_sec": 90,
    "circuit_fail_threshold": 3,
    "circuit_cooldown_sec": 45,
    "auto_failover_keyless": True,
    "reject_spoofed_models": False,
}

# Vendors people already hold keys for. They may charge, so the free `auto/*` combos never call them: only a
# request for the vendor's own model or for `vendor/model` does. A model name that starts with one of
# `own_models` goes to the vendor unchanged.
DIRECT_VENDORS: list[dict[str, Any]] = [
    {"id": "openai", "name": "OpenAI", "url": "https://platform.openai.com/", "api_base": "https://api.openai.com/v1", "own_models": ("gpt-", "chatgpt-", "codex-", "o1", "o3", "o4", "text-embedding-", "whisper-1", "tts-1")},
    {"id": "anthropic", "name": "Anthropic", "url": "https://platform.claude.com/", "api_base": "https://api.anthropic.com/v1", "anthropic_base": "https://api.anthropic.com", "own_models": ("claude-",)},
    {"id": "mistral", "name": "Mistral AI", "url": "https://console.mistral.ai/", "api_base": "https://api.mistral.ai/v1", "own_models": ("mistral-", "ministral-", "codestral-", "devstral-", "magistral-", "pixtral-")},
    {"id": "deepseek", "name": "DeepSeek", "url": "https://platform.deepseek.com/", "api_base": "https://api.deepseek.com/v1", "own_models": ("deepseek-",)},
    {"id": "xai", "name": "xAI Grok", "url": "https://console.x.ai/", "api_base": "https://api.x.ai/v1", "own_models": ("grok-",)},
    {"id": "perplexity", "name": "Perplexity", "url": "https://docs.perplexity.ai/", "api_base": "https://api.perplexity.ai", "own_models": ("sonar",)},
    {"id": "together", "name": "Together AI", "url": "https://api.together.ai/", "api_base": "https://api.together.xyz/v1", "own_models": ()},
    {"id": "fireworks", "name": "Fireworks AI", "url": "https://fireworks.ai/", "api_base": "https://api.fireworks.ai/inference/v1", "own_models": ()},
    {"id": "sambanova", "name": "SambaNova Cloud", "url": "https://cloud.sambanova.ai/", "api_base": "https://api.sambanova.ai/v1", "own_models": ()},
]
VENDOR_IDS = frozenset(v["id"] for v in DIRECT_VENDORS)

# Keys for the router's own helpers, not for chat: no `api_base`, so chat routing never picks them.
SERVICE_PROVIDERS: list[dict[str, Any]] = [
    {"id": "keenable", "name": "Keenable (поиск для /v1/search)", "url": "https://keenable.ai/", "api_base": "", "search_base": "https://api.keenable.ai/v1", "quota_summary": "100 000 поисков в месяц"},
]

# Short and former names -> id in presets.json / WEB_COOKIE_PROVIDERS
PROVIDER_ALIASES: dict[str, str] = {
    "nvidia": "nvidia-nim-build-nvidia-com",
    "nvidia-nim": "nvidia-nim-build-nvidia-com",
    "gemini": "google-ai-studio-gemini-api",
    "google-ai-studio": "google-ai-studio-gemini-api",
    "cerebras": "cerebras-inference",
    "mancer-tech": "mancer",
    "mistral-la-plateforme": "mistral",
    **COOKIE_PROVIDER_ALIASES,
}

# The one table of key looks: quick add and the bulk key checker both use it. A bare `sk-...` is not here on
# purpose: OpenAI's old keys, DeepSeek and most NewAPI gateways share it, and a guess sends the key to a stranger.
KEY_PREFIXES: tuple[tuple[str, str], ...] = (
    ("gsk_", "groq"),
    ("sk-or-", "openrouter"),
    ("nvapi-", "nvidia-nim-build-nvidia-com"),
    ("AIza", "google-ai-studio-gemini-api"),
    ("csk-", "cerebras-inference"),
    ("hf_", "huggingface"),
    ("sk-ant-api", "anthropic"),
    ("sk-proj-", "openai"),
    ("fw_", "fireworks"),
    ("xai-", "xai"),
    ("pplx-", "perplexity"),
    ("tgp_v1_", "together"),
)

ENV_NAME_TO_PROVIDER: dict[str, str] = {
    "GROQ_API_KEY": "groq",
    "OPENROUTER_API_KEY": "openrouter",
    "NVIDIA_API_KEY": "nvidia-nim-build-nvidia-com",
    "NVIDIA_NIM_API_KEY": "nvidia-nim-build-nvidia-com",
    "GEMINI_API_KEY": "google-ai-studio-gemini-api",
    "GOOGLE_API_KEY": "google-ai-studio-gemini-api",
    "GOOGLE_AI_STUDIO_API_KEY": "google-ai-studio-gemini-api",
    "CEREBRAS_API_KEY": "cerebras-inference",
    "MISTRAL_API_KEY": "mistral",
    "DEEPSEEK_API_KEY": "deepseek",
    "HF_TOKEN": "huggingface",
    "HUGGINGFACE_API_KEY": "huggingface",
    "HUGGINGFACEHUB_API_TOKEN": "huggingface",
    "VENICE_API_KEY": "venice-ai",
    "CHUTES_API_KEY": "chutes-ai",
    "TOGETHER_API_KEY": "together",
    "FIREWORKS_API_KEY": "fireworks",
    "XAI_API_KEY": "xai",
    "OPENAI_API_KEY": "openai",
    "ANTHROPIC_API_KEY": "anthropic",
    "SAMBANOVA_API_KEY": "sambanova",
    "COHERE_API_KEY": "cohere",
    "PERPLEXITY_API_KEY": "perplexity",
    "CLOUDFLARE_API_TOKEN": "cloudflare-workers-ai",
    "MANCER_API_KEY": "mancer",
    "FEATHERLESS_API_KEY": "featherless-ai",
    "ARLIAI_API_KEY": "arliai",
    "ELECTRONHUB_API_KEY": "electronhub",
    "KEENABLE_API_KEY": "keenable",
    # Web-cookie / browser-session env variables
    "CLAUDE_WEB_COOKIE": "claude-web",
    "CHATGPT_WEB_COOKIE": "chatgpt-web",
    "GEMINI_WEB_COOKIE": "gemini-web",
    "GROK_WEB_COOKIE": "grok-web",
    "QWEN_WEB_COOKIE": "qwen-web",
    "ZAI_GLM_WEB_COOKIE": "zai-glm-web",
    "DEEPSEEK_WEB_COOKIE": "deepseek-web",
    "KIMI_WEB_COOKIE": "kimi-web",
    "GITHUB_COPILOT_TOKEN": "github-copilot-session",
    "PERPLEXITY_WEB_COOKIE": "perplexity-web",
    "HUGGINGFACE_CHAT_WEB_COOKIE": "huggingface-chat-web",
    "MISTRAL_WEB_COOKIE": "mistral-web",
    "POE_WEB_COOKIE": "poe-web",
    "MINIMAX_WEB_COOKIE": "minimax-web",
    "YOU_WEB_COOKIE": "you-web",
    "VENICE_WEB_COOKIE": "venice-web",
    "PUTER_AUTH_TOKEN": "puter-web",
    "BLACKBOX_WEB_COOKIE": "blackbox-web",
    "STEPFUN_WEB_COOKIE": "stepfun-web",
}

# A key next to one of these belongs to whatever the variable points at, not to the vendor.
_BASE_URL_VARS: dict[str, tuple[str, ...]] = {
    "OPENAI_API_KEY": ("OPENAI_BASE_URL", "OPENAI_API_BASE"),
    "ANTHROPIC_API_KEY": ("ANTHROPIC_BASE_URL",),
    "GEMINI_API_KEY": ("GOOGLE_GEMINI_BASE_URL",),
    "GOOGLE_API_KEY": ("GOOGLE_GEMINI_BASE_URL",),
}


def resolve_provider_id(name: str, providers_map: dict[str, Any]) -> str:
    """Provider id for what a person typed: an id as is, a short or former name through the alias table, else ""."""
    n = (name or "").strip().lower()
    return n if n in providers_map else next((t for t in (PROVIDER_ALIASES.get(n, ""),) if t in providers_map), "")


def vendor_entry(v: dict[str, Any]) -> dict[str, Any]:
    """A `DIRECT_VENDORS` or `SERVICE_PROVIDERS` row in the shape the engine keeps providers in."""
    return {
        "anthropic_base": "",
        "own_models": (),
        "quota_summary": "Твой ключ, тариф вендора",
        **v,
        "openai_compatible": bool(v.get("api_base")),
        "anthropic_compatible": bool(v.get("anthropic_base")),
        "keyless": False,
        "vendor": v["id"] in VENDOR_IDS,
        "auth_mode": "api_key",
        "flagship": False,
        "abuz_score": None,
        "abuz_grade": None,
        "default_model": "auto",
        "models": ["auto"],
        "model_families": [],
        "env_key": v["id"].upper() + "_API_KEY",
        "enabled": True,
    }


UNCENSORED_HOSTED: list[dict[str, Any]] = [
    {
        "id": "venice-ai",
        "name": "Venice.ai — Uncensored 1.2 & DeepSeek V4.1 Raw",
        "tier": "FREE WEB + API",
        "keyless": False,
        "abuz_score": 93,
        "quota": "Zero prompt logging · Venice Uncensored 1.2 (128K), DeepSeek V4.1 Uncensored (1M), GLM-5.4 Heretic",
        "url": "https://venice.ai",
        "api_base": "https://api.venice.ai/api/v1",
        "models": ["venice-uncensored-1.2", "deepseek-v4.1-flash-uncensored", "glm-5.4-heretic"],
        "notes": "Флагманский приватный API без цензуры и без сохранения промптов.",
    },
    {
        "id": "openrouter",
        "name": "OpenRouter — Dolphin Venice & Hermes 4 (:free)",
        "tier": "FREE · БЕЗ КАРТЫ",
        "keyless": False,
        "abuz_score": 92,
        "quota": "Бесплатный пул :free · Dolphin Mistral 24B Venice, Hermes 4 405B, DeepSeek V4.1",
        "url": "https://openrouter.ai/cognitivecomputations/dolphin-mistral-24b-venice-edition:free",
        "api_base": "https://openrouter.ai/api/v1",
        "models": [
            "cognitivecomputations/dolphin-mistral-24b-venice-edition:free",
            "nousresearch/hermes-4-405b:free",
            "deepseek/deepseek-v4.1-flash:free",
        ],
        "notes": "Официальные нецензурированные чекпоинты с нулевыми отказами.",
    },
    {
        "id": "derouter",
        "name": "deRouter — Gemma 4 31B Heretic (TEE · $0)",
        "tier": "БЕЗ КЛЮЧА · 200 OK",
        "keyless": True,
        "abuz_score": 93,
        "quota": "Проверено вживую 200 OK · Gemma 4 31B Heretic в аппаратном TEE без регистрации и ключа",
        "url": "https://derouter.app",
        "api_base": "https://api.derouter.app/v1",
        "models": ["coder3101/gemma-4-31B-it-heretic-TEE"],
        "notes": "Работает в auto/uncensored сразу из коробки без аккаунта и без цензуры.",
    },
    {
        "id": "pollinations",
        "name": "Pollinations.ai — Open-Weights & Raw API",
        "tier": "FREE KEY · БЕЗ КАРТЫ",
        "keyless": False,
        "abuz_score": 88,
        "quota": "Бесплатный ключ на enter.pollinations.ai · Claude, Gemini, DeepSeek, Kimi",
        "url": "https://enter.pollinations.ai/keys",
        "api_base": "https://gen.pollinations.ai/v1",
        "models": ["anthropic/claude-opus-5.6", "moonshotai/kimi-k3.2-flash", "openai/gpt-5.4-nano"],
        "notes": "Быстрый OpenAI-совместимый шлюз после получения бесплатного ключа.",
    },
    {
        "id": "chutes-ai",
        "name": "Chutes.ai — Decentralized Frontier Raw Weights",
        "tier": "ПЛАТНО · ПРЕДОПЛАТА",
        "keyless": False,
        "abuz_score": 40,
        "quota": "Бесплатный тариф закрыт в декабре 2026 · Децентрализованный GPU-кластер · DeepSeek V4.1 Pro, Kimi K3.1 Pro, Hermes 4, Dolphin",
        "url": "https://chutes.ai",
        "api_base": "https://llm.chutes.ai/v1",
        "models": ["deepseek-ai/DeepSeek-V4.1-Pro", "NousResearch/Hermes-4-405B", "moonshotai/Kimi-K3.1-Pro"],
        "notes": "Чистые открытые веса без дополнительной цензурной прослойки.",
    },
    {
        "id": "nous-research",
        "name": "Nous Research Portal — Hermes 4 API",
        "tier": "FREE DEV ACCESS",
        "keyless": False,
        "abuz_score": 86,
        "quota": "Управляемые флагманы Hermes 4 с нативным вызовом инструментов (tools)",
        "url": "https://portal.nousresearch.com",
        "api_base": "https://inference-api.nousresearch.com/v1",
        "models": ["Hermes-4-405B", "Hermes-4-70B", "DeepHermes-4-Preview"],
        "notes": "Строгое следование системному промпту без ложных отказов.",
    },
    {
        "id": "ai-horde",
        "name": "AI Horde (Kobold Horde) — Анонимный кластер",
        "tier": "COMMUNITY CLUSTER",
        "keyless": False,
        "abuz_score": 84,
        "quota": "GPU-воркеры комьюнити · отдельный Horde API (ключ 0000000000)",
        "url": "https://aihorde.net",
        "api_base": "https://aihorde.net/api/v2",
        "models": ["aphrodite/dolphin-3.0", "koboldcpp/L3-8B-Stheno", "koboldcpp/Midnight-Miqu"],
        "notes": "Сообщество добровольных GPU-нод.",
    },
    {
        "id": "mancer",
        "name": "Mancer Tech — 4M стартовых кредитов",
        "tier": "FREE CREDITS · БЕЗ КАРТЫ",
        "keyless": False,
        "abuz_score": 82,
        "quota": "4 000 000 бесплатных кредитов при регистрации · Unfiltered RP & writing",
        "url": "https://mancer.tech",
        "api_base": "https://neuro.mancer.tech/oai/v1",
        "models": ["mytholite", "weaver", "dolphin-3.0"],
        "notes": "OpenAI-совместимый шлюз под нефильтрованный текст.",
    },
    {
        "id": "featherless-ai",
        "name": "Featherless.ai — 3 000+ Abliterated моделей HF",
        "tier": "OPEN-WEIGHTS CATALOG",
        "keyless": False,
        "abuz_score": 82,
        "quota": "Серверлесс-доступ к abliterated версиям DeepSeek V4.1, GLM-5.4, Hermes, Dolphin",
        "url": "https://featherless.ai",
        "api_base": "https://api.featherless.ai/v1",
        "models": ["huihui-ai/DeepSeek-V4.1-Abliterated", "Sao10K/Euryale-70B", "cognitivecomputations/dolphin-3.0"],
        "notes": "Прямой OpenAI API поверх HuggingFace abliterated-чепоинтов.",
    },
    {
        "id": "arliai",
        "name": "ArliAI — Uncensored Open-Weights API",
        "tier": "ПЛАТНО · ОТ $15/МЕС",
        "keyless": False,
        "abuz_score": 40,
        "quota": "Бесплатный тариф закрыт 28.11.2026 · нецензурированные Mistral Large & DeepSeek abliterated",
        "url": "https://www.arliai.com",
        "api_base": "https://api.arliai.com/v1",
        "models": ["Mistral-Large-4-Abliterated", "DeepSeek-V4.1-Abliterated"],
        "notes": "Без провайдерского модератора поверх весов.",
    },
    {
        "id": "huggingface",
        "name": "HuggingFace Router — Abliterated Checkpoints",
        "tier": "FREE MONTHLY CREDITS",
        "keyless": False,
        "abuz_score": 84,
        "quota": "Ежемесячные бесплатные кредиты через router.huggingface.co/v1 (без карты)",
        "url": "https://huggingface.co/models?other=abliterated",
        "api_base": "https://router.huggingface.co/v1",
        "models": ["huihui-ai/DeepSeek-V4.1-Distill-Abliterated", "NousResearch/Hermes-4-70B"],
        "notes": "Один HF-токен открывает тысячи abliterated чекпоинтов.",
    },
    {
        "id": "electronhub",
        "name": "ElectronHub — Ежедневные бесплатные кредиты",
        "tier": "FREE DAILY CREDITS",
        "keyless": False,
        "abuz_score": 79,
        "quota": "Обновляемый дневной баланс под DeepSeek V4.1, GLM-5.4, Hermes 4, Dolphin",
        "url": "https://www.electronhub.ai",
        "api_base": "https://api.electronhub.ai/v1",
        "models": ["deepseek-v4.1-pro", "hermes-4-405b", "dolphin-mistral-24b"],
        "notes": "Чистый OpenAI-шлюз с ежедневным пополнением.",
    },
    {
        "id": "abliteration-ai",
        "name": "Abliteration.ai — Выделенный Abliterated API",
        "tier": "SPECIALIZED API",
        "keyless": False,
        "abuz_score": 78,
        "quota": "Полноразмерные abliterated GLM-5.4 и DeepSeek V4.1 по OpenAI API",
        "url": "https://abliteration.ai",
        "api_base": "https://api.abliteration.ai/v1",
        "models": ["glm-5.4-abliterated", "deepseek-v4.1-abliterated"],
        "notes": "Для ред-тиминга, ИБ-аудита и задач с нулевыми отказами.",
    },
]

LOCAL_UNCENSORED_RECIPES: list[dict[str, str]] = [
    {"name": "DeepSeek V4.1 Abliterated (14B / 32B)", "vram": "10–22 GB", "cmd": "ollama run huihui_ai/deepseek-v4.1-abliterated:14b", "best_for": "Код, рассуждения и агенты с нулевыми отказами"},
    {"name": "GLM-5.4 Heretic (Abliterated)", "vram": "16–24 GB", "cmd": "ollama run huihui_ai/glm-5.4-abliterated", "best_for": "Сложный код, инструменты и длинный контекст"},
    {"name": "Dolphin Mistral 24B Venice Edition", "vram": "16 GB", "cmd": "ollama run cognitivecomputations/dolphin-mistral-24b-venice-edition", "best_for": "Эталонная 24B модель без цензуры"},
    {"name": "Hermes 4 70B (4-bit GGUF)", "vram": "40 GB", "cmd": "ollama run nousresearch/hermes-4:70b", "best_for": "Строгое соблюдение system prompt и JSON"},
    {"name": "Dolphin 3.0 Fast (8B)", "vram": "6 GB", "cmd": "ollama run dolphin3", "best_for": "Мгновенная локальная модель на ноутбуке"},
]

WORK_PACK_TEMPLATES: dict[str, dict[str, Any]] = {
    "vibecoder": {
        "id": "vibecoder",
        "title": "Вайбкодер 2027 · Claude Code, Cursor, Codex и OpenCode",
        "subtitle": "Claude Opus 5.6 / Sonnet 5.6, GPT-6.3 Astra, DeepSeek V4.1 Pro, Kimi K3.1 Pro, GLM-5.4 и Gemini 4 за $0 без карты.",
        "combo": "auto/coding",
        "estimated_value": "500 кред. Bitts + $3.50/день SilvR + $5 GrexLabs + Keyless · $0",
        "steps": [
            {"provider": "bitts", "name": "Bitts.io (Opus 5.6 + GPT-6.3 Astra)", "url": "https://bitts.io", "quota": "500 бесплатных кредитов без карты · Claude Opus 5.6, Sonnet 5.6, GPT-6.3 Astra, Kimi K3.1 Pro, DeepSeek V4.1 Pro", "role": "Главный флагманский пул"},
            {"provider": "silvr-ai", "name": "SilvR AI (Anthropic Native)", "url": "https://silvr.ai", "quota": "$3.50/день бесплатно · Claude Sonnet 5.6 / Opus 5.6 напрямую в Claude Code", "role": "Ежедневный Anthropic-шлюз"},
            {"provider": "grexlabs", "name": "GrexLabs (304 модели)", "url": "https://www.grexlabs.in", "quota": "$5 бесплатно · DeepSeek V4.1 Pro, Claude Sonnet 5.6, GPT-6.3 Astra", "role": "Универсальный резерв флагманов"},
            {"provider": "aihubmix", "name": "AIHubMix (Anthropic + OpenAI)", "url": "https://aihubmix.com", "quota": "1M токенов/день · GLM-5.4, DeepSeek V4.1 Pro, Kimi K3.1 Pro, Gemini 4", "role": "Быстрый кодинг и рефакторинг"},
            {"provider": "openrouter", "name": "OpenRouter (489 моделей)", "url": "https://openrouter.ai/keys", "quota": "Бесплатные :free пулы · DeepSeek V4.1, Kimi K3.1, GLM-5.4, Hermes 4", "role": "Мультимодельный фоллбек"},
            {"provider": "kilo-ai-gateway", "name": "Kilo AI Gateway (Keyless $0)", "url": "https://api.kilo.ai/api/gateway", "quota": "484 модели · 200 OK JSON прямо сейчас · нативный tool_calls БЕЗ ключа", "role": "Мгновенная страховка без регистрации"},
            {"provider": "vireonix", "name": "Vireonix (Keyless $0)", "url": "https://vireonix.ai", "quota": "20M input / 200K output в час · 1M ctx · БЕЗ регистрации и ключа", "role": "Длинный контекст без ключа"},
        ],
    },
    "agent_builder": {
        "id": "agent_builder",
        "title": "AI-агенты 2027, Парсинг, Поиск, OCR и Песочницы",
        "subtitle": "Полный конвейер: флагманская LLM + 100K веб-поисков/мес + $100 AI-сотрудники + Markdown-скрапинг + OCR + песочница.",
        "combo": "auto/smart",
        "estimated_value": "100K поисков/мес + $100–$300 кредитов + песочницы · $0",
        "steps": [
            {"provider": "bitts", "name": "Bitts.io / SilvR AI", "url": "https://bitts.io", "quota": "500 кредитов + $3.50/день на Opus 5.6 / GPT-6.3 Astra с нативным tool-calling", "role": "Мозг оркестратора"},
            {"provider": "keenable", "name": "Keenable AI Search", "url": "https://keenable.ai", "quota": "100 000 бесплатных веб-поисков/мес без карты", "role": "Живой веб-поиск и фактчекинг"},
            {"provider": "viktor-ai", "name": "Viktor / Dash / Appy.AI", "url": "https://viktor.ai", "quota": "По $100 бесплатных кредитов на AI-сотрудников и агентские воркфлоу", "role": "Автономные агенты"},
            {"provider": "jina-reader", "name": "Jina Reader (Keyless)", "url": "https://r.jina.ai", "quota": "Любой URL через r.jina.ai/ → чистый Markdown без ключа", "role": "Чистый парсинг страниц"},
            {"provider": "daytona", "name": "Daytona / Prized / E2B", "url": "https://www.daytona.io", "quota": "$30–$200 бесплатных кредитов на изолированные песочницы и облачные VM", "role": "Запуск кода агента"},
            {"provider": "textin-ocr", "name": "TextIn / DeepRead OCR", "url": "https://www.textin.com", "quota": "Бесплатный OCR для PDF, таблиц и сканов в Markdown/JSON", "role": "Разбор документов"},
        ],
    },
    "uncensored": {
        "id": "uncensored",
        "title": "Флагманы без цензуры 2027 (auto/uncensored)",
        "subtitle": "Venice Uncensored 1.2, Gemma 4 31B Heretic TEE, DeepSeek V4.1 Raw, GLM-5.4 Heretic и Hermes 4 за $0.",
        "combo": "auto/uncensored",
        "estimated_value": "100% без лишних отказов · Облако + TEE + Ollama · $0",
        "steps": [
            {"provider": "venice-ai", "name": "Venice.ai (Zero-Logging)", "url": "https://venice.ai", "quota": "Venice Uncensored 1.2, DeepSeek V4.1 Raw, GLM-5.4 Heretic без логирования", "role": "Главный приватный API"},
            {"provider": "derouter", "name": "deRouter TEE", "url": "https://api.derouter.app", "quota": "Gemma 4 31B Heretic в приватном TEE-анклаве", "role": "Модель без цензуры в TEE"},
            {"provider": "featherless-ai", "name": "Featherless.ai (3 000+ мод.)", "url": "https://featherless.ai", "quota": "Тысячи abliterated чекпоинтов HF по прямому OpenAI API", "role": "Любой abliterated чекпоинт"},
            {"provider": "pollinations", "name": "Pollinations.ai", "url": "https://pollinations.ai", "quota": "Бесплатный тир по ключу", "role": "Резервный raw-маршрут"},
            {"provider": "mancer", "name": "Mancer Tech", "url": "https://mancer.tech", "quota": "4 000 000 стартовых кредитов без карты", "role": "Длинный креатив"},
        ],
    },
    "media_studio": {
        "id": "media_studio",
        "title": "Фото (FLUX.2 / Qwen-Image), Видео, Голос и 3D",
        "subtitle": "Генерация картинок, 4K-роликов LTX-2.5, озвучки и транскрибации за $0 без привязки карты.",
        "combo": "auto/free",
        "estimated_value": "Безлимит FLUX / LTX-2.5 + $200 Deepgram + €50 Gladia · $0",
        "steps": [
            {"provider": "raphael-ai", "name": "Raphael AI / Qwen-Image (Keyless)", "url": "https://raphael.app", "quota": "Безлимитная генерация фото на FLUX и Qwen-Image без карты и регистрации", "role": "Основной фото-ген $0"},
            {"provider": "huggingface", "name": "HuggingFace ZeroGPU Spaces", "url": "https://huggingface.co/spaces", "quota": "Без ключа · FLUX.2, Lightricks LTX-2.5 4K видео, Wan 2.2, Hunyuan3D", "role": "Видео, фото и 3D"},
            {"provider": "deepgram", "name": "Deepgram ($200 кредитов)", "url": "https://deepgram.com", "quota": "$200 бесплатно без карты на STT Nova-3 и TTS", "role": "Топовый голос и распознавание"},
            {"provider": "gladia-ai", "name": "Gladia (€50) / OfflineTTS", "url": "https://www.gladia.io", "quota": "€50 кредитов STT + 106 бесплатных голосов TTS", "role": "Длинные записи и озвучка"},
            {"provider": "pollinations", "name": "Pollinations Image & Audio", "url": "https://pollinations.ai", "quota": "FLUX фото + аудио в 1 GET-запрос, бесплатный тир по ключу", "role": "Картинки и звук одним API"},
        ],
    },
    "zero_signup": {
        "id": "zero_signup",
        "title": "100% Keyless — работает прямо сейчас без регистрации",
        "subtitle": "Проверенные 200 OK Keyless-шлюзы без ключей — или открой @iishkoai в Telegram без установки.",
        "combo": "auto/keyless",
        "estimated_value": "6 живых 200-OK Keyless-шлюзов + @iishkoai · $0",
        "steps": [
            {"provider": "kilo-ai-gateway", "name": "Kilo AI Gateway (Keyless)", "url": "https://api.kilo.ai/api/gateway", "quota": "484 модели · 200 OK JSON · нативный tool_calls БЕЗ ключа", "role": "Основной keyless-шлюз"},
            {"provider": "vireonix", "name": "Vireonix (Keyless)", "url": "https://vireonix.ai", "quota": "20M input / 200K output в час · 1M ctx · БЕЗ ключа", "role": "Длинный контекст без ключа"},
            {"provider": "flm-stonechat", "name": "FLM Stonechat (Keyless)", "url": "https://flm.stonech.at", "quota": "60 RPM · 20 000 req/день · 200 OK JSON БЕЗ регистрации", "role": "Высокий RPM без ключа"},
            {"provider": "free-ai-api", "name": "Free.ai API (Keyless)", "url": "https://free.ai/", "quota": "32K ctx · fair-use по IP", "role": "Резерв для кода"},
            {"provider": "apisfreellm", "name": "APIsFreeLLM (Keyless)", "url": "https://apisfreellm.com/", "quota": "10K запросов или 10M токенов/день на IP · 32K ctx", "role": "Резерв"},
            {"provider": "freeapiai", "name": "FreeAPIAI (Keyless)", "url": "https://freeapiai.com/", "quota": "10K запросов или 10M токенов/день на IP · 32K ctx", "role": "Резерв"},
            {"provider": "jina-reader", "name": "Jina Reader (Keyless)", "url": "https://r.jina.ai", "quota": "https://r.jina.ai/<URL> → чистый Markdown", "role": "Парсинг без ключа"},
        ],
    },
}


def build_starter_pack(role: str, providers_map: dict[str, dict[str, Any]], key_pools: dict[str, list[Any]], port: int = 20128) -> dict[str, Any]:
    r = (role or "vibecoder").strip().lower()
    tpl = WORK_PACK_TEMPLATES.get(r) or WORK_PACK_TEMPLATES["vibecoder"]
    enriched_steps: list[dict[str, Any]] = []
    cli_cmds: list[str] = []
    env_lines: list[str] = [f"# iishkoRouter Work Starter Pack: {tpl['title']}", f"IISHKO_ROUTER_URL=http://127.0.0.1:{port}", f"IISHKO_DEFAULT_MODEL={tpl['combo']}", ""]
    for idx, step in enumerate(tpl["steps"], 1):
        pid = step["provider"]
        pmeta = providers_map.get(pid) or {}  # empty: a separate service the router never calls
        is_keyless = bool(pmeta.get("keyless"))
        ready = is_keyless or bool(key_pools.get(pid))
        env_var = pmeta.get("env_key", "")
        if pmeta and not is_keyless:
            cli_cmds.append(f"python3 iishkorouter/cli.py keys add {pid} YOUR_{env_var}")
            env_lines.append(f"{env_var}=PASTE_KEY_FROM_{pid.upper()}")
        enriched_steps.append(
            {
                "step": idx,
                "provider_id": pid,
                "name": step["name"],
                "signup_url": step["url"],
                "quota": step["quota"],
                "role": step["role"],
                "keyless": is_keyless,
                "configured": ready,
                "key_count": len(key_pools.get(pid) or []),
                "in_router_presets": pid in providers_map,
                "api_base": pmeta.get("api_base", ""),
                "env_key": env_var,
                "cli_add_cmd": "(keyless — works automatically!)" if is_keyless else f"python3 iishkorouter/cli.py keys add {pid} <YOUR_KEY>" if pmeta else "отдельный сервис: роутер к нему не ходит, пользуйся им напрямую",
            }
        )

    base = f"http://127.0.0.1:{port}"
    return {
        "role": tpl["id"],
        "title": tpl["title"],
        "subtitle": tpl["subtitle"],
        "recommended_combo": tpl["combo"],
        "estimated_value": tpl["estimated_value"],
        "progress": {"ready": sum(s["configured"] for s in enriched_steps), "total": sum(s["in_router_presets"] for s in enriched_steps)},
        "steps": enriched_steps,
        "cli_commands": cli_cmds,
        "env_template": "\n".join(env_lines),
        "claude_code_cmd": f'ANTHROPIC_BASE_URL="{base}" ANTHROPIC_AUTH_TOKEN="iishko-local" ANTHROPIC_MODEL="{tpl["combo"]}" claude',
        "available_roles": [{"id": k, "title": v["title"]} for k, v in WORK_PACK_TEMPLATES.items()],
    }


class ControlPlaneStore:
    """SQLite WAL backing store for runtime settings, per-key model ACLs, custom providers & debug logs."""

    def __init__(self, db_path: Path | str) -> None:
        self.db_path = Path(db_path)
        self._key_calls: dict[str, deque[float]] = {}  # key id -> times of its calls in the last minute
        self._init()

    def _init(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with db_conn(self.db_path) as conn:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute(
                """CREATE TABLE IF NOT EXISTS router_settings (
                    k TEXT PRIMARY KEY,
                    v_json TEXT NOT NULL,
                    updated_at REAL NOT NULL
                )"""
            )
            conn.execute(
                """CREATE TABLE IF NOT EXISTS client_acl_keys (
                    key_id TEXT PRIMARY KEY,
                    token TEXT UNIQUE NOT NULL,
                    label TEXT NOT NULL,
                    allowed_models_json TEXT NOT NULL,
                    enabled INTEGER NOT NULL DEFAULT 1,
                    calls_count INTEGER NOT NULL DEFAULT 0,
                    created_at REAL NOT NULL,
                    last_used_at REAL DEFAULT 0
                )"""
            )
            conn.execute(
                """CREATE TABLE IF NOT EXISTS custom_providers (
                    provider_id TEXT PRIMARY KEY,
                    config_json TEXT NOT NULL,
                    updated_at REAL NOT NULL
                )"""
            )
            conn.execute(
                """CREATE TABLE IF NOT EXISTS request_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts REAL NOT NULL,
                    protocol TEXT,
                    model_req TEXT,
                    provider_id TEXT,
                    model_used TEXT,
                    status_code INTEGER,
                    latency_ms INTEGER,
                    saved_tokens INTEGER,
                    req_preview TEXT,
                    resp_preview TEXT
                )"""
            )
            conn.execute(
                """CREATE TABLE IF NOT EXISTS smart_routing_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts REAL NOT NULL,
                    combo TEXT,
                    task_type TEXT,
                    reason TEXT,
                    selected_pool TEXT,
                    excluded_lanes_json TEXT,
                    provider_id TEXT,
                    model TEXT,
                    latency_ms INTEGER,
                    ok INTEGER
                )"""
            )
            conn.execute(
                """CREATE TABLE IF NOT EXISTS swarm_runs (
                    run_id TEXT PRIMARY KEY,
                    ts REAL NOT NULL,
                    combo TEXT,
                    prompt_preview TEXT,
                    complexity TEXT,
                    worker_count INTEGER,
                    stages_json TEXT,
                    final_provider TEXT,
                    latency_ms INTEGER,
                    ok INTEGER
                )"""
            )
            conn.execute(
                """CREATE TABLE IF NOT EXISTS combo_budgets (
                    combo_name TEXT PRIMARY KEY,
                    max_calls_day INTEGER DEFAULT 0,
                    max_output_tokens INTEGER DEFAULT 0,
                    max_cost_usd_day REAL DEFAULT 0,
                    manager_thinking TEXT DEFAULT 'high',
                    worker_thinking TEXT DEFAULT 'medium',
                    updated_at REAL NOT NULL
                )"""
            )
            conn.execute(
                """CREATE TABLE IF NOT EXISTS key_usage (
                    key_id TEXT NOT NULL,
                    day TEXT NOT NULL,
                    calls INTEGER NOT NULL DEFAULT 0,
                    tokens INTEGER NOT NULL DEFAULT 0,
                    PRIMARY KEY (key_id, day)
                )"""
            )
            have = {row[1] for row in conn.execute("PRAGMA table_info(client_acl_keys)")}
            for column in KEY_LIMITS:
                if column not in have:
                    conn.execute(f"ALTER TABLE client_acl_keys ADD COLUMN {column} REAL NOT NULL DEFAULT 0")
            conn.commit()

    def get_settings(self) -> dict[str, Any]:
        out = dict(DEFAULT_SETTINGS)
        with db_conn(self.db_path) as conn:
            for k, vj in conn.execute("SELECT k, v_json FROM router_settings"):
                try:
                    out[k] = json.loads(vj)
                except Exception:
                    pass
        return out

    def update_settings(self, patch: dict[str, Any]) -> dict[str, Any]:
        now = time.time()
        with db_conn(self.db_path) as conn:
            for k, v in patch.items():
                if k in DEFAULT_SETTINGS:
                    conn.execute(
                        "INSERT INTO router_settings(k, v_json, updated_at) VALUES(?,?,?) "
                        "ON CONFLICT(k) DO UPDATE SET v_json=excluded.v_json, updated_at=excluded.updated_at",
                        (k, json.dumps(v), now),
                    )
            conn.commit()
        return self.get_settings()

    # --- Per-Key Model ACL ---
    def create_acl_key(self, label: str, allowed_models: list[str] | None = None, limits: dict[str, Any] | None = None) -> dict[str, Any]:
        kid = f"k_{secrets.token_hex(4)}"
        token = f"isk_{secrets.token_urlsafe(24)}"
        allowed = [m.strip() for m in (allowed_models or ["*"]) if m.strip()] or ["*"]
        now = time.time()
        with db_conn(self.db_path) as conn:
            conn.execute(
                "INSERT INTO client_acl_keys(key_id, token, label, allowed_models_json, enabled, calls_count, created_at) VALUES(?,?,?,?,1,0,?)",
                (kid, token, label.strip() or "Local Key", json.dumps(allowed), now),
            )
            conn.commit()
        self.set_key_limits(kid, limits or {})
        return {"key_id": kid, "token": token, "label": label.strip() or "Local Key", "allowed_models": allowed, "enabled": True, "calls_count": 0}

    def set_key_limits(self, key_id: str, limits: dict[str, Any]) -> bool:
        """Changes only the limits that are given."""
        values = {k: max(0.0, float(limits[k] or 0)) for k in KEY_LIMITS if k in limits}
        if not values:
            return False
        with db_conn(self.db_path) as conn:
            cur = conn.execute(f"UPDATE client_acl_keys SET {', '.join(f'{k}=?' for k in values)} WHERE key_id=?", (*values.values(), key_id))
            conn.commit()
        return cur.rowcount > 0

    def take_key_call(self, raw_token: str) -> tuple[str, str]:
        """Count one call of an issued key. Returns (key id, what limit it has hit); the key id is "" without such a key."""
        found = self._find_acl_key(raw_token)
        if not found:
            return "", ""
        kid, now = found[0], time.time()
        with db_conn(self.db_path) as conn:
            per_min, per_day, tokens_day = conn.execute("SELECT max_calls_min, max_calls_day, max_tokens_day FROM client_acl_keys WHERE key_id=?", (kid,)).fetchone()
            calls, tokens = conn.execute("SELECT calls, tokens FROM key_usage WHERE key_id=? AND day=?", (kid, _today())).fetchone() or (0, 0)
            recent = self._key_calls.setdefault(kid, deque())
            while recent and now - recent[0] >= 60:
                recent.popleft()
            if per_min and len(recent) >= per_min:
                return kid, f"This access key may make {int(per_min)} requests per minute"
            if per_day and calls >= per_day:
                return kid, f"This access key has used its {int(per_day)} requests for today, the count starts again at 00:00 UTC"
            if tokens_day and tokens >= tokens_day:
                return kid, f"This access key has used its {int(tokens_day)} tokens for today, the count starts again at 00:00 UTC"
            recent.append(now)
            conn.execute("UPDATE client_acl_keys SET calls_count=calls_count+1, last_used_at=? WHERE key_id=?", (now, kid))
            self._add_usage(conn, kid, calls=1)
        return kid, ""

    def add_key_tokens(self, key_id: str, tokens: int) -> None:
        if tokens > 0:
            with db_conn(self.db_path) as conn:
                self._add_usage(conn, key_id, tokens=tokens)

    @staticmethod
    def _add_usage(conn: sqlite3.Connection, key_id: str, calls: int = 0, tokens: int = 0) -> None:
        conn.execute(
            "INSERT INTO key_usage(key_id, day, calls, tokens) VALUES(?,?,?,?) ON CONFLICT(key_id, day) DO UPDATE SET calls=calls+excluded.calls, tokens=tokens+excluded.tokens",
            (key_id, _today(), calls, tokens),
        )
        conn.commit()

    def list_acl_keys(self) -> list[dict[str, Any]]:
        with db_conn(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("SELECT * FROM client_acl_keys ORDER BY created_at DESC").fetchall()
            used = {r["key_id"]: r for r in conn.execute("SELECT key_id, calls, tokens FROM key_usage WHERE day=?", (_today(),))}
        out = []
        for r in rows:
            tok = r["token"]
            out.append(
                {
                    "key_id": r["key_id"],
                    "token_masked": f"{tok[:8]}...{tok[-4:]}" if len(tok) > 14 else "isk_***",
                    "label": r["label"],
                    "allowed_models": json.loads(r["allowed_models_json"]),
                    "enabled": bool(r["enabled"]),
                    "calls_count": r["calls_count"],
                    "created_at": r["created_at"],
                    "last_used_at": r["last_used_at"],
                    **{k: r[k] for k in KEY_LIMITS},
                    "expired": bool(r["expires_at"] and r["expires_at"] <= time.time()),
                    "calls_today": used[r["key_id"]]["calls"] if r["key_id"] in used else 0,
                    "tokens_today": used[r["key_id"]]["tokens"] if r["key_id"] in used else 0,
                }
            )
        return out

    def delete_acl_key(self, key_id: str) -> bool:
        with db_conn(self.db_path) as conn:
            cur = conn.execute("DELETE FROM client_acl_keys WHERE key_id=?", (key_id,))
            conn.execute("DELETE FROM key_usage WHERE key_id=?", (key_id,))
            conn.commit()
        return cur.rowcount > 0

    def _find_acl_key(self, raw_token: str) -> tuple[str, list[str], bool] | None:
        """(key id, allowed models, enabled) of an issued key. An expired key is not enabled."""
        tok = (raw_token or "").strip()
        if tok.lower().startswith("bearer "):
            tok = tok[7:].strip()
        if not tok:
            return None
        with db_conn(self.db_path) as conn:
            row = conn.execute("SELECT key_id, allowed_models_json, enabled AND (expires_at=0 OR expires_at>?) FROM client_acl_keys WHERE token=?", (time.time(), tok)).fetchone()
        return (row[0], json.loads(row[1]), bool(row[2])) if row else None

    def is_acl_key(self, raw_token: str) -> bool:
        found = self._find_acl_key(raw_token)
        return bool(found and found[2])

    def verify_acl(self, raw_token: str, model_req: str) -> tuple[bool, str]:
        """Model list of an issued key, an empty name asks only if the key is valid. Who needs a key at all is decided by `access_guard` in server.py."""
        found = self._find_acl_key(raw_token)
        if not found:
            return True, ""
        _, allowed, enabled = found
        if not enabled:
            return False, "This access key is disabled or expired"
        model_req = split_variants(model_req)[0]  # `auto/coding:fast` is still `auto/coding`
        if model_req and "*" not in allowed and model_req not in allowed and not any(a.endswith("*") and model_req.startswith(a[:-1]) for a in allowed):
            return False, f"Model '{model_req}' is not allowed for this API key (allowed: {', '.join(allowed)})"
        return True, ""

    def tunnel_key(self) -> str:
        """The key for requests that come through the tunnel. It stays the same between starts."""
        with db_conn(self.db_path) as conn:
            row = conn.execute("SELECT token FROM client_acl_keys WHERE label='tunnel' AND enabled=1 AND (expires_at=0 OR expires_at>?) ORDER BY created_at LIMIT 1", (time.time(),)).fetchone()
        return row[0] if row else self.create_acl_key("tunnel")["token"]

    # --- Custom Providers ---
    def save_custom_provider(self, cfg: dict[str, Any]) -> dict[str, Any]:
        pid = str(cfg.get("id") or "").strip().lower().replace(" ", "-")
        if not pid:
            raise ValueError("Provider id required")
        with db_conn(self.db_path) as conn:
            conn.execute(
                "INSERT INTO custom_providers(provider_id, config_json, updated_at) VALUES(?,?,?) "
                "ON CONFLICT(provider_id) DO UPDATE SET config_json=excluded.config_json, updated_at=excluded.updated_at",
                (pid, json.dumps(cfg, ensure_ascii=False), time.time()),
            )
            conn.commit()
        return cfg

    def load_custom_providers(self) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        with db_conn(self.db_path) as conn:
            for pid, cj in conn.execute("SELECT provider_id, config_json FROM custom_providers"):
                try:
                    out[pid] = json.loads(cj)
                except Exception:
                    pass
        return out

    # --- Scrubbed Request Inspector Logs ---
    def add_request_log(
        self,
        *,
        protocol: str,
        model_req: str,
        provider_id: str,
        model_used: str,
        status_code: int,
        latency_ms: int,
        saved_tokens: int,
        req_preview: str,
        resp_preview: str,
    ) -> None:
        with db_conn(self.db_path) as conn:
            conn.execute(
                """INSERT INTO request_logs(ts, protocol, model_req, provider_id, model_used, status_code, latency_ms, saved_tokens, req_preview, resp_preview)
                   VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (
                    time.time(),
                    protocol,
                    model_req,
                    provider_id,
                    model_used,
                    status_code,
                    latency_ms,
                    saved_tokens,
                    scrub_secrets(req_preview)[:600],
                    scrub_secrets(resp_preview)[:800],
                ),
            )
            conn.execute("DELETE FROM request_logs WHERE id NOT IN (SELECT id FROM request_logs ORDER BY id DESC LIMIT 150)")
            conn.commit()

    def get_request_logs(self, limit: int = 40) -> list[dict[str, Any]]:
        with db_conn(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("SELECT * FROM request_logs ORDER BY id DESC LIMIT ?", (min(max(limit, 1), 150),)).fetchall()
        return [dict(r) for r in rows]

    # --- Smart Routing Persisted Telemetry ---
    def add_smart_routing_log(
        self,
        *,
        combo: str,
        task_type: str,
        reason: str,
        selected_pool: str,
        excluded_lanes: list[str],
        provider_id: str,
        model: str,
        latency_ms: int,
        ok: bool,
    ) -> None:
        with db_conn(self.db_path) as conn:
            conn.execute(
                """INSERT INTO smart_routing_logs(ts, combo, task_type, reason, selected_pool, excluded_lanes_json, provider_id, model, latency_ms, ok)
                   VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (
                    time.time(),
                    combo,
                    task_type,
                    reason[:200],
                    selected_pool,
                    json.dumps(excluded_lanes[:12]),
                    provider_id,
                    model,
                    latency_ms,
                    1 if ok else 0,
                ),
            )
            conn.execute("DELETE FROM smart_routing_logs WHERE id NOT IN (SELECT id FROM smart_routing_logs ORDER BY id DESC LIMIT 300)")
            conn.commit()

    def get_smart_routing_logs(self, limit: int = 40, task_type: str = "") -> list[dict[str, Any]]:
        with db_conn(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            if task_type:
                rows = conn.execute(
                    "SELECT * FROM smart_routing_logs WHERE task_type=? ORDER BY id DESC LIMIT ?",
                    (task_type, min(max(limit, 1), 200)),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM smart_routing_logs ORDER BY id DESC LIMIT ?",
                    (min(max(limit, 1), 200),),
                ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            try:
                d["excluded_lanes"] = json.loads(d.pop("excluded_lanes_json") or "[]")
            except Exception:
                d["excluded_lanes"] = []
            d["ok"] = bool(d.get("ok"))
            out.append(d)
        return out

    # --- Hierarchical Swarm Runs ---
    def save_swarm_run(
        self,
        *,
        run_id: str,
        combo: str,
        prompt_preview: str,
        complexity: str,
        worker_count: int,
        stages: list[dict[str, Any]],
        final_provider: str,
        latency_ms: int,
        ok: bool,
    ) -> None:
        with db_conn(self.db_path) as conn:
            conn.execute(
                """INSERT INTO swarm_runs(run_id, ts, combo, prompt_preview, complexity, worker_count, stages_json, final_provider, latency_ms, ok)
                   VALUES(?,?,?,?,?,?,?,?,?,?)
                   ON CONFLICT(run_id) DO UPDATE SET stages_json=excluded.stages_json, final_provider=excluded.final_provider, latency_ms=excluded.latency_ms, ok=excluded.ok""",
                (
                    run_id,
                    time.time(),
                    combo,
                    scrub_secrets(prompt_preview)[:300],
                    complexity,
                    worker_count,
                    json.dumps(stages, ensure_ascii=False),
                    final_provider,
                    latency_ms,
                    1 if ok else 0,
                ),
            )
            conn.execute("DELETE FROM swarm_runs WHERE run_id NOT IN (SELECT run_id FROM swarm_runs ORDER BY ts DESC LIMIT 60)")
            conn.commit()

    def get_swarm_runs(self, limit: int = 20) -> list[dict[str, Any]]:
        with db_conn(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("SELECT * FROM swarm_runs ORDER BY ts DESC LIMIT ?", (min(max(limit, 1), 60),)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            try:
                d["stages"] = json.loads(d.pop("stages_json") or "[]")
            except Exception:
                d["stages"] = []
            d["ok"] = bool(d.get("ok"))
            out.append(d)
        return out

    # --- Per-Combo Budgets & Thinking Overrides ---
    def get_combo_budgets(self) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        with db_conn(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            for r in conn.execute("SELECT * FROM combo_budgets"):
                d = dict(r)
                out[d["combo_name"]] = d
        return out

    def save_combo_budget(self, combo_name: str, cfg: dict[str, Any]) -> dict[str, Any]:
        now = time.time()
        max_calls = max(0, int(cfg.get("max_calls_day") or 0))
        max_out = max(0, int(cfg.get("max_output_tokens") or 0))
        max_cost = max(0.0, float(cfg.get("max_cost_usd_day") or 0.0))
        mgr_th = str(cfg.get("manager_thinking") or "high")[:16]
        wrk_th = str(cfg.get("worker_thinking") or "medium")[:16]
        with db_conn(self.db_path) as conn:
            conn.execute(
                """INSERT INTO combo_budgets(combo_name, max_calls_day, max_output_tokens, max_cost_usd_day, manager_thinking, worker_thinking, updated_at)
                   VALUES(?,?,?,?,?,?,?)
                   ON CONFLICT(combo_name) DO UPDATE SET
                     max_calls_day=excluded.max_calls_day, max_output_tokens=excluded.max_output_tokens,
                     max_cost_usd_day=excluded.max_cost_usd_day, manager_thinking=excluded.manager_thinking,
                     worker_thinking=excluded.worker_thinking, updated_at=excluded.updated_at""",
                (combo_name, max_calls, max_out, max_cost, mgr_th, wrk_th, now),
            )
            conn.commit()
        return {
            "combo_name": combo_name,
            "max_calls_day": max_calls,
            "max_output_tokens": max_out,
            "max_cost_usd_day": max_cost,
            "manager_thinking": mgr_th,
            "worker_thinking": wrk_th,
        }


# ==============================================================================
# 1-Click Quick-Add Auto-Detector & Local Environment Scanner
# ==============================================================================

def _custom_endpoint(url: str, key: str, model: str = "", name: str = "") -> dict[str, Any]:
    host = re.sub(r"^https?://", "", url).split("/")[0].split(":")[0]
    pid = re.sub(r"[^a-z0-9-]+", "-", (name or host).lower()).strip("-") or f"custom-{secrets.token_hex(2)}"
    return {"kind": "custom", "provider_id": pid, "name": name or host, "api_base": url, "key": key, "default_model": model or "auto", "source": "url"}


def parse_quick_add_input(raw_text: str, providers_map: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Turn pasted text into keys, cookies and endpoints:

      - EditThisCookie JSON array, Netscape cookies.txt or browser `curl` with `Cookie:`
      - a bare key or session token with a known prefix (`KEY_PREFIXES`, `sk-ant-sid01-`, `ghu_`)
      - `NAME=value` or `export NAME=value` for known variables (incl. `*_COOKIE`)
      - `https://api.example.com/v1 | key [| model]` or `https://panel.example.com | session=...`
      - `provider: key` (including `claude-web: sessionKey=...`, `qwen-web: token=...`, etc.)
      - raw browser `Cookie:` lines with recognizable cookie names (`sessionKey=`, `__Secure-1PSID=`, `p-b=`, `kimi-auth=`, ...)

    A line that fits none of these comes back as `{"kind": "unknown", "error": ...}`, never silently dropped.
    """
    raw_stripped = (raw_text or "").strip()
    if not raw_stripped:
        return []

    # Whole-blob cookie formats (EditThisCookie JSON, Netscape cookies.txt, browser Copy-as-cURL)
    if (
        raw_stripped.startswith("[")
        or (raw_stripped.startswith("{") and '"cookies"' in raw_stripped)
        or "# Netscape" in raw_stripped
        or ("\t" in raw_stripped and bool(re.search(r"(?m)^[^\s#]+\t(?:TRUE|FALSE)\t/", raw_stripped)))
        or (re.match(r"^curl\s+", raw_stripped, re.I) and re.search(r"(?:cookie\s*:|-b\s|--cookie\s)", raw_stripped, re.I))
    ):
        blob = parse_cookie_blob(raw_stripped)
        if blob["ok"] and blob["provider_id"] in providers_map:
            return [{
                "kind": "cookie",
                "provider_id": blob["provider_id"],
                "key": blob["cookie"],
                "api_base": blob.get("api_base", ""),
                "source": f"cookie:{blob['format']}",
            }]

    by_env = {str(m.get("env_key")).upper(): pid for pid, m in providers_map.items() if m.get("env_key")}
    results: list[dict[str, Any]] = []

    def _key(pid: str, key: str, source: str, kind: str = "key", api_base: str = "") -> None:
        item: dict[str, Any] = {"kind": kind, "provider_id": pid, "key": key, "source": source}
        if api_base:
            item["api_base"] = api_base
        results.append(item)

    for raw_line in raw_stripped.splitlines():
        line = raw_line.strip().removeprefix("export ").strip()
        if not line or line.startswith("#"):
            continue

        if "|" in line and "http" in line:
            parts = [x.strip() for x in line.split("|")]
            name = "" if parts[0].startswith("http") else parts.pop(0)
            if parts and parts[0].startswith("http"):
                url, key, model = (parts + ["", ""])[:3]
                # Panel URL | session=... / token=... -> real cookie bridge
                if not name and re.match(r"^(?:cookie\s*:\s*)?(?:session|token|new-api-user)\s*=", key, re.I):
                    blob = parse_cookie_blob(f"{url} | {key}")
                    if blob["ok"] and blob["provider_id"] in providers_map:
                        _key(blob["provider_id"], blob["cookie"], "cookie:url", kind="cookie", api_base=blob["api_base"])
                        continue
                results.append(_custom_endpoint(url, key, model, name))
                continue
        if line.startswith(("http://", "https://")):
            results.append(_custom_endpoint(line, ""))
            continue

        env = re.match(r"([A-Za-z_][A-Za-z0-9_]*)\s*=(?!=)\s*(.*)$", line)
        if env and (env[1].isupper() or env[1].upper() in ENV_NAME_TO_PROVIDER):
            var, val = env[1].upper(), env[2].strip().strip("\"'")
            if not val or val.startswith(("PASTE_", "YOUR_")):
                continue
            pid = ENV_NAME_TO_PROVIDER.get(var) or by_env.get(var, "")
            if pid in providers_map:
                is_c = (providers_map[pid].get("auth_mode") == "cookie")
                _key(pid, val, f"env:{var}", kind="cookie" if is_c else "key")
                continue
            if re.search(r"KEY|TOKEN|COOKIE", var):  # a .env also holds ports, flags and database URLs: not worth a complaint
                results.append({"kind": "unknown", "error": f"{var}: не знаю такого провайдера. Если это OpenAI-совместимый API, добавь строкой «https://адрес/v1 | ключ»"})
            continue

        head, colon, tail = line.partition(":")
        if colon and tail.strip() and head.strip().lower() != "cookie":
            pid = resolve_provider_id(head, providers_map)
            if pid:
                is_c = (providers_map[pid].get("auth_mode") == "cookie")
                val_s = tail.strip()
                if is_c:
                    blob = parse_cookie_blob(val_s, pid)
                    _key(pid, blob["cookie"] or val_s, "cookie:explicit", kind="cookie", api_base=blob.get("api_base", ""))
                else:
                    _key(pid, val_s, "explicit")
            else:
                results.append({"kind": "unknown", "error": f"Провайдера «{head.strip()[:20]}» в роутере нет"})
            continue

        # Distinctive browser session / cookie header lines
        if line.startswith("sk-ant-sid01-") and "claude-web" in providers_map:
            _key("claude-web", f"sessionKey={line}", "cookie:auto-prefix", kind="cookie")
            continue
        if line.startswith("ghu_") and "github-copilot-session" in providers_map:
            _key("github-copilot-session", line, "cookie:auto-prefix", kind="cookie")
            continue
        if "=" in line and not line.startswith("sk-"):
            blob = parse_cookie_blob(line)
            if blob["ok"] and blob["provider_id"] in providers_map:
                _key(blob["provider_id"], blob["cookie"], f"cookie:{blob['format']}", kind="cookie")
                continue

        pid = next((target for prefix, target in KEY_PREFIXES if line.startswith(prefix)), "")
        if pid in providers_map:
            _key(pid, line, "auto-prefix")
        else:
            hint = "так начинаются ключи OpenAI, DeepSeek и большинства шлюзов" if line.startswith("sk-") else "префикс незнаком"
            results.append({"kind": "unknown", "error": f"«{line[:6]}…»: {hint}. Напиши «провайдер: ключ» или «https://адрес/v1 | ключ»"})
    return results


def _same_host(url: str, provider: dict[str, Any]) -> bool:
    host = urlsplit(url).hostname
    return bool(host) and host in {urlsplit(provider.get(k) or "").hostname for k in ("api_base", "anthropic_base")}


def scan_local_environment(providers_map: dict[str, dict[str, Any]], env: dict[str, str] | None = None, home: Path | None = None) -> list[dict[str, Any]]:
    """Look for API keys and local IDE session tokens in the environment, .env files and CLI configs. Nothing leaves this machine.

    Each item is `{"provider_id", "key", "source"}`, or `{"provider_id", "source", "skip": why}` for a key that
    is there but must not be taken.
    """
    home = home or Path.home()
    found: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    by_env = {**{str(m["env_key"]).upper(): pid for pid, m in providers_map.items() if m.get("env_key")}, **ENV_NAME_TO_PROVIDER}

    def _add(pid: str, key: str, source: str, base_url: str = "") -> None:
        val = (key or "").strip().strip("\"'")
        if pid not in providers_map or len(val) < 10 or val.startswith(("PASTE_", "YOUR_", "sk-YOUR", "iishko-", "sk-iishko", "isk_")) or (pid, val) in seen:
            return
        seen.add((pid, val))
        if urlsplit(base_url).hostname in ("127.0.0.1", "localhost", "::1"):
            return  # this router, or another local one
        if base_url and not _same_host(base_url, providers_map[pid]):
            found.append({"provider_id": pid, "source": source, "skip": f"ключ от {urlsplit(base_url).hostname or base_url}, а не от {providers_map[pid].get('name', pid)}"})
        else:
            found.append({"provider_id": pid, "key": val, "source": source})

    def _add_env(env: dict[str, str], source: str) -> None:
        for var, val in env.items():
            pid = by_env.get(var.upper(), "")
            if pid:
                _add(pid, val, source.format(var), next((env[v] for v in _BASE_URL_VARS.get(var.upper(), ()) if env.get(v)), ""))

    _add_env(dict(os.environ) if env is None else env, "env:{}")
    for candidate in dict.fromkeys((home / ".env", Path.cwd() / ".env", home / ".gemini" / ".env")):
        with contextlib.suppress(OSError):
            pairs = (ln.strip().removeprefix("export ").split("=", 1) for ln in candidate.read_text(encoding="utf-8", errors="ignore").splitlines() if "=" in ln and not ln.lstrip().startswith("#"))
            _add_env({k.strip(): v.strip().strip("\"'") for k, v in pairs}, f"file:{candidate.name}")

    def _json(path: Path) -> dict[str, Any]:
        with contextlib.suppress(OSError, ValueError):
            data = json.loads(path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        return {}

    claude_env = _json(home / ".claude" / "settings.json").get("env") or {}
    _add("anthropic", str(claude_env.get("ANTHROPIC_API_KEY") or ""), "cli:~/.claude/settings.json", str(claude_env.get("ANTHROPIC_BASE_URL") or ""))
    _add("openai", str(_json(home / ".codex" / "auth.json").get("OPENAI_API_KEY") or ""), "cli:~/.codex/auth.json")
    for pname, pval in (_json(home / ".config" / "opencode" / "opencode.json").get("provider") or {}).items():
        opts = (pval.get("options") if isinstance(pval, dict) else None) or {}
        _add(resolve_provider_id(pname, providers_map), str(opts.get("apiKey") or ""), "cli:opencode.json", str(opts.get("baseURL") or ""))

    for sess in scan_local_cookie_sessions(home):
        _add(sess["provider_id"], sess["key"], sess["source"])

    return found


# ==============================================================================
# 1-Click CLI Tool Config Writer & Backup Restore
# ==============================================================================

class CLIToolManager:
    """Safely detects, writes, merges & restores 16 local IDE/CLI/Agent/Shell configs in 1 click."""

    def __init__(self, port: int = 20128, base_url: str = "") -> None:
        self.port = port
        self.base_url = base_url.rstrip("/")

    def _base_v1(self) -> str:
        return f"{self._base_root()}/v1"

    def _base_root(self) -> str:
        return self.base_url or f"http://127.0.0.1:{self.port}"

    def _shell_rc_path(self) -> Path:
        home = Path.home()
        shell = os.environ.get("SHELL", "")
        if "zsh" in shell or (home / ".zshrc").is_file():
            return home / ".zshrc"
        return home / ".bashrc"

    def _tool_defs(self) -> list[dict[str, Any]]:
        home = Path.home()
        rc_path = self._shell_rc_path()
        return [
            {
                "id": "claude-code",
                "name": "Claude Code",
                "category": "cli",
                "protocol": "Anthropic /v1/messages",
                "path": str(home / ".claude" / "settings.json"),
                "detect_dirs": [str(home / ".claude")],
                "binary": "claude",
                "writable": True,
                "recommended": True,
                "desc": "Нативный Anthropic API + авто-фоллбек и RTK Token Saver",
            },
            {
                "id": "cursor-mcp",
                "name": "Cursor IDE (MCP + Env)",
                "category": "ide",
                "protocol": "MCP + OpenAI /v1",
                "path": str(home / ".cursor" / "mcp.json"),
                "detect_dirs": [str(home / ".cursor")],
                "binary": "cursor",
                "writable": True,
                "recommended": True,
                "desc": "Подключает встроенный MCP-шлюз в ~/.cursor/mcp.json + Base URL",
            },
            {
                "id": "codex",
                "name": "OpenAI Codex CLI",
                "category": "cli",
                "protocol": "OpenAI / Responses",
                "path": str(home / ".codex" / "config.toml"),
                "detect_dirs": [str(home / ".codex")],
                "binary": "codex",
                "writable": True,
                "recommended": True,
                "desc": "Прописывает профиль iishkorouter в ~/.codex/config.toml",
            },
            {
                "id": "opencode",
                "name": "OpenCode CLI",
                "category": "cli",
                "protocol": "OpenAI /v1",
                "path": str(home / ".config" / "opencode" / "opencode.json"),
                "detect_dirs": [str(home / ".config" / "opencode")],
                "binary": "opencode",
                "writable": True,
                "recommended": True,
                "desc": "Добавляет провайдер iishkoRouter и 4 комбо в opencode.json",
            },
            {
                "id": "cline",
                "name": "Cline / Roo Code",
                "category": "ide",
                "protocol": "OpenAI /v1",
                "path": str(home / ".vscode" / "iishkorouter-cline.json"),
                "detect_dirs": [str(home / ".vscode"), str(home / ".config" / "Code")],
                "binary": "code",
                "writable": True,
                "recommended": False,
                "desc": "Сохраняет готовый OpenAI-Compatible профиль под VS Code / Cline",
            },
            {
                "id": "windsurf-mcp",
                "name": "Windsurf IDE (MCP)",
                "category": "ide",
                "protocol": "MCP JSON-RPC",
                "path": str(home / ".codeium" / "windsurf" / "mcp_config.json"),
                "detect_dirs": [str(home / ".codeium" / "windsurf")],
                "binary": "windsurf",
                "writable": True,
                "recommended": False,
                "desc": "Добавляет iishkoRouter MCP-сервер в mcp_config.json Windsurf",
            },
            {
                "id": "zed",
                "name": "Zed Editor",
                "category": "ide",
                "protocol": "OpenAI /v1",
                "path": str(home / ".config" / "zed" / "settings.json"),
                "detect_dirs": [str(home / ".config" / "zed")],
                "binary": "zed",
                "writable": True,
                "recommended": False,
                "desc": "Добавляет отдельного провайдера iishkorouter в language_models.openai_compatible",
            },
            {
                "id": "continue",
                "name": "Continue.dev",
                "category": "ide",
                "protocol": "OpenAI /v1",
                "path": str(home / ".continue" / "config.yaml"),
                "detect_dirs": [str(home / ".continue")],
                "binary": "continue",
                "writable": True,
                "recommended": False,
                "desc": "Добавляет модель iishkoRouter в ~/.continue/config.yaml",
            },
            {
                "id": "aider",
                "name": "Aider CLI",
                "category": "cli",
                "protocol": "OpenAI /v1",
                "path": str(home / ".aider.conf.yml"),
                "detect_dirs": [str(home / ".aider")],
                "binary": "aider",
                "writable": True,
                "recommended": True,
                "desc": "Записывает openai-api-base, ключ и модель в ~/.aider.conf.yml",
            },
            {
                "id": "gemini-cli",
                "name": "Gemini CLI",
                "category": "cli",
                "protocol": "MCP + Env",
                "path": str(home / ".gemini" / "settings.json"),
                "detect_dirs": [str(home / ".gemini")],
                "binary": "gemini",
                "writable": True,
                "recommended": False,
                "desc": "Подключает MCP-сервер iishkoRouter в ~/.gemini/settings.json",
            },
            {
                "id": "claude-mcp",
                "name": "Claude MCP (~/.claude.json)",
                "category": "agent",
                "protocol": "MCP JSON-RPC",
                "path": str(home / ".claude.json"),
                "detect_dirs": [str(home / ".claude")],
                "binary": "claude",
                "writable": True,
                "recommended": False,
                "desc": "Регистрирует http://127.0.0.1:20128/mcp в глобальном ~/.claude.json",
            },
            {
                "id": "goose",
                "name": "Goose AI Agent",
                "category": "agent",
                "protocol": "OpenAI /v1",
                "path": str(home / ".config" / "goose" / "config.yaml"),
                "detect_dirs": [str(home / ".config" / "goose")],
                "binary": "goose",
                "writable": True,
                "recommended": False,
                "desc": "Настраивает Goose на локальный шлюз iishkoRouter",
            },
            {
                "id": "openhands",
                "name": "OpenHands / SWE-Agent",
                "category": "agent",
                "protocol": "OpenAI /v1",
                "path": str(home / ".openhands" / "config.toml"),
                "detect_dirs": [str(home / ".openhands")],
                "binary": "openhands",
                "writable": True,
                "recommended": False,
                "desc": "Пишет секцию [llm] с локальным base_url и авто-фоллбеком",
            },
            {
                "id": "universal-env",
                "name": "Universal .env (Python / SDK / Agents)",
                "category": "shell",
                "protocol": "OpenAI + Anthropic + Gemini",
                "path": str(home / ".iishkorouter.env"),
                "detect_dirs": [],
                "binary": "python3",
                "writable": True,
                "recommended": True,
                "desc": "Единый ~/.iishkorouter.env для Python, Node, LangChain, CrewAI и n8n",
            },
            {
                "id": "shell-rc",
                "name": f"Shell Auto-Export (~/{rc_path.name})",
                "category": "shell",
                "protocol": "Global ENV",
                "path": str(rc_path),
                "detect_dirs": [],
                "binary": "",  # opt-in only: it redirects every OpenAI/Anthropic SDK started from the shell
                "writable": True,
                "recommended": False,
                "desc": "Блок export в rc-файле: через шлюз пойдут ВСЕ программы на OpenAI/Anthropic SDK",
            },
            {
                "id": "project-mcp",
                "name": "Universal MCP (~/.mcp.json)",
                "category": "shell",
                "protocol": "MCP JSON-RPC 2.0",
                "path": str(home / ".mcp.json"),
                "detect_dirs": [],
                "binary": "",
                "writable": True,
                "recommended": True,
                "desc": "Готовый .mcp.json с живым эндпоинтом /mcp и каталогом 4 491 API",
            },
        ]

    def _mcp_entry(self, tool_id: str) -> dict[str, str]:
        url = f"{self._base_root()}/mcp"
        if tool_id == "gemini-cli":  # in Gemini CLI `url` means SSE, `httpUrl` means Streamable HTTP
            return {"httpUrl": url}
        if tool_id in ("claude-mcp", "project-mcp"):  # Claude Code skips an entry with `url` but no `type`
            return {"type": "http", "url": url}
        return {"url": url}

    def _plan(self, tool_id: str, combo: str, api_key: str) -> tuple[cfgp.Editor, cfgp.Finder]:
        """What to write into a tool's config, and how to recognise it there without a record (router <= 4.1)."""
        k = api_key or "iishko-local"
        m = combo or "auto/coding"
        v1, root = self._base_v1(), self._base_root()
        v1_re, any_val = re.escape(v1), r'[^"\n]*'

        if tool_id == "claude-code":
            env = {
                "ANTHROPIC_BASE_URL": root,
                "ANTHROPIC_AUTH_TOKEN": k,
                "ANTHROPIC_MODEL": m,
                "ANTHROPIC_DEFAULT_HAIKU_MODEL": "auto/keyless",
            }
            return cfgp.json_edit({("env", name): val for name, val in env.items()}), cfgp.json_finder({
                ("env", "ANTHROPIC_BASE_URL"): lambda v: v == root,
                ("env", "ANTHROPIC_AUTH_TOKEN"): lambda v: str(v).startswith(("iishko-", "isk_")),
                ("env", "ANTHROPIC_MODEL"): lambda v: "/" in str(v),
                ("env", "ANTHROPIC_SMALL_FAST_MODEL"): lambda v: v == "auto/keyless",
            })
        if tool_id in ("claude-mcp", "cursor-mcp", "windsurf-mcp", "gemini-cli", "project-mcp"):
            path = ("mcpServers", "iishkorouter")
            return cfgp.json_edit({path: self._mcp_entry(tool_id)}), cfgp.json_finder({path: lambda _v: True})
        if tool_id == "opencode":
            path = ("provider", "iishkorouter")
            entry = {
                "npm": "@ai-sdk/openai-compatible",
                "name": "iishkoRouter",
                "options": {"baseURL": v1, "apiKey": k},
                "models": {
                    m: {"name": f"iishkoRouter ({m})"},
                    "auto/smart": {"name": "iishkoRouter Smart"},
                    "auto/keyless": {"name": "iishkoRouter Keyless $0"},
                    "auto/uncensored": {"name": "iishkoRouter Uncensored"},
                },
            }
            return cfgp.json_edit({path: entry, ("model",): f"iishkorouter/{m}"}), cfgp.json_finder({
                path: lambda _v: True,
                ("model",): lambda v: str(v).startswith("iishkorouter/"),
            })
        if tool_id == "zed":
            entry = {
                "api_url": v1,
                "available_models": [
                    {"name": m, "display_name": f"iishkoRouter ({m})", "max_tokens": 128000},
                    {"name": "auto/smart", "display_name": "iishkoRouter Smart", "max_tokens": 200000},
                ],
            }
            # Old versions took over the user's own `openai` provider.
            return cfgp.json_edit({("language_models", "openai_compatible", "iishkorouter"): entry}), cfgp.json_finder({
                ("language_models", "openai"): lambda v: isinstance(v, dict) and v.get("api_url") == v1,
            })
        if tool_id == "cline":
            vals = {
                "apiProvider": "openai",
                "openAiBaseUrl": v1,
                "openAiApiKey": k,
                "openAiModelId": m,
                "customModels": [m, "auto/smart", "auto/keyless", "auto/uncensored"],
            }
            return cfgp.json_edit({(name,): val for name, val in vals.items()}), cfgp.json_finder({
                ("openAiBaseUrl",): lambda v: v == v1,
                **{(name,): lambda _v: True for name in vals if name != "openAiBaseUrl"},
            }, overwrote=True)
        if tool_id == "codex":
            body = f'name = "iishkoRouter"\nbase_url = "{v1}"\nwire_api = "responses"'
            if k != "iishko-local":
                body += f'\nexperimental_bearer_token = "{k}"'
            return cfgp.toml_edit({"model_provider": '"iishkorouter"', "model": f'"{m}"'}, "model_providers.iishkorouter", body), cfgp.text_finder(
                rf'^model_provider = "iishkorouter"\nmodel = "{any_val}"\n\n\[model_providers\.iishkorouter\]\nname = "iishkoRouter"\n'
                rf'base_url = "{v1_re}"\nenv_key = "OPENAI_API_KEY"\n?'
            )
        if tool_id == "openhands":
            return cfgp.toml_edit({}, "llm", f'base_url = "{v1}"\napi_key = "{k}"\nmodel = "openai/{m}"'), cfgp.text_finder(
                rf'^\[llm\]\nbase_url = "{v1_re}"\napi_key = "{any_val}"\nmodel = "openai/{any_val}"\n?'
            )
        if tool_id == "aider":
            return cfgp.yaml_edit({"openai-api-base": v1, "openai-api-key": k, "model": f"openai/{m}"}), cfgp.text_finder(
                rf"^openai-api-base: {v1_re}\nopenai-api-key: .*\nmodel: openai/.*\n?"
            )
        if tool_id == "goose":
            # OPENAI_HOST is the bare host: Goose appends OPENAI_BASE_PATH itself.
            vals = {"GOOSE_PROVIDER": "openai", "GOOSE_MODEL": m, "OPENAI_HOST": root, "OPENAI_BASE_PATH": "v1/chat/completions"}
            return cfgp.yaml_edit(vals), cfgp.text_finder(rf"^GOOSE_PROVIDER: openai\nOPENAI_HOST: {v1_re}\nGOOSE_MODEL: .*\n?")
        if tool_id == "continue":
            item = f"  - name: iishkoRouter ({m})\n    provider: openai\n    apiBase: {v1}\n    apiKey: {k}\n    model: {m}"
            header = "name: Local Config\nversion: 1.0.0\nschema: v1"  # required by Continue
            return cfgp.yaml_list_item_edit("models", item, header), self._find_in_continue
        if tool_id in ("universal-env", "shell-rc"):
            lines = [
                f'export OPENAI_BASE_URL="{v1}"',
                f'export OPENAI_API_BASE="{v1}"',
                f'export OPENAI_API_KEY="{k}"',
                f'export ANTHROPIC_BASE_URL="{root}"',
                f'export ANTHROPIC_AUTH_TOKEN="{k}"',
                f'export ANTHROPIC_MODEL="{m}"',
            ]
            if tool_id == "universal-env":
                lines += [
                    f'export GOOGLE_GEMINI_BASE_URL="{root}"',  # Gemini CLI and Google's SDK
                    f'export GEMINI_API_BASE="{root}"',  # LiteLLM
                    f'export GEMINI_API_KEY="{k}"',
                    f'export IISHKO_MODEL="{m}"',
                ]
            return cfgp.block_edit("\n".join(lines)), cfgp.text_finder(
                r"^# iishkoRouter universal environment .*\n(?:export [A-Z_]+=.*\n?)+"
            )
        raise KeyError(tool_id)

    @staticmethod
    def _find_in_continue(text: str, backup: str) -> dict[str, str] | None:
        found = cfgp.text_finder(
            r"^  - name: iishkoRouter \(.*\)\n    provider: openai\n    apiBase: .*\n    apiKey: .*\n    model: .*\n?", overwrote=False
        )(text, backup)
        if found and cfgp.BEGIN not in text and "models:" not in backup:  # 4.1 added the key itself
            found["text"] = re.sub(r"^models:\n\Z", "", found["text"], flags=re.M)
        return found

    NOTES = {
        "gemini-cli": "Подключены инструменты MCP, отвечает по-прежнему Google. Чтобы и ответы шли через роутер: в Gemini CLI выбери /auth, «Use Gemini API key», "
        "и запускай его так: GOOGLE_GEMINI_BASE_URL={root} GEMINI_API_KEY=iishko-local gemini -m auto/coding",
        "goose": "Goose берёт ключ только из окружения: export OPENAI_API_KEY=iishko-local",
        "zed": "Zed спросит ключ для iishkorouter: подойдёт любой, например iishko-local",
        "openhands": "Новый OpenHands CLI читает ~/.openhands/agent_settings.json: если правка не подхватилась, задай модель там",
    }

    def snippet_for(self, tool_id: str, combo: str = "auto/coding", api_key: str = "iishko-local") -> str:
        """The same text `apply` would put into an empty file, for pasting by hand."""
        if tool_id == "claude-code":
            return (
                f'export ANTHROPIC_BASE_URL="{self._base_root()}"\n'
                f'export ANTHROPIC_AUTH_TOKEN="{api_key or "iishko-local"}"\n'
                f'export ANTHROPIC_MODEL="{combo or "auto/coding"}"\nclaude'
            )
        text, _ = self._plan(tool_id, combo, api_key)[0]("")
        return "\n".join(ln for ln in text.splitlines() if ln not in (cfgp.BEGIN, cfgp.END))

    def _is_configured(self, tool_id: str, path: Path) -> bool:
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            return False
        ours = f"127.0.0.1:{self.port}"
        if path.suffix == ".json":
            try:
                data = cfgp.parse_json_object(text)
            except cfgp.ConfigConflict:
                return ours in text  # JSON with comments: the snippet may have been pasted by hand
            # Look at our keys, not at the whole text: ~/.claude.json also holds paths and prompt history.
            keys = {
                "claude-code": [("env", "ANTHROPIC_BASE_URL")],
                "opencode": [("provider", "iishkorouter")],
                "zed": [("language_models", "openai_compatible", "iishkorouter"), ("language_models", "openai")],
                "cline": [("openAiBaseUrl",)],
            }.get(tool_id, [("mcpServers", "iishkorouter")])
            return any(ours in json.dumps(cfgp.get_path(data, k)) for k in keys)
        return cfgp.BEGIN in text or ours in text

    def status(self, combo: str = "auto/coding", api_key: str = "iishko-local") -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for t in self._tool_defs():
            p = Path(t["path"])
            bin_ok = bool(t.get("binary") and shutil.which(t["binary"]))
            dir_ok = any(Path(d).exists() for d in (t.get("detect_dirs") or []))
            out.append(
                {
                    "id": t["id"],
                    "name": t["name"],
                    "category": t["category"],
                    "protocol": t["protocol"],
                    "path": t["path"],
                    "writable": t["writable"],
                    "recommended": t["recommended"],
                    "desc": t["desc"],
                    "installed": bool(bin_ok or dir_ok),
                    "configured": p.is_file() and self._is_configured(t["id"], p),
                    "has_backup": cfgp.backup_path(p).is_file() or cfgp.state_path(p).is_file(),
                    "snippet": self.snippet_for(t["id"], combo=combo, api_key=api_key),
                }
            )
        return out

    def apply(self, tool_id: str, combo: str = "auto/coding", api_key: str = "iishko-local") -> dict[str, Any]:
        tool = next((t for t in self._tool_defs() if t["id"] == tool_id and t["writable"]), None)
        if tool is None:
            return {"ok": False, "error": f"Неизвестный инструмент '{tool_id}'"}
        target = Path(tool["path"])
        if os.environ.get("IISHKO_IN_CONTAINER"):  # the file would appear inside the container, and nobody would read it there
            return {"ok": False, "tool": tool_id, "error": f"{tool['name']}: роутер работает в контейнере и до твоих конфигов не дотянется, скопируй настройки вручную", "snippet": self.snippet_for(tool_id, combo=combo, api_key=api_key)}
        try:
            done = cfgp.apply_edit(target, *self._plan(tool_id, combo, api_key))
        except (cfgp.ConfigConflict, OSError) as exc:
            return {
                "ok": False,
                "tool": tool_id,
                "path": str(target),
                "error": f"{tool['name']}: {exc}. Файл не тронут, вставь настройки вручную: {target}",
                "snippet": self.snippet_for(tool_id, combo=combo, api_key=api_key),
            }
        if tool_id == "cursor-mcp":
            self._cursor_env(target).write_text(
                f"OPENAI_BASE_URL={self._base_v1()}\nOPENAI_API_KEY={api_key or 'iishko-local'}\nIISHKO_MODEL={combo or 'auto/coding'}\n",
                encoding="utf-8",
            )
        res = {"ok": True, "tool": tool_id, "name": tool["name"], "path": str(target), "backup": "", **done}
        if tool_id in self.NOTES:
            res["note"] = self.NOTES[tool_id].replace("{root}", self._base_root())
        return res

    @staticmethod
    def _cursor_env(target: Path) -> Path:
        return target.parent / "iishkorouter.env"

    def apply_all(self, mode: str = "detected", combo: str = "auto/coding", api_key: str = "iishko-local", tools: list[str] | None = None) -> dict[str, Any]:
        st = self.status(combo=combo, api_key=api_key)
        if tools:
            wanted = [t for t in st if t["id"] in set(tools) and t["writable"]]
        elif mode == "all":
            wanted = [t for t in st if t["writable"]]
        elif mode == "recommended":
            wanted = [t for t in st if t["writable"] and (t["installed"] or t["recommended"])]
        else:
            # Default "detected": every installed IDE/CLI + universal .env & project MCP
            wanted = [t for t in st if t["writable"] and (t["installed"] or t["id"] in ("universal-env", "project-mcp"))]
        applied: list[dict[str, Any]] = []
        errors: list[dict[str, Any]] = []
        for t in wanted:
            res = self.apply(t["id"], combo=combo, api_key=api_key)
            if res.get("ok"):
                applied.append(res)
            else:
                errors.append({"tool": t["id"], "error": res.get("error", "failed"), "snippet": res.get("snippet", "")})
        return {"ok": True, "mode": mode, "applied_count": len(applied), "applied": applied, "errors": errors}

    def restore(self, tool_id: str) -> dict[str, Any]:
        tool = next((t for t in self._tool_defs() if t["id"] == tool_id), None)
        if tool is None:
            return {"ok": False, "error": "Unknown tool"}
        target = Path(tool["path"])
        try:
            res = cfgp.undo_edit(target, self._plan(tool_id, "", "")[1])
        except (cfgp.ConfigConflict, OSError) as exc:
            return {"ok": False, "tool": tool_id, "error": f"{tool['name']}: {exc}. Файл не тронут: {target}"}
        if not res["ok"]:
            return {"ok": False, "tool": tool_id, "error": f"{tool['name']}: {res['error']}"}
        if tool_id == "cursor-mcp":
            env = self._cursor_env(target)
            if env.is_file() and re.fullmatch(r"OPENAI_BASE_URL=.*\nOPENAI_API_KEY=.*\nIISHKO_MODEL=.*\n", env.read_text(encoding="utf-8", errors="ignore")):
                env.unlink()
        return {"tool": tool_id, **res}

    def restore_all(self) -> dict[str, Any]:
        restored: list[str] = []
        errors: list[dict[str, str]] = []
        for t in self.status():
            if t["configured"] or t["has_backup"]:
                r = self.restore(t["id"])
                if r["ok"]:
                    restored.append(t["id"])
                else:
                    errors.append({"tool": t["id"], "error": r["error"]})
        return {"ok": True, "restored_count": len(restored), "restored": restored, "errors": errors}


# ==============================================================================
# 1-Click Cloudflare Quick Tunnel & Tailscale Manager
# ==============================================================================

class TunnelManager:
    """Manages optional Cloudflare Quick Tunnel & Tailscale inspection from dashboard."""

    def __init__(self) -> None:
        self._proc: subprocess.Popen[str] | None = None
        self._url: str = ""
        self._kind: str = ""
        self._started_at: float = 0.0
        self._last_err: str = ""

    def status(self) -> dict[str, Any]:
        running = bool(self._proc and self._proc.poll() is None)
        if not running:
            self._proc = None
        cf_bin = shutil.which("cloudflared") or ""
        ts_bin = shutil.which("tailscale") or ""
        ts_ip = ""
        if ts_bin:
            try:
                out = subprocess.check_output([ts_bin, "ip", "-4"], text=True, timeout=1.5, stderr=subprocess.DEVNULL).strip()
                ts_ip = out.splitlines()[0] if out else ""
            except Exception:
                ts_ip = ""
        return {
            "running": running,
            "kind": self._kind if running else "",
            "public_url": self._url if running else "",
            "uptime_sec": int(time.time() - self._started_at) if running and self._started_at else 0,
            "cloudflared_installed": bool(cf_bin),
            "tailscale_installed": bool(ts_bin),
            "tailscale_ip": ts_ip,
            "last_error": self._last_err,
        }

    def start_cloudflare(self, port: int = 20128, wait_s: float = 20.0) -> dict[str, Any]:
        """Blocks until cloudflared prints the address, so call it from a thread."""
        cf_bin = shutil.which("cloudflared")
        if not cf_bin:
            self._last_err = "cloudflared не установлен (установите: https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/)"
            return {"ok": False, "error": self._last_err}
        self.stop()
        self._last_err = ""
        try:
            self._proc = subprocess.Popen(
                [cf_bin, "tunnel", "--url", f"http://127.0.0.1:{port}", "--no-autoupdate"],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            )
        except OSError as exc:
            self._last_err = str(exc)
            return {"ok": False, "error": self._last_err}
        self._kind = "cloudflare"
        self._started_at = time.time()
        known = threading.Event()
        threading.Thread(target=self._read_log, args=(self._proc, known), daemon=True).start()
        known.wait(wait_s)
        if self._url:
            return {"ok": True, **self.status()}
        error = self._last_err or f"cloudflared не дал адрес за {wait_s:.0f} секунд"
        self.stop()
        self._last_err = error
        return {"ok": False, "error": error}

    def _read_log(self, proc: subprocess.Popen[str], known: threading.Event) -> None:
        """Reads until cloudflared exits: with nobody emptying the pipe it would stop working once the pipe is full."""
        with proc.stdout as log_lines:
            for line in log_lines:
                if proc is not self._proc:
                    continue
                m = re.search(r"https://(?!api\.)[a-z0-9-]+\.trycloudflare\.com", line)
                if m and not self._url:
                    self._url = m.group(0)
                    known.set()
                elif " ERR " in line or "failed" in line:
                    self._last_err = line.strip()[-300:]
        known.set()

    def stop(self) -> dict[str, Any]:
        if self._proc and self._proc.poll() is None:
            try:
                self._proc.terminate()
                self._proc.wait(timeout=3)
            except Exception:
                try:
                    self._proc.kill()
                except Exception:
                    pass
        self._proc = None
        self._url = ""
        self._kind = ""
        self._last_err = ""
        return {"ok": True, **self.status()}

