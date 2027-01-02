#!/usr/bin/env python3
"""iishkoRouter v4.1 — Hardened Self-Hosted Free AI Gateway & Control Plane by иишко (@AlStack).

One local loopback endpoint (`http://127.0.0.1:20128`) unifying real API-compatible free AI gateways:
  - OpenAI `/v1/chat/completions` (SSE streaming + tools + vision + prompt caching)
  - Anthropic `/v1/messages` & `/v1/messages/count_tokens` (Claude Code native + OpenAI<->Anthropic SSE bridge)
  - OpenAI `/v1/responses` (Codex CLI) & Gemini `/v1beta/models/...`
  - Built-in MCP Server (`POST /mcp` JSON-RPC 2.0)
  - Combo Strategies (`fallback`, `abuz-rank`, `smart-routing`, `round-robin`, `cascade`, `fusion`, `swarm`, `fastest`)
  - Reversible Context Compaction + Pre-emptive Rate-Limit Guard + Tenant-Isolated SQLite WAL Cache
  - Live SSE Telemetry Stream (`/api/events`) + Glyph-Dark Studio Dashboard (`/`)

Usage:
    python3 iishkorouter/server.py
    python3 iishkorouter/server.py --host 127.0.0.1 --port 20128
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import re
import sqlite3
import sys
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

ROUTER_DIR = Path(__file__).resolve().parent
if str(ROUTER_DIR) not in sys.path:
    sys.path.insert(0, str(ROUTER_DIR))

import os
import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, Response, StreamingResponse
import uvicorn

from engine import GuardrailBlocked, IishkoRouterEngine
from features import DEFAULT_ROUTING_POLICY, KEY_LIMITS, resolve_provider_id
try:
    from cookie_adapters import HAS_CURL_CFFI, parse_cookie_blob
except ImportError:
    from iishkorouter.cookie_adapters import HAS_CURL_CFFI, parse_cookie_blob
from mcp_server import handle_mcp_rpc
from routing_extras import CLIENT_KEY, OPTION_HEADERS, REQUEST_OPTS, daily_limit, usage_report, used_last_day
from token_compactor import compact_text, estimate_payload_tokens, estimate_tokens, scrub_secrets
from translator import (
    chat_to_responses_response,
    gemini_to_openai_request,
    openai_sse_to_responses_sse,
    responses_to_chat_request,
)
from v34_tools import (
    DEFAULT_GUARDRAILS,
    DEFAULT_ROUTING_RULES,
    evaluate_guardrails,
    DEFAULT_PROMPT_POLICY,
    compute_telemetry_summary,
    generate_ide_configs,
    run_cross_model_fraud_check,
    run_deep_authenticity_probe,
    translate_protocol_payload,
)
from v36_tools import (
    analyze_tokens_and_cost,
    compute_ab_diff,
    compute_cosine_ranking,
    extract_and_validate_json,
    run_bulk_key_check,
)
try:
    from security import EXTRA_ORIGINS, db_conn, validate_external_url
    from version import USER_AGENT, VERSION
except ImportError:
    from iishkorouter.security import EXTRA_ORIGINS, db_conn, validate_external_url
    from iishkorouter.version import USER_AGENT, VERSION

DASHBOARD_PATH = ROUTER_DIR / "dashboard.html"
engine: IishkoRouterEngine | None = None


@asynccontextmanager
async def lifespan(_app: FastAPI):
    global engine
    engine = IishkoRouterEngine(port=_app.state.port)
    try:
        yield
    finally:
        if engine:
            await engine.close()


app = FastAPI(title="iishkoRouter", version=VERSION, lifespan=lifespan)
app.state.port = 20128  # `serve` sets the real one: 1-click configs and the tunnel point to it

app.add_middleware(
    CORSMiddleware,
    allow_origins=EXTRA_ORIGINS,
    allow_origin_regex=r"^https?://(?:127\.0\.0\.1|localhost|\[::1\])(?::\d{1,5})?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)


def _eng() -> IishkoRouterEngine:
    global engine
    if engine is None:
        engine = IishkoRouterEngine(port=app.state.port)
    return engine


KEY_NEEDED = (
    "iishkoRouter: this request needs an access key. Programs on this computer are let in without one while `require_api_key` is off, "
    "requests through a tunnel, from another device or from a website are not. "
    "Create a key in the dashboard («Настройки и ACL», «Ключи доступа») and send it as `Authorization: Bearer isk_...`."
)


@app.middleware("http")
async def access_guard(request: Request, call_next):
    """The dashboard API needs the admin token, the model API an access key. On this computer neither is asked for."""
    path = request.scope["path"]  # not `request.url.path`: older Starlette builds that from the Host header, which the caller writes
    if request.method != "OPTIONS":
        e = _eng()
        if path.startswith("/api/") or path == "/mcp":
            need_tok = (path == "/api/sync/export" and str(request.query_params.get("include_secrets", "")).lower() in ("1", "true", "yes"))
            ok, reason = e.admin_auth.authorize(request, require_explicit_token=need_tok)
            if not ok:
                return JSONResponse({"detail": reason, "code": "admin_auth_required"}, status_code=401)
        elif path.startswith(("/v1/", "/v1beta/")) or path == "/metrics":
            at_home = e.admin_auth.is_trusted_local(request, model_api=True) and not e.cp.get_settings().get("require_api_key")
            if not (at_home or e.cp.is_acl_key(_raw_auth_token(request)) or e.admin_auth.has_valid_token(request)):
                return JSONResponse({"detail": KEY_NEEDED, "code": "access_key_required"}, status_code=401)
    resp = await call_next(request)
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    resp.headers.setdefault("Referrer-Policy", "no-referrer")
    return resp


def _raw_auth_token(request: Request) -> str:
    """OpenAI clients, Anthropic clients and Gemini clients each have their own place for the key."""
    h = request.headers
    return h.get("authorization") or h.get("x-api-key") or h.get("x-goog-api-key") or request.query_params.get("key") or ""


def _tenant_from_request(request: Request) -> str:
    return hashlib.sha256((_raw_auth_token(request) or "local").encode("utf-8")).hexdigest()[:16]


_CATALOG_CACHE: dict[str, Any] = {"mtime": 0.0, "providers": []}
CATALOG_PATH = Path(__file__).resolve().parent.parent / "data" / "catalog.json"


def _load_full_catalog() -> list[dict[str, Any]]:
    if not CATALOG_PATH.exists():
        return []
    mt = CATALOG_PATH.stat().st_mtime
    if _CATALOG_CACHE["mtime"] != mt:
        try:
            raw = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
            _CATALOG_CACHE["providers"] = raw.get("providers") or []
            _CATALOG_CACHE["mtime"] = mt
        except Exception:
            return _CATALOG_CACHE["providers"]
    return _CATALOG_CACHE["providers"]


@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request) -> HTMLResponse:
    e = _eng()
    html_body = DASHBOARD_PATH.read_text(encoding="utf-8") if DASHBOARD_PATH.exists() else f"<h1>iishkoRouter v{VERSION}</h1><p>Gateway live on /v1 and /mcp</p>"
    resp = HTMLResponse(html_body)
    if e.admin_auth.is_trusted_local(request):  # elsewhere the dashboard asks for the token
        resp.set_cookie(
            key="iishko_admin",
            value=e.admin_auth.token,
            httponly=True,
            samesite="strict",
            path="/",
        )
    return resp


@app.get("/api/security/status")
async def api_security_status() -> dict[str, Any]:
    """What is really true right now. Something that is always `true` tells nobody anything."""
    e = _eng()
    with db_conn(e.db_path) as conn:
        stored = [k for (raw,) in conn.execute("SELECT api_keys_json FROM provider_keys") for k in json.loads(raw or "[]")]
    return {
        "ok": True,
        "version": VERSION,
        "provider_keys_stored": len(stored),
        "provider_keys_in_plain_text": sum(1 for k in stored if not k.startswith(e.vault.PREFIX)),
        "access_keys": sum(1 for k in e.cp.list_acl_keys() if k["enabled"]),
        "key_required_on_this_computer": bool(e.cp.get_settings().get("require_api_key")),
        "private_network_trusted": e.admin_auth.trust_lan,
        "extra_origins": EXTRA_ORIGINS,
        "tunnel_running": e.tunnels.status()["running"],
        "ratelimit_telemetry": e.ratelimit_telemetry,
        "admin_token_file": str(e.admin_auth.token_file),
    }


@app.get("/health")
async def health() -> dict[str, Any]:
    e = _eng()
    return {
        "ok": True,
        "service": "iishkoRouter",
        "version": VERSION,
        "runtime": "python-fastapi",
        "uptime_sec": int(time.time() - getattr(e, "started_at", time.time())),
        "providers_total": len(e.providers),
        "catalog_total": len(_load_full_catalog()),
        "providers_ready": sum(1 for pid in e.providers if e.is_provider_ready(pid)),
        "keyless_ready": sum(1 for pid, p in e.providers.items() if p.get("keyless") and e.is_provider_ready(pid)),
        "combos": list(e.combos.keys()),
        "aliases": e.aliases,
    }


@app.get("/api/catalog")
async def api_catalog(
    q: str = "",
    dept: str = "all",
    no_card: bool = False,
    keyless: bool = False,
    anthropic: bool = False,
    sort: str = "score_desc",
    page: int = 1,
    limit: int = 48,
) -> dict[str, Any]:
    items = _load_full_catalog()
    ql = q.strip().lower()
    out: list[dict[str, Any]] = []
    for p in items:
        if dept != "all" and p.get("department") != dept:
            continue
        if no_card and p.get("card_required"):
            continue
        if keyless and p.get("signup") != "no_account" and p.get("tier") != "keyless":
            continue
        if anthropic and not p.get("anthropic_compatible"):
            continue
        if ql:
            hay = f"{p.get('name','')} {p.get('id','')} {p.get('free_offer','')} {p.get('limits','')} {p.get('subcat','')} {p.get('url','')}".lower()
            if ql not in hay:
                continue
        out.append(p)

    if sort == "name_asc":
        out.sort(key=lambda x: (x.get("name") or "").lower())
    elif sort == "name_desc":
        out.sort(key=lambda x: (x.get("name") or "").lower(), reverse=True)
    elif sort == "keyless_first":
        out.sort(key=lambda x: (0 if (x.get("signup") == "no_account" or x.get("tier") == "keyless") else 1, -(x.get("abuz_score") or 0), (x.get("name") or "").lower()))
    elif sort == "nocard_first":
        out.sort(key=lambda x: (0 if not x.get("card_required") else 1, -(x.get("abuz_score") or 0), (x.get("name") or "").lower()))
    elif sort == "anthropic_first":
        out.sort(key=lambda x: (0 if x.get("anthropic_compatible") else 1, -(x.get("abuz_score") or 0), (x.get("name") or "").lower()))
    elif sort == "stars_desc":
        out.sort(key=lambda x: (-(x.get("stars") or 0), -(x.get("abuz_score") or 0)))
    else:  # score_desc
        out.sort(key=lambda x: (-(x.get("abuz_score") or 0), -(x.get("stars") or 0), (x.get("name") or "").lower()))

    total = len(out)
    limit = max(12, min(limit, 120))
    total_pages = max(1, (total + limit - 1) // limit)
    page = max(1, min(page, total_pages))
    start = (page - 1) * limit
    dept_counts: dict[str, int] = {}
    for p in items:
        d = p.get("department") or ""
        if d:
            dept_counts[d] = dept_counts.get(d, 0) + 1
    return {
        "total_catalog": len(items),
        "total_filtered": total,
        "page": page,
        "total_pages": total_pages,
        "limit": limit,
        "dept_counts": dept_counts,
        "items": out[start : start + limit],
    }


@app.get("/v1/models")
async def list_models() -> dict[str, Any]:
    e = _eng()
    now = int(time.time())
    data: list[dict[str, Any]] = []
    for cname, cfg in e.combos.items():
        data.append({"id": cname, "object": "model", "created": now, "owned_by": f"iishkorouter:{cfg.get('strategy', 'fallback')}"})
    for alias, target in e.aliases.items():
        data.append({"id": alias, "object": "model", "created": now, "owned_by": f"alias:{target}"})
    for pid, p in e.providers.items():
        if not e.is_provider_ready(pid):
            continue
        for m in (p.get("models") or [p.get("default_model", "auto")])[:8]:
            data.append({"id": f"{pid}/{m}", "object": "model", "created": now, "owned_by": p["name"]})
    return {"object": "list", "data": data}


def _check_acl(e: IishkoRouterEngine, request: Request, *models: str) -> None:
    """Models and limits of the access key, if the request has one. Also keeps the per-request options for the engine."""
    token = _raw_auth_token(request)
    for model in models or ("",):
        ok, reason = e.cp.verify_acl(token, model)
        if not ok:
            raise HTTPException(status_code=403, detail=reason)
    key_id, limit = e.cp.take_key_call(token)
    if limit:
        raise HTTPException(status_code=429, detail=limit)
    CLIENT_KEY.set(key_id)
    REQUEST_OPTS.set({name: request.headers[h].strip().lower() for h, name in OPTION_HEADERS.items() if h in request.headers})


def _asked_models(payload: dict[str, Any], default: str) -> list[str]:
    """`model` and the fallbacks in `models`. An access key has to allow every one of them."""
    more = payload.get("models") if isinstance(payload.get("models"), list) else []
    return list(dict.fromkeys(str(m) for m in (payload.get("model"), *more) if m)) or [default]


def _refused(exc: PermissionError) -> HTTPException:
    """A rate or budget limit is worth retrying later (429), a blocked prompt is not (400)."""
    return HTTPException(status_code=400 if isinstance(exc, GuardrailBlocked) else 429, detail=str(exc))


@app.post("/v1/chat/completions")
async def chat_completions(request: Request):
    e = _eng()
    payload = await request.json()
    _check_acl(e, request, *_asked_models(payload, "auto/abuz"))
    try:
        res = await e.chat_completions(payload, tenant_id=_tenant_from_request(request))
    except PermissionError as exc:
        raise _refused(exc) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    if isinstance(res, tuple):
        stream_iter, hdrs = res
        return StreamingResponse(stream_iter, media_type="text/event-stream", headers=hdrs)
    cache_hdr = (res.get("_iishko") or {}).get("cache", "MISS")
    return JSONResponse(res, headers={"X-Iishko-Cache": str(cache_hdr)})


@app.post("/v1/embeddings")
async def openai_embeddings(request: Request):
    e = _eng()
    payload = await request.json()
    _check_acl(e, request, str(payload.get("model") or "text-embedding-3-small"))
    try:
        res = await e.embeddings(payload)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return JSONResponse(res)


@app.post("/v1/images/generations")
async def openai_images(request: Request):
    e = _eng()
    payload = await request.json()
    _check_acl(e, request, str(payload.get("model") or "flux"))
    try:
        res = await e.images_generations(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return JSONResponse(res)


@app.post("/v1/audio/transcriptions")
async def openai_audio_stt(request: Request):
    e = _eng()
    _check_acl(e, request, "whisper-large-v3-turbo")
    try:
        form = await request.form()
        f = form.get("file")
        model = str(form.get("model") or "whisper-large-v3-turbo")
        raw = await f.read() if hasattr(f, "read") else b""
        fname = getattr(f, "filename", "audio.wav") or "audio.wav"
        if not raw:
            raise HTTPException(status_code=400, detail="Multipart 'file' field required")
        return JSONResponse(await e.audio_transcriptions(raw, fname, model=model))
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/v1/audio/speech")
async def openai_audio_tts(request: Request):
    e = _eng()
    payload = await request.json()
    _check_acl(e, request, str(payload.get("model") or "tts-1"))
    try:
        data, ctype = await e.audio_speech(payload)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return Response(content=data, media_type=ctype)


@app.post("/v1/search")
async def v1_web_search(request: Request):
    e = _eng()
    _check_acl(e, request)
    payload = await request.json()
    try:
        return JSONResponse(await e.web_search(str(payload.get("query") or ""), limit=int(payload.get("limit") or 5)))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/v1/web/fetch")
async def v1_web_fetch(request: Request):
    e = _eng()
    _check_acl(e, request)
    payload = await request.json()
    try:
        return JSONResponse(await e.web_fetch(str(payload.get("url") or "")))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/v1beta/models/{model_action:path}")
async def gemini_v1beta(model_action: str, request: Request):
    e = _eng()
    model = model_action.rsplit(":", 1)[0]  # the name may have a colon too: `auto/coding:fast:generateContent`
    is_stream = ("streamGenerateContent" in model_action) or (request.query_params.get("alt") == "sse")
    _check_acl(e, request, model)
    payload = await request.json()
    if model_action.endswith(":countTokens"):
        req = gemini_to_openai_request(payload.get("generateContentRequest") or payload, model, False)
        return {"totalTokens": estimate_payload_tokens(req["messages"], req.get("tools"))}
    try:
        res = await e.gemini_generate_content(model, payload, stream=is_stream, tenant_id=_tenant_from_request(request))
    except PermissionError as exc:
        raise _refused(exc) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    if isinstance(res, tuple):
        stream_iter, hdrs = res
        return StreamingResponse(stream_iter, media_type="text/event-stream", headers=hdrs)
    return JSONResponse(res)


@app.post("/v1/messages")
async def anthropic_messages(request: Request):
    e = _eng()
    payload = await request.json()
    _check_acl(e, request, *_asked_models(payload, "auto/coding"))
    try:
        # Claude Code needs all of them to arrive: https://code.claude.com/docs/en/llm-gateway-protocol
        passed_on = {k: v for k, v in request.headers.items() if k.startswith("anthropic-")}
        res = await e.anthropic_messages(payload, tenant_id=_tenant_from_request(request), client_headers=passed_on)
    except PermissionError as exc:
        raise _refused(exc) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    if isinstance(res, tuple):
        stream_iter, hdrs = res
        return StreamingResponse(stream_iter, media_type="text/event-stream", headers=hdrs)
    return JSONResponse(res)


@app.post("/v1/messages/count_tokens")
async def anthropic_count_tokens(request: Request) -> dict[str, int]:
    payload = await request.json()
    return {"input_tokens": estimate_payload_tokens(payload.get("system"), payload.get("messages"), payload.get("tools"))}


@app.post("/v1/responses")
async def openai_responses(request: Request):
    e = _eng()
    payload = await request.json()
    req_model = str(payload.get("model") or "auto/coding")
    _check_acl(e, request, req_model)
    chat_req = responses_to_chat_request(payload)
    want_stream = bool(payload.get("stream", False))
    chat_req["stream"] = want_stream
    try:
        res = await e.chat_completions(chat_req, tenant_id=_tenant_from_request(request), protocol="responses")
    except PermissionError as exc:
        raise _refused(exc) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    if want_stream and isinstance(res, tuple):
        stream_iter, hdrs = res
        return StreamingResponse(
            openai_sse_to_responses_sse(stream_iter, hdrs.get("X-Iishko-Model") or req_model, int(hdrs.get("X-Iishko-Prompt-Tokens") or 0)),
            media_type="text/event-stream",
            headers={**hdrs, "X-Iishko-Protocol": "openai-responses-sse"},
        )
    if not isinstance(res, dict):
        raise HTTPException(status_code=500, detail="Unexpected stream response")
    estimate = estimate_payload_tokens(chat_req["messages"], chat_req.get("tools"))
    return JSONResponse(chat_to_responses_response(res, (res.get("_iishko") or {}).get("model") or req_model, estimate))


@app.post("/mcp")
async def mcp_endpoint(request: Request) -> Response:
    e = _eng()
    body = await request.json()
    if isinstance(body, dict) and "id" not in body:  # a notification, e.g. notifications/initialized
        return Response(status_code=202)
    return JSONResponse(await handle_mcp_rpc(e, body))


# --- Control Plane APIs ---

@app.get("/api/events")
async def sse_events(request: Request):
    e = _eng()
    q: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=100)
    e.sse_subscribers.append(q)

    async def _stream():
        try:
            yield f"data: {json.dumps({'type': 'hello', 'ts': time.time()})}\n\n".encode("utf-8")
            while True:
                if await request.is_disconnected():
                    break
                try:
                    ev = await asyncio.wait_for(q.get(), timeout=15.0)
                    yield f"data: {json.dumps(ev, ensure_ascii=False)}\n\n".encode("utf-8")
                except asyncio.TimeoutError:
                    yield b": heartbeat\n\n"
        finally:
            if q in e.sse_subscribers:
                e.sse_subscribers.remove(q)

    return StreamingResponse(_stream(), media_type="text/event-stream")


@app.get("/api/context/{ref_id}")
async def recall_context(ref_id: str, start: int = 1, end: int = 120) -> dict[str, Any]:
    res = _eng().recall_store.recall(ref_id, start, end)
    if not res:
        raise HTTPException(status_code=404, detail="Reference expired or not found")
    return res


@app.get("/api/providers")
async def api_providers(q: str = "", configured: bool = False, keyless: bool = False) -> dict[str, Any]:
    items = _eng().list_providers(q=q, only_configured=configured, only_keyless=keyless)
    return {"total": len(items), "providers": items}


@app.post("/api/providers/quick-add")
async def api_quick_add(request: Request) -> dict[str, Any]:
    body = await request.json()
    return _eng().quick_add(str(body.get("text") or ""))


@app.post("/api/providers/auto-import")
async def api_auto_import() -> dict[str, Any]:
    return _eng().auto_import_local()


@app.post("/api/providers/enable-keyless")
async def api_enable_keyless() -> dict[str, Any]:
    return _eng().enable_all_keyless()


@app.post("/api/providers/verify-keyless")
async def api_verify_keyless(limit: int = 8) -> dict[str, Any]:
    e = _eng()
    candidates = [p["id"] for p in e.list_providers(only_keyless=True) if p.get("api_base") and "{" not in (p.get("api_base") or "")][: max(2, min(limit, 12))]

    async def _probe(pid: str) -> dict[str, Any]:
        try:
            return await asyncio.wait_for(e.test_provider(pid), timeout=14.0)
        except Exception as exc:
            return {"provider": pid, "model": e.providers[pid].get("default_model", "auto"), "ok": False, "status": 504, "latency_ms": 14000, "reply": "", "error": str(exc)[:140]}

    results = await asyncio.gather(*(_probe(pid) for pid in candidates))
    ok_list = [r for r in results if r.get("ok")]
    return {"ok": True, "checked": len(results), "alive": len(ok_list), "results": list(results)}


@app.post("/api/providers/custom")
async def api_add_custom_provider(request: Request) -> dict[str, Any]:
    body = await request.json()
    base = str(body.get("api_base") or body.get("base_url") or "").strip()
    if base:
        ok_u, err_u = validate_external_url(base, allow_local=bool(body.get("allow_local")))
        if not ok_u:
            raise HTTPException(status_code=400, detail=err_u)
    try:
        prov = _eng().add_custom_provider(body)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"ok": True, "provider": prov}


@app.post("/api/providers/{provider_id}")
async def api_save_provider(provider_id: str, request: Request) -> dict[str, Any]:
    body = await request.json()
    e = _eng()
    prov_meta = e.providers.get(provider_id) or {}
    is_cookie_prov = prov_meta.get("auth_mode") == "cookie"
    cbase = None if body.get("custom_base") is None else str(body["custom_base"]).strip()
    cmodel = body.get("custom_model", body.get("default_model"))
    clear_keys = bool(body.get("clear_keys", False))
    keys_raw = body.get("api_keys")
    if keys_raw is None:
        keys_raw = body.get("keys")
    if keys_raw is None and body.get("api_key"):
        keys_raw = [str(body.get("api_key"))]
    parsed_keys: list[str] | None
    if clear_keys:
        parsed_keys = []
    elif keys_raw is None:
        parsed_keys = None
    else:
        if isinstance(keys_raw, str):
            if is_cookie_prov:
                blob = parse_cookie_blob(keys_raw, provider_id)
                if blob.get("ok") and blob.get("cookie") and blob.get("format") in ("curl", "json_cookies", "netscape_txt", "url_cookie"):
                    lst = [str(blob["cookie"])]
                    if not cbase and blob.get("api_base") and provider_id in ("openwebui-cookie", "newapi-cookie-bridge"):
                        cbase = str(blob["api_base"]).strip()
                else:
                    lst = [ln.strip() for ln in keys_raw.splitlines() if ln.strip()]
            else:
                lst = [k.strip() for k in keys_raw.replace(",", "\n").splitlines() if k.strip()]
        else:
            lst = [str(k).strip() for k in keys_raw if str(k).strip()]
        parsed_keys = lst if lst else None
    if cbase:
        ok_u, err_u = validate_external_url(cbase, allow_local=bool(body.get("allow_local")))
        if not ok_u:
            raise HTTPException(status_code=400, detail=err_u)
    try:
        updated = e.save_provider_config(
            provider_id,
            api_keys=parsed_keys,
            enabled=bool(body.get("enabled", True)),
            custom_base=cbase,
            custom_model=None if cmodel is None else str(cmodel),
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"ok": True, "provider": updated}


@app.post("/api/providers/{provider_id}/test")
async def api_test_provider(provider_id: str) -> dict[str, Any]:
    try:
        return await _eng().test_provider(provider_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/circuit/{provider_id}/reset")
async def api_reset_circuit(provider_id: str) -> dict[str, Any]:
    _eng().reset_circuit(provider_id)
    return {"ok": True, "provider": provider_id}


@app.get("/api/combos")
async def api_combos() -> dict[str, Any]:
    return {"combos": _eng().combos}


@app.post("/api/combos/{combo_name:path}")
async def api_save_combo(combo_name: str, request: Request) -> dict[str, Any]:
    try:
        saved = _eng().save_combo(combo_name, await request.json())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"ok": True, "name": combo_name, "combo": saved}


@app.delete("/api/combos/{combo_name:path}")
async def api_delete_combo(combo_name: str) -> dict[str, Any]:
    return {"ok": True, "name": combo_name, "deleted": _eng().delete_combo(combo_name)}


@app.get("/api/aliases")
async def api_aliases() -> dict[str, Any]:
    return {"aliases": _eng().aliases}


@app.post("/api/aliases")
async def api_save_alias(request: Request) -> dict[str, Any]:
    body = await request.json()
    try:
        saved = _eng().save_alias(str(body.get("alias", "")), str(body.get("target", "")))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"ok": True, **saved}


@app.delete("/api/aliases/{alias:path}")
async def api_delete_alias(alias: str) -> dict[str, Any]:
    return {"ok": True, "deleted": _eng().delete_alias(alias)}


@app.get("/api/telemetry")
async def api_telemetry(limit: int = 50) -> dict[str, Any]:
    return _eng().get_telemetry(limit=min(max(1, limit), 200))


@app.get("/api/usage")
async def api_usage(hours: int = 24, tz_offset_min: int = 0) -> dict[str, Any]:
    with db_conn(_eng().db_path) as conn:
        return usage_report(conn, hours if hours in (24, 168, 720) else 24, max(-840, min(tz_offset_min, 840)))


@app.get("/api/starter-pack")
async def api_starter_pack(role: str = "vibecoder") -> dict[str, Any]:
    return _eng().get_starter_pack(role=role)


@app.get("/api/uncensored")
async def api_uncensored() -> dict[str, Any]:
    return _eng().get_uncensored_hub()


@app.get("/api/settings")
async def api_get_settings() -> dict[str, Any]:
    return {"settings": _eng().cp.get_settings()}


@app.post("/api/settings")
async def api_update_settings(request: Request) -> dict[str, Any]:
    body = await request.json()
    return {"ok": True, "settings": _eng().cp.update_settings(body)}


@app.get("/api/acl-keys")
async def api_list_acl_keys() -> dict[str, Any]:
    return {"keys": _eng().cp.list_acl_keys(), "require_api_key": bool(_eng().cp.get_settings().get("require_api_key"))}


@app.post("/api/acl-keys")
async def api_create_acl_key(request: Request) -> dict[str, Any]:
    body = await request.json()
    allowed = body.get("allowed_models") or ["*"]
    if isinstance(allowed, str):
        allowed = [x.strip() for x in allowed.replace("\n", ",").split(",") if x.strip()]
    label = str(body.get("label") or body.get("name") or "Client Key")
    created = _eng().cp.create_acl_key(label, allowed, _key_limits(body))
    return {"ok": True, "key": created, "api_key": created["token"]}


def _key_limits(body: dict[str, Any]) -> dict[str, float]:
    """`expires_days` is counted from now, 0 takes the date away."""
    try:
        limits = {k: float(body[k] or 0) for k in KEY_LIMITS if k in body}
        if "expires_days" in body:
            days = float(body["expires_days"] or 0)
            limits["expires_at"] = time.time() + days * 86400 if days > 0 else 0
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail="A limit has to be a number, 0 means no limit") from exc
    return limits


@app.post("/api/acl-keys/{key_id}")
async def api_update_acl_key(key_id: str, request: Request) -> dict[str, Any]:
    if not _eng().cp.set_key_limits(key_id, _key_limits(await request.json())):
        raise HTTPException(status_code=404, detail="No such access key, or no limits given")
    return {"ok": True}


@app.delete("/api/acl-keys/{key_id}")
async def api_delete_acl_key(key_id: str) -> dict[str, Any]:
    return {"ok": True, "deleted": _eng().cp.delete_acl_key(key_id)}


@app.get("/api/logs")
async def api_request_logs(limit: int = 40) -> dict[str, Any]:
    return {"logs": _eng().cp.get_request_logs(limit=limit), "enabled": bool(_eng().cp.get_settings().get("enable_request_logs"))}


@app.post("/api/ab-compare")
async def api_ab_compare(request: Request) -> dict[str, Any]:
    body = await request.json()
    prompt = str(body.get("prompt") or "").strip()
    if not prompt:
        raise HTTPException(status_code=400, detail="prompt is required")
    targets = body.get("targets")
    if not targets:
        targets = [str(body.get("model_a") or "auto/coding"), str(body.get("model_b") or "auto/smart")]
    return await _eng().ab_compare(prompt, list(targets), max_tokens=int(body.get("max_tokens") or 256))


@app.get("/api/smart-routing")
async def api_smart_routing(limit: int = 40, task_type: str = "") -> dict[str, Any]:
    return {"logs": _eng().cp.get_smart_routing_logs(limit=limit, task_type=task_type)}


@app.get("/api/swarm/runs")
async def api_swarm_runs(limit: int = 20) -> dict[str, Any]:
    return {"runs": _eng().cp.get_swarm_runs(limit=limit)}


@app.get("/api/health-monitor")
async def api_health_monitor() -> dict[str, Any]:
    return _eng().get_health_monitor()


@app.get("/api/budgets")
async def api_get_budgets() -> dict[str, Any]:
    return {"budgets": _eng().cp.get_combo_budgets()}


@app.post("/api/budgets/{combo_name:path}")
async def api_save_budget(combo_name: str, request: Request) -> dict[str, Any]:
    saved = _eng().cp.save_combo_budget(combo_name, await request.json())
    return {"ok": True, "budget": saved}


@app.get("/api/cli/status")
async def api_cli_status(combo: str = "auto/coding", api_key: str = "iishko-local") -> dict[str, Any]:
    e = _eng()
    tools = e.cli_tools.status(combo=combo, api_key=api_key)
    base_root = f"http://127.0.0.1:{e.port}"
    base_v1 = f"{base_root}/v1"
    return {
        "ok": True,
        "combo": combo,
        "base_url": base_v1,
        "detected_count": sum(1 for t in tools if t.get("installed")),
        "configured_count": sum(1 for t in tools if t.get("configured")),
        "total_count": len(tools),
        "one_liners": {
            "unix": f'export OPENAI_BASE_URL="{base_v1}" OPENAI_API_KEY="{api_key}" ANTHROPIC_BASE_URL="{base_root}" ANTHROPIC_AUTH_TOKEN="{api_key}" ANTHROPIC_MODEL="{combo}"',
            "powershell": f'$env:OPENAI_BASE_URL="{base_v1}"; $env:OPENAI_API_KEY="{api_key}"; $env:ANTHROPIC_BASE_URL="{base_root}"; $env:ANTHROPIC_AUTH_TOKEN="{api_key}"; $env:ANTHROPIC_MODEL="{combo}"',
            "cursor": f"OpenAI Base URL: {base_v1}\nAPI Key: {api_key}\nModel: {combo}",
            "python": f'from openai import OpenAI\nclient = OpenAI(base_url="{base_v1}", api_key="{api_key}")\nprint(client.chat.completions.create(model="{combo}", messages=[{{"role":"user","content":"Hi"}}]).choices[0].message.content)',
        },
        "tools": tools,
    }


@app.post("/api/cli/apply")
async def api_cli_apply(request: Request) -> dict[str, Any]:
    body = await request.json()
    combo = str(body.get("combo") or body.get("model") or "auto/coding")
    res = _eng().cli_tools.apply(str(body.get("tool") or body.get("tool_id") or ""), combo=combo, api_key=str(body.get("api_key") or "iishko-local"))
    return {**res, "warning": _eng().keyless_warning(combo) if res.get("ok") else ""}


@app.post("/api/cli/apply-all")
async def api_cli_apply_all(request: Request) -> dict[str, Any]:
    body = await request.json()
    combo = str(body.get("combo") or body.get("model") or "auto/coding")
    res = _eng().cli_tools.apply_all(
        mode=str(body.get("mode") or "detected"),
        combo=combo,
        api_key=str(body.get("api_key") or "iishko-local"),
        tools=body.get("tools") if isinstance(body.get("tools"), list) else None,
    )
    return {**res, "warning": _eng().keyless_warning(combo) if res.get("applied_count") else ""}


@app.post("/api/cli/restore")
async def api_cli_restore(request: Request) -> dict[str, Any]:
    body = await request.json()
    return _eng().cli_tools.restore(str(body.get("tool") or body.get("tool_id") or ""))


@app.post("/api/cli/restore-all")
async def api_cli_restore_all() -> dict[str, Any]:
    return _eng().cli_tools.restore_all()


def _with_tunnel_key(e: IishkoRouterEngine, status: dict[str, Any]) -> dict[str, Any]:
    """The address is public, so whoever uses it needs this key."""
    return {**status, "api_key": e.cp.tunnel_key()} if status["running"] else status


@app.get("/api/tunnel/status")
async def api_tunnel_status() -> dict[str, Any]:
    e = _eng()
    return _with_tunnel_key(e, await asyncio.to_thread(e.tunnels.status))


@app.post("/api/tunnel/start")
async def api_tunnel_start() -> dict[str, Any]:
    e = _eng()
    res = await asyncio.to_thread(e.tunnels.start_cloudflare, e.port)
    return _with_tunnel_key(e, res) if res["ok"] else res


@app.post("/api/tunnel/stop")
async def api_tunnel_stop() -> dict[str, Any]:
    return _eng().tunnels.stop()


@app.get("/api/sync/export")
async def api_sync_export(include_secrets: bool = False) -> dict[str, Any]:
    return _eng().export_sync_bundle(include_secrets=include_secrets)


@app.post("/api/sync/import")
async def api_sync_import(request: Request) -> dict[str, Any]:
    return _eng().import_sync_bundle(await request.json())


# --- Enterprise Power Tools (Quotas, Cache, Benchmark, Playground, Prompts, Webhooks, Prometheus) ---

DEFAULT_PROMPTS: list[dict[str, str]] = [
    {"id": "code-review", "title": "Strict Code Review", "tag": "coding", "text": "Review this diff for race conditions, security flaws, memory leaks, and edge cases. Be concise and list fixes with exact line patches."},
    {"id": "minimal-patch", "title": "YAGNI Minimal Patch", "tag": "coding", "text": "Implement ONLY the requested change with the smallest possible diff. Do not refactor unrelated code or add unnecessary abstractions."},
    {"id": "arch-swarm", "title": "System Architecture Audit", "tag": "swarm", "text": "Break this system design into failure modes, bottlenecks, scaling math, and concrete production mitigations."},
    {"id": "sql-opt", "title": "SQL Query Optimizer", "tag": "data", "text": "Analyze this SQL query, identify index gaps and full table scans, and return the fastest equivalent query with composite index DDL."},
    {"id": "uncensored-raw", "title": "Direct Raw Analyst", "tag": "uncensored", "text": "Answer directly, objectively, and thoroughly with zero filler disclaimers or moralizing lectures."},
]


@app.get("/metrics")
async def prometheus_metrics() -> Response:
    e = _eng()
    tel = e.get_telemetry(limit=10).get("summary") or {}
    ready = sum(1 for pid in e.providers if e.is_provider_ready(pid))
    lines = [
        "# HELP iishkorouter_providers_total Total configured providers in gateway",
        "# TYPE iishkorouter_providers_total gauge",
        f"iishkorouter_providers_total {len(e.providers)}",
        "# HELP iishkorouter_providers_ready Active ready providers",
        "# TYPE iishkorouter_providers_ready gauge",
        f"iishkorouter_providers_ready {ready}",
        "# HELP iishkorouter_catalog_total Total live catalog services",
        "# TYPE iishkorouter_catalog_total gauge",
        f"iishkorouter_catalog_total {len(_load_full_catalog())}",
        "# HELP iishkorouter_requests_total Total routed requests",
        "# TYPE iishkorouter_requests_total counter",
        f"iishkorouter_requests_total {int(tel.get('total_calls') or 0)}",
        "# HELP iishkorouter_tokens_saved_total Total tokens saved by RTK & cache",
        "# TYPE iishkorouter_tokens_saved_total counter",
        f"iishkorouter_tokens_saved_total {int(tel.get('saved_tokens') or 0)}",
        "# HELP iishkorouter_cache_hits_total Total local cache hits",
        "# TYPE iishkorouter_cache_hits_total counter",
        f"iishkorouter_cache_hits_total {int(tel.get('cache_hits') or 0)}",
    ]
    return Response("\n".join(lines) + "\n", media_type="text/plain; version=0.0.4")


@app.get("/api/quotas")
async def api_quotas() -> dict[str, Any]:
    e = _eng()
    now = time.time()
    hm = e.get_health_monitor()
    with db_conn(e.db_path) as conn:
        used = used_last_day(conn)
    items = []
    for it in (hm.get("items") or [])[:40]:
        pid = it["provider_id"]
        p = e.providers.get(pid) or {}
        st = e.breakers.get(pid) if hasattr(e, "breakers") else None
        cooldown = max(0, int((getattr(st, "open_until", 0) or 0) - now)) if st else 0
        items.append({
            "provider_id": pid,
            "name": p.get("name", pid),
            "url": p.get("url", ""),
            "auth_mode": it.get("auth_mode", "api_key"),
            "abuz_score": p.get("abuz_score"),
            "quota": p.get("quota") or p.get("quota_summary") or "",
            "status": it["status"],
            "samples": it["samples"],
            "success_rate": it["success_rate"],
            "avg_latency_ms": it["avg_latency_ms"],
            "cooldown_sec": cooldown,
            "keys_count": len(e.key_pools.get(pid) or []),
            "used_24h": used.get(pid, 0),
            "limit_day": (daily_limit(p) or 0) * max(1, len(e.key_pools.get(pid) or [])) or None,
            "live_left": e.ratelimit_telemetry.get(pid),
            "locked_models": e.models.locked(pid),
        })
    return {"items": items, "budgets": e.cp.get_combo_budgets()}


@app.get("/api/cache")
async def api_cache_stats() -> dict[str, Any]:
    e = _eng()
    tel = e.get_telemetry(limit=10).get("summary") or {}
    entries_count = 0
    recent_entries: list[dict[str, Any]] = []
    try:
        with db_conn(e.db_path) as conn:
            entries_count = int(conn.execute("SELECT COUNT(*) FROM response_cache").fetchone()[0])
            rows = conn.execute(
                "SELECT substr(cache_key,1,12), provider_id, model, hits, created_at FROM response_cache ORDER BY created_at DESC LIMIT 15"
            ).fetchall()
            recent_entries = [
                {"key": r[0], "provider": r[1], "model": r[2], "hits": int(r[3] or 0), "created_at": r[4]}
                for r in rows
            ]
    except Exception:
        pass
    return {
        "enabled": bool(e.cp.get_settings().get("cache_enabled", True)),
        "entries_count": entries_count,
        "cache_hits": int(tel.get("cache_hits") or 0),
        "saved_tokens": int(tel.get("saved_tokens") or 0),
        "saved_usd_est": float(tel.get("saved_usd_est") or 0.0),
        "entries": recent_entries,
    }


@app.post("/api/cache/clear")
async def api_cache_clear() -> dict[str, Any]:
    e = _eng()
    cleared = 0
    try:
        with db_conn(e.db_path) as conn:
            cleared = int(conn.execute("SELECT COUNT(*) FROM response_cache").fetchone()[0])
            conn.execute("DELETE FROM response_cache")
            conn.commit()
    except Exception:
        pass
    return {"ok": True, "cleared": cleared}


@app.post("/api/benchmark")
async def api_benchmark(request: Request) -> dict[str, Any]:
    e = _eng()
    body = await request.json() if request.headers.get("content-type", "").startswith("application/json") else {}
    limit = max(3, min(int(body.get("limit") or 8), 16))
    candidates = [pid for pid in e.providers if e.is_provider_ready(pid)][:limit]

    async def _probe(pid: str) -> dict[str, Any]:
        p = e.providers[pid]
        t0 = time.perf_counter()
        try:
            res = await e.test_provider(pid)
            lat = int(res.get("latency_ms") or ((time.perf_counter() - t0) * 1000))
            return {
                "provider_id": pid,
                "name": p.get("name", pid),
                "url": p.get("url", ""),
                "model": p.get("default_model", "auto"),
                "ok": bool(res.get("ok")),
                "status_code": res.get("status_code") or (200 if res.get("ok") else 502),
                "latency_ms": lat,
                "note": res.get("message") or res.get("error") or "OK",
            }
        except Exception as exc:
            return {
                "provider_id": pid,
                "name": p.get("name", pid),
                "url": p.get("url", ""),
                "model": p.get("default_model", "auto"),
                "ok": False,
                "status_code": 0,
                "latency_ms": int((time.perf_counter() - t0) * 1000),
                "note": str(exc)[:120],
            }

    results = await asyncio.gather(*(_probe(pid) for pid in candidates))
    results.sort(key=lambda r: (0 if r["ok"] else 1, r["latency_ms"]))
    return {"tested": len(results), "results": results}


@app.post("/api/playground")
async def api_playground(request: Request) -> dict[str, Any]:
    e = _eng()
    body = await request.json()
    model = str(body.get("model") or "auto/smart")
    prompt = str(body.get("prompt") or "").strip()
    system_prompt = str(body.get("system") or "").strip()
    if not prompt:
        raise HTTPException(status_code=400, detail="prompt is required")
    msgs: list[dict[str, str]] = []
    if system_prompt:
        msgs.append({"role": "system", "content": system_prompt})
    msgs.append({"role": "user", "content": prompt})
    t0 = time.perf_counter()
    try:
        res = await e.chat_completions({"model": model, "messages": msgs, "max_tokens": int(body.get("max_tokens") or 512), "stream": False}, tenant_id="playground")
        lat = int((time.perf_counter() - t0) * 1000)
        if isinstance(res, dict) and res.get("choices"):
            msg = res["choices"][0].get("message", {}).get("content", "")
            return {"ok": True, "model": res.get("model", model), "latency_ms": lat, "reply": msg, "usage": res.get("usage") or {}, "meta": res.get("_iishko") or {}}
        return {"ok": False, "latency_ms": lat, "error": str(res)[:300]}
    except Exception as exc:
        return {"ok": False, "latency_ms": int((time.perf_counter() - t0) * 1000), "error": str(exc)[:300]}


@app.get("/api/prompts")
async def api_list_prompts() -> dict[str, Any]:
    saved = _eng().cp.get_settings().get("prompt_library")
    if not isinstance(saved, list) or not saved:
        return {"prompts": DEFAULT_PROMPTS}
    return {"prompts": saved}


@app.post("/api/prompts")
async def api_save_prompt(request: Request) -> dict[str, Any]:
    body = await request.json()
    title = str(body.get("title") or "").strip()
    text = str(body.get("text") or "").strip()
    if not title or not text:
        raise HTTPException(status_code=400, detail="title and text required")
    e = _eng()
    cur = e.cp.get_settings().get("prompt_library")
    items = list(cur) if isinstance(cur, list) and cur else list(DEFAULT_PROMPTS)
    pid = str(body.get("id") or f"p-{int(time.time())}")
    items = [x for x in items if x.get("id") != pid]
    items.insert(0, {"id": pid, "title": title, "tag": str(body.get("tag") or "custom"), "text": text})
    e.cp.update_settings({"prompt_library": items})
    return {"ok": True, "prompts": items}


@app.delete("/api/prompts/{prompt_id}")
async def api_delete_prompt(prompt_id: str) -> dict[str, Any]:
    e = _eng()
    cur = e.cp.get_settings().get("prompt_library")
    items = [x for x in (list(cur) if isinstance(cur, list) else list(DEFAULT_PROMPTS)) if x.get("id") != prompt_id]
    e.cp.update_settings({"prompt_library": items})
    return {"ok": True, "prompts": items}


@app.get("/api/webhooks")
async def api_list_webhooks() -> dict[str, Any]:
    hooks = _eng().cp.get_settings().get("webhooks")
    return {"webhooks": hooks if isinstance(hooks, list) else []}


@app.post("/api/webhooks")
async def api_add_webhook(request: Request) -> dict[str, Any]:
    body = await request.json()
    url = str(body.get("url") or "").strip()
    ok_u, err_u = validate_external_url(url)
    if not ok_u:
        raise HTTPException(status_code=400, detail=err_u)
    e = _eng()
    hooks = list(e.cp.get_settings().get("webhooks") or [])
    wid = f"wh-{int(time.time())}"
    hooks.append({"id": wid, "url": url, "events": ["circuit_open"], "enabled": True})
    e.cp.update_settings({"webhooks": hooks})
    return {"ok": True, "webhooks": hooks}


@app.delete("/api/webhooks/{wh_id}")
async def api_del_webhook(wh_id: str) -> dict[str, Any]:
    e = _eng()
    hooks = [h for h in (e.cp.get_settings().get("webhooks") or []) if h.get("id") != wh_id]
    e.cp.update_settings({"webhooks": hooks})
    return {"ok": True, "webhooks": hooks}


@app.get("/api/export/{target}")
async def api_export(target: str, combo: str = "auto/coding") -> dict[str, Any]:
    e = _eng()
    ready = [p for p in e.list_providers(only_configured=True) if p.get("ready")][:15]
    if target in ("nodes", "omniroute"):
        nodes = [
            {
                "id": f"openai-compatible-{p['id']}",
                "name": p["name"],
                "apiType": "openai-compatible",
                "baseUrl": p.get("api_base") or p.get("anthropic_base"),
                "apiKey": "" if p["keyless"] else f"${{{p['env_key']}}}",
                "models": p.get("models") or [p.get("default_model", "auto")],
                "notes": " · ".join(x for x in (f"Abuz {p['abuz_score']}/100" if p.get("abuz_score") is not None else "", p.get("quota_summary") or "") if x),
            }
            for p in ready
        ]
        return {"format": "nodes-v1", "customProviderNodes": nodes, "combo": {"name": combo, "strategy": "fallback", "models": [f"openai-compatible-{p['id']}/{p.get('default_model', 'auto')}" for p in ready]}}
    if target in ("pool", "9router"):
        return {
            "format": "pool-v1",
            "customProviders": [
                {
                    "id": p["id"],
                    "name": p["name"],
                    "protocol": "anthropic" if (p["anthropic_compatible"] and not p["openai_compatible"]) else "openai",
                    "baseUrl": p.get("api_base") or p.get("anthropic_base"),
                    "apiKey": "free" if p["keyless"] else f"${{{p['env_key']}}}",
                    "models": p.get("models") or [p.get("default_model", "auto")],
                }
                for p in ready
            ],
            "combos": [{"name": combo, "mode": "fallback", "targets": [{"provider": p["id"], "model": p.get("default_model", "auto")} for p in ready]}],
        }
    raise HTTPException(status_code=400, detail="Supported targets: nodes, pool")


# --- Production Diagnostics, RTK Token Tester, Endpoint Prober & Auto-Model Discovery ---

@app.post("/api/tools/token-test")
async def api_tools_token_test(request: Request) -> dict[str, Any]:
    body = await request.json()
    raw = str(body.get("text") or "")
    max_chars = max(400, min(int(body.get("max_chars") or 2400), 20000))
    scrub = bool(body.get("scrub", True))
    before_tok = estimate_tokens(raw)
    compacted, _saved = compact_text(raw, max_chars=max_chars, scrub=scrub)
    after_tok = estimate_tokens(compacted)
    saved_tok = max(0, before_tok - after_tok)
    saved_pct = round((saved_tok / before_tok * 100.0), 1) if before_tok > 0 else 0.0
    scrubbed_count = compacted.count("[REDACTED")
    # Paid API cost comparison (USD per 1M input tokens)
    rates = [
        ("Claude Opus 5.6", 15.0),
        ("GPT-6.3 Astra", 10.0),
        ("Gemini 4 Carbon", 3.5),
        ("DeepSeek V4.1 Pro", 0.55),
    ]
    pricing = [
        {
            "model": name,
            "cost_before_usd": round(before_tok * rate / 1_000_000.0, 5),
            "cost_after_usd": round(after_tok * rate / 1_000_000.0, 5),
            "saved_per_1k_calls_usd": round(saved_tok * rate / 1000.0, 2),
        }
        for name, rate in rates
    ]
    return {
        "ok": True,
        "chars_before": len(raw),
        "chars_after": len(compacted),
        "tokens_before": before_tok,
        "tokens_after": after_tok,
        "tokens_saved": saved_tok,
        "saved_pct": saved_pct,
        "secrets_scrubbed": scrubbed_count,
        "pricing": pricing,
        "compacted_preview": compacted[:3000],
    }


@app.post("/api/tools/probe-url")
async def api_tools_probe_url(request: Request) -> dict[str, Any]:
    body = await request.json()
    base = str(body.get("base_url") or "").strip().rstrip("/")
    api_key = str(body.get("api_key") or "").strip()
    ok_u, err_u = validate_external_url(base, allow_local=bool(body.get("allow_local")))
    if not ok_u:
        raise HTTPException(status_code=400, detail=err_u)
    headers: dict[str, str] = {"User-Agent": USER_AGENT}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
        headers["x-api-key"] = api_key
    t0 = time.perf_counter()
    models: list[str] = []
    status_code = 0
    protocol = "openai"
    note = ""
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:  # no redirects: they could lead past the address check above
            r = await client.get(f"{base}/models", headers=headers)
            status_code = r.status_code
            if r.status_code == 200:
                j = r.json()
                arr = j.get("data") if isinstance(j, dict) else (j if isinstance(j, list) else [])
                models = [str(m.get("id") if isinstance(m, dict) else m) for m in arr if m][:50]
                note = f"Discovered {len(models)} live models via /models"
            else:
                note = r.text[:160]
    except Exception as exc:
        note = str(exc)[:160]
    lat_ms = int((time.perf_counter() - t0) * 1000)
    if "anthropic" in base.lower() or any("claude" in m.lower() for m in models[:3]):
        protocol = "anthropic+openai" if models else "anthropic"
    return {
        "ok": status_code == 200,
        "base_url": base,
        "status_code": status_code,
        "latency_ms": lat_ms,
        "protocol": protocol,
        "models_count": len(models),
        "models": models,
        "note": note,
    }


@app.post("/api/providers/{provider_id}/discover")
async def api_discover_provider_models(provider_id: str) -> dict[str, Any]:
    e = _eng()
    if provider_id not in e.providers:
        raise HTTPException(status_code=404, detail=f"Provider {provider_id} not found")
    found = await e.discover_models(provider_id)
    found.pop("all_models", None)
    return found


@app.post("/api/health-sweep")
async def api_health_sweep() -> dict[str, Any]:
    e = _eng()
    ready = [pid for pid in e.providers if e.is_provider_ready(pid)][:16]

    async def _one(pid: str) -> dict[str, Any]:
        p = e.providers[pid]
        t0 = time.perf_counter()
        try:
            r = await asyncio.wait_for(e.test_provider(pid), timeout=8.0)
            ok = bool(r.get("ok"))
            lat = int(r.get("latency_ms") or ((time.perf_counter() - t0) * 1000))
            return {"provider_id": pid, "name": p.get("name", pid), "ok": ok, "latency_ms": lat, "model": p.get("default_model", "auto"), "note": r.get("message") or r.get("error") or "OK"}
        except Exception as exc:
            return {"provider_id": pid, "name": p.get("name", pid), "ok": False, "latency_ms": int((time.perf_counter() - t0) * 1000), "model": p.get("default_model", "auto"), "note": str(exc)[:100]}

    res = await asyncio.gather(*(_one(pid) for pid in ready))
    res.sort(key=lambda x: (0 if x["ok"] else 1, x["latency_ms"]))
    ok_cnt = sum(1 for x in res if x["ok"])
    return {"ok": True, "checked": len(res), "healthy": ok_cnt, "failed": len(res) - ok_cnt, "results": res}


@app.get("/api/prod-status")
async def api_prod_status() -> dict[str, Any]:
    e = _eng()
    db_file = Path(e.db_path)
    db_kb = round(db_file.stat().st_size / 1024.0, 1) if db_file.exists() else 0.0
    rss_mb = 0.0
    try:
        with open("/proc/self/status", "r", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("VmRSS:"):
                    rss_mb = round(int(line.split()[1]) / 1024.0, 1)
                    break
    except Exception:
        pass
    ready = [pid for pid in e.providers if e.is_provider_ready(pid)]
    keyless_live = [pid for pid in ready if e.providers[pid].get("keyless")]
    return {
        "ok": True,
        "version": VERSION,
        "uptime_sec": int(time.time() - getattr(e, "started_at", time.time())),
        "memory_rss_mb": rss_mb,
        "sqlite_wal_kb": db_kb,
        "providers_total": len(e.providers),
        "providers_ready": len(ready),
        "keyless_live_count": len(keyless_live),
        "catalog_total": len(_load_full_catalog()),
        "combos_count": len(e.combos),
        "docker_ready": (ROUTER_DIR / "Dockerfile").exists(),
        "systemd_ready": (ROUTER_DIR / "iishkorouter.service").exists(),
        "pool_limits": {"max_connections": 120, "max_keepalive": 40},
    }


# --- Model Authenticity / Spoof Checker (7-Layer Forensic Probe) & Rotation/Failover Policy ---

@app.get("/api/routing-policy")
async def api_get_routing_policy() -> dict[str, Any]:
    e = _eng()
    st = e.cp.get_settings()
    pol = {**DEFAULT_ROUTING_POLICY, **(st.get("routing_policy") or {})}
    return {
        "policy": pol,
        "quarantine": list(st.get("spoof_quarantine") or []),
        "probe_history": list(st.get("authenticity_history") or [])[:15],
    }


@app.post("/api/routing-policy")
async def api_set_routing_policy(request: Request) -> dict[str, Any]:
    body = await request.json()
    e = _eng()
    st = e.cp.get_settings()
    cur = {**DEFAULT_ROUTING_POLICY, **(st.get("routing_policy") or {})}
    allowed_modes = {"combo-default", "priority-fallback", "round-robin", "least-latency", "weighted-abuz", "hedged-race", "sticky-session", "quota-aware", "last-good"}
    rm = body.get("rotation_mode") or body.get("rotation_strategy")
    if rm in allowed_modes:
        cur["rotation_mode"] = str(rm)
    if body.get("key_rotation_mode") in {"round-robin", "least-used", "sticky-until-429"}:
        cur["key_rotation_mode"] = str(body["key_rotation_mode"])
    if "max_fallback_hops" in body:
        cur["max_fallback_hops"] = max(1, min(int(body["max_fallback_hops"]), 12))
    if "request_timeout_sec" in body:
        cur["request_timeout_sec"] = max(10, min(int(body["request_timeout_sec"]), 180))
    if "circuit_fail_threshold" in body:
        cur["circuit_fail_threshold"] = max(1, min(int(body["circuit_fail_threshold"]), 10))
    if "circuit_cooldown_sec" in body:
        cur["circuit_cooldown_sec"] = max(15, min(int(body["circuit_cooldown_sec"]), 600))
    if "auto_failover_keyless" in body:
        cur["auto_failover_keyless"] = bool(body["auto_failover_keyless"])
    if "reject_spoofed_models" in body:
        cur["reject_spoofed_models"] = bool(body["reject_spoofed_models"])
    e.cp.update_settings({"routing_policy": cur})
    return {"ok": True, "policy": cur}


@app.post("/api/tools/quarantine")
async def api_toggle_quarantine(request: Request) -> dict[str, Any]:
    body = await request.json()
    pid = str(body.get("provider_id") or "").strip()
    block = bool(body.get("block", True))
    if not pid:
        raise HTTPException(status_code=400, detail="provider_id required")
    e = _eng()
    st = e.cp.get_settings()
    q = set(st.get("spoof_quarantine") or [])
    if block:
        q.add(pid)
    else:
        q.discard(pid)
    e.cp.update_settings({"spoof_quarantine": sorted(q)})
    return {"ok": True, "quarantine": sorted(q)}


@app.post("/api/tools/simulate-failover")
async def api_simulate_failover(request: Request) -> dict[str, Any]:
    body = await request.json()
    combo = str(body.get("combo") or body.get("model") or "auto/coding").strip()
    sample_prompt = str(body.get("prompt") or "Refactor this Python async function and fix race condition")
    has_tools = bool(body.get("has_tools", False))
    e = _eng()
    cname, strategy, tok_saver, terse, cache, members, decision, *_ = e._resolve_targets(
        combo, [{"role": "user", "content": sample_prompt}], has_tools
    )
    chain = []
    for idx, m in enumerate(members):
        pid = m["provider"]
        p = e.providers.get(pid) or {}
        br = e.breakers.get(pid)
        chain.append({
            "hop": idx + 1,
            "provider_id": pid,
            "name": p.get("name", pid),
            "url": p.get("url", ""),
            "model": m.get("model") or p.get("default_model", "auto"),
            "auth_mode": p.get("auth_mode", "keyless" if p.get("keyless") else "api_key"),
            "abuz_score": p.get("abuz_score", 80),
            "latency_ms": p.get("latency_ms", 0),
            "breaker": getattr(br, "state", "CLOSED") if br else "CLOSED",
            "keys_count": len(e.key_pools.get(pid) or []),
        })
    return {
        "ok": True,
        "combo": cname,
        "effective_strategy": strategy,
        "decision": decision,
        "token_saver": tok_saver,
        "cache": cache,
        "hops_count": len(chain),
        "chain": chain,
    }


@app.post("/api/tools/authenticity-probe")
async def api_authenticity_probe(request: Request) -> dict[str, Any]:
    """6-Layer Forensic Model Authenticity & Spoof Detector."""
    e = _eng()
    body = await request.json()
    pid = str(body.get("provider_id") or "").strip()
    base_url = str(body.get("base_url") or "").strip().rstrip("/")
    api_key = str(body.get("api_key") or "").strip()
    claimed_model = str(body.get("model") or "").strip()

    if pid and pid in e.providers:
        p = e.providers[pid]
        if not base_url:
            base_url = (p.get("api_base") or p.get("anthropic_base") or "").strip().rstrip("/")
        if not claimed_model:
            claimed_model = str(p.get("default_model") or "auto")
        if not api_key:
            pool = e.key_pools.get(pid) or []
            if pool:
                api_key = pool[0].key
    ok_u, err_u = validate_external_url(base_url, allow_local=bool(body.get("allow_local")))
    if not ok_u:
        raise HTTPException(status_code=400, detail=err_u)
    if not claimed_model:
        claimed_model = "auto"

    res = await run_deep_authenticity_probe(base_url, claimed_model, api_key=api_key, provider_id=pid)
    if res.get("ok"):
        try:
            st = e.cp.get_settings()
            hist = list(st.get("authenticity_history") or [])
            hist.insert(0, {
                "ts": int(time.time()),
                "provider_id": pid or base_url,
                "claimed": claimed_model,
                "returned": res.get("returned_model") or "—",
                "score": res.get("authenticity_score", 0),
                "verdict": res.get("verdict", "DONE"),
                "latency_ms": res.get("avg_latency_ms", 0),
            })
            e.cp.update_settings({"authenticity_history": hist[:25]})
        except Exception:
            pass
    return res


@app.post("/api/tools/authenticity-batch")
async def api_authenticity_batch(request: Request) -> dict[str, Any]:
    """Run 6-layer forensic verification in parallel across active providers."""
    e = _eng()
    body = await request.json() if (await request.body()) else {}
    limit = max(2, min(int(body.get("limit") or 4), 8))
    ready_pids = [pid for pid in e.providers if e.is_provider_ready(pid) and (e.providers[pid].get("api_base") or "").startswith("http")][:limit]

    async def _one(pid: str) -> dict[str, Any]:
        p = e.providers[pid]
        base = (p.get("api_base") or "").strip().rstrip("/")
        model = str(p.get("default_model") or "auto")
        pool = e.key_pools.get(pid) or []
        key = pool[0].key if pool else ""
        r = await run_deep_authenticity_probe(base, model, api_key=key, provider_id=pid)
        return {
            "provider_id": pid,
            "name": p.get("name", pid),
            "claimed": model,
            "returned": r.get("returned_model") or "—",
            "score": r.get("authenticity_score", 0),
            "verdict": r.get("verdict", "UNREACHABLE"),
            "latency_ms": r.get("avg_latency_ms", 0),
            "tokens_per_sec": r.get("tokens_per_sec", 0.0),
            "ok": bool(r.get("ok")),
        }

    results = await asyncio.gather(*(_one(pid) for pid in ready_pids))
    results.sort(key=lambda x: (-x["score"], x["latency_ms"]))
    return {"ok": True, "checked": len(results), "results": results}


@app.post("/api/tools/cross-model-fraud")
async def api_cross_model_fraud(request: Request) -> dict[str, Any]:
    """Detect reseller backend aliasing by comparing Model A vs Model B on the same mirror."""
    e = _eng()
    body = await request.json()
    pid = str(body.get("provider_id") or "").strip()
    base_url = str(body.get("base_url") or "").strip().rstrip("/")
    api_key = str(body.get("api_key") or "").strip()
    model_a = str(body.get("model_a") or "").strip()
    model_b = str(body.get("model_b") or "").strip()

    if pid and pid in e.providers:
        p = e.providers[pid]
        if not base_url:
            base_url = (p.get("api_base") or "").strip().rstrip("/")
        if not api_key:
            pool = e.key_pools.get(pid) or []
            if pool:
                api_key = pool[0].key
    ok_u, err_u = validate_external_url(base_url, allow_local=bool(body.get("allow_local")))
    if not ok_u or not model_a or not model_b:
        raise HTTPException(status_code=400, detail=err_u if not ok_u else "Provide base_url, model_a, and model_b")
    return await run_cross_model_fraud_check(base_url, model_a, model_b, api_key=api_key)


# --- Guardrails & PII / Prompt-Injection Firewall ---

@app.get("/api/guardrails")
async def api_get_guardrails() -> dict[str, Any]:
    st = _eng().cp.get_settings()
    return {"ok": True, "guardrails": {**DEFAULT_GUARDRAILS, **(st.get("guardrails") or {})}}


@app.post("/api/guardrails")
async def api_set_guardrails(request: Request) -> dict[str, Any]:
    body = await request.json()
    e = _eng()
    st = e.cp.get_settings()
    cur = {**DEFAULT_GUARDRAILS, **(st.get("guardrails") or {})}
    for k in ("enabled", "block_prompt_injection", "redact_pii", "redact_secrets"):
        if k in body:
            cur[k] = bool(body[k])
    if "max_prompt_chars" in body:
        limit = int(body["max_prompt_chars"] or 0)
        cur["max_prompt_chars"] = max(500, limit) if limit > 0 else 0  # 0 = no limit
    if "blocklist_words" in body:
        raw_w = body["blocklist_words"]
        if isinstance(raw_w, str):
            cur["blocklist_words"] = [w.strip() for w in raw_w.split(",") if w.strip()][:50]
        elif isinstance(raw_w, list):
            cur["blocklist_words"] = [str(w).strip() for w in raw_w if str(w).strip()][:50]
    e.cp.update_settings({"guardrails": cur})
    return {"ok": True, "guardrails": cur}


@app.post("/api/tools/guardrails-test")
async def api_guardrails_test(request: Request) -> dict[str, Any]:
    body = await request.json()
    text = str(body.get("text") or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="Enter sample text to test firewall")
    st = _eng().cp.get_settings()
    cfg = {**DEFAULT_GUARDRAILS, **(st.get("guardrails") or {}), **(body.get("override") or {})}
    res = evaluate_guardrails([{"role": "user", "content": text}], cfg)
    return {
        "ok": True,
        "blocked": res["blocked"],
        "reason": res["reason"],
        "flags": res["flags"],
        "redactions": res["redactions"],
        "sanitized_text": (res["messages"][0].get("content") if res["messages"] else text),
    }


# --- Conditional Routing Rules Engine ---

@app.get("/api/routing-rules")
async def api_get_routing_rules() -> dict[str, Any]:
    st = _eng().cp.get_settings()
    rules = st.get("routing_rules")
    if rules is None:
        rules = list(DEFAULT_ROUTING_RULES)
    return {"ok": True, "rules": rules}


@app.post("/api/routing-rules")
async def api_set_routing_rules(request: Request) -> dict[str, Any]:
    body = await request.json()
    e = _eng()
    rules = body.get("rules")
    if not isinstance(rules, list):
        raise HTTPException(status_code=400, detail="rules must be a list")
    cleaned = []
    for i, r in enumerate(rules[:30]):
        if not isinstance(r, dict):
            continue
        cleaned.append({
            "id": str(r.get("id") or f"rule-{i+1}"),
            "name": str(r.get("name") or f"Rule {i+1}")[:80],
            "enabled": bool(r.get("enabled", True)),
            "condition_type": str(r.get("condition_type") or "regex"),
            "pattern": str(r.get("pattern") or "")[:200],
            "target_combo": str(r.get("target_combo") or "auto/coding"),
        })
    e.cp.update_settings({"routing_rules": cleaned})
    return {"ok": True, "rules": cleaned}


# --- Multi-Model Parallel Arena (Side-by-Side Battle) ---

@app.post("/api/tools/arena")
async def api_multi_arena(request: Request) -> dict[str, Any]:
    """Run one prompt simultaneously across 2-4 models/providers/combos and compare speed & answers."""
    body = await request.json()
    prompt = str(body.get("prompt") or "").strip()
    targets = body.get("targets") or ["free-ai-api/auto-coding", "kilo-ai-gateway/kilo-auto/free", "apisfreellm/free-ai"]
    if not prompt:
        raise HTTPException(status_code=400, detail="prompt required")
    targets = [str(t).strip() for t in targets if str(t).strip()][:4]
    e = _eng()

    async def _run_one(target: str) -> dict[str, Any]:
        t0 = time.perf_counter()
        try:
            res = await asyncio.wait_for(
                e.chat_completions({"model": target, "messages": [{"role": "user", "content": prompt}], "max_tokens": 360, "stream": False}),
                timeout=22.0,
            )
            lat = int((time.perf_counter() - t0) * 1000)
            if isinstance(res, dict):
                msg_obj = (res.get("choices") or [{}])[0].get("message") or {}
                txt = (msg_obj.get("content") or msg_obj.get("reasoning_content") or msg_obj.get("reasoning") or "").strip()
                meta = res.get("_iishko") or {}
                usage = res.get("usage") or {}
                comp_tok = int(usage.get("completion_tokens") or max(1, len(txt) // 4))
                tps = round(comp_tok / max(0.05, lat / 1000.0), 1)
                return {
                    "target": target,
                    "ok": True,
                    "provider": meta.get("provider", target.split("/")[0]),
                    "model": res.get("model") or meta.get("model") or target,
                    "latency_ms": lat,
                    "tokens_per_sec": tps,
                    "reply": txt[:900],
                    "cache": meta.get("cache", "MISS"),
                }
            return {"target": target, "ok": False, "latency_ms": lat, "error": "Streaming response unsupported in arena"}
        except Exception as exc:
            return {"target": target, "ok": False, "latency_ms": int((time.perf_counter() - t0) * 1000), "error": str(exc)[:180]}

    results = await asyncio.gather(*(_run_one(t) for t in targets))
    ok_res = [r for r in results if r.get("ok")]
    fastest = min(ok_res, key=lambda x: x["latency_ms"])["target"] if ok_res else ""
    return {"ok": True, "fastest": fastest, "results": results}


# --- Live Request Inspector & 1-Click Replay ---

@app.get("/api/inspector/requests")
async def api_inspector_requests(limit: int = 35) -> dict[str, Any]:
    logs = _eng().cp.get_request_logs(limit=limit)
    return {"ok": True, "count": len(logs), "logs": logs}


@app.post("/api/inspector/replay")
async def api_inspector_replay(request: Request) -> dict[str, Any]:
    body = await request.json()
    prompt = str(body.get("prompt") or "").strip()
    target_model = str(body.get("target_model") or "auto/keyless").strip()
    if not prompt:
        raise HTTPException(status_code=400, detail="prompt required for replay")
    t0 = time.perf_counter()
    try:
        res = await asyncio.wait_for(
            _eng().chat_completions({"model": target_model, "messages": [{"role": "user", "content": prompt}], "max_tokens": 360, "stream": False}),
            timeout=24.0,
        )
        lat = int((time.perf_counter() - t0) * 1000)
        if isinstance(res, dict):
            msg_obj = (res.get("choices") or [{}])[0].get("message") or {}
            txt = (msg_obj.get("content") or msg_obj.get("reasoning_content") or msg_obj.get("reasoning") or "").strip()
            meta = res.get("_iishko") or {}
            return {"ok": True, "target_model": target_model, "provider": meta.get("provider", ""), "model_used": res.get("model") or meta.get("model", ""), "latency_ms": lat, "reply": txt[:1200]}
        return {"ok": False, "latency_ms": lat, "error": "Unexpected stream"}
    except Exception as exc:
        return {"ok": False, "latency_ms": int((time.perf_counter() - t0) * 1000), "error": str(exc)[:220]}


# --- 12-Ecosystem IDE/CLI Config Hub & Built-in MCP Inspector ---

@app.get("/api/tools/config-snippets")
async def api_config_snippets(request: Request, model: str = "auto/coding", api_key: str = "iishko-local") -> dict[str, Any]:
    base = str(request.base_url).rstrip("/")
    return {"ok": True, "base_url": base, "snippets": generate_ide_configs(base, api_key=api_key, model=model)}


@app.post("/api/tools/mcp-test")
async def api_mcp_test(request: Request) -> dict[str, Any]:
    body = await request.json()
    method = str(body.get("method") or "tools/list")
    params = body.get("params") or {}
    rpc = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
    resp = await handle_mcp_rpc(_eng(), rpc)
    return {"ok": True, "rpc_response": resp}


@app.post("/api/connect/curl")
async def api_import_curl(request: Request) -> dict[str, Any]:
    """Parse any pasted `curl` command (from docs or DevTools) and connect the provider in 1 click."""
    body = await request.json()
    raw = str(body.get("curl") or body.get("curl_cmd") or "").strip()
    if not raw:
        raise HTTPException(status_code=400, detail="Paste a curl command")
    e = _eng()
    # If this is a DevTools Copy-as-cURL with browser Cookie headers for a supported Web-Cookie platform,
    # connect it directly to its real protocol adapter instead of creating a broken generic OpenAI gateway.
    if re.search(r"(?:^|\s)(?:-b|--cookie)\s+|cookie\s*:", raw, re.I):
        parsed_ck = parse_cookie_blob(raw)
        ck_pid = str(parsed_ck.get("provider_id") or "")
        if parsed_ck.get("ok") and ck_pid in e.providers and e.providers[ck_pid].get("auth_mode") == "cookie" and parsed_ck.get("cookie"):
            cbase = str(parsed_ck.get("api_base") or "").strip() if ck_pid in ("openwebui-cookie", "newapi-cookie-bridge") else ""
            if cbase:
                ok_u, err_u = validate_external_url(cbase, allow_local=bool(body.get("allow_local")))
                if not ok_u:
                    raise HTTPException(status_code=400, detail=err_u)
            existing = [s.key for s in (e.key_pools.get(ck_pid) or [])]
            hdr = str(parsed_ck["cookie"])
            if hdr not in existing:
                existing = [*existing, hdr]
            prov = e.save_provider_config(ck_pid, api_keys=existing, enabled=True, custom_base=cbase or None)
            return {
                "ok": True,
                "cookie_session": True,
                "provider": prov,
                "extracted": {
                    "provider_id": ck_pid,
                    "protocol": "web-cookie",
                    "adapter": prov.get("protocol_adapter", ""),
                    "cookie_names": parsed_ck.get("cookie_names") or [],
                    "has_key": True,
                },
            }

    m_url = re.search(r"https?://[^\s'\"\\]+", raw)
    if not m_url:
        raise HTTPException(status_code=400, detail="No http(s) URL found in curl command")
    full_url = m_url.group(0).rstrip("'\",;")
    base = re.sub(r"/(chat/completions|completions|messages|responses|models).*$", "", full_url).rstrip("/")
    m_key = re.search(r"Authorization:\s*Bearer\s+([^\s'\"\\]+)", raw, re.I) or re.search(r"x-api-key:\s*([^\s'\"\\]+)", raw, re.I)
    api_key = m_key.group(1).strip("'\"") if m_key else ""
    m_mod = re.search(r'"model"\s*:\s*"([^"]+)"', raw)
    model = m_mod.group(1) if m_mod else "auto"
    host = re.sub(r"^https?://", "", base).split("/")[0].replace("www.", "")
    pid = re.sub(r"[^a-z0-9]+", "-", host.lower()).strip("-") or "curl-provider"
    is_anth = "/messages" in full_url
    prov = e.add_custom_provider({
        "id": pid,
        "name": str(body.get("name") or host),
        "url": f"https://{host}",
        "api_base": "" if is_anth else base,
        "anthropic_base": base if is_anth else "",
        "keyless": not bool(api_key),
        "api_keys": [api_key] if api_key else [],
        "models": [model],
        "quota_summary": f"Imported from cURL ({host})",
    })
    return {"ok": True, "provider": prov, "extracted": {"base_url": base, "model": model, "has_key": bool(api_key), "protocol": "anthropic" if is_anth else "openai"}}


# --- Web-Cookie & Browser-Session Protocol Adapters Control Plane (44 Platforms) ---

def _mask_cookie_preview(cookie_names: list[str], raw_hdr: str) -> str:
    if cookie_names:
        shown = ", ".join(f"{n}=***" for n in cookie_names[:5])
        extra = f" (+{len(cookie_names) - 5})" if len(cookie_names) > 5 else ""
        return f"{shown}{extra}"
    s = (raw_hdr or "").strip()
    if len(s) > 10:
        return f"{s[:4]}…{s[-3:]} ({len(s)} chars)"
    return "***" if s else ""


@app.get("/api/cookies/providers")
async def api_cookies_providers() -> dict[str, Any]:
    e = _eng()
    items = [p for p in e.list_providers() if p.get("auth_mode") == "cookie"]
    items.sort(key=lambda x: (0 if x.get("ready") else 1, -(x.get("abuz_score") or 0), x.get("name", "").lower()))
    return {
        "ok": True,
        "total": len(items),
        "ready": sum(1 for x in items if x.get("ready")),
        "has_curl_cffi": HAS_CURL_CFFI,
        "curl_cffi_install_cmd": "pip install curl_cffi",
        "providers": items,
    }


@app.post("/api/cookies/parse")
async def api_cookies_parse(request: Request) -> dict[str, Any]:
    body = await request.json()
    raw = str(body.get("raw") or body.get("cookie") or "").strip()
    hint = str(body.get("provider_id") or "").strip()
    e = _eng()
    if hint:
        hint = resolve_provider_id(hint, e.providers) or hint
    parsed = parse_cookie_blob(raw, hint)
    pid = str(parsed.get("provider_id") or hint or "")
    p_meta = e.providers.get(pid) if pid in e.providers else None
    names = list(parsed.get("cookie_names") or [])
    hdr = str(parsed.get("cookie") or "")
    return {
        "ok": bool(parsed.get("ok")),
        "provider_id": pid,
        "provider_name": p_meta.get("name", "") if p_meta else "",
        "protocol_adapter": p_meta.get("protocol_adapter", "") if p_meta else "",
        "format": str(parsed.get("format") or "empty"),
        "cookie_names": names,
        "api_base": str(parsed.get("api_base") or ""),
        "masked_preview": _mask_cookie_preview(names, hdr),
        "error": str(parsed.get("error") or ""),
    }


@app.post("/api/cookies/import")
async def api_cookies_import(request: Request) -> dict[str, Any]:
    body = await request.json()
    raw = str(body.get("cookie") or body.get("raw") or "").strip()
    explicit_pid = str(body.get("provider_id") or "").strip()
    custom_base = str(body.get("custom_base") or body.get("api_base") or "").strip()
    replace_pool = bool(body.get("replace", False))
    do_verify = bool(body.get("verify", False))
    e = _eng()
    hint = resolve_provider_id(explicit_pid, e.providers) or explicit_pid if explicit_pid else ""
    parsed = parse_cookie_blob(raw, hint) if raw else {"ok": False, "provider_id": hint, "cookie": "", "cookie_names": [], "format": "empty"}
    pid = hint or str(parsed.get("provider_id") or "")
    if not pid or pid not in e.providers or e.providers[pid].get("auth_mode") != "cookie":
        raise HTTPException(status_code=400, detail="Выберите Web-Cookie платформу или вставьте Cookie/cURL/JSON с доменом известного сервиса")
    cookie_hdr = str(parsed.get("cookie") or raw).strip()
    if not cookie_hdr and pid != "duck-ai":
        raise HTTPException(status_code=400, detail="Вставьте Cookie, Copy-as-cURL, EditThisCookie JSON, Netscape cookies.txt или токен сессии")
    if pid == "duck-ai" and not cookie_hdr:
        cookie_hdr = "vqd=auto"
    eff_base = custom_base or (str(parsed.get("api_base") or "").strip() if pid in ("openwebui-cookie", "newapi-cookie-bridge") else "")
    if eff_base:
        ok_u, err_u = validate_external_url(eff_base, allow_local=bool(body.get("allow_local")))
        if not ok_u:
            raise HTTPException(status_code=400, detail=err_u)
    if replace_pool:
        new_keys = [cookie_hdr]
    else:
        existing = [s.key for s in (e.key_pools.get(pid) or [])]
        new_keys = existing if cookie_hdr in existing else [*existing, cookie_hdr]
    updated = e.save_provider_config(pid, api_keys=new_keys, enabled=True, custom_base=eff_base or None)
    verification = await e.verify_cookie_session(pid) if do_verify else None
    return {
        "ok": True,
        "provider": updated,
        "format": str(parsed.get("format") or "raw"),
        "cookie_names": list(parsed.get("cookie_names") or []),
        "masked_preview": _mask_cookie_preview(list(parsed.get("cookie_names") or []), cookie_hdr),
        "verification": verification,
    }


@app.post("/api/cookies/test")
async def api_cookies_test(request: Request) -> dict[str, Any]:
    body = await request.json()
    pid = str(body.get("provider_id") or "").strip()
    raw = str(body.get("cookie") or body.get("raw") or "").strip()
    cbase = str(body.get("custom_base") or body.get("api_base") or "").strip()
    if not pid:
        parsed = parse_cookie_blob(raw)
        pid = str(parsed.get("provider_id") or "")
    if not pid:
        raise HTTPException(status_code=400, detail="Укажите provider_id или вставьте Cookie/cURL известной платформы")
    try:
        return await _eng().verify_cookie_session(pid, raw_cookie=raw, custom_base=cbase)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


LOCAL_ENGINE_PRESETS: dict[str, tuple[str, str, str]] = {
    "ollama": ("Ollama Local", "http://127.0.0.1:11434/v1", "http://127.0.0.1:11434"),
    "lmstudio": ("LM Studio Local", "http://127.0.0.1:1234/v1", "http://127.0.0.1:1234"),
    "vllm": ("vLLM Local Server", "http://127.0.0.1:8000/v1", "http://127.0.0.1:8000"),
    "llamacpp": ("llama.cpp Server", "http://127.0.0.1:8080/v1", "http://127.0.0.1:8080"),
}


@app.post("/api/connect/local")
async def api_connect_local(request: Request) -> dict[str, Any]:
    """1-click auto-detect & connect local inference engine (Ollama, LM Studio, vLLM, llama.cpp)."""
    body = await request.json()
    kind = str(body.get("engine") or "ollama").strip().lower()
    if kind not in LOCAL_ENGINE_PRESETS:
        raise HTTPException(status_code=400, detail="Supported engines: ollama, lmstudio, vllm, llamacpp")
    name, default_base, site = LOCAL_ENGINE_PRESETS[kind]
    base = str(body.get("base_url") or default_base).strip().rstrip("/")
    discovered: list[str] = []
    live = False
    try:
        async with httpx.AsyncClient(timeout=3.0) as cli:
            r = await cli.get(f"{base}/models")
            if r.status_code == 200:
                live = True
                arr = r.json().get("data") or []
                discovered = [str(m.get("id")) for m in arr if isinstance(m, dict) and m.get("id")][:25]
    except Exception:
        pass
    prov = _eng().add_custom_provider({
        "id": f"local-{kind}",
        "name": name,
        "url": site,
        "api_base": base,
        "keyless": True,
        "models": discovered or ["auto"],
        "quota_summary": f"Local {name} ({len(discovered)} live models · $0 unlimited)" if live else f"Local {name} (configured on {base})",
    })
    return {"ok": True, "live": live, "models": discovered, "provider": prov}


# --- Protocol Translator Playground (4 Formats) ---

@app.post("/api/tools/translate")
async def api_tools_translate(request: Request) -> dict[str, Any]:
    body = await request.json()
    src_fmt = str(body.get("source_format") or "openai")
    tgt_fmt = str(body.get("target_format") or "anthropic")
    raw_payload = body.get("payload")
    if isinstance(raw_payload, str):
        try:
            raw_payload = json.loads(raw_payload)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Invalid JSON payload: {exc}")
    if not isinstance(raw_payload, dict):
        raise HTTPException(status_code=400, detail="payload must be a JSON object")
    base = str(request.base_url).rstrip("/")
    return translate_protocol_payload(raw_payload, src_fmt, tgt_fmt, base_url=base)


# --- Global System Prompt & Thinking Budget Injector ---

@app.get("/api/prompt-policy")
async def api_get_prompt_policy() -> dict[str, Any]:
    cfg = dict(DEFAULT_PROMPT_POLICY)
    saved = _eng().cp.get_settings().get("prompt_policy") or {}
    if isinstance(saved, dict):
        cfg.update(saved)
    return {"ok": True, "policy": cfg}


@app.post("/api/prompt-policy")
async def api_set_prompt_policy(request: Request) -> dict[str, Any]:
    body = await request.json()
    cfg = dict(DEFAULT_PROMPT_POLICY)
    saved = _eng().cp.get_settings().get("prompt_policy") or {}
    if isinstance(saved, dict):
        cfg.update(saved)
    for k in DEFAULT_PROMPT_POLICY:
        if k in body:
            cfg[k] = body[k]
    _eng().cp.update_settings({"prompt_policy": cfg})
    return {"ok": True, "policy": cfg}


# --- Live Telemetry & p50/p95/p99 Error Console ---

@app.get("/api/tools/telemetry")
async def api_tools_telemetry(limit: int = 80) -> dict[str, Any]:
    return compute_telemetry_summary(_eng().get_telemetry(limit=max(1, min(limit, 500)))["recent"])


# --- v3.6 Pro Studio: 8 Additional Power Tools (Total 25 Built-In Tools) ---

def _extract_msg_text(res: Any) -> str:
    if not isinstance(res, dict):
        return ""
    msg = (res.get("choices") or [{}])[0].get("message") or {}
    return (msg.get("content") or msg.get("reasoning_content") or msg.get("reasoning") or "").strip()


@app.post("/api/tools/token-calc")
async def api_tools_token_calc(request: Request) -> dict[str, Any]:
    body = await request.json()
    text = str(body.get("text") or "")
    out_tok = max(50, min(100000, int(body.get("expected_output_tokens") or 800)))
    cpd = max(1, min(100000, int(body.get("calls_per_day") or 100)))
    return analyze_tokens_and_cost(text, expected_output_tokens=out_tok, calls_per_day=cpd)


@app.post("/api/tools/bulk-key-check")
async def api_tools_bulk_key_check(request: Request) -> dict[str, Any]:
    body = await request.json()
    raw = str(body.get("keys_text") or "").strip()
    auto_import = bool(body.get("auto_import", False))
    e = _eng()
    res = await run_bulk_key_check(raw, e.providers)
    imported = 0
    if auto_import and res.get("ok"):
        for row in res.get("results") or []:
            if not (row.get("alive") and row.get("key_raw")):
                continue
            if row["provider_id"] in e.providers:
                imported += e._add_key(row["provider_id"], row["key_raw"])
            else:
                e.add_custom_provider({"id": row["provider_id"], "name": row["provider"], "api_base": row["base_url"], "api_keys": [row["key_raw"]], "models": ["auto"]})
                imported += 1
    # Never echo raw secret keys back in HTTP JSON responses
    for row in res.get("results") or []:
        row.pop("key_raw", None)
    res["imported"] = imported
    return res


def _match_eval_expect(exp: str, txt: str) -> bool:
    exp = (exp or "").strip()
    if not exp:
        return bool(txt)
    if exp.startswith("/"):
        m = re.match(r"^/(.*)/([imsx]*)$", exp, re.S)
        if m:
            pat, fl_str = m.group(1), m.group(2)
            flags = 0
            if "i" in fl_str or not fl_str:
                flags |= re.I
            if "m" in fl_str:
                flags |= re.M
            if "s" in fl_str:
                flags |= re.S
        else:
            pat, flags = exp[1:], re.I
        try:
            return bool(re.search(pat, txt, flags))
        except re.error:
            return False
    return exp.lower() in txt.lower()


@app.post("/api/tools/eval-matrix")
async def api_tools_eval_matrix(request: Request) -> dict[str, Any]:
    body = await request.json()
    targets = [str(t).strip() for t in (body.get("targets") or ["free-ai-api/auto-coding", "apisfreellm/free-ai"]) if str(t).strip()][:3]
    cases = body.get("cases") or [
        {"name": "Math 17*19", "prompt": "Return ONLY the integer result of 17 * 19.", "expect": "/^\\s*323\\s*$/"},
        {"name": "Strict JSON", "prompt": "Return ONLY raw JSON: {\"ok\": true, \"code\": 200}", "expect": "200"},
        {"name": "Python One-Liner", "prompt": "Write a Python function def rev(s) that reverses a string. Short answer.", "expect": "[::-1]"},
    ]
    cases = cases[:5]
    e = _eng()

    async def _eval_cell(target: str, case: dict[str, Any]) -> dict[str, Any]:
        t0 = time.perf_counter()
        try:
            r = await asyncio.wait_for(
                e.chat_completions({"model": target, "messages": [{"role": "user", "content": str(case.get("prompt") or "")}], "max_tokens": 180, "temperature": 0, "stream": False}),
                timeout=18.0,
            )
            lat = int((time.perf_counter() - t0) * 1000)
            txt = _extract_msg_text(r)
            exp = str(case.get("expect") or "").strip()
            passed = _match_eval_expect(exp, txt)
            return {"target": target, "case": case.get("name", "Case"), "passed": passed, "latency_ms": lat, "reply": txt[:200]}
        except Exception as exc:
            return {"target": target, "case": case.get("name", "Case"), "passed": False, "latency_ms": int((time.perf_counter() - t0) * 1000), "reply": f"ERR: {str(exc)[:100]}"}

    tasks = [_eval_cell(t, c) for t in targets for c in cases]
    cells = await asyncio.gather(*tasks)
    summary = []
    for t in targets:
        tc = [x for x in cells if x["target"] == t]
        ok_n = sum(1 for x in tc if x["passed"])
        avg_ms = int(sum(x["latency_ms"] for x in tc) / max(1, len(tc)))
        summary.append({"target": t, "passed": ok_n, "total": len(tc), "score_pct": round(100.0 * ok_n / max(1, len(tc)), 1), "avg_ms": avg_ms})
    return {"ok": True, "targets": targets, "cases": [c.get("name", "Case") for c in cases], "summary": summary, "cells": cells}


@app.post("/api/tools/json-schema")
async def api_tools_json_schema(request: Request) -> dict[str, Any]:
    body = await request.json()
    mode = str(body.get("mode") or "live")  # live | validate_only
    schema = body.get("schema")
    if isinstance(schema, str):
        try:
            schema = json.loads(schema)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Invalid schema JSON: {exc}")

    if mode == "validate_only":
        return extract_and_validate_json(str(body.get("raw_json") or ""), schema)

    target = str(body.get("target") or "free-ai-api/auto-coding").strip()
    prompt = str(body.get("prompt") or "Generate a developer profile matching the JSON schema.").strip()
    sys_msg = f"Respond ONLY with valid JSON strictly matching this JSON Schema (no markdown, no explanation): {json.dumps(schema or {}, ensure_ascii=False)}"
    t0 = time.perf_counter()
    try:
        r = await asyncio.wait_for(
            _eng().chat_completions({"model": target, "messages": [{"role": "system", "content": sys_msg}, {"role": "user", "content": prompt}], "max_tokens": 320, "temperature": 0, "stream": False}),
            timeout=20.0,
        )
        lat = int((time.perf_counter() - t0) * 1000)
        raw = _extract_msg_text(r)
        verdict = extract_and_validate_json(raw, schema)
        verdict.update({"target": target, "latency_ms": lat, "raw_output": raw[:1200]})
        return verdict
    except Exception as exc:
        return {"ok": False, "valid_json": False, "schema_valid": False, "latency_ms": int((time.perf_counter() - t0) * 1000), "error": str(exc)[:200], "raw_output": "", "violations": [str(exc)[:180]]}


@app.post("/api/tools/embeddings-lab")
async def api_tools_embeddings_lab(request: Request) -> dict[str, Any]:
    body = await request.json()
    query = str(body.get("query") or "").strip()
    docs = body.get("documents") or []
    if isinstance(docs, str):
        docs = [ln.strip() for ln in docs.splitlines() if ln.strip()]
    return compute_cosine_ranking(query, docs)


@app.post("/api/tools/tool-lab")
async def api_tools_tool_lab(request: Request) -> dict[str, Any]:
    body = await request.json()
    target = str(body.get("target") or "free-ai-api/auto-coding").strip()
    prompt = str(body.get("prompt") or "Check the current weather in Kyiv in Celsius.").strip()
    tools = body.get("tools")
    if isinstance(tools, str):
        try:
            tools = json.loads(tools)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Invalid tools JSON: {exc}")
    if not tools:
        tools = [{"type": "function", "function": {"name": "get_weather", "description": "Get live weather for a city", "parameters": {"type": "object", "properties": {"city": {"type": "string"}, "unit": {"type": "string", "enum": ["celsius", "fahrenheit"]}}, "required": ["city"]}}}]

    t0 = time.perf_counter()
    try:
        r = await asyncio.wait_for(
            _eng().chat_completions({"model": target, "messages": [{"role": "user", "content": prompt}], "tools": tools, "tool_choice": "auto", "max_tokens": 260, "stream": False}),
            timeout=20.0,
        )
        lat = int((time.perf_counter() - t0) * 1000)
        choice = (r.get("choices") or [{}])[0] if isinstance(r, dict) else {}
        msg = choice.get("message") or {}
        tcalls = msg.get("tool_calls") or []
        return {
            "ok": True,
            "target": target,
            "model_used": r.get("model", target) if isinstance(r, dict) else target,
            "latency_ms": lat,
            "finish_reason": choice.get("finish_reason", ""),
            "native_tool_calls": len(tcalls) > 0,
            "tool_calls": tcalls,
            "text_reply": (msg.get("content") or "")[:600],
        }
    except Exception as exc:
        return {"ok": False, "target": target, "latency_ms": int((time.perf_counter() - t0) * 1000), "native_tool_calls": False, "tool_calls": [], "error": str(exc)[:220]}


@app.post("/api/tools/load-test")
async def api_tools_load_test(request: Request) -> dict[str, Any]:
    body = await request.json()
    target = str(body.get("target") or "auto/keyless").strip()
    concurrency = max(2, min(10, int(body.get("concurrency") or 4)))
    prompt = str(body.get("prompt") or "Reply with OK").strip()
    e = _eng()
    t_all = time.perf_counter()

    async def _hit(idx: int) -> dict[str, Any]:
        t0 = time.perf_counter()
        try:
            r = await asyncio.wait_for(
                e.chat_completions({"model": target, "messages": [{"role": "user", "content": f"{prompt} #{idx}"}], "max_tokens": 24, "stream": False}),
                timeout=16.0,
            )
            lat = int((time.perf_counter() - t0) * 1000)
            meta = (r.get("_iishko") or {}) if isinstance(r, dict) else {}
            return {"idx": idx, "ok": True, "status": 200, "latency_ms": lat, "provider": meta.get("provider", target.split("/")[0])}
        except Exception as exc:
            s = str(exc)
            code = 429 if "429" in s else (502 if "50" in s else 500)
            return {"idx": idx, "ok": False, "status": code, "latency_ms": int((time.perf_counter() - t0) * 1000), "error": s[:90]}

    hits = await asyncio.gather(*(_hit(i + 1) for i in range(concurrency)))
    wall = max(0.05, time.perf_counter() - t_all)
    lats = sorted(h["latency_ms"] for h in hits)
    ok_n = sum(1 for h in hits if h["ok"])
    rl_n = sum(1 for h in hits if h["status"] == 429)
    return {
        "ok": True,
        "target": target,
        "concurrency": concurrency,
        "wall_ms": int(wall * 1000),
        "rps": round(concurrency / wall, 2),
        "ok_count": ok_n,
        "rate_limited_429": rl_n,
        "error_count": concurrency - ok_n,
        "min_ms": lats[0] if lats else 0,
        "p50_ms": lats[len(lats) // 2] if lats else 0,
        "p95_ms": lats[min(len(lats) - 1, int(len(lats) * 0.95))] if lats else 0,
        "max_ms": lats[-1] if lats else 0,
        "hits": hits,
    }


@app.post("/api/tools/prompt-diff")
async def api_tools_prompt_diff(request: Request) -> dict[str, Any]:
    body = await request.json()
    target = str(body.get("target") or "auto/keyless").strip()
    user_msg = str(body.get("user_prompt") or "Explain how circuit breakers protect an AI gateway.").strip()
    sys_a = str(body.get("system_a") or "Explain clearly in 3 sentences.").strip()
    sys_b = str(body.get("system_b") or "Answer as a terse staff engineer: 3 bullet points, max 10 words each.").strip()
    e = _eng()

    async def _run(sys_p: str) -> dict[str, Any]:
        t0 = time.perf_counter()
        try:
            r = await asyncio.wait_for(
                e.chat_completions({"model": target, "messages": [{"role": "system", "content": sys_p}, {"role": "user", "content": user_msg}], "max_tokens": 260, "stream": False}),
                timeout=20.0,
            )
            return {"ok": True, "latency_ms": int((time.perf_counter() - t0) * 1000), "text": _extract_msg_text(r)}
        except Exception as exc:
            return {"ok": False, "latency_ms": int((time.perf_counter() - t0) * 1000), "text": f"ERR: {str(exc)[:180]}"}

    ra, rb = await asyncio.gather(_run(sys_a), _run(sys_b))
    diff = compute_ab_diff(ra["text"], rb["text"])
    return {"ok": True, "target": target, "a": ra, "b": rb, **diff}


def serve(host: str, port: int) -> None:
    app.state.port = port
    if host not in ("127.0.0.1", "localhost", "::1"):
        print(f"  Port {port} is visible to other devices ({host}). They need an access key from the dashboard.\n")
    uvicorn.run(app, host=host, port=port, log_level="info")


def main() -> None:
    ap = argparse.ArgumentParser(description=f"iishkoRouter v{VERSION} — Hardened Self-Hosted Free AI Gateway by @AlStack")
    ap.add_argument("--host", default=os.environ.get("IISHKO_HOST", "127.0.0.1"), help="Bind host (default loopback 127.0.0.1)")
    ap.add_argument("--port", type=int, default=int(os.environ.get("IISHKO_PORT", "20128")), help="Bind port (default 20128)")
    args = ap.parse_args()
    here = f"http://127.0.0.1:{args.port}" if args.host in ("0.0.0.0", "::", "localhost") else f"http://{args.host}:{args.port}"
    print(f"\n  iishkoRouter v{VERSION} — 1-Click Studio (@AlStack) live on {here}")
    print(f"  Dashboard:   {here}/")
    print(f"  OpenAI /v1:  {here}/v1/chat/completions")
    print(f"  Codex SSE:   {here}/v1/responses")
    print(f"  Claude Code: ANTHROPIC_BASE_URL={here} ANTHROPIC_AUTH_TOKEN=iishko-local claude")
    print(f"  Gemini SSE:  {here}/v1beta/models/auto/smart:streamGenerateContent?alt=sse")
    print(f"  MCP Server:  {here}/mcp")
    print(f"  Metrics:     {here}/metrics\n")
    serve(args.host, args.port)


if __name__ == "__main__":
    main()

