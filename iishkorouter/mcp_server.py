"""iishkoRouter v3.9 — Built-In Full MCP Server (JSON-RPC 2.0 over Streamable HTTP POST /mcp).

Combines all 7 full-catalog stack-discovery & live-validation tools from `mcp_server/iishko_mcp.py`
(`recommend_stack`, `find_abuz`, `get_top_abuz`, `live_validate_api`, `generate_router_config`,
`list_hf_spaces`, `get_provider_details`) with 9 live iishkoRouter control-plane tools:
  1. `router_health` — live telemetry, ready providers, circuit breakers, cache stats
  2. `list_combos` — all 10 routing combos (incl. `auto/fastest` hedged race) & aliases
  3. `test_provider` — live inference ping & latency check on any provider ID
  4. `recall_context` — exact recall of `[iishko-ref:<id>]` compacted outputs
  5. `forensic_verify_model` — 7-Layer Forensic Authenticity Probe (OpenAI + Anthropic)
  6. `verify_keyless_pool` — live parallel 200-OK probe across `$0` keyless gateways
  7. `discover_provider_models` — live `/v1/models` catalog discovery on any provider
  8. `manage_combo` — create, update, or delete custom routing combos (8 strategies incl. `race`)
  9. `run_arena_compare` — parallel side-by-side latency & answer comparison across 2–3 models
-> 16 total agent tools!
"""
from __future__ import annotations

import asyncio
import json
import sys
import time
from pathlib import Path
from typing import Any

import httpx

ROUTER_DIR = Path(__file__).resolve().parent
ROOT_DIR = ROUTER_DIR.parent
MCP_DIR = ROOT_DIR / "mcp_server"
if str(ROUTER_DIR) not in sys.path:
    sys.path.insert(0, str(ROUTER_DIR))
if str(MCP_DIR) not in sys.path:
    sys.path.insert(0, str(MCP_DIR))

try:
    from iishko_mcp import CATALOG_MCP_TOOLS, dispatch_catalog_tool
except ImportError:
    CATALOG_MCP_TOOLS: list[dict[str, Any]] = []

    async def dispatch_catalog_tool(name: str, args: dict[str, Any]) -> Any:
        return {"ok": False, "error": f"Catalog MCP tool '{name}' requires the optional awesome-free-ai-apis catalog"}

from v34_tools import run_deep_authenticity_probe

ROUTER_MCP_TOOLS: list[dict[str, Any]] = [
    {
        "name": "router_health",
        "description": "Inspect live iishkoRouter health, ready providers, open circuit breakers, cache hits, and tokens saved.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "list_combos",
        "description": "List all configured iishkoRouter routing combos (race, fallback, smart-routing, abuz-rank, cascade, fusion, swarm, round-robin) and model aliases.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "test_provider",
        "description": "Run a live inference ping against a specific provider ID configured in iishkoRouter and return latency & status.",
        "inputSchema": {
            "type": "object",
            "properties": {"provider_id": {"type": "string"}},
            "required": ["provider_id"],
        },
    },
    {
        "name": "recall_context",
        "description": "Recall exact original lines from a compacted `[iishko-ref:<id>]` tool output stored in iishkoRouter.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "ref_id": {"type": "string"},
                "start_line": {"type": "integer", "default": 1},
                "end_line": {"type": "integer", "default": 120},
            },
            "required": ["ref_id"],
        },
    },
    {
        "name": "forensic_verify_model",
        "description": "Run 7-Layer Forensic Authenticity Probe (OpenAI or Anthropic) to detect model spoofing, hidden wrapper bloat, BPE tokenizer mismatch, native tool_calls, and reasoning closure trace.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "base_url": {"type": "string", "description": "Provider API base URL (e.g. https://api.kilo.ai/api/gateway)"},
                "claimed_model": {"type": "string", "description": "Model ID claimed by the endpoint"},
                "api_key": {"type": "string", "default": ""},
                "protocol": {"type": "string", "enum": ["auto", "openai", "anthropic"], "default": "auto"},
            },
            "required": ["base_url", "claimed_model"],
        },
    },
    {
        "name": "verify_keyless_pool",
        "description": "Probe top $0 keyless AI gateways in parallel right now and return live 200 OK endpoints sorted by latency.",
        "inputSchema": {
            "type": "object",
            "properties": {"limit": {"type": "integer", "default": 6}},
        },
    },
    {
        "name": "discover_provider_models",
        "description": "Fetch live /v1/models catalog directly from any pre-wired or custom provider ID inside iishkoRouter.",
        "inputSchema": {
            "type": "object",
            "properties": {"provider_id": {"type": "string"}},
            "required": ["provider_id"],
        },
    },
    {
        "name": "manage_combo",
        "description": "Create, update, or delete a custom routing combo in iishkoRouter (supports 8 strategies: race, fallback, smart-routing, abuz-rank, round-robin, cascade, fusion, swarm).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["save", "delete"]},
                "name": {"type": "string", "description": "Combo name (e.g. my/fast-code)"},
                "strategy": {"type": "string", "default": "race"},
                "description": {"type": "string", "default": ""},
                "members": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {"provider": {"type": "string"}, "model": {"type": "string"}},
                        "required": ["provider", "model"],
                    },
                },
            },
            "required": ["action", "name"],
        },
    },
    {
        "name": "run_arena_compare",
        "description": "Send the same prompt to 2-3 models or combos in parallel and compare speed, provider, and answers side-by-side.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "prompt": {"type": "string"},
                "targets": {"type": "array", "items": {"type": "string"}},
                "max_tokens": {"type": "integer", "default": 180},
            },
            "required": ["prompt"],
        },
    },
]

MCP_TOOLS: list[dict[str, Any]] = CATALOG_MCP_TOOLS + ROUTER_MCP_TOOLS


async def _discover_models_for_provider(engine: Any, pid: str) -> dict[str, Any]:
    p = engine.providers.get(pid)
    if not p:
        return {"ok": False, "error": f"Unknown provider: {pid}"}
    base = (p.get("api_base") or "").rstrip("/")
    if not base:
        return {"ok": False, "error": "Provider has no OpenAI api_base"}
    url = f"{base[:-17]}/models" if base.endswith("/chat/completions") else f"{base}/models"
    slot = engine._pick_key(pid)
    headers = {"User-Agent": "iishkoRouter/3.9"}
    if slot and slot.key:
        headers["Authorization"] = f"Bearer {slot.key}"
    t0 = time.perf_counter()
    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            r = await client.get(url, headers=headers)
        lat = int((time.perf_counter() - t0) * 1000)
        if r.status_code != 200:
            return {"ok": False, "provider": pid, "status": r.status_code, "latency_ms": lat, "models": []}
        raw = r.json()
        arr = raw.get("data") if isinstance(raw, dict) else (raw if isinstance(raw, list) else [])
        models = [str(m.get("id") or m.get("name") or "") for m in arr if isinstance(m, dict) and (m.get("id") or m.get("name"))]
        return {"ok": True, "provider": pid, "count": len(models), "latency_ms": lat, "models": models[:60]}
    except Exception as exc:
        return {"ok": False, "provider": pid, "error": str(exc)[:180], "models": []}


async def handle_mcp_rpc(engine: Any, body: dict[str, Any]) -> dict[str, Any]:
    rpc_id = body.get("id")
    method = body.get("method", "")
    params = body.get("params") or {}

    if method == "ping":
        return {"jsonrpc": "2.0", "id": rpc_id, "result": {}}

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": rpc_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "serverInfo": {"name": "iishkoRouter", "version": "3.9.0"},
                "capabilities": {"tools": {}},
            },
        }

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": rpc_id, "result": {"tools": MCP_TOOLS}}

    if method == "tools/call":
        tname = str(params.get("name") or "")
        args = params.get("arguments") or {}

        # 1. Live router control-plane tools (9 tools)
        if tname == "router_health":
            out: Any = engine.get_telemetry(limit=10)["summary"]
        elif tname == "list_combos":
            out = {"combos": engine.combos, "aliases": engine.aliases}
        elif tname == "test_provider":
            out = await engine.test_provider(str(args.get("provider_id", "")))
        elif tname == "recall_context":
            out = engine.recall_store.recall(
                str(args.get("ref_id", "")),
                int(args.get("start_line", 1)),
                int(args.get("end_line", 120)),
            ) or {"error": "ref_id not found or expired"}
        elif tname == "forensic_verify_model":
            out = await run_deep_authenticity_probe(
                base_url=str(args.get("base_url") or ""),
                claimed_model=str(args.get("claimed_model") or "auto"),
                api_key=str(args.get("api_key") or ""),
                provider_id=str(args.get("base_url") or "mcp-probe"),
                protocol=str(args.get("protocol") or "auto"),
            )
        elif tname == "verify_keyless_pool":
            limit = max(2, min(int(args.get("limit") or 6), 10))
            cands = [p["id"] for p in engine.list_providers(only_keyless=True) if p.get("api_base") and "{" not in (p.get("api_base") or "")][:limit]

            async def _p(pid: str) -> dict[str, Any]:
                try:
                    return await asyncio.wait_for(engine.test_provider(pid), timeout=12.0)
                except Exception as exc:
                    return {"provider": pid, "ok": False, "status": 504, "latency_ms": 12000, "error": str(exc)[:120]}

            res = list(await asyncio.gather(*(_p(pid) for pid in cands)))
            res.sort(key=lambda x: (0 if x.get("ok") else 1, x.get("latency_ms", 99999)))
            out = {"checked": len(res), "alive": sum(1 for x in res if x.get("ok")), "results": res}
        elif tname == "discover_provider_models":
            out = await _discover_models_for_provider(engine, str(args.get("provider_id") or ""))
        elif tname == "manage_combo":
            act = str(args.get("action") or "save").lower()
            cname = str(args.get("name") or "").strip()
            if act == "delete":
                out = {"ok": True, "action": "delete", "name": cname, "deleted": engine.delete_combo(cname)}
            else:
                saved = engine.save_combo(
                    cname,
                    {
                        "strategy": str(args.get("strategy") or "race"),
                        "description": str(args.get("description") or ""),
                        "members": args.get("members") or [],
                    },
                )
                out = {"ok": True, "action": "save", "name": cname, "combo": saved}
        elif tname == "run_arena_compare":
            prompt = str(args.get("prompt") or "").strip()
            targets = args.get("targets") or ["auto/fastest", "auto/keyless"]
            out = await engine.ab_compare(prompt, list(targets)[:3], max_tokens=int(args.get("max_tokens") or 180))
        # Legacy aliases
        elif tname == "search_models":
            out = await asyncio.to_thread(
                dispatch_catalog_tool,
                "find_abuz",
                {"query": args.get("query", ""), "limit": args.get("limit", 10)},
            )
        elif tname == "top_abuz":
            out = await asyncio.to_thread(
                dispatch_catalog_tool,
                "get_top_abuz",
                {"category": "llm", "limit": args.get("limit", 10)},
            )
        else:
            # 2. Full-catalog MCP tools (7 tools)
            out = await asyncio.to_thread(dispatch_catalog_tool, tname, args)
            if out is None:
                return {"jsonrpc": "2.0", "id": rpc_id, "error": {"code": -32601, "message": f"Unknown tool: {tname}"}}

        return {
            "jsonrpc": "2.0",
            "id": rpc_id,
            "result": {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False, indent=2)}]},
        }

    return {"jsonrpc": "2.0", "id": rpc_id, "error": {"code": -32601, "message": f"Unsupported method: {method}"}}
