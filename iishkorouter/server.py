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
import sys
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

ROUTER_DIR = Path(__file__).resolve().parent
if str(ROUTER_DIR) not in sys.path:
    sys.path.insert(0, str(ROUTER_DIR))

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, Response, StreamingResponse
import uvicorn

from engine import IishkoRouterEngine
from mcp_server import handle_mcp_rpc
from token_compactor import estimate_tokens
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


app = FastAPI(title="iishkoRouter", version="2.0.0", lifespan=lifespan)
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


@app.get("/", response_class=HTMLResponse)
async def dashboard() -> HTMLResponse:
    if DASHBOARD_PATH.exists():
        return HTMLResponse(DASHBOARD_PATH.read_text(encoding="utf-8"))
    return HTMLResponse("<h1>iishkoRouter v2.0</h1><p>Gateway live on /v1 and /mcp</p>")


@app.get("/health")
async def health() -> dict[str, Any]:
    e = _eng()
    return {
        "ok": True,
        "service": "iishkoRouter",
        "version": "2.0.0",
        "providers_total": len(e.providers),
        "providers_ready": sum(1 for pid in e.providers if e.is_provider_ready(pid)),
        "combos": list(e.combos.keys()),
        "aliases": e.aliases,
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
    keys_raw = body.get("api_keys", [])
    if isinstance(keys_raw, str):
        keys_raw = [k.strip() for k in keys_raw.replace(",", "\n").splitlines() if k.strip()]
    try:
        updated = _eng().save_provider_config(
            provider_id,
            api_keys=keys_raw,
            enabled=bool(body.get("enabled", True)),
            custom_base=str(body.get("custom_base", "")),
            custom_model=str(body.get("custom_model", "")),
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
    created = _eng().cp.create_acl_key(str(body.get("label") or "Client Key"), allowed)
    return {"ok": True, "key": created}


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
    targets = body.get("targets") or ["auto/abuz", "auto/coding"]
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
        str(body.get("tool") or ""),
        combo=str(body.get("combo") or "auto/coding"),
        api_key=str(body.get("api_key") or "iishko-local"),
    )


@app.post("/api/cli/restore")
async def api_cli_restore(request: Request) -> dict[str, Any]:
    body = await request.json()
    return _eng().cli_tools.restore(str(body.get("tool") or ""))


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


def main() -> None:
    ap = argparse.ArgumentParser(description="iishkoRouter v3.0 — Self-Hosted Free AI Gateway by @AlStack")
    ap.add_argument("--host", default="127.0.0.1", help="Bind host (default loopback 127.0.0.1)")
    ap.add_argument("--port", type=int, default=20128, help="Bind port (default 20128)")
    args = ap.parse_args()
    print(f"\n  iishkoRouter v3.0 (@AlStack) live on http://{args.host}:{args.port}")
    print(f"  Dashboard:   http://{args.host}:{args.port}/")
    print(f"  OpenAI /v1:  http://{args.host}:{args.port}/v1/chat/completions")
    print(f"  Claude Code: ANTHROPIC_BASE_URL=http://{args.host}:{args.port} ANTHROPIC_AUTH_TOKEN=iishko-local claude")
    print(f"  Gemini API:  http://{args.host}:{args.port}/v1beta/models/auto/smart:generateContent")
    print(f"  MCP Server:  http://{args.host}:{args.port}/mcp\n")
    uvicorn.run(app, host=args.host, port=args.port, log_level="info")


if __name__ == "__main__":
    main()

