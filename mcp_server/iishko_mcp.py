#!/usr/bin/env python3
"""iishko MCP Server — Standalone & Embeddable Free AI Stack Discovery, Truth Validator & Router Config MCP.

Connect Claude Code, Cursor, OpenCode, Codex, Cline, or Claude Desktop directly to 4,450+ live-audited
free AI, photo, parsing, sandbox, and cloud APIs so your agent can automatically find the best $0 stack
for your exact task, live-verify any URL, and generate ready router configs.

Transports:
  1. Stdio (default — zero external dependencies, works out-of-the-box with Claude Code / Cursor / Claude Desktop):
       python3 mcp_server/iishko_mcp.py
  2. Streamable HTTP JSON-RPC (`POST /mcp`):
       python3 mcp_server/iishko_mcp.py --http --host 127.0.0.1 --port 20129

Curated by иишко (@AlStack) · https://t.me/AlStack
"""
from __future__ import annotations

import argparse
import json
import re
import ssl
import sys
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
CATALOG_PATH = ROOT / "data/catalog.json"
MODELS_PATH = ROOT / "data/models_index.json"
PRESETS_PATH = ROOT / "iishkorouter/presets.json"

_CACHE: dict[str, Any] = {"ts": 0.0, "providers": [], "by_id": {}, "models": [], "presets": {}}


def _load_data() -> dict[str, Any]:
    now = time.time()
    if _CACHE["providers"] and (now - _CACHE["ts"]) < 120:
        return _CACHE
    providers: list[dict[str, Any]] = []
    if CATALOG_PATH.exists():
        raw = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
        providers = raw.get("providers", [])
    models: list[dict[str, Any]] = []
    if MODELS_PATH.exists():
        mraw = json.loads(MODELS_PATH.read_text(encoding="utf-8"))
        models = mraw.get("entries", [])
    presets: dict[str, Any] = {}
    if PRESETS_PATH.exists():
        presets = json.loads(PRESETS_PATH.read_text(encoding="utf-8"))
    _CACHE.update(
        {
            "ts": now,
            "providers": providers,
            "by_id": {p["id"]: p for p in providers if p.get("id")},
            "models": models,
            "presets": presets,
        }
    )
    return _CACHE


def _compact_provider(p: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": p.get("id", ""),
        "name": p.get("name", ""),
        "department": p.get("department", ""),
        "subcat": p.get("subcat", ""),
        "abuz_score": int(p.get("abuz_score") or 0),
        "abuz_grade": p.get("abuz_grade", "B"),
        "audit_status": p.get("audit_status", "verified_200"),
        "keyless": p.get("signup") == "no_account",
        "no_card": bool(p.get("no_card", True)),
        "free_offer": p.get("free_offer", ""),
        "quota_summary": p.get("quota_summary", ""),
        "url": p.get("url", ""),
        "api_base": p.get("api_base", ""),
        "anthropic_base": p.get("anthropic_base", ""),
        "models": (p.get("models") or [])[:8],
    }


def tool_find_abuz(args: dict[str, Any]) -> dict[str, Any]:
    data = _load_data()
    q = str(args.get("query") or "").strip().lower()
    model_q = str(args.get("model") or "").strip().lower()
    dept = str(args.get("department") or "").strip().lower()
    keyless_only = bool(args.get("keyless_only", False))
    no_card_only = bool(args.get("no_card_only", True))
    exclude_403 = bool(args.get("exclude_403", True))
    min_score = int(args.get("min_score") or 0)
    limit = min(max(int(args.get("limit") or 12), 1), 30)

    tokens = [t for t in re.split(r"[\s,/]+", q) if t]
    out: list[tuple[tuple[int, int, int], dict[str, Any]]] = []

    for p in data["providers"]:
        score = int(p.get("abuz_score") or 0)
        if score < min_score:
            continue
        if exclude_403 and p.get("audit_status") == "waf_403":
            continue
        if keyless_only and p.get("signup") != "no_account":
            continue
        if no_card_only and not p.get("no_card", True):
            continue
        if dept and dept not in (p.get("department", "").lower() + " " + p.get("subcat", "").lower()):
            continue

        hay = " ".join(
            [
                p.get("id", ""),
                p.get("name", ""),
                p.get("department", ""),
                p.get("subcat", ""),
                p.get("free_offer", ""),
                p.get("quota_summary", ""),
                p.get("notes", ""),
                " ".join(p.get("models") or []),
                " ".join(p.get("tags") or []),
            ]
        ).lower()

        if model_q:
            mhay = " ".join((p.get("models") or []) + (p.get("tags") or [])) + " " + p.get("free_offer", "") + " " + p.get("name", "")
            if model_q not in mhay.lower():
                continue

        match_bonus = 0
        if tokens:
            hits = sum(1 for tok in tokens if tok in hay)
            if hits == 0:
                continue
            match_bonus = hits * 10
            if q in p.get("name", "").lower() or q in p.get("id", "").lower():
                match_bonus += 20

        out.append(((match_bonus, score, 1 if p.get("flagship") else 0), p))

    out.sort(key=lambda x: x[0], reverse=True)
    return {
        "total_matched": len(out),
        "returned": min(len(out), limit),
        "items": [_compact_provider(p) for _, p in out[:limit]],
    }


def tool_get_top_abuz(args: dict[str, Any]) -> dict[str, Any]:
    data = _load_data()
    cat = str(args.get("category") or "all").strip().lower()
    limit = min(max(int(args.get("limit") or 15), 1), 30)

    def _matches(p: dict[str, Any]) -> bool:
        if p.get("audit_status") == "waf_403":
            return False
        if cat in ("", "all"):
            return True
        if cat == "llm":
            return p.get("department") == "01-llm-inference"
        if cat == "keyless":
            return p.get("signup") == "no_account" and p.get("department") != "09-local-and-selfhosted-oss"
        if cat in ("anthropic", "claude"):
            return bool(p.get("anthropic_compatible") or p.get("anthropic_base"))
        if cat in ("parsing", "scraping", "serp", "ocr"):
            return p.get("department") == "02-parsing-scraping-search"
        if cat in ("media", "photo", "image", "video", "voice"):
            return p.get("department") == "04-multimodal-media"
        if cat in ("compute", "vps", "gpu", "sandbox"):
            return p.get("department") == "05-compute-vps-sandboxes"
        if cat in ("grants", "credits", "cloud"):
            return p.get("department") == "06-cloud-credits-and-grants"
        if cat in ("hf_spaces", "spaces", "huggingface"):
            return "huggingface.co/spaces/" in (p.get("url") or "").lower()
        if cat in ("tg_bots", "telegram", "bots"):
            return p.get("signup") == "telegram" or "t.me/" in (p.get("url") or "").lower()
        if cat in ("uncensored", "abliterated", "raw"):
            hay = (p.get("name", "") + " " + p.get("free_offer", "") + " " + " ".join(p.get("tags") or []) + " " + " ".join(p.get("models") or [])).lower()
            return bool(p.get("uncensored")) or any(k in hay for k in ("uncensored", "abliterated", "dolphin", "venice", "hermes", "chutes", "arliai", "mancer", "featherless", "aihorde", "pollinations"))
        return cat in (p.get("department", "") + " " + p.get("subcat", "")).lower()

    picks = [p for p in data["providers"] if _matches(p)]
    picks.sort(
        key=lambda p: (
            -int(p.get("abuz_score") or 0),
            0 if p.get("flagship") else 1,
            -int(p.get("api_models_count") or 0),
            int(p.get("latency_ms") or 99999),
        )
    )
    return {
        "category": cat,
        "total_clean": len(picks),
        "items": [_compact_provider(p) for p in picks[:limit]],
    }


def tool_recommend_stack(args: dict[str, Any]) -> dict[str, Any]:
    """Analyze the user/agent's task and assemble a tailored multi-layer $0 stack with zero 403s."""
    data = _load_data()
    task = str(args.get("task") or "").strip()
    role = str(args.get("role") or "").strip().lower()
    keyless_only = bool(args.get("keyless_only", False))
    no_card_only = bool(args.get("no_card_only", True))
    needs_claude_code = bool(args.get("needs_claude_code", False))

    tl = (task + " " + role).lower()

    # Always include LLM; detect every additional required layer from task intent
    layers: list[tuple[str, str, list[str]]] = []
    if needs_claude_code or any(k in tl for k in ("claude", "code", "coding", "cursor", "opencode", "agent", "vibe", "dev", "програм", "код")):
        layers.append(("llm_coding", "Primary LLM & Coding Agent Layer (OpenAI / Anthropic API)", ["01-llm-inference", "03-coding-agents-ide"]))
    else:
        layers.append(("llm", "Primary LLM Inference Layer ($0 Free Tier)", ["01-llm-inference"]))

    if any(k in tl for k in ("scrap", "parse", "crawl", "serp", "search", "ocr", "pdf", "web", "proxy", "парс", "поиск", "скрап", "документ")):
        layers.append(("parsing_search", "Parsing, Web Search (SERP), OCR & Proxy Layer", ["02-parsing-scraping-search"]))

    if any(k in tl for k in ("photo", "image", "flux", "video", "voice", "tts", "stt", "audio", "music", "3d", "фото", "картин", "видео", "голос", "озвуч")):
        layers.append(("multimodal_media", "Free Photo, Video, Voice, Music & 3D Media Layer", ["04-multimodal-media"]))

    if any(k in tl for k in ("vps", "gpu", "sandbox", "server", "host", "deploy", "docker", "tunnel", "сервер", "хост", "песочн", "бот")):
        layers.append(("compute_hosting", "Compute, Sandboxes, Free VPS & Tunnels Layer", ["05-compute-vps-sandboxes"]))

    if any(k in tl for k in ("db", "database", "postgres", "redis", "vector", "rag", "embed", "auth", "email", "storage", "баз", "бэкенд")):
        layers.append(("backend_infra", "Backend, Vector DB, Auth & Storage Layer", ["07-backend-data-infra"]))

    if any(k in tl for k in ("osint", "finance", "crypto", "stock", "weather", "geo", "gov", "ip", "финанс", "крипт", "реестр")):
        layers.append(("public_data", "Public Data, Finance & OSINT Layer", ["08-public-data-osint-finance"]))

    if any(k in tl for k in ("grant", "credit", "startup", "aws", "gcp", "azure", "cloud", "грант", "кредит")):
        layers.append(("cloud_grants", "Startup Cloud Credits & Grants Layer", ["06-cloud-credits-and-grants"]))

    # If user gave a very broad prompt, always add parsing + media + compute so stack feels complete
    if len(layers) == 1:
        layers.append(("parsing_search", "Recommended Web Search & Parsing Layer", ["02-parsing-scraping-search"]))
        layers.append(("compute_hosting", "Recommended Free Compute / Sandbox Layer", ["05-compute-vps-sandboxes"]))

    task_tokens = [w for w in re.findall(r"[a-zа-я0-9_-]{3,}", tl) if w not in {"for", "and", "the", "with", "free", "api", "для", "или", "без", "под"}]

    recommended_layers: list[dict[str, Any]] = []
    router_provider_ids: list[str] = []

    for lid, title, depts in layers:
        cands: list[tuple[tuple[int, int, int], dict[str, Any]]] = []
        for p in data["providers"]:
            if p.get("audit_status") == "waf_403":
                continue
            if p.get("department") not in depts:
                continue
            if keyless_only and p.get("signup") != "no_account":
                continue
            if no_card_only and not p.get("no_card", True):
                continue

            score = int(p.get("abuz_score") or 0)
            bonus = 0
            if lid == "llm_coding" and (p.get("anthropic_compatible") or p.get("anthropic_base")):
                bonus += 15
            if p.get("api_base"):
                bonus += 8
            if p.get("flagship"):
                bonus += 6
            hay = (p.get("name", "") + " " + p.get("subcat", "") + " " + p.get("free_offer", "") + " " + " ".join(p.get("models") or [])).lower()
            bonus += min(sum(4 for tok in task_tokens if tok in hay), 20)
            cands.append(((score + bonus, score, int(p.get("api_models_count") or 0)), p))

        cands.sort(key=lambda x: x[0], reverse=True)
        chosen = [p for _, p in cands[:4]]
        for p in chosen:
            if p.get("department") == "01-llm-inference" and p.get("api_base") and p["id"] not in router_provider_ids:
                router_provider_ids.append(p["id"])
        recommended_layers.append(
            {
                "layer": lid,
                "title": title,
                "providers": [_compact_provider(p) for p in chosen],
            }
        )

    # Matching zero-auth HF Spaces if media/OCR/LLM requested
    hf_picks = tool_list_hf_spaces({"task": task, "limit": 4})["spaces"]

    combo = "auto/keyless" if keyless_only else ("auto/coding" if needs_claude_code or "llm_coding" in [x[0] for x in layers] else "auto/abuz")
    quick_connect = {
        "iishkorouter_start": "python3 iishkorouter/cli.py start",
        "openai_base_url": "http://127.0.0.1:20128/v1",
        "recommended_combo": combo,
        "claude_code_env": f'ANTHROPIC_BASE_URL="http://127.0.0.1:20128" ANTHROPIC_AUTH_TOKEN="iishko-local" ANTHROPIC_MODEL="{combo}" claude',
        "top_llm_provider_ids": router_provider_ids[:6],
    }

    return {
        "task": task or "General $0 AI development stack",
        "filters": {"keyless_only": keyless_only, "no_card_only": no_card_only, "zero_403_waf": True},
        "layers": recommended_layers,
        "zero_auth_hf_spaces": hf_picks,
        "quick_connect": quick_connect,
    }


def tool_live_validate_api(args: dict[str, Any]) -> dict[str, Any]:
    """Run live Truth Validator v2 audit on any URL / OpenAI base URL."""
    raw_url = str(args.get("url") or "").strip()
    if not raw_url:
        return {"error": "url is required"}
    if not raw_url.startswith(("http://", "https://")):
        raw_url = "https://" + raw_url

    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    def _probe(u: str, timeout: float = 9.0) -> tuple[int, str, str, int]:
        req = urllib.request.Request(
            u,
            headers={
                "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36",
                "Accept": "application/json, text/html;q=0.9,*/*;q=0.8",
            },
        )
        t0 = time.perf_counter()
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
                body = r.read(65536).decode("utf-8", errors="ignore")
                return r.status, body, r.headers.get("content-type", ""), int((time.perf_counter() - t0) * 1000)
        except urllib.error.HTTPError as e:
            body = ""
            try:
                body = e.read(16384).decode("utf-8", errors="ignore")
            except Exception:
                pass
            return e.code, body, e.headers.get("content-type", "") if e.headers else "", int((time.perf_counter() - t0) * 1000)
        except Exception as exc:
            return 0, str(exc)[:180], "", int((time.perf_counter() - t0) * 1000)

    st, body, ctype, lat = _probe(raw_url)
    bl = body.lower()
    waf_403 = st == 403 or "cf-browser-verification" in bl or "just a moment..." in bl
    parked = any(p in bl for p in ("domain is for sale", "buy this domain", "sedoparking", "hugedomains", "dan.com"))
    qq_trap = any(p in bl for p in ("linux.do", "qq群", "仅限qq", "加qq", "qq登录"))

    # Check OpenAI /v1/models and NewAPI /api/status if looks like API or web root
    parsed = urlparse(raw_url)
    root_origin = f"{parsed.scheme}://{parsed.netloc}"
    models_url = raw_url.rstrip("/") + ("/models" if raw_url.rstrip("/").endswith("/v1") else "/v1/models")
    mst, mbody, _, mlat = _probe(models_url, timeout=6.0)
    models_count = 0
    models_sample: list[str] = []
    if mst == 200 and mbody.strip().startswith("{"):
        try:
            mj = json.loads(mbody)
            if isinstance(mj.get("data"), list):
                models_count = len(mj["data"])
                models_sample = [str(x.get("id", "")) for x in mj["data"][:8] if isinstance(x, dict)]
        except Exception:
            pass

    newapi_info: dict[str, Any] = {}
    ast, abody, _, _ = _probe(f"{root_origin}/api/status", timeout=5.0)
    if ast == 200 and abody.strip().startswith("{"):
        try:
            aj = json.loads(abody)
            d = aj.get("data") or {}
            if isinstance(d, dict) and ("system_name" in d or "linuxdo_oauth" in d or "github_oauth" in d):
                newapi_info = {
                    "is_newapi": True,
                    "system_name": d.get("system_name", ""),
                    "email_verification": bool(d.get("email_verification")),
                    "github_oauth": bool(d.get("github_oauth")),
                    "linuxdo_only_risk": bool(d.get("linuxdo_oauth")) and not bool(d.get("github_oauth")) and not bool(d.get("email_verification")),
                }
        except Exception:
            pass

    # Compute transparent Abuz Score (0-100)
    score = 0
    if st == 200 and not parked:
        score = 62
        if lat < 1000:
            score += 8
        elif lat < 2500:
            score += 4
        if "json" in ctype.lower():
            score += 10
        if models_count > 0:
            score += min(20, 10 + (models_count // 10))
        elif mst == 401:
            score += 6
    elif st == 401:
        score = 54
    elif waf_403:
        score = 22
    elif st in (400, 404, 405):
        score = 45
    if qq_trap or newapi_info.get("linuxdo_only_risk"):
        score = max(10, score - 35)
    if parked or st == 0:
        score = 0
    score = min(100, max(0, score))

    grade = "S" if score >= 88 else ("A" if score >= 75 else ("B" if score >= 60 else ("C" if score >= 45 else "D")))
    status = "dead" if (st == 0 or parked) else ("waf_403" if waf_403 else ("auth_401" if st == 401 else ("verified_200" if st == 200 else f"http_{st}")))

    return {
        "url": raw_url,
        "http_status": st,
        "audit_status": status,
        "latency_ms": lat,
        "content_type": ctype,
        "waf_403": waf_403,
        "parked": parked,
        "qq_or_linuxdo_trap": bool(qq_trap or newapi_info.get("linuxdo_only_risk")),
        "models_endpoint_status": mst,
        "models_count": models_count,
        "models_sample": models_sample,
        "newapi_status": newapi_info or None,
        "abuz_score": score,
        "abuz_grade": grade,
        "verdict": (
            "S/A-Tier Clean Live API" if score >= 75 else
            "Live (verify free quota / signup)" if score >= 55 else
            "403 WAF / Restricted — skip for direct automation" if waf_403 else
            "Dead / Parked / Trap — DO NOT USE"
        ),
    }


def tool_generate_router_config(args: dict[str, Any]) -> dict[str, Any]:
    data = _load_data()
    target = str(args.get("target") or "iishkorouter").strip().lower()
    stack = str(args.get("stack") or "coding").strip().lower()
    custom_ids = [str(x).strip() for x in (args.get("provider_ids") or []) if str(x).strip()]
    port = int(args.get("port") or 20128)
    base = f"http://127.0.0.1:{port}"

    presets_list = (data["presets"] or {}).get("providers", [])
    by_pid = {p["id"]: p for p in presets_list}

    selected: list[dict[str, Any]] = []
    for pid in custom_ids:
        if pid in by_pid:
            selected.append(by_pid[pid])
        elif pid in data["by_id"]:
            p = data["by_id"][pid]
            selected.append({
                "id": p["id"], "name": p["name"], "api_base": p.get("api_base", ""),
                "anthropic_base": p.get("anthropic_base", ""), "keyless": p.get("signup") == "no_account",
                "abuz_score": p.get("abuz_score", 0), "models": p.get("models") or ["auto"],
                "default_model": (p.get("models") or ["auto"])[0], "env_key": p["id"].upper().replace("-", "_") + "_API_KEY",
            })

    if not selected:
        pool = [p for p in presets_list if p.get("audit_status") != "waf_403" and (p.get("api_base") or p.get("anthropic_base"))]
        if stack == "keyless":
            pool = [p for p in pool if p.get("keyless")]
        elif stack in ("anthropic", "claude"):
            pool = [p for p in pool if p.get("anthropic_compatible") or p.get("anthropic_base")]
        pool.sort(key=lambda x: (-(x.get("abuz_score") or 0), -(x.get("api_models_count") or 0)))
        selected = pool[:8]

    combo = f"auto/{'keyless' if stack == 'keyless' else ('coding' if stack in ('coding', 'claude', 'anthropic') else 'abuz')}"

    if target in ("claude", "claude_code"):
        return {
            "target": "Claude Code",
            "combo": combo,
            "env_snippet": "\n".join([
                f'export ANTHROPIC_BASE_URL="{base}"',
                'export ANTHROPIC_AUTH_TOKEN="iishko-local"',
                f'export ANTHROPIC_MODEL="{combo}"',
                "claude",
            ]),
            "start_router": "python3 iishkorouter/cli.py start",
        }
    if target == "opencode":
        return {
            "target": "OpenCode (~/.config/opencode/opencode.json)",
            "config": {
                "$schema": "https://opencode.ai/config.json",
                "provider": {
                    "iishkorouter": {
                        "npm": "@ai-sdk/openai-compatible",
                        "name": "iishkoRouter",
                        "options": {"baseURL": f"{base}/v1", "apiKey": "iishko-local"},
                        "models": {combo: {"name": f"iishkoRouter {combo}"}},
                    }
                },
                "model": f"iishkorouter/{combo}",
            },
        }
    if target == "codex":
        return {
            "target": "Codex CLI (~/.codex/config.toml)",
            "toml": "\n".join([
                'model_provider = "iishkorouter"',
                f'model = "{combo}"',
                "",
                "[model_providers.iishkorouter]",
                'name = "iishkoRouter"',
                f'base_url = "{base}/v1"',
                'env_key = "IISHKO_API_KEY"',
                'wire_api = "responses"',
            ]),
        }
    if target == "omniroute":
        return {
            "target": "OmniRoute",
            "customProviderNodes": [
                {
                    "id": f"openai-compatible-{p['id']}",
                    "name": p["name"],
                    "apiType": "openai-compatible",
                    "baseUrl": p.get("api_base") or p.get("anthropic_base"),
                    "apiKey": "" if p.get("keyless") else f"${{{p.get('env_key', 'API_KEY')}}}",
                    "models": (p.get("models") or [p.get("default_model", "auto")])[:6],
                }
                for p in selected
            ],
            "combo": {"name": combo, "strategy": "fallback", "models": [f"openai-compatible-{p['id']}/{p.get('default_model', 'auto')}" for p in selected]},
        }
    if target == "9router":
        return {
            "target": "9Router",
            "customProviders": [
                {
                    "id": p["id"],
                    "name": p["name"],
                    "protocol": "anthropic" if (p.get("anthropic_base") and not p.get("api_base")) else "openai",
                    "baseUrl": p.get("api_base") or p.get("anthropic_base"),
                    "apiKey": "free" if p.get("keyless") else f"${{{p.get('env_key', 'API_KEY')}}}",
                    "models": (p.get("models") or [p.get("default_model", "auto")])[:6],
                }
                for p in selected
            ],
            "combos": [{"name": combo, "mode": "fallback", "targets": [{"provider": p["id"], "model": p.get("default_model", "auto")} for p in selected]}],
        }

    # Default: native iishkoRouter providers.json
    return {
        "target": "iishkoRouter (iishkorouter/providers.json)",
        "start_command": "python3 iishkorouter/cli.py start --open",
        "config": {
            "providers": {
                p["id"]: {
                    "name": p["name"],
                    "api_base": p.get("api_base", ""),
                    "anthropic_base": p.get("anthropic_base", ""),
                    "keyless": bool(p.get("keyless")),
                    "api_keys": [] if p.get("keyless") else [f"PASTE_{p.get('env_key', 'API_KEY')}"],
                    "enabled": True,
                }
                for p in selected
            },
            "combos": {
                combo: {
                    "strategy": "abuz-rank",
                    "token_saver": True,
                    "cache": True,
                    "members": [{"provider": p["id"], "model": p.get("default_model", "auto")} for p in selected],
                }
            },
        },
    }


def tool_list_hf_spaces(args: dict[str, Any]) -> dict[str, Any]:
    data = _load_data()
    task = str(args.get("task") or "").strip().lower()
    limit = min(max(int(args.get("limit") or 12), 1), 30)
    tokens = [w for w in re.findall(r"[a-z0-9_-]{2,}", task) if w not in {"for", "and", "the", "free", "space"}]

    spaces: list[tuple[int, dict[str, Any]]] = []
    for p in data["providers"]:
        url = p.get("url") or ""
        if "huggingface.co/spaces/" not in url.lower() or p.get("audit_status") == "waf_403":
            continue
        hay = (p.get("name", "") + " " + p.get("subcat", "") + " " + p.get("free_offer", "") + " " + url).lower()
        hits = sum(1 for tok in tokens if tok in hay) if tokens else 1
        if tokens and hits == 0:
            continue
        m = re.search(r"huggingface\.co/spaces/([^/?#]+/[^/?#]+)", url, re.I)
        slug = m.group(1) if m else ""
        spaces.append(
            (
                hits * 20 + int(p.get("abuz_score") or 0),
                {
                    "id": p["id"],
                    "name": p["name"],
                    "space_slug": slug,
                    "abuz_score": int(p.get("abuz_score") or 0),
                    "subcat": p.get("subcat", ""),
                    "free_offer": p.get("free_offer", ""),
                    "url": url,
                    "python_snippet": f'from gradio_client import Client\nclient = Client("{slug}")' if slug else "",
                },
            )
        )
    spaces.sort(key=lambda x: x[0], reverse=True)
    return {"total": len(spaces), "spaces": [s for _, s in spaces[:limit]]}


def tool_get_provider_details(args: dict[str, Any]) -> dict[str, Any]:
    data = _load_data()
    pid = str(args.get("provider_id") or "").strip().lower()
    p = data["by_id"].get(pid)
    if not p:
        # Fallback fuzzy name lookup
        p = next((x for x in data["providers"] if pid in x["id"].lower() or pid in x.get("name", "").lower()), None)
    if not p:
        return {"error": f"Provider '{pid}' not found"}

    api_base = (p.get("api_base") or "").rstrip("/")
    model = (p.get("models") or ["auto"])[0]
    keyless = p.get("signup") == "no_account"
    auth_hdr = "" if keyless else ' -H "Authorization: Bearer $API_KEY"'
    snippets: dict[str, str] = {}
    if api_base:
        snippets["curl"] = (
            f'curl -s {api_base}/chat/completions -H "Content-Type: application/json"{auth_hdr} '
            f'-d \'{{"model":"{model}","messages":[{{"role":"user","content":"Hi"}}]}}\''
        )
        snippets["python_openai"] = (
            f'from openai import OpenAI\n'
            f'client = OpenAI(base_url="{api_base}", api_key="{"free" if keyless else "YOUR_KEY"}")\n'
            f'print(client.chat.completions.create(model="{model}", messages=[{{"role":"user","content":"Hi"}}]).choices[0].message.content)'
        )
    if p.get("anthropic_base"):
        snippets["claude_code"] = f'ANTHROPIC_BASE_URL="{p["anthropic_base"]}" ANTHROPIC_AUTH_TOKEN="YOUR_KEY" claude'

    return {
        "provider": _compact_provider(p),
        "notes": p.get("notes", ""),
        "signup": p.get("signup", ""),
        "latency_ms": p.get("latency_ms"),
        "api_models_count": p.get("api_models_count", 0),
        "snippets": snippets,
    }


CATALOG_MCP_TOOLS: list[dict[str, Any]] = [
    {
        "name": "recommend_stack",
        "description": "Analyze a user's project or agent task and recommend a complete multi-layer $0 free AI stack (LLM, Parsing/SERP/OCR, Photo/Video/Voice, Sandboxes/VPS, Backend/DB, zero-auth HF Spaces) ranked strictly by live Abuz Score (0-100) with zero 403/WAF blocks, plus a ready iishkoRouter/Claude Code config.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "task": {"type": "string", "description": "What you want to build or automate (e.g. 'scraping + PDF OCR + Claude Code agent + free FLUX images')"},
                "role": {"type": "string", "description": "Optional role hint (vibe-coder, scraper, media-creator, researcher, indie-founder)"},
                "keyless_only": {"type": "boolean", "default": False, "description": "Only return zero-signup/zero-key APIs"},
                "no_card_only": {"type": "boolean", "default": True, "description": "Only return APIs requiring zero credit card"},
                "needs_claude_code": {"type": "boolean", "default": False, "description": "Prioritize native Anthropic / Claude Code compatible endpoints"},
            },
            "required": ["task"],
        },
    },
    {
        "name": "find_abuz",
        "description": "Search 4,450+ live-audited free AI, photo, parsing, SERP, OCR, sandbox, VPS, cloud grant, and OSINT APIs by keyword, model family (opus, deepseek, gemini, qwen, flux, whisper), or department with exact RPM/RPD quotas and Abuz Score (0-100).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search keywords (e.g. 'ocr pdf', 'flux image', 'free vps', 'anthropic')"},
                "model": {"type": "string", "description": "Filter by model name/family (e.g. 'claude', 'deepseek', 'gemini', 'qwen', 'flux', 'llama')"},
                "department": {"type": "string", "description": "Optional department filter (llm, parsing, coding, media, compute, grants, backend, osint, oss)"},
                "keyless_only": {"type": "boolean", "default": False},
                "no_card_only": {"type": "boolean", "default": True},
                "exclude_403": {"type": "boolean", "default": True},
                "min_score": {"type": "integer", "default": 0},
                "limit": {"type": "integer", "default": 12},
            },
        },
    },
    {
        "name": "get_top_abuz",
        "description": "Return the Top-for-Abuz 2.0 S/A-tier leaderboard (highest live Abuz Score 0-100, zero 403/WAF blocks) overall or by category.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "category": {
                    "type": "string",
                    "default": "all",
                    "description": "all | llm | keyless | anthropic | parsing | media | compute | grants | hf_spaces | tg_bots",
                },
                "limit": {"type": "integer", "default": 15},
            },
        },
    },
    {
        "name": "live_validate_api",
        "description": "Run live Truth Validator v2 against any website or OpenAI-compatible API URL right now: checks HTTP 200 vs 403 WAF, latency, /v1/models catalog count, parked domain traps, and QQ/Linux.do-only NewAPI locks, returning an honest Abuz Score (0-100).",
        "inputSchema": {
            "type": "object",
            "properties": {"url": {"type": "string", "description": "Website or API base URL to verify live"}},
            "required": ["url"],
        },
    },
    {
        "name": "generate_router_config",
        "description": "Generate ready-to-paste gateway configuration for iishkoRouter, Claude Code, OpenCode, Codex CLI, OmniRoute, or 9Router using the highest-scored live free providers.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "target": {"type": "string", "default": "iishkorouter", "description": "iishkorouter | claude_code | opencode | codex | omniroute | 9router"},
                "stack": {"type": "string", "default": "coding", "description": "coding | keyless | abuz | anthropic"},
                "provider_ids": {"type": "array", "items": {"type": "string"}, "description": "Optional explicit provider IDs"},
                "port": {"type": "integer", "default": 20128},
            },
        },
    },
    {
        "name": "list_hf_spaces",
        "description": "List verified live RUNNING zero-auth HuggingFace ZeroGPU Spaces (FLUX.2, Wan 2.2, Kokoro TTS, Whisper, DeepSeek-OCR, Hunyuan3D, Qwen3) with copy-paste gradio_client Python code.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "task": {"type": "string", "description": "Task keyword (e.g. 'image', 'video', 'tts', 'ocr', '3d', 'music')"},
                "limit": {"type": "integer", "default": 12},
            },
        },
    },
    {
        "name": "get_provider_details",
        "description": "Get full audited details, exact free quotas, endpoints, and copy-paste curl / Python / Claude Code snippets for any provider ID or name.",
        "inputSchema": {
            "type": "object",
            "properties": {"provider_id": {"type": "string", "description": "Provider id or name (e.g. 'groq', 'openrouter', 'vireonix', 'keenable')"}},
            "required": ["provider_id"],
        },
    },
    {
        "name": "build_starter_pack",
        "description": "Build a concrete 5-minute registration & iishkoRouter key-setup pack for a user's role (vibecoder, agent_builder, uncensored, media_studio, zero_signup) with exact signup URLs, free quotas, CLI key-add commands, and ready .env/Claude Code commands.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "role": {"type": "string", "default": "vibecoder", "description": "vibecoder | agent_builder | uncensored | media_studio | zero_signup"},
                "port": {"type": "integer", "default": 20128},
            },
        },
    },
]


def tool_build_starter_pack(args: dict[str, Any]) -> dict[str, Any]:
    router_dir = ROOT / "iishkorouter"
    if str(router_dir) not in sys.path:
        sys.path.insert(0, str(router_dir))
    from features import build_starter_pack as _build_pack

    data = _load_data()
    pmap = {p["id"]: p for p in (data["presets"] or {}).get("providers", []) if p.get("id")}
    return _build_pack(str(args.get("role") or "vibecoder"), pmap, {}, port=int(args.get("port") or 20128))


_TOOL_HANDLERS = {
    "recommend_stack": tool_recommend_stack,
    "find_abuz": tool_find_abuz,
    "get_top_abuz": tool_get_top_abuz,
    "live_validate_api": tool_live_validate_api,
    "generate_router_config": tool_generate_router_config,
    "list_hf_spaces": tool_list_hf_spaces,
    "get_provider_details": tool_get_provider_details,
    "build_starter_pack": tool_build_starter_pack,
}


def dispatch_catalog_tool(name: str, args: dict[str, Any]) -> dict[str, Any] | None:
    fn = _TOOL_HANDLERS.get(name)
    if not fn:
        return None
    return fn(args or {})


def handle_standalone_rpc(body: dict[str, Any]) -> dict[str, Any] | None:
    rpc_id = body.get("id")
    method = body.get("method", "")
    params = body.get("params") or {}

    if method == "notifications/initialized":
        return None
    if method == "ping":
        return {"jsonrpc": "2.0", "id": rpc_id, "result": {}}
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": rpc_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "serverInfo": {"name": "iishko-abuz-mcp", "version": "2.0.0"},
                "capabilities": {"tools": {}},
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": rpc_id, "result": {"tools": CATALOG_MCP_TOOLS}}
    if method == "tools/call":
        tname = str(params.get("name") or "")
        targs = params.get("arguments") or {}
        out = dispatch_catalog_tool(tname, targs)
        if out is None:
            return {"jsonrpc": "2.0", "id": rpc_id, "error": {"code": -32601, "message": f"Unknown tool: {tname}"}}
        return {
            "jsonrpc": "2.0",
            "id": rpc_id,
            "result": {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False, indent=2)}]},
        }
    return {"jsonrpc": "2.0", "id": rpc_id, "error": {"code": -32601, "message": f"Unsupported method: {method}"}}


def run_stdio() -> None:
    """Standard newline-delimited JSON-RPC 2.0 MCP stdio server."""
    for line in sys.stdin:
        raw = line.strip()
        if not raw:
            continue
        try:
            body = json.loads(raw)
        except Exception as exc:
            resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {exc}"}}
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
            continue
        resp = handle_standalone_rpc(body)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()


def run_http(host: str, port: int) -> None:
    class _Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:
            return

        def do_GET(self) -> None:
            if self.path in ("/", "/health"):
                data = _load_data()
                payload = json.dumps(
                    {"ok": True, "service": "iishko-abuz-mcp", "version": "2.0.0", "providers": len(data["providers"]), "tools": [t["name"] for t in CATALOG_MCP_TOOLS]},
                    ensure_ascii=False,
                ).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(payload)
                return
            self.send_response(404)
            self.end_headers()

        def do_POST(self) -> None:
            if self.path != "/mcp":
                self.send_response(404)
                self.end_headers()
                return
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length)
            try:
                body = json.loads(raw.decode("utf-8"))
                resp = handle_standalone_rpc(body) or {"jsonrpc": "2.0", "id": body.get("id"), "result": {}}
            except Exception as exc:
                resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}}
            out = json.dumps(resp, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(out)

    srv = ThreadingHTTPServer((host, port), _Handler)
    print(f"iishko-abuz-mcp v2.0 live on http://{host}:{port}/mcp (7 tools, {len(_load_data()['providers']):,} APIs)", file=sys.stderr)
    srv.serve_forever()


def main() -> None:
    ap = argparse.ArgumentParser(description="iishko MCP Server — Free AI Stack Recommender & Live Validator")
    ap.add_argument("--http", action="store_true", help="Run Streamable HTTP server instead of stdio")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=20129)
    args = ap.parse_args()
    if args.http:
        run_http(args.host, args.port)
    else:
        run_stdio()


if __name__ == "__main__":
    main()
