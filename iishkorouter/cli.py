#!/usr/bin/env python3
"""iishkoRouter CLI — One-command client auto-setup, doctor diagnostics & OmniRoute/9Router exporter.

Always emits `http://127.0.0.1:<port>` (avoids IPv6 `::1` localhost resolution traps in Node/Go CLIs).

Examples:
    python3 iishkorouter/cli.py setup claude
    python3 iishkorouter/cli.py setup opencode --write
    python3 iishkorouter/cli.py setup codex --write
    python3 iishkorouter/cli.py setup cursor
    python3 iishkorouter/cli.py doctor
    python3 iishkorouter/cli.py export omniroute
    python3 iishkorouter/cli.py export 9router
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from pathlib import Path

ROUTER_DIR = Path(__file__).resolve().parent
PRESETS_PATH = ROUTER_DIR / "presets.json"


def cmd_setup(args: argparse.Namespace) -> int:
    base = f"http://127.0.0.1:{args.port}"
    model = args.model or "auto/coding"
    tool = args.tool

    if tool == "claude":
        snippet = "\n".join([
            "# Claude Code -> iishkoRouter (native /v1/messages + automatic OpenAI<->Anthropic translation)",
            f'export ANTHROPIC_BASE_URL="{base}"',
            'export ANTHROPIC_AUTH_TOKEN="iishko-local"',
            f'export ANTHROPIC_MODEL="{model}"',
            "claude",
        ])
        print(snippet)
        return 0

    if tool == "opencode":
        cfg_path = Path.home() / ".config/opencode/opencode.json"
        cfg = {
            "$schema": "https://opencode.ai/config.json",
            "provider": {
                "iishkorouter": {
                    "npm": "@ai-sdk/openai-compatible",
                    "name": "iishkoRouter",
                    "options": {"baseURL": f"{base}/v1", "apiKey": "iishko-local"},
                    "models": {
                        "auto/abuz": {"name": "iishkoRouter Top Abuz"},
                        "auto/coding": {"name": "iishkoRouter Free Coding"},
                        "auto/free": {"name": "iishkoRouter Smart Free"},
                        "auto/keyless": {"name": "iishkoRouter Keyless $0"},
                    },
                }
            },
            "model": f"iishkorouter/{model}",
        }
        if args.write:
            cfg_path.parent.mkdir(parents=True, exist_ok=True)
            if cfg_path.exists():
                try:
                    existing = json.loads(cfg_path.read_text(encoding="utf-8"))
                    existing.setdefault("provider", {})["iishkorouter"] = cfg["provider"]["iishkorouter"]
                    existing["model"] = cfg["model"]
                    cfg = existing
                except Exception:
                    pass
            cfg_path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
            print(f"Wrote OpenCode config -> {cfg_path}")
        else:
            print(f"# Preview for {cfg_path} (pass --write to apply):\n")
            print(json.dumps(cfg, indent=2))
        return 0

    if tool == "codex":
        cfg_path = Path.home() / ".codex/config.toml"
        block = (
            f'model = "{model}"\n'
            f'model_provider = "iishkorouter"\n\n'
            f'[model_providers.iishkorouter]\n'
            f'name = "iishkoRouter"\n'
            f'base_url = "{base}/v1"\n'
            f'env_key = "IISHKO_ROUTER_KEY"\n'
        )
        if args.write:
            cfg_path.parent.mkdir(parents=True, exist_ok=True)
            cfg_path.write_text(block, encoding="utf-8")
            print(f"Wrote Codex CLI config -> {cfg_path}")
        else:
            print(f"# Preview for {cfg_path} (pass --write to apply):\n\n{block}")
        return 0

    # cursor / cline
    print(
        f"# {tool.title()} OpenAI-Compatible Settings\n"
        f"Base URL:  {base}/v1\n"
        f"API Key:   iishko-local\n"
        f"Model ID:  {model}  (or auto/abuz, auto/free, auto/keyless, auto/cascade, auto/fusion, auto/swarm)\n"
        f"MCP URL:   {base}/mcp\n"
    )
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    url = f"http://127.0.0.1:{args.port}/health"
    try:
        with urllib.request.urlopen(url, timeout=4) as r:
            d = json.loads(r.read().decode("utf-8"))
        print(f"OK | iishkoRouter LIVE on http://127.0.0.1:{args.port}")
        print(f"   Providers total: {d.get('providers_total')} | Ready now: {d.get('providers_ready')}")
        print(f"   Combos ({len(d.get('combos', []))}): {', '.join(d.get('combos', []))}")
        return 0
    except Exception as exc:
        print(f"NOT RUNNING on http://127.0.0.1:{args.port} ({exc})")
        print("Start it with: python3 iishkorouter/server.py")
        return 1


def cmd_export(args: argparse.Namespace) -> int:
    presets = json.loads(PRESETS_PATH.read_text(encoding="utf-8")) if PRESETS_PATH.exists() else {"providers": []}
    top = [p for p in presets.get("providers", []) if p.get("api_base") or p.get("anthropic_base")][: args.limit]
    if args.target == "omniroute":
        nodes = [
            {
                "id": f"openai-compatible-{p['id']}",
                "name": p["name"],
                "apiType": "openai-compatible",
                "baseUrl": p.get("api_base") or p.get("anthropic_base"),
                "apiKey": "" if p.get("keyless") else f"${{{p.get('env_key', 'API_KEY')}}}",
                "models": p.get("models") or [p.get("default_model", "auto")],
                "notes": f"Abuz {p.get('abuz_score', 0)}/100 · {p.get('quota_summary', '')}",
            }
            for p in top
        ]
        print(json.dumps({"target": "OmniRoute", "customProviderNodes": nodes, "combo": {"name": "iishko-free", "strategy": "fallback", "models": [f"{n['id']}/{n['models'][0]}" for n in nodes]}}, indent=2, ensure_ascii=False))
    else:
        provs = [
            {
                "id": p["id"],
                "name": p["name"],
                "protocol": "anthropic" if (p.get("anthropic_compatible") and not p.get("openai_compatible")) else "openai",
                "baseUrl": p.get("api_base") or p.get("anthropic_base"),
                "apiKey": "free" if p.get("keyless") else f"${{{p.get('env_key', 'API_KEY')}}}",
                "models": p.get("models") or [p.get("default_model", "auto")],
                "limits": p.get("quota_summary", ""),
            }
            for p in top
        ]
        print(json.dumps({"target": "9Router", "customProviders": provs, "combos": [{"name": "iishko-free", "mode": "fallback", "targets": [{"provider": p["id"], "model": p["models"][0]} for p in provs]}]}, indent=2, ensure_ascii=False))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="iishkoRouter CLI — Auto-Setup, Doctor & Config Exporter")
    ap.add_argument("--port", type=int, default=20128)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_set = sub.add_parser("setup", help="Generate or write client config (claude, opencode, codex, cursor, cline)")
    p_set.add_argument("tool", choices=["claude", "opencode", "codex", "cursor", "cline"])
    p_set.add_argument("--model", default="auto/coding")
    p_set.add_argument("--write", action="store_true", help="Write directly to user config file")
    p_set.set_defaults(func=cmd_setup)

    p_doc = sub.add_parser("doctor", help="Check live iishkoRouter health")
    p_doc.set_defaults(func=cmd_doctor)

    p_exp = sub.add_parser("export", help="Export top free providers to OmniRoute or 9Router JSON")
    p_exp.add_argument("target", choices=["omniroute", "9router"])
    p_exp.add_argument("--limit", type=int, default=12)
    p_exp.set_defaults(func=cmd_export)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
