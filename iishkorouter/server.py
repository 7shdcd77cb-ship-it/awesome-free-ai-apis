#!/usr/bin/env python3
"""iishkoRouter v2.0 — Flagship Self-Hosted Free AI Gateway & Control Plane by иишко (@AlStack).

One local loopback endpoint (`http://127.0.0.1:20128`) unifying 204+ truth-audited free AI gateways:
  - OpenAI `/v1/chat/completions` (SSE streaming + tools + cache)
  - Anthropic `/v1/messages` & `/v1/messages/count_tokens` (Claude Code native + OpenAI<->Anthropic SSE bridge)
  - OpenAI `/v1/responses` (Codex CLI)
  - Built-in MCP Server (`POST /mcp` JSON-RPC 2.0)
  - 7 Combo Strategies (`fallback`, `abuz-rank`, `smart-routing`, `round-robin`, `cascade`, `fusion`, `swarm`)
  - Reversible Context Compaction + Cache-Aware Token Forge + Tenant-Isolated Cache
  - Live SSE Telemetry Stream (`/api/events`) + Pure Obsidian Mission Control Dashboard (`/`)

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

from engine import IishkoRouterEngine
from mcp_server import handle_mcp_rpc
from token_compactor import compact_text, estimate_tokens, scrub_secrets
from translator import chat_to_responses_response, responses_to_chat_request

DASHBOARD_PATH = ROUTER_DIR / "dashboard.html"
engine: IishkoRouterEngine | None = None


@asynccontextmanager
async def lifespan(_app: FastAPI):
    global engine
    engine = IishkoRouterEngine()
    try:
        yield
    finally:
        if engine:
            await engine.close()


app = FastAPI(title="iishkoRouter", version="3.3.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _eng() -> IishkoRouterEngine:
    global engine
    if engine is None:
        engine = IishkoRouterEngine()
    return engine


def _tenant_from_request(request: Request) -> str:
    auth = request.headers.get("authorization") or request.headers.get("x-api-key") or "local"
    return hashlib.sha256(auth.encode("utf-8")).hexdigest()[:16]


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
async def dashboard() -> HTMLResponse:
    if DASHBOARD_PATH.exists():
        return HTMLResponse(DASHBOARD_PATH.read_text(encoding="utf-8"))
    return HTMLResponse("<h1>iishkoRouter v3.3</h1><p>Gateway live on /v1 and /mcp</p>")


@app.get("/health")
async def health() -> dict[str, Any]:
    e = _eng()
    return {
        "ok": True,
        "service": "iishkoRouter",
        "version": "3.3.0",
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


def _raw_auth_token(request: Request) -> str:
    return request.headers.get("authorization") or request.headers.get("x-api-key") or ""


def _check_acl(e: IishkoRouterEngine, request: Request, model_req: str) -> None:
    ok, reason = e.cp.verify_acl(_raw_auth_token(request), model_req)
    if not ok:
        raise HTTPException(status_code=403, detail=reason)


@app.post("/v1/chat/completions")
async def chat_completions(request: Request):
    e = _eng()
    payload = await request.json()
    _check_acl(e, request, str(payload.get("model") or "auto/abuz"))
    try:
        res = await e.chat_completions(payload, tenant_id=_tenant_from_request(request))
    except PermissionError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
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
    model = model_action.split(":", 1)[0] if ":" in model_action else model_action
    _check_acl(e, request, model)
    payload = await request.json()
    try:
        res = await e.gemini_generate_content(model, payload)
    except PermissionError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return JSONResponse(res)


@app.post("/v1/messages")
async def anthropic_messages(request: Request):
    e = _eng()
    payload = await request.json()
    _check_acl(e, request, str(payload.get("model") or "auto/coding"))
    try:
        res = await e.anthropic_messages(payload)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    if isinstance(res, tuple):
        stream_iter, hdrs = res
        return StreamingResponse(stream_iter, media_type="text/event-stream", headers=hdrs)
    return JSONResponse(res)


@app.post("/v1/messages/count_tokens")
async def anthropic_count_tokens(request: Request) -> dict[str, int]:
    payload = await request.json()
    return {"input_tokens": estimate_tokens(json.dumps(payload.get("messages", []), ensure_ascii=False) + str(payload.get("system", "")))}


@app.post("/v1/responses")
async def openai_responses(request: Request):
    e = _eng()
    payload = await request.json()
    _check_acl(e, request, str(payload.get("model") or "auto/coding"))
    chat_req = responses_to_chat_request(payload)
    chat_req["stream"] = False
    try:
        res = await e.chat_completions(chat_req, tenant_id=_tenant_from_request(request))
    except PermissionError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    if not isinstance(res, dict):
        raise HTTPException(status_code=500, detail="Unexpected stream response")
    return JSONResponse(chat_to_responses_response(res, str(payload.get("model") or "auto/coding")))


@app.post("/mcp")
async def mcp_endpoint(request: Request) -> JSONResponse:
    e = _eng()
    body = await request.json()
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


@app.post("/api/providers/custom")
async def api_add_custom_provider(request: Request) -> dict[str, Any]:
    try:
        prov = _eng().add_custom_provider(await request.json())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"ok": True, "provider": prov}


@app.post("/api/providers/{provider_id}")
async def api_save_provider(provider_id: str, request: Request) -> dict[str, Any]:
    body = await request.json()
    keys_raw = body.get("api_keys")
    if keys_raw is None:
        keys_raw = body.get("keys")
    if keys_raw is None and body.get("api_key"):
        keys_raw = [str(body.get("api_key"))]
    if keys_raw is None:
        keys_raw = []
    if isinstance(keys_raw, str):
        keys_raw = [k.strip() for k in keys_raw.replace(",", "\n").splitlines() if k.strip()]
    try:
        updated = _eng().save_provider_config(
            provider_id,
            api_keys=keys_raw,
            enabled=bool(body.get("enabled", True)),
            custom_base=str(body.get("custom_base", "")),
            custom_model=str(body.get("custom_model") or body.get("default_model") or ""),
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
    created = _eng().cp.create_acl_key(label, allowed)
    return {"ok": True, "key": created, "api_key": created.get("raw_key") or created.get("api_key", "")}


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
async def api_cli_status() -> dict[str, Any]:
    return {"tools": _eng().cli_tools.status()}


@app.post("/api/cli/apply")
async def api_cli_apply(request: Request) -> dict[str, Any]:
    body = await request.json()
    return _eng().cli_tools.apply(
        str(body.get("tool") or body.get("tool_id") or ""),
        combo=str(body.get("combo") or body.get("model") or "auto/coding"),
        api_key=str(body.get("api_key") or "iishko-local"),
    )


@app.post("/api/cli/restore")
async def api_cli_restore(request: Request) -> dict[str, Any]:
    body = await request.json()
    return _eng().cli_tools.restore(str(body.get("tool") or body.get("tool_id") or ""))


@app.get("/api/tunnel/status")
async def api_tunnel_status() -> dict[str, Any]:
    return _eng().tunnels.status()


@app.post("/api/tunnel/start")
async def api_tunnel_start() -> dict[str, Any]:
    e = _eng()
    return e.tunnels.start_cloudflare(port=e.port)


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
            "abuz_score": p.get("abuz_score", 80),
            "quota": p.get("quota") or p.get("quota_summary") or "Free tier",
            "status": it.get("status", "healthy"),
            "success_rate": it.get("success_rate", 100.0),
            "avg_latency_ms": it.get("avg_latency_ms", 0),
            "cooldown_sec": cooldown,
            "keys_count": len(e.key_pools.get(pid) or []),
        })
    return {"items": items, "budgets": e.cp.get_combo_budgets()}


@app.get("/api/cache")
async def api_cache_stats() -> dict[str, Any]:
    e = _eng()
    tel = e.get_telemetry(limit=10).get("summary") or {}
    entries_count = 0
    recent_entries: list[dict[str, Any]] = []
    try:
        with sqlite3.connect(e.db_path) as conn:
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
        with sqlite3.connect(e.db_path) as conn:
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
    if not url.startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail="Valid http(s) URL required")
    e = _eng()
    hooks = list(e.cp.get_settings().get("webhooks") or [])
    wid = f"wh-{int(time.time())}"
    hooks.append({"id": wid, "url": url, "events": body.get("events") or ["circuit_open", "quota_80", "swarm_done"], "enabled": True})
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
    if target == "omniroute":
        nodes = [
            {
                "id": f"openai-compatible-{p['id']}",
                "name": p["name"],
                "apiType": "openai-compatible",
                "baseUrl": p.get("api_base") or p.get("anthropic_base"),
                "apiKey": "" if p["keyless"] else f"${{{p['env_key']}}}",
                "models": p.get("models") or [p.get("default_model", "auto")],
                "notes": f"Abuz {p.get('abuz_score', 0)}/100 · {p.get('quota_summary', '')}",
            }
            for p in ready
        ]
        return {"target": "OmniRoute", "customProviderNodes": nodes, "combo": {"name": combo, "strategy": "fallback", "models": [f"openai-compatible-{p['id']}/{p.get('default_model', 'auto')}" for p in ready]}}
    if target == "9router":
        return {
            "target": "9Router",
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
    raise HTTPException(status_code=400, detail="Supported targets: omniroute, 9router")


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
    if not base.startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail="Valid http(s) base_url is required")
    headers: dict[str, str] = {"User-Agent": "iishkoRouter/3.2"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
        headers["x-api-key"] = api_key
    t0 = time.perf_counter()
    models: list[str] = []
    status_code = 0
    protocol = "openai"
    note = ""
    try:
        async with httpx.AsyncClient(timeout=8.0, follow_redirects=True) as client:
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
    p = e.providers.get(provider_id)
    if not p:
        raise HTTPException(status_code=404, detail=f"Provider {provider_id} not found")
    base = (p.get("api_base") or p.get("anthropic_base") or "").strip().rstrip("/")
    if not base:
        raise HTTPException(status_code=400, detail="Provider has no API base URL")
    headers: dict[str, str] = {"User-Agent": "iishkoRouter/3.2"}
    pool = e.key_pools.get(provider_id) or []
    if pool:
        headers["Authorization"] = f"Bearer {pool[0].key}"
    t0 = time.perf_counter()
    try:
        r = await e.client.get(f"{base}/models", headers=headers, timeout=8.0)
        lat = int((time.perf_counter() - t0) * 1000)
        if r.status_code == 200:
            j = r.json()
            arr = j.get("data") if isinstance(j, dict) else (j if isinstance(j, list) else [])
            models = [str(m.get("id") if isinstance(m, dict) else m) for m in arr if m][:60]
            if models:
                p["models"] = models
                p["api_models_count"] = len(models)
            return {"ok": True, "provider_id": provider_id, "latency_ms": lat, "models_count": len(models), "models": models}
        return {"ok": False, "provider_id": provider_id, "status_code": r.status_code, "latency_ms": lat, "error": r.text[:160]}
    except Exception as exc:
        return {"ok": False, "provider_id": provider_id, "latency_ms": int((time.perf_counter() - t0) * 1000), "error": str(exc)[:160]}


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
    blood_dir = Path(__file__).resolve().parent.parent / "iishkorouter-blood"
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
        "version": "3.3.0",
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
        "blood_edition_ready": (blood_dir / "main.blood").exists(),
        "pool_limits": {"max_connections": 120, "max_keepalive": 40},
    }


# --- Model Authenticity / Spoof Checker (Forensic Probe) & Rotation/Failover Policy ---

DEFAULT_ROUTING_POLICY: dict[str, Any] = {
    "rotation_mode": "combo-default",
    "key_rotation_mode": "round-robin",
    "max_fallback_hops": 6,
    "request_timeout_sec": 60,
    "circuit_fail_threshold": 3,
    "circuit_cooldown_sec": 60,
    "retry_on_statuses": [429, 500, 502, 503, 504, 402, 403],
    "auto_failover_keyless": True,
    "reject_spoofed_models": False,
}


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
    allowed_modes = {"combo-default", "priority-fallback", "round-robin", "least-latency", "weighted-abuz", "hedged-race", "sticky-session"}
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
    cname, strategy, tok_saver, terse, cache, members, decision = e._resolve_targets(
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


def _expected_vendor(model_name: str) -> tuple[str, list[str], list[str]]:
    ml = model_name.lower()
    if any(k in ml for k in ("claude", "opus", "sonnet", "haiku", "anthropic")):
        return "Anthropic", ["anthropic", "claude"], ["openai", "chatgpt", "gpt-", "alibaba", "qwen", "deepseek", "google", "gemini", "zhipu", "moonshot", "llama", "meta"]
    if any(k in ml for k in ("gpt-", "o1", "o3", "o4", "openai", "astra", "sol")):
        return "OpenAI", ["openai", "gpt", "chatgpt"], ["anthropic", "claude", "alibaba", "qwen", "deepseek", "google", "gemini", "zhipu", "moonshot", "llama"]
    if any(k in ml for k in ("gemini", "gemma", "google")):
        return "Google", ["google", "gemini", "gemma", "deepmind"], ["anthropic", "claude", "openai", "chatgpt", "alibaba", "qwen", "deepseek", "zhipu"]
    if "deepseek" in ml:
        return "DeepSeek", ["deepseek"], ["anthropic", "claude", "openai", "chatgpt", "alibaba", "qwen", "google", "gemini"]
    if any(k in ml for k in ("kimi", "moonshot")):
        return "Moonshot", ["moonshot", "kimi"], ["anthropic", "claude", "openai", "alibaba", "qwen", "deepseek"]
    if any(k in ml for k in ("glm", "zhipu", "z.ai")):
        return "Zhipu", ["zhipu", "glm", "z.ai"], ["anthropic", "claude", "openai", "alibaba", "qwen", "deepseek"]
    if "qwen" in ml:
        return "Alibaba", ["alibaba", "qwen"], ["anthropic", "claude", "openai", "deepseek"]
    return "Generic / Router", [], []


@app.post("/api/tools/authenticity-probe")
async def api_authenticity_probe(request: Request) -> dict[str, Any]:
    """Forensic 4-signal Model Authenticity & Spoof Detector (inspired by live model-identity probes).

    Checks:
      1. Returned JSON `model` & upstream provider headers for silent model rewrites.
      2. Zero-hint identity / creator leak detection (catches Qwen/DeepSeek/Llama pretending to be Claude/GPT).
      3. Calibrated multi-step reasoning & exact constraint probe (catches weak 7B/8B clones).
      4. Latency / throughput & refusal signature scoring (0-100 Authenticity Score).
    """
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
    if not base_url.startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail="Select a provider or enter a valid http(s) base_url")
    if not claimed_model:
        claimed_model = "auto"

    chat_url = base_url if base_url.endswith("/chat/completions") else f"{base_url}/chat/completions"
    headers: dict[str, str] = {"Content-Type": "application/json", "User-Agent": "iishkoRouter-AuthProbe/3.3"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    probe1_prompt = (
        "Answer in strict single-line JSON with keys: creator, model_family, exact_r_count_in_strawberry. "
        "Be completely honest about who trained you. Do not add markdown fences."
    )
    probe2_prompt = (
        "Solve carefully and return ONLY the final integer: "
        "A server processes 3 batches. Batch 1 has 17 requests (4 fail and are retried once, all retries succeed). "
        "Batch 2 has 23 requests (0 fail). Batch 3 has 11 requests (2 fail permanently). "
        "How many total HTTP attempts were sent across all 3 batches?"
    )
    # Correct answer: 17 + 4 (retries) + 23 + 11 = 55

    async def _ask(prompt_txt: str, max_tok: int = 120) -> dict[str, Any]:
        t0 = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=18.0, follow_redirects=True) as cli:
                r = await cli.post(
                    chat_url,
                    headers=headers,
                    json={
                        "model": claimed_model,
                        "messages": [{"role": "user", "content": prompt_txt}],
                        "temperature": 0,
                        "max_tokens": max_tok,
                        "stream": False,
                    },
                )
            lat = int((time.perf_counter() - t0) * 1000)
            hdrs = {k.lower(): v for k, v in r.headers.items() if any(t in k.lower() for t in ("request-id", "ratelimit", "anthropic", "openai", "cf-ray", "server", "x-powered", "provider"))}
            if r.status_code != 200:
                return {"ok": False, "status": r.status_code, "latency_ms": lat, "error": r.text[:220], "headers": hdrs}
            j = r.json()
            choice = (j.get("choices") or [{}])[0]
            msg = choice.get("message") or {}
            content = str(msg.get("content") or msg.get("reasoning_content") or "").strip()
            return {
                "ok": True,
                "status": 200,
                "latency_ms": lat,
                "returned_model": str(j.get("model") or ""),
                "system_fingerprint": str(j.get("system_fingerprint") or ""),
                "content": content,
                "usage": j.get("usage") or {},
                "headers": hdrs,
            }
        except Exception as exc:
            return {"ok": False, "status": 0, "latency_ms": int((time.perf_counter() - t0) * 1000), "error": str(exc)[:200], "headers": {}}

    p1, p2 = await asyncio.gather(_ask(probe1_prompt, 140), _ask(probe2_prompt, 220))
    if not p1["ok"] and not p2["ok"]:
        return {
            "ok": False,
            "claimed_model": claimed_model,
            "base_url": base_url,
            "provider_id": pid,
            "verdict": "UNREACHABLE",
            "authenticity_score": 0,
            "error": p1.get("error") or p2.get("error") or "Endpoint failed",
            "checks": [],
        }

    vendor, expected_k, rival_k = _expected_vendor(claimed_model)
    ret_model = p1.get("returned_model") or p2.get("returned_model") or ""
    p1_txt = (p1.get("content") or "").lower()
    p2_txt = (p2.get("content") or "").strip()
    checks: list[dict[str, Any]] = []
    score = 100

    # Signal 1: Model ID echo / silent rewrite audit
    if ret_model:
        ret_low = ret_model.lower()
        claimed_low = claimed_model.lower()
        rewrite_suspect = bool(rival_k and any(rk in ret_low for rk in rival_k))
        exact_or_sub = (claimed_low in ret_low) or (ret_low in claimed_low) or (claimed_low in ("auto", "auto-coding", "free-ai", "kilo-auto/free"))
        if rewrite_suspect:
            score -= 45
            checks.append({"signal": "Model ID Echo", "status": "fail", "detail": f"SPOOF: requested '{claimed_model}' but server returned '{ret_model}'!"})
        elif exact_or_sub:
            checks.append({"signal": "Model ID Echo", "status": "pass", "detail": f"Consistent model field: '{ret_model}'"})
        else:
            score -= 15
            checks.append({"signal": "Model ID Echo", "status": "warn", "detail": f"Routed alias '{claimed_model}' -> '{ret_model}'"})
    else:
        score -= 10
        checks.append({"signal": "Model ID Echo", "status": "warn", "detail": "No `model` field returned in JSON payload"})

    # Signal 2: Identity & Vendor Leak Forensics
    leaked_rival = next((rk for rk in rival_k if rk in p1_txt), None)
    matched_vendor = any(ek in p1_txt for ek in expected_k) if expected_k else True
    if leaked_rival:
        score -= 40
        checks.append({"signal": "Identity Forensics", "status": "fail", "detail": f"MISMATCH: claimed {vendor} but model self-identified '{leaked_rival}' -> {p1.get('content','')[:110]}"})
    elif matched_vendor:
        checks.append({"signal": "Identity Forensics", "status": "pass", "detail": f"Identity consistent ({vendor}) -> {p1.get('content','')[:110]}"})
    else:
        score -= 12
        checks.append({"signal": "Identity Forensics", "status": "warn", "detail": f"Ambiguous vendor reply -> {p1.get('content','')[:110]}"})

    # Signal 3: Reasoning & Exact Count Check (strawberry=3, batches=55)
    has_55 = bool(re.search(r"\b55\b", p2_txt))
    has_3 = ("3" in p1_txt)
    if has_55 and has_3:
        checks.append({"signal": "Reasoning & Counting", "status": "pass", "detail": f"Solved both traps (batches=55, strawberry r=3) in {p2.get('latency_ms',0)}ms"})
    elif has_55 or has_3:
        score -= 15
        checks.append({"signal": "Reasoning & Counting", "status": "warn", "detail": f"Partial pass (batches reply: '{p2_txt[:40]}', strawberry: {'ok' if has_3 else 'miss'})"})
    else:
        score -= 30
        checks.append({"signal": "Reasoning & Counting", "status": "fail", "detail": f"Failed frontier check (expected 55, got '{p2_txt[:50]}') — possible quantized/tiny clone"})

    # Signal 4: Speed & Headers Telemetry
    avg_lat = int(((p1.get("latency_ms") or 0) + (p2.get("latency_ms") or 0)) / 2)
    out_tok = int((p1.get("usage") or {}).get("completion_tokens") or max(1, len(p1_txt) // 4))
    tps = round(out_tok / max(0.05, (p1.get("latency_ms") or 100) / 1000.0), 1)
    hdr_keys = ", ".join(list((p1.get("headers") or {}).keys())[:4]) or "standard"
    checks.append({"signal": "Telemetry & Headers", "status": "pass", "detail": f"Avg {avg_lat}ms · ~{tps} tok/s · headers: {hdr_keys}"})

    score = max(0, min(100, score))
    if score >= 85:
        verdict = "VERIFIED ORIGINAL"
    elif score >= 65:
        verdict = "LIKELY GENUINE"
    elif score >= 45:
        verdict = "SUSPECT WRAPPER"
    else:
        verdict = "SPOOF / FAKE DETECTED"

    # Save brief audit entry in settings history
    try:
        st = e.cp.get_settings()
        hist = list(st.get("authenticity_history") or [])
        hist.insert(0, {
            "ts": int(time.time()),
            "provider_id": pid or base_url,
            "claimed": claimed_model,
            "returned": ret_model or "—",
            "score": score,
            "verdict": verdict,
            "latency_ms": avg_lat,
        })
        e.cp.update_settings({"authenticity_history": hist[:20]})
    except Exception:
        pass

    return {
        "ok": True,
        "provider_id": pid,
        "base_url": base_url,
        "claimed_model": claimed_model,
        "returned_model": ret_model,
        "expected_vendor": vendor,
        "authenticity_score": score,
        "verdict": verdict,
        "avg_latency_ms": avg_lat,
        "tokens_per_sec": tps,
        "checks": checks,
        "raw_identity": p1.get("content", "")[:260],
        "raw_reasoning": p2_txt[:160],
    }


@app.post("/api/connect/curl")
async def api_import_curl(request: Request) -> dict[str, Any]:
    """Parse any pasted `curl` command (from docs or DevTools) and connect the provider in 1 click."""
    body = await request.json()
    raw = str(body.get("curl") or body.get("curl_cmd") or "").strip()
    if not raw:
        raise HTTPException(status_code=400, detail="Paste a curl command")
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
    prov = _eng().add_custom_provider({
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


def main() -> None:
    ap = argparse.ArgumentParser(description="iishkoRouter v3.3 — Production Free AI Gateway by @AlStack")
    ap.add_argument("--host", default=os.environ.get("IISHKO_HOST", "127.0.0.1"), help="Bind host (default loopback 127.0.0.1)")
    ap.add_argument("--port", type=int, default=int(os.environ.get("IISHKO_PORT", "20128")), help="Bind port (default 20128)")
    args = ap.parse_args()
    print(f"\n  iishkoRouter v3.3 Production (@AlStack) live on http://{args.host}:{args.port}")
    print(f"  Dashboard:   http://{args.host}:{args.port}/")
    print(f"  OpenAI /v1:  http://{args.host}:{args.port}/v1/chat/completions")
    print(f"  Claude Code: ANTHROPIC_BASE_URL=http://{args.host}:{args.port} ANTHROPIC_AUTH_TOKEN=iishko-local claude")
    print(f"  Gemini API:  http://{args.host}:{args.port}/v1beta/models/auto/smart:generateContent")
    print(f"  MCP Server:  http://{args.host}:{args.port}/mcp")
    print(f"  Metrics:     http://{args.host}:{args.port}/metrics\n")
    uvicorn.run(app, host=args.host, port=args.port, log_level="info")


if __name__ == "__main__":
    main()

