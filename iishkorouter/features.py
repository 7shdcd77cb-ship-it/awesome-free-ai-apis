"""iishkoRouter v3.0 — Control Plane Extensions:
  - Work Starter Pack Generator (5-minute signup & key-setup packs by role)
  - Dedicated Uncensored / Abliterated / Raw Open-Weights Hub
  - Web-Cookie / Browser-Session Provider Catalog (with capability gating)
  - 1-Click Quick-Add (auto-detect key prefix, .env bulk import, URL|key, cookies)
  - 1-Click Local Auto-Import & 1-Click CLI Tool Config Writer (+ backup restore)
  - Cloudflare Quick Tunnel / Tailscale Manager & Cross-Device Sync
  - Smart Routing Telemetry, Hierarchical Swarm Run Store & Combo Budgets (SQLite WAL)
"""
from __future__ import annotations

import json
import os
import re
import secrets
import shutil
import sqlite3
import subprocess
import time
from pathlib import Path
from typing import Any

from token_compactor import scrub_secrets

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
    "headroom_url": "",
    "routing_policy": {},
    "spoof_quarantine": [],
    "authenticity_history": [],
    "prompt_library": [],
    "webhooks": [],
    "guardrails": {},
    "routing_rules": None,
    "prompt_policy": {},
}

WEB_COOKIE_PROVIDERS: list[dict[str, Any]] = [
    {"id": "claude-web", "name": "Claude Web", "api_base": "https://claude.ai/api", "url": "https://claude.ai", "models": ["claude-opus-5-6", "claude-sonnet-5-6"], "abuz_score": 88, "quota": "Бесплатная веб-сессия · Claude Opus 5.6 / Sonnet 5.6", "notes": "Вставьте sessionKey из DevTools; автоматически исключается из tool-calling."},
    {"id": "chatgpt-web", "name": "ChatGPT Web", "api_base": "https://chatgpt.com/backend-api", "url": "https://chatgpt.com", "models": ["gpt-6.3-astra", "gpt-6.2-sol"], "abuz_score": 87, "quota": "Бесплатная веб-сессия · GPT-6.3 Astra / GPT-6.2 Sol", "notes": "Вставьте session token из DevTools."},
    {"id": "gemini-web", "name": "Gemini Web", "api_base": "https://gemini.google.com/u/0/_/BardChatUi", "url": "https://gemini.google.com", "models": ["gemini-4-carbon", "gemini-4-neon"], "abuz_score": 87, "quota": "Бесплатная веб-сессия · Gemini 4 Carbon / Neon (1M ctx)", "notes": "Длинный контекст через __Secure-1PSID."},
    {"id": "deepseek-web", "name": "DeepSeek Web", "api_base": "https://chat.deepseek.com/api/v0", "url": "https://chat.deepseek.com", "models": ["deepseek-v4.1-pro", "deepseek-v4.1-flash"], "abuz_score": 89, "quota": "Бесплатная веб-сессия · DeepSeek V4.1 Pro & Flash", "notes": "Research-линия без лимита API-кредитов."},
    {"id": "grok-web", "name": "Grok Web", "api_base": "https://grok.com/rest/app-chat", "url": "https://grok.com", "models": ["grok-4.7", "grok-4.7-fast"], "abuz_score": 86, "quota": "Бесплатная веб-сессия · Grok 4.7 с живым поиском", "notes": "Вставьте sso / sso-rw cookie из DevTools."},
    {"id": "kimi-web", "name": "Kimi Web", "api_base": "https://kimi.moonshot.cn/api", "url": "https://www.kimi.com", "models": ["kimi-k3.1-pro", "kimi-k3.2-flash"], "abuz_score": 86, "quota": "Бесплатная веб-сессия · Kimi K3.1 Pro / K3.2 Flash", "notes": "Вставьте refresh_token / cookie из веб-версии Kimi."},
    {"id": "glm-web", "name": "Z.ai / GLM Web", "api_base": "https://chat.z.ai/api", "url": "https://chat.z.ai", "models": ["glm-5.4", "glm-5.4-air"], "abuz_score": 85, "quota": "Бесплатная веб-сессия · GLM-5.4", "notes": "Браузерная сессия для GLM-5.4."},
    {"id": "venice-web", "name": "Venice Web (Без цензуры)", "api_base": "https://venice.ai/api", "url": "https://venice.ai", "models": ["venice-uncensored-1.2", "deepseek-v4.1-uncensored"], "abuz_score": 86, "quota": "Без логирования · Venice Uncensored 1.2 & DeepSeek V4.1 Raw", "notes": "Приватная веб-линия без цензуры."},
    {"id": "perplexity-web", "name": "Perplexity Web", "api_base": "https://www.perplexity.ai/rest", "url": "https://www.perplexity.ai", "models": ["sonar-pro-2026", "sonar-reasoning"], "abuz_score": 84, "quota": "Веб-поиск + синтез источников · session cookie", "notes": "Для ресерча с цитированием."},
    {"id": "meta-muse-web", "name": "Meta Muse Web", "api_base": "https://www.meta.ai/api", "url": "https://www.meta.ai", "models": ["muse-frontier", "llama-4-maverick"], "abuz_score": 84, "quota": "Бесплатная веб-сессия Meta Muse", "notes": "Быстрая браузерная линия."},
    {"id": "duckduckgo-web", "name": "Duck.ai Web", "api_base": "https://duckduckgo.com/duckchat/v1", "url": "https://duck.ai", "models": ["gpt-6.2-sol", "claude-sonnet-5-6", "mistral-large-4"], "abuz_score": 84, "quota": "Анонимный веб-чат без регистрации", "notes": "Работает без логина."},
    {"id": "mistral-lechat-web", "name": "Mistral Le Chat Web", "api_base": "https://chat.mistral.ai/api", "url": "https://chat.mistral.ai", "models": ["mistral-large-4", "codestral-2026"], "abuz_score": 83, "quota": "1,000 tok/s Flash Answers веб-сессия", "notes": "Быстрая генерация кода."},
    {"id": "blackbox-web", "name": "Blackbox AI Web", "api_base": "https://www.blackbox.ai/api/chat", "url": "https://www.blackbox.ai", "models": ["claude-sonnet-5-6", "deepseek-v4.1-pro"], "abuz_score": 82, "quota": "Бесплатный веб-эндпоинт для кода", "notes": "Резервный coding-маршрут."},
    {"id": "copilot-web", "name": "Copilot Web", "api_base": "https://copilot.microsoft.com/c/api", "url": "https://copilot.microsoft.com", "models": ["gpt-6.3-astra", "copilot-think-deeper"], "abuz_score": 82, "quota": "Think Deeper веб-сессия", "notes": "Для рассуждений и анализа."},
    {"id": "poe-web", "name": "Poe Web", "api_base": "https://poe.com/api", "url": "https://poe.com", "models": ["claude-opus-5-6", "gpt-6.3-astra", "gemini-4-carbon"], "abuz_score": 80, "quota": "Ежедневные бесплатные поинты · p-b cookie", "notes": "Мультимодельный веб-агрегатор."},
    {"id": "v0-web", "name": "v0 Web", "api_base": "https://v0.dev/api", "url": "https://v0.dev", "models": ["v0-frontier-ui"], "abuz_score": 79, "quota": "Бесплатные ежемесячные кредиты UI", "notes": "Генерация интерфейсов."},
    {"id": "notion-ai-web", "name": "Notion AI Web", "api_base": "https://www.notion.so/api/v3", "url": "https://www.notion.so", "models": ["claude-sonnet-5-6", "gpt-6.2-sol"], "abuz_score": 78, "quota": "Workspace token_v2 сессия", "notes": "Работа с документами."},
    {"id": "huggingchat-web", "name": "HuggingChat Web", "api_base": "https://huggingface.co/chat/api", "url": "https://huggingface.co/chat", "models": ["deepseek-v4.1-pro", "kimi-k3.1-pro"], "abuz_score": 82, "quota": "Открытые флагманы + веб-поиск", "notes": "hf-chat cookie."},
    {"id": "hailuo-web", "name": "MiniMax Web", "api_base": "https://chat.minimax.io/api", "url": "https://chat.minimax.io", "models": ["minimax-m3", "minimax-text-02"], "abuz_score": 80, "quota": "1M контекст бесплатно", "notes": "Длинный контекст."},
    {"id": "t3-web", "name": "T3 Chat Web", "api_base": "https://t3.chat/api", "url": "https://t3.chat", "models": ["gemini-4-neon", "deepseek-v4.1-flash"], "abuz_score": 79, "quota": "Быстрый бесплатный веб-чат", "notes": "Резервный канал."},
    {"id": "you-web", "name": "You.com Web", "api_base": "https://you.com/api", "url": "https://you.com", "models": ["you-research-pro", "gpt-6.2-sol"], "abuz_score": 79, "quota": "Ежедневные research-запросы", "notes": "Поиск + LLM."},
    {"id": "cohere-coral-web", "name": "Cohere Coral Web", "api_base": "https://coral.cohere.com/api", "url": "https://coral.cohere.com", "models": ["command-a-pro"], "abuz_score": 79, "quota": "RAG и русский язык бесплатно", "notes": "Сильная работа с документами."},
    {"id": "arena-web", "name": "LM Arena Web", "api_base": "https://lmarena.ai/api", "url": "https://lmarena.ai", "models": ["claude-opus-5-6", "gpt-6.3-astra", "gemini-4-carbon"], "abuz_score": 83, "quota": "Прямой чат с флагманами бесплатно", "notes": "Тестирование флагманских моделей."},
    {"id": "qwen-web", "name": "Qwen4 Web", "api_base": "https://chat.qwen.ai/api/v1", "url": "https://chat.qwen.ai", "models": ["qwen4-max"], "abuz_score": 80, "quota": "Бесплатная веб-сессия Qwen4-Max", "notes": "Резервная браузерная линия."},
]

KEY_PREFIX_HINTS: list[tuple[str, str, str]] = [
    ("gsk_", "groq", "Groq Cloud"),
    ("sk-or-v1-", "openrouter", "OpenRouter"),
    ("sk-or-", "openrouter", "OpenRouter"),
    ("nvapi-", "nvidia-nim", "NVIDIA NIM"),
    ("AIza", "google-ai-studio", "Google AI Studio"),
    ("csk-", "cerebras", "Cerebras Inference"),
    ("hf_", "huggingface", "HuggingFace Router"),
    ("sk-ant-", "anthropic", "Anthropic"),
    ("fw_", "fireworks", "Fireworks AI"),
    ("xai-", "xai", "xAI Grok"),
    ("pplx-", "perplexity", "Perplexity"),
    ("sk-proj-", "openai", "OpenAI"),
    ("r8_", "replicate", "Replicate"),
]

ENV_NAME_TO_PROVIDER: dict[str, str] = {
    "GROQ_API_KEY": "groq",
    "OPENROUTER_API_KEY": "openrouter",
    "NVIDIA_API_KEY": "nvidia-nim",
    "NVIDIA_NIM_API_KEY": "nvidia-nim",
    "GEMINI_API_KEY": "google-ai-studio",
    "GOOGLE_API_KEY": "google-ai-studio",
    "GOOGLE_AI_STUDIO_API_KEY": "google-ai-studio",
    "CEREBRAS_API_KEY": "cerebras",
    "MISTRAL_API_KEY": "mistral-la-plateforme",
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
    "KEENABLE_API_KEY": "keenable",
    "TAVILY_API_KEY": "tavily",
    "MANCER_API_KEY": "mancer-tech",
    "FEATHERLESS_API_KEY": "featherless-ai",
    "ARLIAI_API_KEY": "arliai",
    "ELECTRONHUB_API_KEY": "electronhub",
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
        "tier": "FREE TIER · БЕЗ КАРТЫ",
        "keyless": False,
        "abuz_score": 88,
        "quota": "Децентрализованный GPU-кластер · DeepSeek V4.1 Pro, Kimi K3.1 Pro, Hermes 4, Dolphin",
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
        "id": "mancer-tech",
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
        "tier": "FREE TIER",
        "keyless": False,
        "abuz_score": 80,
        "quota": "Бесплатный тариф под нецензурированные Mistral Large & DeepSeek abliterated",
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
            {"provider": "derouter", "name": "deRouter TEE (Keyless)", "url": "https://api.derouter.app", "quota": "Gemma 4 31B Heretic в приватном TEE-анклаве · БЕЗ регистрации", "role": "Мгновенный keyless без цензуры"},
            {"provider": "chutes-ai", "name": "Chutes.ai", "url": "https://chutes.ai", "quota": "Децентрализованный DeepSeek V4.1 Pro & Hermes 4 без провайдерских фильтров", "role": "Открытые флагманские веса"},
            {"provider": "featherless-ai", "name": "Featherless.ai (3 000+ мод.)", "url": "https://featherless.ai", "quota": "Тысячи abliterated чекпоинтов HF по прямому OpenAI API", "role": "Любой abliterated чекпоинт"},
            {"provider": "pollinations", "name": "Pollinations.ai (Keyless)", "url": "https://text.pollinations.ai", "quota": "Без регистрации · мгновенный резервный raw-маршрут", "role": "Резерв без ключа"},
            {"provider": "mancer-tech", "name": "Mancer Tech", "url": "https://mancer.tech", "quota": "4 000 000 стартовых кредитов без карты", "role": "Длинный креатив"},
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
            {"provider": "pollinations", "name": "Pollinations Image & Audio (Keyless)", "url": "https://pollinations.ai", "quota": "100% без ключа · FLUX фото + аудио в 1 GET-запрос", "role": "Мгновенный API без ключа"},
        ],
    },
    "zero_signup": {
        "id": "zero_signup",
        "title": "100% Keyless + 24 Web-Cookie — работает прямо сейчас",
        "subtitle": "5 проверенных 200-OK Keyless-шлюзов + 24 Web-Cookie флагманов — или просто открой @iishkoai в Telegram.",
        "combo": "auto/keyless",
        "estimated_value": "5 живых 200-OK Keyless + 24 Web-Cookie + @iishkoai · $0",
        "steps": [
            {"provider": "kilo-ai-gateway", "name": "Kilo AI Gateway (Keyless)", "url": "https://api.kilo.ai/api/gateway", "quota": "484 модели · 200 OK JSON · нативный tool_calls БЕЗ ключа", "role": "Основной keyless-шлюз"},
            {"provider": "vireonix", "name": "Vireonix (Keyless)", "url": "https://vireonix.ai", "quota": "20M input / 200K output в час · 1M ctx · БЕЗ ключа", "role": "Длинный контекст без ключа"},
            {"provider": "flm-stonechat", "name": "FLM Stonechat (Keyless)", "url": "https://flm.stonech.at", "quota": "60 RPM · 20 000 req/день · 200 OK JSON БЕЗ регистрации", "role": "Высокий RPM без ключа"},
            {"provider": "tensornet-app", "name": "TensorNet (Keyless)", "url": "https://api.tensornet.app", "quota": "200 OK OpenAI API · быстрый бесплатный резерв", "role": "Быстрый резерв"},
            {"provider": "pollinations", "name": "Pollinations.ai (Keyless)", "url": "https://text.pollinations.ai", "quota": "Текст + FLUX фото · 200 OK БЕЗ регистрации", "role": "Универсальный keyless"},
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
    configured_cnt = 0

    for idx, step in enumerate(tpl["steps"], 1):
        pid = step["provider"]
        pmeta = providers_map.get(pid) or {}
        is_keyless = bool(pmeta.get("keyless")) or "keyless" in step["name"].lower() or "zero" in step["quota"].lower()
        has_keys = bool(key_pools.get(pid))
        ready = is_keyless or has_keys
        if ready:
            configured_cnt += 1
        env_var = pmeta.get("env_key") or (pid.upper().replace("-", "_") + "_API_KEY")
        if not is_keyless:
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
                "cli_add_cmd": "(keyless — works automatically!)" if is_keyless else f"python3 iishkorouter/cli.py keys add {pid} <YOUR_KEY>",
            }
        )

    base = f"http://127.0.0.1:{port}"
    return {
        "role": tpl["id"],
        "title": tpl["title"],
        "subtitle": tpl["subtitle"],
        "recommended_combo": tpl["combo"],
        "estimated_value": tpl["estimated_value"],
        "progress": {"ready": configured_cnt, "total": len(enriched_steps)},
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
        self._init()

    def _init(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path) as conn:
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
            conn.commit()

    def get_settings(self) -> dict[str, Any]:
        out = dict(DEFAULT_SETTINGS)
        with sqlite3.connect(self.db_path) as conn:
            for k, vj in conn.execute("SELECT k, v_json FROM router_settings"):
                try:
                    out[k] = json.loads(vj)
                except Exception:
                    pass
        return out

    def update_settings(self, patch: dict[str, Any]) -> dict[str, Any]:
        now = time.time()
        with sqlite3.connect(self.db_path) as conn:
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
    def create_acl_key(self, label: str, allowed_models: list[str] | None = None) -> dict[str, Any]:
        kid = f"k_{secrets.token_hex(4)}"
        token = f"isk_{secrets.token_urlsafe(24)}"
        allowed = [m.strip() for m in (allowed_models or ["*"]) if m.strip()] or ["*"]
        now = time.time()
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO client_acl_keys(key_id, token, label, allowed_models_json, enabled, calls_count, created_at) VALUES(?,?,?,?,1,0,?)",
                (kid, token, label.strip() or "Local Key", json.dumps(allowed), now),
            )
            conn.commit()
        return {"key_id": kid, "token": token, "label": label.strip() or "Local Key", "allowed_models": allowed, "enabled": True, "calls_count": 0}

    def list_acl_keys(self) -> list[dict[str, Any]]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("SELECT key_id, token, label, allowed_models_json, enabled, calls_count, created_at, last_used_at FROM client_acl_keys ORDER BY created_at DESC").fetchall()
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
                }
            )
        return out

    def delete_acl_key(self, key_id: str) -> bool:
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.execute("DELETE FROM client_acl_keys WHERE key_id=?", (key_id,))
            conn.commit()
        return cur.rowcount > 0

    def verify_acl(self, raw_token: str, model_req: str) -> tuple[bool, str]:
        settings = self.get_settings()
        tok = (raw_token or "").strip()
        if tok.lower().startswith("bearer "):
            tok = tok[7:].strip()

        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT key_id, allowed_models_json, enabled FROM client_acl_keys WHERE token=?",
                (tok,),
            ).fetchone() if tok else None

            if not row:
                if settings.get("require_api_key"):
                    return False, "Missing or invalid iishkoRouter API key (REQUIRE_API_KEY is enabled)"
                return True, ""

            if not row[2]:
                return False, "API key is disabled"
            allowed = json.loads(row[1])
            if "*" not in allowed and model_req not in allowed and not any(
                a.endswith("*") and model_req.startswith(a[:-1]) for a in allowed
            ):
                return False, f"Model '{model_req}' is not allowed for this API key (allowed: {', '.join(allowed)})"
            conn.execute("UPDATE client_acl_keys SET calls_count=calls_count+1, last_used_at=? WHERE key_id=?", (time.time(), row[0]))
            conn.commit()
        return True, ""

    # --- Custom Providers ---
    def save_custom_provider(self, cfg: dict[str, Any]) -> dict[str, Any]:
        pid = str(cfg.get("id") or "").strip().lower().replace(" ", "-")
        if not pid:
            raise ValueError("Provider id required")
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO custom_providers(provider_id, config_json, updated_at) VALUES(?,?,?) "
                "ON CONFLICT(provider_id) DO UPDATE SET config_json=excluded.config_json, updated_at=excluded.updated_at",
                (pid, json.dumps(cfg, ensure_ascii=False), time.time()),
            )
            conn.commit()
        return cfg

    def load_custom_providers(self) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        with sqlite3.connect(self.db_path) as conn:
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
        with sqlite3.connect(self.db_path) as conn:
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
        with sqlite3.connect(self.db_path) as conn:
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
        with sqlite3.connect(self.db_path) as conn:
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
        with sqlite3.connect(self.db_path) as conn:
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
        with sqlite3.connect(self.db_path) as conn:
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
        with sqlite3.connect(self.db_path) as conn:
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
        with sqlite3.connect(self.db_path) as conn:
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
        with sqlite3.connect(self.db_path) as conn:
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

def parse_quick_add_input(raw_text: str, providers_map: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Parse 1-click pasted text into provider credentials / custom endpoints.
    Supports:
      - Bare API keys with automatic prefix detection (gsk_, sk-or-v1-, nvapi-, AIza, csk-, hf_, sk-ant-, fw_, xai-, ...)
      - .env / export KEY=VALUE blocks (multi-line)
      - Custom endpoint lines: https://api.example.com/v1 | sk-123 [| model]
      - Explicit provider:secret lines (e.g. qwen-web:session=..., openrouter:sk-or-...)
    """
    results: list[dict[str, Any]] = []
    for raw_line in (raw_text or "").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()

        # 1. Pipe-delimited custom endpoint: [name |] https://... | key [| model]
        if "|" in line and "http" in line:
            parts = [p.strip() for p in line.split("|") if p.strip()]
            if len(parts) >= 2:
                if parts[0].startswith("http"):
                    url, key = parts[0], parts[1]
                    model = parts[2] if len(parts) >= 3 else "gpt-4o-mini"
                    host = re.sub(r"^https?://", "", url).split("/")[0].split(":")[0]
                    pid = re.sub(r"[^a-z0-9-]+", "-", host.lower()).strip("-") or f"custom-{secrets.token_hex(2)}"
                    name = host
                else:
                    name, url = parts[0], parts[1]
                    key = parts[2] if len(parts) >= 3 else ""
                    model = parts[3] if len(parts) >= 4 else "gpt-4o-mini"
                    pid = re.sub(r"[^a-z0-9-]+", "-", name.lower()).strip("-") or f"custom-{secrets.token_hex(2)}"
                results.append({"kind": "custom", "provider_id": pid, "name": name, "api_base": url, "key": key, "default_model": model, "source": "quick-url"})
                continue

        # 2. ENV_VAR=VALUE line
        if "=" in line and not line.startswith("http") and " " not in line.split("=", 1)[0]:
            k, v = line.split("=", 1)
            k_up = k.strip().upper()
            val = v.strip().strip('"').strip("'")
            if not val or val.startswith("PASTE_") or val.startswith("YOUR_"):
                continue
            pid = ENV_NAME_TO_PROVIDER.get(k_up)
            if not pid:
                for p_id, p_meta in providers_map.items():
                    if (p_meta.get("env_key") or "").upper() == k_up:
                        pid = p_id
                        break
            if pid:
                results.append({"kind": "key", "provider_id": pid, "key": val, "source": f"env:{k_up}"})
                continue

        # 3. Explicit provider_id:secret (supports cookies with '=' inside value)
        if ":" in line and not line.startswith("http"):
            maybe_pid, maybe_val = line.split(":", 1)
            mp = maybe_pid.strip().lower()
            mv = maybe_val.strip()
            if mp in providers_map and mv:
                results.append({"kind": "key", "provider_id": mp, "key": mv, "source": "explicit"})
                continue

        # 4. Bare URL (keyless custom OpenAI endpoint)
        if line.startswith("http://") or line.startswith("https://"):
            host = re.sub(r"^https?://", "", line).split("/")[0].split(":")[0]
            pid = re.sub(r"[^a-z0-9-]+", "-", host.lower()).strip("-") or f"custom-{secrets.token_hex(2)}"
            results.append({"kind": "custom", "provider_id": pid, "name": host, "api_base": line, "key": "", "default_model": "auto", "source": "url-keyless"})
            continue

        # 5. Bare API key — auto-detect by known prefix
        matched_pid = ""
        for prefix, pid, _label in KEY_PREFIX_HINTS:
            if line.startswith(prefix):
                matched_pid = pid
                break
        if matched_pid:
            results.append({"kind": "key", "provider_id": matched_pid, "key": line, "source": "auto-prefix"})
        elif len(line) >= 16:
            results.append({"kind": "unknown", "raw": line[:12] + "...", "error": "Не удалось определить провайдера по префиксу. Укажите формат provider:KEY или https://api/v1 | KEY"})
    return results


def scan_local_environment(providers_map: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Scan OS environment, .env files & standard CLI configs for API keys (stays 100% local)."""
    found: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    skip_tokens = {"iishko-local", "sk-iishko", "local", "dummy", "none", "test", "null"}

    def _add(pid: str, key: str, source: str) -> None:
        val = (key or "").strip().strip('"').strip("'")
        if not val or len(val) < 10 or val.lower() in skip_tokens or val.startswith(("PASTE_", "YOUR_", "sk-YOUR", "iishko-")):
            return
        if (pid, val) in seen:
            return
        seen.add((pid, val))
        found.append({"provider_id": pid, "key": val, "source": source})

    # 1. Process env
    for env_k, pid in ENV_NAME_TO_PROVIDER.items():
        if os.getenv(env_k):
            _add(pid, os.getenv(env_k, ""), f"env:{env_k}")
    for pid, meta in providers_map.items():
        ek = meta.get("env_key") or ""
        if ek and os.getenv(ek):
            _add(pid, os.getenv(ek, ""), f"env:{ek}")

    # 2. ~/.env, ./.env and ~/.gemini/.env
    for candidate in (Path.home() / ".env", Path.cwd() / ".env", Path.home() / ".gemini" / ".env"):
        if not candidate.is_file():
            continue
        try:
            for raw in candidate.read_text(encoding="utf-8", errors="ignore").splitlines():
                ln = raw.strip()
                if not ln or ln.startswith("#") or "=" not in ln:
                    continue
                if ln.startswith("export "):
                    ln = ln[7:].strip()
                k, v = ln.split("=", 1)
                k_up = k.strip().upper()
                pid = ENV_NAME_TO_PROVIDER.get(k_up)
                if pid:
                    _add(pid, v, f"file:{candidate.name}")
        except Exception:
            pass

    # 3. ~/.claude/settings.json (only if not already pointing at localhost iishkoRouter)
    claude_cfg = Path.home() / ".claude" / "settings.json"
    if claude_cfg.is_file():
        try:
            cdata = json.loads(claude_cfg.read_text(encoding="utf-8"))
            cenv = cdata.get("env") or {}
            cbase = str(cenv.get("ANTHROPIC_BASE_URL") or "")
            if "127.0.0.1" not in cbase and "localhost" not in cbase:
                for ek in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
                    if cenv.get(ek) and "anthropic" in providers_map:
                        _add("anthropic", str(cenv[ek]), "cli:~/.claude/settings.json")
        except Exception:
            pass

    # 4. ~/.codex/auth.json
    codex_auth = Path.home() / ".codex" / "auth.json"
    if codex_auth.is_file():
        try:
            adata = json.loads(codex_auth.read_text(encoding="utf-8"))
            if adata.get("OPENAI_API_KEY") and "openai" in providers_map:
                _add("openai", str(adata["OPENAI_API_KEY"]), "cli:~/.codex/auth.json")
        except Exception:
            pass

    # 5. ~/.config/opencode/opencode.json
    oc_cfg = Path.home() / ".config" / "opencode" / "opencode.json"
    if oc_cfg.is_file():
        try:
            odata = json.loads(oc_cfg.read_text(encoding="utf-8"))
            for pname, pval in (odata.get("provider") or {}).items():
                if not isinstance(pval, dict):
                    continue
                opts = pval.get("options") or {}
                burl = str(opts.get("baseURL") or "")
                akey = str(opts.get("apiKey") or "")
                if akey and "127.0.0.1" not in burl and "localhost" not in burl:
                    pid = pname.lower().strip()
                    if pid in providers_map:
                        _add(pid, akey, "cli:opencode.json")
        except Exception:
            pass

    # 6. GitHub CLI `gh auth token` -> GitHub Models (free GPT/DeepSeek/Llama tier)
    if "github-models" in providers_map and shutil.which("gh"):
        try:
            proc = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, timeout=2.0)
            tok = (proc.stdout or "").strip()
            if proc.returncode == 0 and tok.startswith(("ghp_", "gho_", "github_pat_")):
                _add("github-models", tok, "cli:gh-auth")
        except Exception:
            pass

    return found


# ==============================================================================
# 1-Click CLI Tool Config Writer & Backup Restore
# ==============================================================================

class CLIToolManager:
    """Safely detects, writes, merges & restores 16 local IDE/CLI/Agent/Shell configs in 1 click."""

    def __init__(self, port: int = 20128) -> None:
        self.port = port

    def _base_v1(self) -> str:
        return f"http://127.0.0.1:{self.port}/v1"

    def _base_root(self) -> str:
        return f"http://127.0.0.1:{self.port}"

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
                "desc": "Аккуратно дописывает language_models.openai в settings.json",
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
                "binary": "bash",
                "writable": True,
                "recommended": True,
                "desc": "Безопасный блок export OPENAI/ANTHROPIC_BASE_URL с откатом в 1 клик",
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

    def snippet_for(self, tool_id: str, combo: str = "auto/coding", api_key: str = "iishko-local") -> str:
        v1 = self._base_v1()
        root = self._base_root()
        k = api_key or "iishko-local"
        m = combo or "auto/coding"
        if tool_id == "claude-code":
            return f'export ANTHROPIC_BASE_URL="{root}"\nexport ANTHROPIC_AUTH_TOKEN="{k}"\nexport ANTHROPIC_MODEL="{m}"\nclaude'
        if tool_id in ("claude-mcp", "cursor-mcp", "windsurf-mcp", "project-mcp", "gemini-cli"):
            return json.dumps({"mcpServers": {"iishkorouter": {"url": f"{root}/mcp"}}}, indent=2)
        if tool_id == "codex":
            return f'model_provider = "iishkorouter"\nmodel = "{m}"\n\n[model_providers.iishkorouter]\nname = "iishkoRouter"\nbase_url = "{v1}"\nenv_key = "OPENAI_API_KEY"'
        if tool_id == "opencode":
            return json.dumps({"provider": {"iishkorouter": {"npm": "@ai-sdk/openai-compatible", "options": {"baseURL": v1, "apiKey": k}, "models": {m: {"name": f"iishkoRouter ({m})"}}}}}, indent=2)
        if tool_id == "aider":
            return f"openai-api-base: {v1}\nopenai-api-key: {k}\nmodel: openai/{m}"
        if tool_id == "continue":
            return f"models:\n  - name: iishkoRouter ({m})\n    provider: openai\n    apiBase: {v1}\n    apiKey: {k}\n    model: {m}"
        if tool_id == "zed":
            return json.dumps({"language_models": {"openai": {"api_url": v1, "available_models": [{"name": m, "display_name": f"iishkoRouter {m}", "max_tokens": 128000}]}}}, indent=2)
        if tool_id == "cline":
            return json.dumps({"apiProvider": "openai", "openAiBaseUrl": v1, "openAiApiKey": k, "openAiModelId": m}, indent=2)
        if tool_id == "goose":
            return f"GOOSE_PROVIDER: openai\nOPENAI_HOST: {v1}\nGOOSE_MODEL: {m}\n"
        if tool_id == "openhands":
            return f'[llm]\nbase_url = "{v1}"\napi_key = "{k}"\nmodel = "openai/{m}"\n'
        if tool_id in ("universal-env", "shell-rc"):
            return (
                f'export OPENAI_BASE_URL="{v1}"\n'
                f'export OPENAI_API_BASE="{v1}"\n'
                f'export OPENAI_API_KEY="{k}"\n'
                f'export ANTHROPIC_BASE_URL="{root}"\n'
                f'export ANTHROPIC_AUTH_TOKEN="{k}"\n'
                f'export ANTHROPIC_MODEL="{m}"'
            )
        return f"Base URL: {v1}\nAPI Key: {k}\nModel: {m}"

    def status(self, combo: str = "auto/coding", api_key: str = "iishko-local") -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for t in self._tool_defs():
            p = Path(t["path"]) if t["path"] else None
            bak = Path(t["path"] + ".iishko.bak") if t["path"] else None
            configured = False
            if p and p.is_file():
                try:
                    txt = p.read_text(encoding="utf-8", errors="ignore")
                    configured = f":{self.port}" in txt or "iishkorouter" in txt.lower()
                except Exception:
                    pass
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
                    "configured": configured,
                    "has_backup": bool(bak and bak.is_file()),
                    "snippet": self.snippet_for(t["id"], combo=combo, api_key=api_key),
                }
            )
        return out

    def _merge_json_file(self, target: Path, mutator: Any) -> None:
        cur: dict[str, Any] = {}
        if target.is_file():
            try:
                cur = json.loads(target.read_text(encoding="utf-8"))
                if not isinstance(cur, dict):
                    cur = {}
            except Exception:
                cur = {}
        mutator(cur)
        target.write_text(json.dumps(cur, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    def apply(self, tool_id: str, combo: str = "auto/coding", api_key: str = "iishko-local") -> dict[str, Any]:
        defs = {t["id"]: t for t in self._tool_defs()}
        if tool_id not in defs or not defs[tool_id]["writable"]:
            return {"ok": False, "error": f"Неизвестный инструмент '{tool_id}'"}
        target = Path(defs[tool_id]["path"])
        target.parent.mkdir(parents=True, exist_ok=True)
        bak = Path(str(target) + ".iishko.bak")
        if target.is_file() and not bak.is_file():
            shutil.copy2(target, bak)

        k = api_key or "iishko-local"
        m = combo or "auto/coding"
        v1 = self._base_v1()
        root = self._base_root()

        if tool_id == "claude-code":
            def _mut(cur: dict[str, Any]) -> None:
                env = dict(cur.get("env") or {})
                env["ANTHROPIC_BASE_URL"] = root
                env["ANTHROPIC_AUTH_TOKEN"] = k
                env["ANTHROPIC_MODEL"] = m
                env["ANTHROPIC_SMALL_FAST_MODEL"] = "auto/keyless"
                cur["env"] = env
            self._merge_json_file(target, _mut)
        elif tool_id in ("claude-mcp", "cursor-mcp", "windsurf-mcp", "gemini-cli", "project-mcp"):
            def _mut_mcp(cur: dict[str, Any]) -> None:
                mcps = dict(cur.get("mcpServers") or {})
                mcps["iishkorouter"] = {"url": f"{root}/mcp"}
                cur["mcpServers"] = mcps
            self._merge_json_file(target, _mut_mcp)
            if tool_id == "cursor-mcp":
                (target.parent / "iishkorouter.env").write_text(
                    f"OPENAI_BASE_URL={v1}\nOPENAI_API_KEY={k}\nIISHKO_MODEL={m}\n",
                    encoding="utf-8",
                )
        elif tool_id == "opencode":
            def _mut_oc(cur: dict[str, Any]) -> None:
                provs = dict(cur.get("provider") or {})
                provs["iishkorouter"] = {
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
                cur["provider"] = provs
                cur["model"] = f"iishkorouter/{m}"
            self._merge_json_file(target, _mut_oc)
        elif tool_id == "zed":
            def _mut_zed(cur: dict[str, Any]) -> None:
                lm = dict(cur.get("language_models") or {})
                lm["openai"] = {
                    "api_url": v1,
                    "available_models": [
                        {"name": m, "display_name": f"iishkoRouter ({m})", "max_tokens": 128000},
                        {"name": "auto/smart", "display_name": "iishkoRouter Smart", "max_tokens": 200000},
                    ],
                }
                cur["language_models"] = lm
            self._merge_json_file(target, _mut_zed)
        elif tool_id == "cline":
            target.write_text(
                json.dumps(
                    {
                        "apiProvider": "openai",
                        "openAiBaseUrl": v1,
                        "openAiApiKey": k,
                        "openAiModelId": m,
                        "customModels": [m, "auto/smart", "auto/keyless", "auto/uncensored"],
                    },
                    indent=2,
                    ensure_ascii=False,
                ) + "\n",
                encoding="utf-8",
            )
        elif tool_id == "codex":
            target.write_text(
                f'model_provider = "iishkorouter"\n'
                f'model = "{m}"\n\n'
                f'[model_providers.iishkorouter]\n'
                f'name = "iishkoRouter"\n'
                f'base_url = "{v1}"\n'
                f'env_key = "OPENAI_API_KEY"\n',
                encoding="utf-8",
            )
        elif tool_id == "aider":
            target.write_text(
                f"openai-api-base: {v1}\n"
                f"openai-api-key: {k}\n"
                f"model: openai/{m}\n",
                encoding="utf-8",
            )
        elif tool_id == "continue":
            existing = target.read_text(encoding="utf-8", errors="ignore") if target.is_file() else ""
            entry = (
                f"  - name: iishkoRouter ({m})\n"
                f"    provider: openai\n"
                f"    apiBase: {v1}\n"
                f"    apiKey: {k}\n"
                f"    model: {m}\n"
            )
            if "iishkoRouter" not in existing:
                if "models:" in existing:
                    target.write_text(existing.rstrip() + "\n" + entry, encoding="utf-8")
                else:
                    target.write_text((existing.rstrip() + "\n\n" if existing.strip() else "") + "models:\n" + entry, encoding="utf-8")
            else:
                target.write_text("models:\n" + entry, encoding="utf-8")
        elif tool_id == "goose":
            target.write_text(
                f"GOOSE_PROVIDER: openai\n"
                f"OPENAI_HOST: {v1}\n"
                f"GOOSE_MODEL: {m}\n",
                encoding="utf-8",
            )
        elif tool_id == "openhands":
            target.write_text(
                f'[llm]\n'
                f'base_url = "{v1}"\n'
                f'api_key = "{k}"\n'
                f'model = "openai/{m}"\n',
                encoding="utf-8",
            )
        elif tool_id == "universal-env":
            target.write_text(
                f"# iishkoRouter universal environment (source ~/.iishkorouter.env)\n"
                f'export OPENAI_BASE_URL="{v1}"\n'
                f'export OPENAI_API_BASE="{v1}"\n'
                f'export OPENAI_API_KEY="{k}"\n'
                f'export ANTHROPIC_BASE_URL="{root}"\n'
                f'export ANTHROPIC_AUTH_TOKEN="{k}"\n'
                f'export ANTHROPIC_MODEL="{m}"\n'
                f'export GEMINI_API_BASE="{root}"\n'
                f'export IISHKO_MODEL="{m}"\n',
                encoding="utf-8",
            )
        elif tool_id == "shell-rc":
            existing = target.read_text(encoding="utf-8", errors="ignore") if target.is_file() else ""
            cleaned = re.sub(r"\n?# >>> iishkoRouter >>>[\s\S]*?# <<< iishkoRouter <<<\n?", "\n", existing)
            block = (
                "\n# >>> iishkoRouter >>>\n"
                f'export OPENAI_BASE_URL="{v1}"\n'
                f'export OPENAI_API_BASE="{v1}"\n'
                f'export OPENAI_API_KEY="{k}"\n'
                f'export ANTHROPIC_BASE_URL="{root}"\n'
                f'export ANTHROPIC_AUTH_TOKEN="{k}"\n'
                f'export ANTHROPIC_MODEL="{m}"\n'
                "# <<< iishkoRouter <<<\n"
            )
            target.write_text(cleaned.rstrip() + "\n" + block, encoding="utf-8")

        return {"ok": True, "tool": tool_id, "name": defs[tool_id]["name"], "path": str(target), "backup": str(bak) if bak.is_file() else ""}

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
                errors.append({"tool": t["id"], "error": res.get("error", "failed")})
        return {"ok": True, "mode": mode, "applied_count": len(applied), "applied": applied, "errors": errors}

    def restore(self, tool_id: str) -> dict[str, Any]:
        defs = {t["id"]: t for t in self._tool_defs()}
        if tool_id not in defs or not defs[tool_id]["path"]:
            return {"ok": False, "error": "Unknown tool"}
        target = Path(defs[tool_id]["path"])
        bak = Path(str(target) + ".iishko.bak")
        if tool_id == "shell-rc" and target.is_file() and not bak.is_file():
            existing = target.read_text(encoding="utf-8", errors="ignore")
            cleaned = re.sub(r"\n?# >>> iishkoRouter >>>[\s\S]*?# <<< iishkoRouter <<<\n?", "\n", existing)
            target.write_text(cleaned.rstrip() + "\n", encoding="utf-8")
            return {"ok": True, "restored": str(target)}
        if bak.is_file():
            shutil.move(str(bak), str(target))
            return {"ok": True, "restored": str(target)}
        if target.is_file():
            target.unlink()
            return {"ok": True, "removed": str(target)}
        return {"ok": False, "error": "Бэкап не найден"}

    def restore_all(self) -> dict[str, Any]:
        restored: list[str] = []
        for t in self.status():
            if t.get("configured") or t.get("has_backup"):
                r = self.restore(t["id"])
                if r.get("ok"):
                    restored.append(t["id"])
        return {"ok": True, "restored_count": len(restored), "restored": restored}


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

    def start_cloudflare(self, port: int = 20128) -> dict[str, Any]:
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
            self._kind = "cloudflare"
            self._started_at = time.time()
            self._url = ""
            deadline = time.time() + 8.0
            while time.time() < deadline and self._proc.stdout:
                line = self._proc.stdout.readline()
                if not line:
                    break
                m = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", line)
                if m:
                    self._url = m.group(0)
                    break
            return {"ok": True, **self.status()}
        except Exception as exc:
            self._last_err = str(exc)
            return {"ok": False, "error": self._last_err}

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
        return {"ok": True, **self.status()}

