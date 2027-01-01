#!/usr/bin/env python3
"""iishkoRouter v2.0 CLI — Launch gateway, manage multi-key pools, inspect Top for Abuz 2.0,
auto-configure coding CLIs, run live smoke tests, and export OmniRoute/9Router configs.

Always emits `http://127.0.0.1:<port>` (avoids IPv6 `::1` localhost resolution traps in Node/Go CLIs).

Examples:
    iishkorouter start --open
    iishkorouter top --keyless
    iishkorouter keys add groq gsk_YOUR_FREE_KEY
    iishkorouter keys list
    iishkorouter setup claude
    iishkorouter setup opencode --write
    iishkorouter setup codex --write
    iishkorouter test --model auto/keyless
    iishkorouter doctor
    iishkorouter export omniroute
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path
from typing import Any

ROUTER_DIR = Path(__file__).resolve().parent
if str(ROUTER_DIR) not in sys.path:
    sys.path.insert(0, str(ROUTER_DIR))

PRESETS_PATH = ROUTER_DIR / "presets.json"
PROVIDERS_PATH = ROUTER_DIR / "providers.json"


def _load_presets() -> dict[str, Any]:
    if PRESETS_PATH.exists():
        return json.loads(PRESETS_PATH.read_text(encoding="utf-8"))
    return {"providers": [], "combos": {}}


def _load_user_cfg() -> dict[str, Any]:
    if PROVIDERS_PATH.exists():
        try:
            return json.loads(PROVIDERS_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"providers": {}, "combos": {}}


def _save_user_cfg(cfg: dict[str, Any]) -> None:
    PROVIDERS_PATH.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")


def cmd_start(args: argparse.Namespace) -> int:
    presets = _load_presets()
    provs = presets.get("providers", [])
    n_keyless = sum(1 for p in provs if p.get("keyless"))
    combos = list((presets.get("combos") or {}).keys())
    host = args.host
    port = args.port
    url = f"http://127.0.0.1:{port}"

    print("")
    print("  ┌──────────────────────────────────────────────────────────────────┐")
    print("  │  iishkoRouter v2.0  ·  Self-Hosted $0 AI Gateway  (@AlStack)     │")
    print("  ├──────────────────────────────────────────────────────────────────┤")
    print(f"  │  Mission Control UI :  {url + '/':<41s}│")
    print(f"  │  OpenAI Base URL    :  {url + '/v1':<41s}│")
    print(f"  │  Anthropic / Claude :  {url:<41s}│")
    print(f"  │  Built-in MCP URL   :  {url + '/mcp':<41s}│")
    print(f"  │  Preloaded Gateways :  {len(provs)} total ({n_keyless} keyless $0 ready now){'':<12s}│"[:70] + "│")
    print(f"  │  Combos ({len(combos)})         :  {', '.join(combos[:4]):<41s}│")
    print("  └──────────────────────────────────────────────────────────────────┘")
    print("")
    print("  Quick Claude Code:  python3 iishkorouter/cli.py setup claude")
    print("  Add a free key   :  python3 iishkorouter/cli.py keys add groq gsk_...")
    print("  Helper Bot (TG)  :  https://t.me/Iishkorouterbot")
    print("")

    if args.open:
        try:
            webbrowser.open(f"{url}/")
        except Exception:
            pass

    import uvicorn
    from server import app

    uvicorn.run(app, host=host, port=port, log_level="info")
    return 0


def cmd_keys(args: argparse.Namespace) -> int:
    cfg = _load_user_cfg()
    provs_cfg = cfg.setdefault("providers", {})
    presets_by_id = {p["id"]: p for p in _load_presets().get("providers", [])}

    if args.action == "list":
        configured = [(pid, p) for pid, p in provs_cfg.items() if p.get("api_keys")]
        print(f"Configured provider key pools in {PROVIDERS_PATH.name} ({len(configured)} providers):")
        if not configured:
            print("  (none yet — 17+ keyless $0 routes work automatically!)")
            print("  Add a key: python3 iishkorouter/cli.py keys add groq gsk_YOUR_KEY")
        for pid, p in configured:
            keys = p.get("api_keys") or []
            masked = [f"{k[:6]}...{k[-4:]}" if len(k) > 12 else "***" for k in keys]
            print(f"  - {pid:28s} ({len(keys)} key(s)): {', '.join(masked)}")
        return 0

    if not args.provider:
        print("Error: specify provider id (e.g. groq, openrouter, grexlabs, aihubmix, z-ai)")
        return 1

    pid = args.provider.strip().lower()
    if args.action == "add":
        if not args.key:
            print("Error: specify API key: iishkorouter keys add <provider> <api_key>")
            return 1
        meta = presets_by_id.get(pid, {})
        entry = provs_cfg.setdefault(
            pid,
            {
                "name": meta.get("name", pid),
                "api_base": meta.get("api_base", ""),
                "anthropic_base": meta.get("anthropic_base", ""),
                "api_keys": [],
                "enabled": True,
            },
        )
        keys = entry.setdefault("api_keys", [])
        if args.key not in keys:
            keys.append(args.key)
        entry["enabled"] = True
        _save_user_cfg(cfg)
        print(f"Added key to '{pid}' ({len(keys)} key(s) in round-robin pool) -> {PROVIDERS_PATH}")
        if pid not in presets_by_id:
            print(f"Note: '{pid}' is a custom provider id — set api_base in {PROVIDERS_PATH} if not a built-in preset.")
        return 0

    if args.action == "remove":
        if pid in provs_cfg:
            provs_cfg.pop(pid, None)
            _save_user_cfg(cfg)
            print(f"Removed key pool for '{pid}' from {PROVIDERS_PATH}")
        else:
            print(f"No custom keys stored for '{pid}'.")
        return 0

    return 0


def cmd_top(args: argparse.Namespace) -> int:
    provs = _load_presets().get("providers", [])
    if args.keyless:
        provs = [p for p in provs if p.get("keyless")]
    if args.anthropic:
        provs = [p for p in provs if p.get("anthropic_compatible")]
    provs = [p for p in provs if p.get("audit_status") != "waf_403"]
    provs.sort(key=lambda x: (-(x.get("abuz_score") or 0), -(x.get("api_models_count") or 0), x.get("latency_ms") or 99999))
    print(f"Top for Abuz 2.0 — Pre-Wired iishkoRouter Gateways (showing {min(len(provs), args.limit)} of {len(provs)}):\n")
    for idx, p in enumerate(provs[: args.limit], 1):
        tags = []
        if p.get("keyless"):
            tags.append("KEYLESS $0")
        if p.get("anthropic_compatible"):
            tags.append("CLAUDE")
        if p.get("api_models_count"):
            tags.append(f"{p['api_models_count']} models")
        if p.get("latency_ms"):
            tags.append(f"{p['latency_ms']}ms")
        print(f"{idx:2d}. [{p.get('abuz_score', 0):2d} {p.get('abuz_grade', '?')}] {p['name']} (id: {p['id']})  —  {' · '.join(tags)}")
        print(f"    Base: {p.get('api_base') or p.get('anthropic_base') or p.get('url')}")
        if p.get("quota_summary"):
            print(f"    Free: {p['quota_summary']}")
    return 0


def cmd_test(args: argparse.Namespace) -> int:
    url = f"http://127.0.0.1:{args.port}/v1/chat/completions"
    body = json.dumps({
        "model": args.model,
        "messages": [{"role": "user", "content": args.prompt}],
        "max_tokens": 96,
        "stream": False,
    }).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json", "Authorization": "Bearer iishko-local"},
        method="POST",
    )
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            dt = int((time.perf_counter() - t0) * 1000)
            cache = r.headers.get("X-Iishko-Cache", "MISS")
            data = json.loads(r.read().decode("utf-8"))
        meta = data.get("_iishko") or {}
        content = ((data.get("choices") or [{}])[0].get("message") or {}).get("content", "")
        print(f"OK ({dt} ms) | Cache: {cache} | Provider: {meta.get('provider', '?')} | Model: {data.get('model', args.model)} | Cost: $0.00")
        print(f"Reply: {content.strip()}")
        return 0
    except Exception as exc:
        print(f"TEST FAILED against {url}: {exc}")
        print("Make sure iishkoRouter is running: python3 iishkorouter/cli.py start")
        return 1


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
        print("Start it with: python3 iishkorouter/cli.py start")
        return 1


def cmd_export(args: argparse.Namespace) -> int:
    presets = _load_presets()
    top = [p for p in presets.get("providers", []) if (p.get("api_base") or p.get("anthropic_base")) and p.get("audit_status") != "waf_403"][: args.limit]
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
    ap = argparse.ArgumentParser(description="iishkoRouter v2.0 CLI — Launch, Key Pools, Top Abuz, Auto-Setup & Export")
    ap.add_argument("--port", type=int, default=20128)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_st = sub.add_parser("start", help="Launch iishkoRouter gateway + Obsidian Mission Control UI")
    p_st.add_argument("--host", default="127.0.0.1")
    p_st.add_argument("--open", action="store_true", help="Open Mission Control UI in default browser")
    p_st.set_defaults(func=cmd_start)

    p_k = sub.add_parser("keys", help="Manage multi-key pools in providers.json (add, list, remove)")
    p_k.add_argument("action", choices=["add", "list", "remove"])
    p_k.add_argument("provider", nargs="?", default="")
    p_k.add_argument("key", nargs="?", default="")
    p_k.set_defaults(func=cmd_keys)

    p_t = sub.add_parser("top", help="Show Top for Abuz 2.0 ranked pre-wired gateways")
    p_t.add_argument("--limit", "-n", type=int, default=15)
    p_t.add_argument("--keyless", "-k", action="store_true")
    p_t.add_argument("--anthropic", "-a", action="store_true")
    p_t.set_defaults(func=cmd_top)

    p_ts = sub.add_parser("test", help="Fire a live smoke test request against running iishkoRouter")
    p_ts.add_argument("--model", default="auto/keyless")
    p_ts.add_argument("--prompt", default="Reply with OK and your model name in 5 words.")
    p_ts.set_defaults(func=cmd_test)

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
