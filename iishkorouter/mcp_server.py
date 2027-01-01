"""iishkoRouter — Built-In Focused MCP Server (JSON-RPC 2.0 over Streamable HTTP POST /mcp).

Exposes 6 compact, high-value agent tools so Claude Code, Cursor, OpenCode, or Hermes can
search free models/quotas, query Top-for-Abuz 2.0, inspect router health, and recall
compacted context chunks directly over MCP.
"""
from __future__ import annotations

import json
from typing import Any

MCP_TOOLS = [
    {
        "name": "search_models",
        "description": "Search 250+ preloaded free AI gateways by model family (opus, deepseek, gemini, qwen, claude, keyless) and inspect exact quotas & Abuz Score (0-100).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Model or provider keyword (e.g. deepseek, claude, gemini, keyless)"},
                "only_ready": {"type": "boolean", "description": "Return only currently ready/keyless providers"},
                "limit": {"type": "integer", "default": 10},
            },
        },
    },
    {
        "name": "top_abuz",
        "description": "Get Top-for-Abuz 2.0 highest-scored live free AI gateways (Abuz Score 0-100, zero 403/WAF).",
        "inputSchema": {
            "type": "object",
            "properties": {"limit": {"type": "integer", "default": 10}},
        },
    },
    {
        "name": "router_health",
        "description": "Inspect live iishkoRouter health, ready providers, open circuit breakers, cache hits, and tokens saved.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "list_combos",
        "description": "List all configured iishkoRouter routing combos (fallback, smart-routing, abuz-rank, cascade, fusion, swarm, round-robin).",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "test_provider",
        "description": "Run a live ping against a specific provider ID in iishkoRouter and return latency & status.",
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
]


async def handle_mcp_rpc(engine: Any, body: dict[str, Any]) -> dict[str, Any]:
    rpc_id = body.get("id")
    method = body.get("method", "")
    params = body.get("params") or {}

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": rpc_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "serverInfo": {"name": "iishkoRouter", "version": "2.0.0"},
                "capabilities": {"tools": {}},
            },
        }

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": rpc_id, "result": {"tools": MCP_TOOLS}}

    if method == "tools/call":
        tname = params.get("name", "")
        args = params.get("arguments") or {}
        if tname == "search_models":
            items = engine.list_providers(q=str(args.get("query", "")), only_configured=bool(args.get("only_ready", False)))[: int(args.get("limit", 10))]
            out = [
                {
                    "id": p["id"],
                    "name": p["name"],
                    "abuz_score": p.get("abuz_score", 0),
                    "ready": p["ready"],
                    "keyless": p["keyless"],
                    "quota": p.get("quota_summary", ""),
                    "api_base": p.get("api_base", ""),
                    "models": p.get("models", [])[:6],
                }
                for p in items
            ]
        elif tname == "top_abuz":
            items = sorted(engine.list_providers(), key=lambda x: (-x.get("abuz_score", 0), -(x.get("api_models_count") or 0)))[: int(args.get("limit", 10))]
            out = [
                {"id": p["id"], "name": p["name"], "abuz_score": p.get("abuz_score", 0), "quota": p.get("quota_summary", ""), "url": p.get("url", ""), "api_base": p.get("api_base", "")}
                for p in items
            ]
        elif tname == "router_health":
            out = engine.get_telemetry(limit=10)["summary"]
        elif tname == "list_combos":
            out = engine.combos
        elif tname == "test_provider":
            out = await engine.test_provider(str(args.get("provider_id", "")))
        elif tname == "recall_context":
            out = engine.recall_store.recall(
                str(args.get("ref_id", "")),
                int(args.get("start_line", 1)),
                int(args.get("end_line", 120)),
            ) or {"error": "ref_id not found or expired"}
        else:
            return {"jsonrpc": "2.0", "id": rpc_id, "error": {"code": -32601, "message": f"Unknown tool: {tname}"}}

        return {
            "jsonrpc": "2.0",
            "id": rpc_id,
            "result": {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False, indent=2)}]},
        }

    return {"jsonrpc": "2.0", "id": rpc_id, "error": {"code": -32601, "message": f"Unsupported method: {method}"}}
