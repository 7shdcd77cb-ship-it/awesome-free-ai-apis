#!/usr/bin/env python3
"""AlStack Router — Self-Hosted Free AI Gateway & Control Plane by иишко (@AlStack).

One local endpoint (http://127.0.0.1:20128/v1) across 204+ live-verified free LLM providers:
  - OpenAI /v1/chat/completions (streaming + tools)
  - Native Anthropic /v1/messages (Claude Code ANTHROPIC_BASE_URL + OpenAI<->Anthropic SSE translation)
  - OpenAI /v1/responses (Codex CLI)
  - 6 combo routing strategies: fallback, round-robin, smart-routing, cascade, fusion, swarm
  - Automatic Token Compactor (git diff / grep / log folding) + circuit breakers + multi-key pools
  - Built-in pure obsidian monochrome Web Control Plane at http://127.0.0.1:20128/

Usage:
    python3 router/alstack_router.py
    python3 router/alstack_router.py --host 127.0.0.1 --port 20128
"""
from __future__ import annotations

import argparse
import sys
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

# Allow running from repo root (`python3 router/alstack_router.py`) or inside `router/`
ROUTER_DIR = Path(__file__).resolve().parent
if str(ROUTER_DIR) not in sys.path:
    sys.path.insert(0, str(ROUTER_DIR))

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
import uvicorn

from engine import RouterEngine
from translator import chat_to_responses_response, responses_to_chat_request

DASHBOARD_PATH = ROUTER_DIR / "dashboard.html"
engine: RouterEngine | None = None


@asynccontextmanager
async def lifespan(_app: FastAPI):
    global engine
    engine = RouterEngine()
    try:
        yield
    finally:
        if engine:
            await engine.close()


app = FastAPI(title="AlStack Router", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _eng() -> RouterEngine:
    global engine
    if engine is None:
        engine = RouterEngine()
    return engine


@app.get("/", response_class=HTMLResponse)
async def dashboard() -> HTMLResponse:
    if DASHBOARD_PATH.exists():
        return HTMLResponse(DASHBOARD_PATH.read_text(encoding="utf-8"))
    return HTMLResponse("<h1>AlStack Router</h1><p>Endpoint ready at /v1/chat/completions and /v1/messages</p>")


@app.get("/health")
async def health() -> dict[str, Any]:
    e = _eng()
    return {
        "ok": True,
        "service": "AlStack Router",
        "providers_total": len(e.providers),
        "providers_ready": sum(1 for pid in e.providers if e.is_provider_ready(pid)),
        "combos": list(e.combos.keys()),
    }


@app.get("/v1/models")
async def list_models() -> dict[str, Any]:
    e = _eng()
    now = int(time.time())
    data: list[dict[str, Any]] = []
    for cname, cfg in e.combos.items():
        data.append({
            "id": cname,
            "object": "model",
            "created": now,
            "owned_by": f"alstack-combo:{cfg.get('strategy', 'fallback')}",
        })
    for pid, p in e.providers.items():
        if not e.is_provider_ready(pid):
            continue
        for m in (p.get("models") or [p.get("default_model", "auto")])[:8]:
            data.append({
                "id": f"{pid}/{m}",
                "object": "model",
                "created": now,
                "owned_by": p["name"],
            })
    return {"object": "list", "data": data}


@app.post("/v1/chat/completions")
async def chat_completions(request: Request):
    e = _eng()
    payload = await request.json()
    try:
        res = await e.chat_completions(payload)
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
    try:
        res = await e.anthropic_messages(payload)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    if isinstance(res, tuple):
        stream_iter, hdrs = res
        return StreamingResponse(stream_iter, media_type="text/event-stream", headers=hdrs)
    return JSONResponse(res)


@app.post("/v1/responses")
async def openai_responses(request: Request):
    e = _eng()
    payload = await request.json()
    chat_req = responses_to_chat_request(payload)
    chat_req["stream"] = False
    try:
        res = await e.chat_completions(chat_req)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    if not isinstance(res, dict):
        raise HTTPException(status_code=500, detail="Unexpected stream response")
    return JSONResponse(chat_to_responses_response(res, str(payload.get("model") or "auto/coding")))


# --- Control Plane Management APIs ---

@app.get("/api/providers")
async def api_providers(q: str = "", configured: bool = False, keyless: bool = False) -> dict[str, Any]:
    e = _eng()
    items = e.list_providers(q=q, only_configured=configured, only_keyless=keyless)
    return {"total": len(items), "providers": items}


@app.post("/api/providers/{provider_id}")
async def api_save_provider(provider_id: str, request: Request) -> dict[str, Any]:
    e = _eng()
    body = await request.json()
    keys_raw = body.get("api_keys", [])
    if isinstance(keys_raw, str):
        keys_raw = [k.strip() for k in keys_raw.replace(",", "\n").splitlines() if k.strip()]
    try:
        updated = e.save_provider_config(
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
    e = _eng()
    try:
        return await e.test_provider(provider_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/circuit/{provider_id}/reset")
async def api_reset_circuit(provider_id: str) -> dict[str, Any]:
    e = _eng()
    e.reset_circuit(provider_id)
    return {"ok": True, "provider": provider_id}


@app.get("/api/combos")
async def api_combos() -> dict[str, Any]:
    e = _eng()
    return {"combos": e.combos}


@app.post("/api/combos/{combo_name:path}")
async def api_save_combo(combo_name: str, request: Request) -> dict[str, Any]:
    e = _eng()
    body = await request.json()
    try:
        saved = e.save_combo(combo_name, body)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"ok": True, "name": combo_name, "combo": saved}


@app.get("/api/telemetry")
async def api_telemetry(limit: int = 50) -> dict[str, Any]:
    e = _eng()
    return e.get_telemetry(limit=min(max(1, limit), 200))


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
                "notes": p.get("quota_summary", ""),
            }
            for p in ready
        ]
        return {
            "target": "OmniRoute",
            "customProviderNodes": nodes,
            "combo": {
                "name": combo,
                "strategy": "fallback",
                "models": [f"openai-compatible-{p['id']}/{p.get('default_model', 'auto')}" for p in ready],
            },
        }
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
            "combos": [
                {
                    "name": combo,
                    "mode": "fallback",
                    "targets": [{"provider": p["id"], "model": p.get("default_model", "auto")} for p in ready],
                }
            ],
        }
    raise HTTPException(status_code=400, detail="Supported targets: omniroute, 9router")


def main() -> None:
    ap = argparse.ArgumentParser(description="AlStack Router — Self-Hosted Free AI Gateway by @AlStack")
    ap.add_argument("--host", default="127.0.0.1", help="Bind host (default 127.0.0.1)")
    ap.add_argument("--port", type=int, default=20128, help="Bind port (default 20128)")
    args = ap.parse_args()
    print(f"\n  AlStack Router (@AlStack) listening on http://{args.host}:{args.port}")
    print(f"  Dashboard:   http://{args.host}:{args.port}/")
    print(f"  OpenAI API:  http://{args.host}:{args.port}/v1/chat/completions")
    print(f"  Claude Code: ANTHROPIC_BASE_URL=http://{args.host}:{args.port} ANTHROPIC_AUTH_TOKEN=local claude\n")
    uvicorn.run(app, host=args.host, port=args.port, log_level="info")


if __name__ == "__main__":
    main()
