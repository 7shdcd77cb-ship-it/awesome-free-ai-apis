"""iishkoRouter — Built-In Full MCP Server (JSON-RPC 2.0 over Streamable HTTP POST /mcp).

Combines all 7 full-catalog stack-discovery & live-validation tools from `mcp_server/iishko_mcp.py`
(`recommend_stack`, `find_abuz`, `get_top_abuz`, `live_validate_api`, `generate_router_config`,
`list_hf_spaces`, `get_provider_details`) with 4 live iishkoRouter control-plane tools
(`router_health`, `list_combos`, `test_provider`, `recall_context`) -> 11 total agent tools!
"""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
MCP_DIR = ROOT_DIR / "mcp_server"
if str(MCP_DIR) not in sys.path:
    sys.path.insert(0, str(MCP_DIR))

from iishko_mcp import CATALOG_MCP_TOOLS, dispatch_catalog_tool

ROUTER_MCP_TOOLS: list[dict[str, Any]] = [
    {
        "name": "router_health",
        "description": "Inspect live iishkoRouter health, ready providers, open circuit breakers, cache hits, and tokens saved.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "list_combos",
        "description": "List all configured iishkoRouter routing combos (fallback, smart-routing, abuz-rank, cascade, fusion, swarm, round-robin) and model aliases.",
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
]

MCP_TOOLS: list[dict[str, Any]] = CATALOG_MCP_TOOLS + ROUTER_MCP_TOOLS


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
                "serverInfo": {"name": "iishkoRouter", "version": "2.0.0"},
                "capabilities": {"tools": {}},
            },
        }

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": rpc_id, "result": {"tools": MCP_TOOLS}}

    if method == "tools/call":
        tname = str(params.get("name") or "")
        args = params.get("arguments") or {}

        # 1. Live router control-plane tools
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
        # Legacy alias for backwards compatibility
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
            # 2. Full-catalog MCP tools (run in worker thread so live_validate_api never blocks event loop)
            out = await asyncio.to_thread(dispatch_catalog_tool, tname, args)
            if out is None:
                return {"jsonrpc": "2.0", "id": rpc_id, "error": {"code": -32601, "message": f"Unknown tool: {tname}"}}

        return {
            "jsonrpc": "2.0",
            "id": rpc_id,
            "result": {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False, indent=2)}]},
        }

    return {"jsonrpc": "2.0", "id": rpc_id, "error": {"code": -32601, "message": f"Unsupported method: {method}"}}
