#!/usr/bin/env python3
"""Build the Models & Quotas Index (data/models_index.json) and the router presets (iishkorouter/presets.json).

Reads data/catalog.json and data/audit_report.json, normalizes model families, parses exact
request limits / RPM / RPD / TPM / free credit amounts / context windows / reset cadences,
and writes:
  - data/models_index.json (consumed by docs/index.html Model & Quota Explorer + scripts/find.py)
  - iishkorouter/presets.json (providers and built-in combos of iishkoRouter)

Usage:
    python3 scripts/build_models_index.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
CATALOG_PATH = ROOT / "data/catalog.json"
AUDIT_PATH = ROOT / "data/audit_report.json"
OUT_INDEX = ROOT / "data/models_index.json"
OUT_PRESETS = ROOT / "iishkorouter/presets.json"

# Canonical model families: (id, display_label, category, regex)
MODEL_FAMILIES: list[tuple[str, str, str, str]] = [
    ("claude-opus", "Claude Opus 5.6 / 4.x", "llm", r"\bclaude[\s\-_]*opus|\bopus[\s\-_]*(?:4|5)(?:\.\d+)?\b"),
    ("claude-sonnet", "Claude Sonnet 5.6 / 4.x", "llm", r"\bclaude[\s\-_]*sonnet|\bsonnet[\s\-_]*(?:3\.7|4|5)(?:\.\d+)?\b"),
    ("claude", "Claude (Anthropic API)", "llm", r"\bclaude\b|\banthropic\b"),
    ("gpt-6-astra", "GPT-6.3 Astra / GPT-6", "llm", r"\bgpt[\s\-_]*6(?:\.\d+)?|\bastra[\s\-_]*6|\bgpt[\s\-_]*6\.3\b|\bastra\b"),
    ("gpt-5", "GPT-5 / GPT-OSS", "llm", r"\bgpt[\s\-_]*(?:5|oss)\b|\bo[134][\s\-_]mini\b"),
    ("gemini", "Gemini 3 / 2.5 / Flash", "llm", r"\bgemini\b"),
    ("deepseek", "DeepSeek V4 / V3 / R1", "llm", r"\bdeepseek\b"),
    ("qwen", "Qwen 4 / 3 / Coder", "llm", r"\bqwen\b"),
    ("kimi", "Kimi K3 / K2 (Moonshot)", "llm", r"\bkimi\b|\bmoonshot\b"),
    ("glm", "GLM-5 / GLM-4 (Z.AI)", "llm", r"\bglm[\s\-_]*(?:4|5)\b|\bz\.ai\b|\bzhipu\b"),
    ("llama", "Llama 4 / 3.3", "llm", r"\bllama[\s\-_]*(?:3|4)\b|\bmeta-llama\b"),
    ("mistral", "Mistral / Devstral / Codestral", "llm", r"\bmistral\b|\bdevstral\b|\bcodestral\b|\bmixtral\b"),
    ("minimax", "MiniMax M3 / M2", "llm", r"\bminimax\b"),
    ("nemotron", "NVIDIA Nemotron", "llm", r"\bnemotron\b"),
    ("grok", "Grok (xAI)", "llm", r"\bgrok\b"),
    ("flux", "FLUX / Qwen-Image / SDXL", "image", r"\bflux\b|\bqwen[\s\-_]*image\b|\bsdxl\b|\bstable[\s\-_]*diffusion\b|\bideogram\b|\bimagen\b|\brecraft\b"),
    ("video-gen", "Video Gen (Kling / Hailuo / Veo)", "video", r"\bkling\b|\bhailuo\b|\bveo\b|\brunway\b|\bluma\b|\bltx\b|\bwan[\s\-_]*2\b|\bminimax[\s\-_]*video\b"),
    ("audio-stt-tts", "Voice / TTS / Whisper STT", "audio", r"\bwhisper\b|\btts\b|\bspeech[\s\-_]*to[\s\-_]*text\b|\btext[\s\-_]*to[\s\-_]*speech\b|\bdeepgram\b|\belevenlabs\b|\bgladia\b"),
    ("embeddings-rerank", "Embeddings & Rerank", "embed", r"\bembed(?:ding|dings)?\b|\brerank\b|\bbge\b|\bnomic\b|\bvoyage\b"),
]

MODEL_COMPILED = [(fid, label, cat, re.compile(rx, re.I)) for fid, label, cat, rx in MODEL_FAMILIES]

RE_RPM = re.compile(r"(\d[\d,\.]*\s*(?:[–\-]\s*\d[\d,\.]*)?\s*(?:RPM|req(?:uests?)?/min(?:ute)?|calls?/min))", re.I)
RE_RPD = re.compile(
    r"(\d[\d,\.]*\s*[KMB]?\s*(?:[–\-]\s*\d[\d,\.]*\s*[KMB]?)?\s*"
    r"(?:RPD|req(?:uests?)?/day|req(?:uests?)?/d|calls?/day|Neurons/day|credits?/day|images?/day|queries/day|prompts?/day|generations?/day|mins?/day|minutes/day))",
    re.I,
)
RE_RPH = re.compile(r"(\d[\d,\.]*\s*[KMB]?\s*(?:req(?:uests?)?/h(?:our)?|calls?/h(?:our)?))", re.I)
RE_TPM = re.compile(
    r"(\d[\d,\.]*\s*[KMB]?\s*(?:[–\-]\s*\d[\d,\.]*\s*[KMB]?)?\s*"
    r"(?:TPM|TPD|tokens?/(?:min|day|mo(?:nth)?)|req(?:uests?)?/mo(?:nth)?|calls?/mo(?:nth)?|checks?/mo(?:nth)?|chars?/mo(?:nth)?|credits?/mo(?:nth)?|pages?/mo(?:nth)?|hours?/mo(?:nth)?|searches?/mo(?:nth)?))",
    re.I,
)
RE_CREDITS = re.compile(
    r"(?:(\$|€|£)\s*(\d[\d,\.]*\s*[KMB]?)(?:\s*(?:/\s*(?:day|mo(?:nth)?|week)|in\s+free|free|starter|trial|credits?|bonus))?|"
    r"(\d[\d,\.]*\s*[KMB]?)\s*(?:free\s+)?(?:credits?|tokens?)(?:\s*/\s*(?:day|mo(?:nth)?))?)",
    re.I,
)
RE_CTX = re.compile(r"\b(\d+(?:\.\d+)?[KM]\s*(?:ctx|context|tokens?\s*context)?)\b", re.I)
RE_NUM_USD = re.compile(r"(?:\$|€)\s*(\d[\d,]*(?:\.\d+)?)\s*([KM])?(?:\s*/\s*(day|mo))?", re.I)
RE_NUM_RPM = re.compile(r"(\d[\d,]*)\s*(?:RPM|req(?:uests?)?/min)", re.I)
RE_NUM_RPD = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*([KM])?\s*(?:RPD|req(?:uests?)?/day|calls?/day)", re.I)


def _to_float(num_s: str, suffix: str | None) -> float:
    val = float(num_s.replace(",", ""))
    if suffix:
        s = suffix.upper()
        if s == "K":
            val *= 1_000
        elif s == "M":
            val *= 1_000_000
    return val


def parse_quota(p: dict[str, Any]) -> dict[str, Any]:
    offer = p.get("free_offer", "") or ""
    limits = p.get("limits", "") or ""
    blob = f"{limits} | {offer}"
    low = blob.lower()

    rpm_m = RE_RPM.search(blob)
    rpd_m = RE_RPD.search(blob)
    rph_m = RE_RPH.search(blob)
    tpm_m = RE_TPM.search(blob)

    rpm_val = None
    m_rpm_n = RE_NUM_RPM.search(blob)
    if m_rpm_n:
        try:
            rpm_val = int(m_rpm_n.group(1).replace(",", ""))
        except ValueError:
            pass

    rpd_val = None
    m_rpd_n = RE_NUM_RPD.search(blob)
    if m_rpd_n:
        try:
            rpd_val = int(_to_float(m_rpd_n.group(1), m_rpd_n.group(2)))
        except ValueError:
            pass

    credits_usd = None
    credits_text = ""
    best_usd = 0.0
    for m in RE_NUM_USD.finditer(blob):
        try:
            amt = _to_float(m.group(1), m.group(2))
            # Ignore tiny per-million price fragments like $0.0001
            if amt < 0.5:
                continue
            if amt > best_usd:
                best_usd = amt
                unit = f"/{m.group(3)}" if m.group(3) else ""
                prefix = m.group(0).strip()[0]
                suffix = m.group(2) or ""
                credits_text = f"{prefix}{m.group(1)}{suffix}{unit}"
        except ValueError:
            pass
    if best_usd > 0:
        credits_usd = best_usd

    if not credits_text:
        m_cr = re.search(r"(\d[\d,\.]*\s*[KMB]?\s*(?:free\s+)?credits?(?:/(?:day|mo(?:nth)?))?)", blob, re.I)
        if m_cr:
            credits_text = m_cr.group(1).strip()

    ctx_text = ""
    m_ctx = re.search(r"\b(1M|2M|512K|256K|200K|128K|64K|32K)\b(?:\s*(?:ctx|context))?", blob, re.I)
    if m_ctx:
        ctx_text = m_ctx.group(1).upper() + " ctx"

    if "unlimited" in low or "безлимит" in low:
        reset = "unlimited"
    elif any(w in low for w in ("/day", "daily", "per day", "rpd", "00:00 utc", "check-in", "в день")):
        reset = "daily"
    elif any(w in low for w in ("/month", "/mo", "monthly", "per month", "в мес")):
        reset = "monthly"
    elif p.get("tier") == "renewable" or "renewable" in low:
        reset = "renewable"
    elif p.get("signup") == "no_account" or p.get("tier") in ("keyless", "permanent"):
        reset = "permanent"
    else:
        reset = "trial"

    parts: list[str] = []
    if credits_text:
        parts.append(credits_text)
    if rpm_m:
        parts.append(re.sub(r"\s+", " ", rpm_m.group(1)).strip())
    if rpd_m:
        parts.append(re.sub(r"\s+", " ", rpd_m.group(1)).strip())
    elif rph_m:
        parts.append(re.sub(r"\s+", " ", rph_m.group(1)).strip())
    if tpm_m:
        t = re.sub(r"\s+", " ", tpm_m.group(1)).strip()
        if t.lower() not in " ".join(parts).lower():
            parts.append(t)
    if ctx_text and len(parts) < 3:
        parts.append(ctx_text)
    if not parts:
        if "unlimited" in low or "безлимит" in low:
            parts.append("Unlimited fair-use")
        elif p.get("signup") == "no_account":
            parts.append("Keyless fair-use")
        elif limits:
            parts.append(limits[:58].rstrip(" ,.;"))
        else:
            parts.append(f"Free ({p.get('tier', 'free')})")

    return {
        "credits_usd": credits_usd,
        "credits_text": credits_text,
        "rpm": rpm_val,
        "rpm_text": re.sub(r"\s+", " ", rpm_m.group(1)).strip() if rpm_m else "",
        "rpd": rpd_val,
        "rpd_text": re.sub(r"\s+", " ", rpd_m.group(1)).strip() if rpd_m else (re.sub(r"\s+", " ", rph_m.group(1)).strip() if rph_m else ""),
        "tpm_text": re.sub(r"\s+", " ", tpm_m.group(1)).strip() if tpm_m else "",
        "context": ctx_text,
        "reset": reset,
        "summary": " · ".join(parts[:3]),
    }


def detect_families(p: dict[str, Any]) -> list[str]:
    blob = " ".join([
        p.get("name", ""),
        p.get("free_offer", ""),
        p.get("free_offer_ru", ""),
        p.get("limits", ""),
        " ".join(p.get("models_sample") or []),
    ])
    fams: list[str] = []
    for fid, _label, _cat, rx in MODEL_COMPILED:
        if rx.search(blob):
            fams.append(fid)
    if p.get("anthropic_compatible") and "claude" not in fams:
        fams.append("claude")
    return fams


def normalize_api_base(url: str) -> str:
    u = (url or "").strip().rstrip("/")
    return u


def main() -> None:
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    providers = catalog.get("providers", [])

    audit_map: dict[str, dict[str, Any]] = {}
    if AUDIT_PATH.exists():
        aud = json.loads(AUDIT_PATH.read_text(encoding="utf-8"))
        for r in aud.get("results", []):
            audit_map[r.get("id", "")] = r

    entries: list[dict[str, Any]] = []
    fam_counts: dict[str, int] = {fid: 0 for fid, *_ in MODEL_FAMILIES}
    fam_samples: dict[str, list[str]] = {fid: [] for fid, *_ in MODEL_FAMILIES}

    router_providers: list[dict[str, Any]] = []

    for p in providers:
        pid = p["id"]
        dept = p.get("department", "")
        fams = detect_families(p)
        quota = parse_quota(p)
        aud = audit_map.get(pid, {})
        mc = aud.get("api_models_count")
        if isinstance(mc, str):
            mc = int(mc) if mc.isdigit() else None
        lat = aud.get("latency_ms")
        if isinstance(lat, str):
            lat = int(lat) if lat.isdigit() else None

        is_model_provider = (
            dept in ("01-llm-inference", "04-multimodal-media")
            or bool(fams)
            or bool(p.get("openai_compatible"))
            or bool(p.get("anthropic_compatible"))
            or bool(p.get("models_sample"))
        )

        abuz_score = p.get("abuz_score")
        if abuz_score is None:
            abuz_score = aud.get("abuz_score")
        if abuz_score is None:
            abuz_score = 72 if p.get("flagship") else 55
        abuz_grade = p.get("abuz_grade") or aud.get("abuz_grade") or (
            "S" if abuz_score >= 88 else ("A" if abuz_score >= 75 else ("B" if abuz_score >= 60 else ("C" if abuz_score >= 45 else "D")))
        )
        audit_status = p.get("audit_status") or aud.get("status") or "live"
        api_probe_status = p.get("api_probe_status") or aud.get("api_probe_status") or ""

        if is_model_provider:
            entries.append({
                "id": pid,
                "name": p["name"],
                "department": dept,
                "subcat": p.get("subcat", ""),
                "tier": p.get("tier", ""),
                "url": p.get("url", ""),
                "api_base": normalize_api_base(p.get("api_base", "")),
                "anthropic_base": normalize_api_base(p.get("anthropic_base", "")),
                "signup": p.get("signup", ""),
                "card_required": bool(p.get("card_required", False)),
                "openai_compatible": bool(p.get("openai_compatible", False)),
                "anthropic_compatible": bool(p.get("anthropic_compatible", False)),
                "flagship": bool(p.get("flagship", False)),
                "free_offer": p.get("free_offer", ""),
                "free_offer_ru": p.get("free_offer_ru", ""),
                "limits": p.get("limits", ""),
                "caveat": p.get("caveat", ""),
                "models_sample": p.get("models_sample") or [],
                "model_families": fams,
                "quota": quota,
                "api_models_count": mc,
                "latency_ms": lat,
                "abuz_score": int(abuz_score),
                "abuz_grade": abuz_grade,
                "audit_status": audit_status,
                "api_probe_status": api_probe_status,
            })

        # Build clean router preset for every OpenAI / Anthropic LLM endpoint with api_base or anthropic_base
        api_base = normalize_api_base(p.get("api_base", ""))
        anth_base = normalize_api_base(p.get("anthropic_base", ""))
        if dept == "01-llm-inference" and (api_base or anth_base) and (p.get("openai_compatible") or p.get("anthropic_compatible")):
            live_default_overrides = {
                "kilo-ai-gateway": "kilo-auto/free",
                "vireonix": "auto",
                "flm-stonechat": "auto",
                "tensornet-app": "auto",
                "derouter": "coder3101/gemma-4-31B-it-heretic-TEE",
                "free-ai-api": "auto-coding",
            }
            default_model = live_default_overrides.get(pid) or (p.get("models_sample") or ["auto"])[0]
            models_list = list(p.get("models_sample") or [])
            if pid in live_default_overrides and default_model not in models_list:
                models_list.insert(0, default_model)
            router_providers.append({
                "id": pid,
                "name": p["name"],
                "url": p.get("url", ""),
                "api_base": api_base,
                "anthropic_base": anth_base,
                "protocol": "anthropic" if (p.get("anthropic_compatible") and not p.get("openai_compatible")) else "openai",
                "openai_compatible": bool(p.get("openai_compatible", False)),
                "anthropic_compatible": bool(p.get("anthropic_compatible", False)),
                "keyless": p.get("signup") == "no_account",
                "card_required": bool(p.get("card_required", False)),
                "flagship": bool(p.get("flagship", False)),
                "tier": p.get("tier", ""),
                "default_model": default_model,
                "models": models_list,
                "model_families": fams,
                "free_offer": p.get("free_offer", ""),
                "limits": p.get("limits", ""),
                "quota_summary": quota["summary"],
                "rpm": quota["rpm"] or 30,
                "rpd": quota["rpd"] or 1000,
                "api_models_count": mc,
                "latency_ms": lat,
                "abuz_score": int(abuz_score),
                "abuz_grade": abuz_grade,
                "audit_status": audit_status,
                "api_probe_status": api_probe_status,
                "env_key": re.sub(r"[^A-Z0-9]+", "_", pid.upper()).strip("_") + "_API_KEY",
            })

    # Rank entries: Abuz Score + department + live /v1/models + no-403 first
    entries.sort(
        key=lambda x: (
            0 if x["audit_status"] not in ("waf_403", "api_401_needs_key") else 1,
            0 if x["department"] == "01-llm-inference" else (1 if x["department"] == "04-multimodal-media" else 2),
            -x["abuz_score"],
            0 if x["flagship"] else 1,
            -(x["api_models_count"] or 0),
            -(x["quota"]["credits_usd"] or 0),
            x["name"].lower(),
        )
    )

    for e in entries:
        for fid in e["model_families"]:
            fam_counts[fid] += 1
            if len(fam_samples[fid]) < 6:
                fam_samples[fid].append(e["name"])

    # Enforce live-verified 200 OK chat keyless allowlist & ensure non-empty models on every preset
    VERIFIED_LIVE_KEYLESS = {
        "kilo-ai-gateway",
        "vireonix",
        "flm-stonechat",
        "free-ai-api",
        "apisfreellm",
        "freeapiai",
    }
    for rp in router_providers:
        if rp.get("keyless") and rp["id"] not in VERIFIED_LIVE_KEYLESS:
            rp["keyless"] = False
        if not rp.get("models"):
            rp["models"] = [rp.get("default_model") or "auto"]

    valid_pids = {rp["id"] for rp in router_providers}

    router_providers.sort(
        key=lambda x: (
            0 if x["audit_status"] not in ("waf_403", "api_401_needs_key") else 1,
            -x["abuz_score"],
            0 if x["keyless"] else 1,
            0 if x["flagship"] else 1,
            -(x["api_models_count"] or 0),
            x["name"].lower(),
        )
    )

    families_out = [
        {
            "id": fid,
            "label": label,
            "category": cat,
            "count": fam_counts[fid],
            "top_providers": fam_samples[fid],
        }
        for fid, label, cat, _rx in MODEL_FAMILIES
        if fam_counts[fid] > 0
    ]

    OUT_INDEX.parent.mkdir(parents=True, exist_ok=True)
    OUT_INDEX.write_text(
        json.dumps(
            {
                "version": catalog.get("version", "2.0.0"),
                "verified_at": catalog.get("verified_at", "2027-01-01"),
                "total_model_providers": len(entries),
                "total_catalog_providers": len(providers),
                "families": families_out,
                "entries": entries,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    # Built-in combos. The engine takes them from here as they are and adds only `auto/uncensored`, whose
    # providers are not in the catalog. Roles are the ones `_classify_task` asks for: tools, reasoning, keyless.
    default_combos = {
        "auto/smart": {
            "strategy": "smart-routing",
            "description": "Выбирает по задаче: код и инструменты, рассуждения или простой вопрос. Сначала провайдеры с твоими ключами, потом шлюзы без ключа.",
            "token_saver": True,
            "terse": False,
            "members": [
                {"provider": "aclide", "model": "claude-opus-5-6", "role": "tools"},
                {"provider": "silvr-ai", "model": "claude-sonnet-5-6", "role": "tools"},
                {"provider": "github-models", "model": "gpt-6.3-astra", "role": "tools"},
                {"provider": "google-ai-studio-gemini-api", "model": "gemini-4-carbon", "role": "reasoning"},
                {"provider": "grexlabs", "model": "deepseek-v4.1-pro", "role": "reasoning"},
                {"provider": "openrouter", "model": "moonshotai/kimi-k3.1-pro:free", "role": "tools"},
                {"provider": "kilo-ai-gateway", "model": "kilo-auto/free", "role": "keyless"},
                {"provider": "vireonix", "model": "auto", "role": "keyless"},
                {"provider": "flm-stonechat", "model": "auto", "role": "keyless"},
                {"provider": "free-ai-api", "model": "auto-coding", "role": "keyless"},
            ],
        },
        "auto/abuz": {
            "strategy": "abuz-rank",
            "description": "Первым зовёт того, кто у тебя отвечает надёжнее и быстрее. Пока своих запросов нет, смотрит на пробы и Abuz Score.",
            "token_saver": True,
            "terse": False,
            "members": [
                {"provider": "aclide", "model": "claude-opus-5-6"},
                {"provider": "silvr-ai", "model": "claude-sonnet-5-6"},
                {"provider": "grexlabs", "model": "deepseek-v4.1-pro"},
                {"provider": "aihubmix", "model": "glm-5.4-free"},
                {"provider": "openrouter", "model": "deepseek/deepseek-v4.1-pro:free"},
                {"provider": "kilo-ai-gateway", "model": "kilo-auto/free"},
                {"provider": "vireonix", "model": "auto"},
                {"provider": "flm-stonechat", "model": "auto"},
                {"provider": "free-ai-api", "model": "auto-coding"},
                {"provider": "apisfreellm", "model": "free-ai"},
            ],
        },
        "auto/coding": {
            "strategy": "fallback",
            "description": "Для Claude Code, Cursor, Cline, Codex и OpenCode. С твоими ключами: Opus 5.6 → Sonnet 5.6 → GPT-6.3 Astra → DeepSeek V4.1 Pro и дальше по списку. Без ключей отвечают Kilo, Vireonix и FLM, модель они выбирают сами.",
            "token_saver": True,
            "terse": False,
            "members": [
                {"provider": "aclide", "model": "claude-opus-5-6"},
                {"provider": "silvr-ai", "model": "claude-sonnet-5-6"},
                {"provider": "github-models", "model": "gpt-6.3-astra"},
                {"provider": "grexlabs", "model": "deepseek-v4.1-pro"},
                {"provider": "aihubmix", "model": "glm-5.4-free"},
                {"provider": "google-ai-studio-gemini-api", "model": "gemini-4-carbon"},
                {"provider": "openrouter", "model": "moonshotai/kimi-k3.1-pro:free"},
                {"provider": "kilo-ai-gateway", "model": "kilo-auto/free"},
                {"provider": "vireonix", "model": "auto"},
                {"provider": "flm-stonechat", "model": "auto"},
            ],
        },
        "auto/keyless": {
            "strategy": "fallback",
            "description": "Шлюзы без регистрации и ключей. Промпты уходят этим сервисам, модель они выбирают сами.",
            "token_saver": True,
            "terse": False,
            "members": [
                {"provider": "kilo-ai-gateway", "model": "kilo-auto/free"},
                {"provider": "vireonix", "model": "auto"},
                {"provider": "flm-stonechat", "model": "auto"},
                {"provider": "free-ai-api", "model": "auto-coding"},
                {"provider": "apisfreellm", "model": "free-ai"},
                {"provider": "freeapiai", "model": "free-ai"},
            ],
        },
        "auto/free": {
            "strategy": "smart-routing",
            "description": "Код и инструменты отдаёт провайдерам с твоими ключами, простые вопросы шлюзам без ключа.",
            "token_saver": True,
            "terse": False,
            "members": [
                {"provider": "silvr-ai", "model": "claude-sonnet-5-6", "role": "tools"},
                {"provider": "grexlabs", "model": "deepseek-v4.1-pro", "role": "reasoning"},
                {"provider": "google-ai-studio-gemini-api", "model": "gemini-4-carbon", "role": "tools"},
                {"provider": "openrouter", "model": "deepseek/deepseek-v4.1-pro:free", "role": "reasoning"},
                {"provider": "kilo-ai-gateway", "model": "kilo-auto/free", "role": "keyless"},
                {"provider": "vireonix", "model": "auto", "role": "fast"},
                {"provider": "flm-stonechat", "model": "auto", "role": "keyless"},
            ],
        },
        "auto/fastest": {
            "strategy": "race",
            "description": "Шлёт запрос сразу двум первым живым шлюзам и отдаёт тот ответ, который пришёл раньше. Второй запрос отменяется.",
            "token_saver": True,
            "terse": False,
            "members": [
                {"provider": "kilo-ai-gateway", "model": "kilo-auto/free"},
                {"provider": "vireonix", "model": "auto"},
                {"provider": "flm-stonechat", "model": "auto"},
                {"provider": "free-ai-api", "model": "auto-coding"},
                {"provider": "groq", "model": "llama-3.3-70b-versatile"},
            ],
        },
        "auto/cascade": {
            "strategy": "cascade",
            "description": "Прогрессивная эскалация: сначала быстрый keyless/free-шлюз, при низкой уверенности — эскалация на флагман 2027.",
            "token_saver": True,
            "terse": False,
            "members": [
                {"provider": "kilo-ai-gateway", "model": "kilo-auto/free"},
                {"provider": "vireonix", "model": "auto"},
                {"provider": "grexlabs", "model": "deepseek-v4.1-pro"},
                {"provider": "aclide", "model": "claude-opus-5-6"},
            ],
        },
        "auto/fusion": {
            "strategy": "fusion",
            "description": "Параллельная панель нескольких моделей + судья-синтезатор поверх бесплатных шлюзов.",
            "token_saver": True,
            "terse": False,
            "members": [
                {"provider": "kilo-ai-gateway", "model": "kilo-auto/free"},
                {"provider": "vireonix", "model": "auto"},
                {"provider": "grexlabs", "model": "deepseek-v4.1-pro"},
            ],
        },
        "auto/swarm": {
            "strategy": "swarm",
            "description": "5-стадийный рой (Planner → Parallel Workers → Synthesizer) для ресёрча и многофайлового кодинга.",
            "token_saver": True,
            "terse": False,
            "members": [
                {"provider": "aclide", "model": "claude-opus-5-6", "role": "manager"},
                {"provider": "grexlabs", "model": "deepseek-v4.1-pro", "role": "worker"},
                {"provider": "kilo-ai-gateway", "model": "kilo-auto/free", "role": "worker"},
                {"provider": "vireonix", "model": "auto", "role": "worker"},
            ],
        },
    }

    for cname, ccfg in default_combos.items():
        gone = [m["provider"] for m in ccfg["members"] if m["provider"] not in valid_pids]
        if gone:  # the nightly audit removes dead services, and it must not stop here because of one of them
            print(f"[build_models_index.py] {cname}: left out, no such provider in the presets: {', '.join(gone)}", file=sys.stderr)
            ccfg["members"] = [m for m in ccfg["members"] if m["provider"] not in gone]
        if not ccfg["members"]:
            raise SystemExit(f"[build_models_index.py] {cname}: nobody is left in this combo, pick other providers")

    presets_payload = json.dumps(
        {
            "version": "4.1.0",
            "verified_at": catalog.get("verified_at", "2027-01-01"),
            "provider_count": len(router_providers),
            "combos": default_combos,
            "providers": router_providers,
        },
        ensure_ascii=False,
        indent=2,
    )
    OUT_PRESETS.write_text(presets_payload, encoding="utf-8")

    print(
        f"[build_models_index.py] Wrote {len(entries):,} model/media entries across {len(families_out)} families -> {OUT_INDEX.relative_to(ROOT)} "
        f"& {len(router_providers):,} pre-wired LLM gateways -> iishkorouter/presets.json"
    )


if __name__ == "__main__":
    main()
