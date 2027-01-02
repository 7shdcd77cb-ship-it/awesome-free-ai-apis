#!/usr/bin/env python3
"""iishkoRouter v4.1 CLI — Launch Glyph-Dark Studio gateway, manage multi-key pools,
auto-configure 16 IDEs/CLIs in 1 command (with .iishko.bak backups & rollback),
run 7-Layer Forensic Authenticity probes (OpenAI + Anthropic), and live smoke tests.

Always emits `http://127.0.0.1:<port>` (avoids IPv6 `::1` localhost resolution traps in Node/Go CLIs).

Examples:
    iishkorouter start --open
    iishkorouter setup --all
    iishkorouter setup claude-code --write
    iishkorouter restore --all
    iishkorouter verify https://api.kilo.ai/api/gateway kilo-auto/free
    iishkorouter top --keyless
    iishkorouter keys add grexlabs YOUR_FREE_KEY
    iishkorouter test --model auto/keyless
    iishkorouter doctor
"""
from __future__ import annotations

import argparse
import asyncio
import difflib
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

try:
    from version import VERSION
except ImportError:
    from iishkorouter.version import VERSION

PRESETS_PATH = ROUTER_DIR / "presets.json"
PROVIDERS_PATH = ROUTER_DIR / "providers.json"


def _load_presets() -> dict[str, Any]:
    if PRESETS_PATH.exists():
        return json.loads(PRESETS_PATH.read_text(encoding="utf-8"))
    return {"providers": [], "combos": {}}


def _load_user_cfg() -> dict[str, Any]:
    if not PROVIDERS_PATH.exists():
        return {"providers": {}, "combos": {}}
    try:
        cfg = json.loads(PROVIDERS_PATH.read_text(encoding="utf-8"))
    except ValueError as exc:
        # Starting over would overwrite the file and lose every key in it
        raise SystemExit(f"Error: {PROVIDERS_PATH} is not valid JSON ({exc}). Fix it first, nothing was changed.") from exc
    if not isinstance(cfg, dict):
        raise SystemExit(f"Error: {PROVIDERS_PATH} must hold a JSON object. Nothing was changed.")
    return cfg


def _save_user_cfg(cfg: dict[str, Any]) -> None:
    from config_patch import write_atomic

    write_atomic(PROVIDERS_PATH, (json.dumps(cfg, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))  # keys inside: a new file is 0600


def _builtin_providers() -> dict[str, dict[str, Any]]:
    from features import DIRECT_VENDORS, UNCENSORED_HOSTED, WEB_COOKIE_PROVIDERS

    return {p["id"]: p for p in (*DIRECT_VENDORS, *UNCENSORED_HOSTED, *WEB_COOKIE_PROVIDERS, *_load_presets().get("providers", []))}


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
    print(f"  │  iishkoRouter v{VERSION} · Hardened Studio & $0 AI Gateway (@AlStack)│")
    print("  ├──────────────────────────────────────────────────────────────────┤")
    print(f"  │  Studio Dashboard   :  {url + '/':<41s}│")
    print(f"  │  OpenAI Base URL    :  {url + '/v1':<41s}│")
    print(f"  │  Anthropic / Claude :  {url:<41s}│")
    print(f"  │  Built-in MCP URL   :  {url + '/mcp':<41s}│")
    print(f"  │  Preloaded Gateways :  {len(provs)} total ({n_keyless} keyless $0 ready now){'':<12s}│"[:70] + "│")
    print(f"  │  Combos ({len(combos)})         :  {', '.join(combos[:4]):<41s}│")
    print("  └──────────────────────────────────────────────────────────────────┘")
    print("")
    print("  Auto-setup 16 IDEs :  iishkorouter setup --all")
    print("  7L Forensic Check  :  iishkorouter verify https://api.kilo.ai/api/gateway kilo-auto/free")
    print("  Helper Bot (TG)    :  https://t.me/Iishkorouterbot  |  Free Models: https://t.me/iishkoai")
    print("")

    if args.open:
        try:
            webbrowser.open(f"{url}/")
        except Exception:
            pass

    from server import serve

    serve(host, port)
    return 0


def cmd_keys(args: argparse.Namespace) -> int:
    cfg = _load_user_cfg()
    provs_cfg = cfg.setdefault("providers", {})

    if args.action == "list":
        configured = [(pid, p) for pid, p in provs_cfg.items() if p.get("api_keys")]
        print(f"Configured provider key pools in {PROVIDERS_PATH.name} ({len(configured)} providers):")
        if not configured:
            print("  (none yet — live keyless $0 routes work automatically!)")
            print("  Add a key: iishkorouter keys add grexlabs YOUR_FREE_KEY")
        for pid, p in configured:
            keys = p.get("api_keys") or []
            masked = [f"{k[:6]}...{k[-4:]}" if len(k) > 12 else "***" for k in keys]
            print(f"  - {pid:28s} ({len(keys)} key(s)): {', '.join(masked)}")
        return 0

    if not args.provider:
        print("Error: specify provider id (e.g. silvr-ai, grexlabs, aihubmix, openrouter, groq)")
        return 1

    from features import resolve_provider_id

    pid = args.provider.strip().lower()
    builtin = _builtin_providers()
    known = resolve_provider_id(pid, builtin)
    if args.action == "add":
        if not args.key:
            print("Error: specify API key: iishkorouter keys add <provider> <api_key>")
            return 1
        if not known and not (provs_cfg.get(pid) or {}).get("api_base"):
            near = difflib.get_close_matches(pid, builtin, n=3, cutoff=0.5)
            print(f"Error: no provider '{pid}'." + (f" Did you mean: {', '.join(near)}?" if near else ""))
            print(f"For your own gateway add it in the dashboard, or put \"{pid}\": {{\"api_base\": \"https://.../v1\"}} under \"providers\" in {PROVIDERS_PATH}")
            return 1
        pid = known or pid
        entry = provs_cfg.setdefault(pid, {"name": builtin.get(pid, {}).get("name", pid), "api_keys": [], "enabled": True})
        keys = entry.setdefault("api_keys", [])
        if args.key not in keys:
            keys.append(args.key)
        entry["enabled"] = True
        _save_user_cfg(cfg)
        print(f"Added key to '{pid}' ({len(keys)} key(s) in round-robin pool) -> {PROVIDERS_PATH}")
        print("Restart the router to pick it up.")
        return 0

    if args.action == "remove":
        pid = pid if pid in provs_cfg else known
        if pid in provs_cfg:
            provs_cfg.pop(pid, None)
            _save_user_cfg(cfg)
            print(f"Removed key pool for '{pid}' from {PROVIDERS_PATH}")
        else:
            print(f"No custom keys stored for '{args.provider}'.")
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
        print(f"OK ({dt} ms) | Cache: {cache} | Provider: {meta.get('provider', '?')} | Model: {data.get('model', args.model)}")
        print(f"Reply: {content.strip()}")
        return 0
    except Exception as exc:
        print(f"TEST FAILED against {url}: {exc}")
        print("Make sure iishkoRouter is running: iishkorouter start")
        return 1


TOOL_ALIASES = {
    "claude": "claude-code",
    "cursor": "cursor-mcp",
    "windsurf": "windsurf-mcp",
    "env": "universal-env",
    "shell": "shell-rc",
    "mcp": "project-mcp",
}


KEYLESS_NOTE = (
    "Without your own keys the auto/* combos are answered by keyless gateways (Kilo, Vireonix, FLM Stonechat):\n"
    "they choose the model themselves, and your code goes to them. Add a key: iishkorouter keys add <provider> <key>"
)


def cmd_setup(args: argparse.Namespace) -> int:
    from features import CLIToolManager

    mgr = CLIToolManager(port=args.port)
    model = args.model or "auto/coding"

    if args.list:
        tools = mgr.status(combo=model)
        print(f"16 Supported 1-Click Auto-Config Targets (model={model}, port={args.port}):\n")
        for t in tools:
            flag = "CONFIGURED" if t["configured"] else ("DETECTED" if t["installed"] else "available")
            print(f"  - {t['id']:16s} [{flag:10s}] {t['name']} -> {t['path']}")
        print("\nRun `iishkorouter setup --all` to configure all detected tools (undo: `iishkorouter restore --all`).")
        print("`shell-rc` is never part of --all: it redirects every OpenAI/Anthropic SDK started from your shell.")
        return 0

    if args.all:
        mode = "all" if args.force_all else "detected"
        res = mgr.apply_all(combo=model, mode=mode)
        print(f"[OK] Auto-configured {res['applied_count']} target(s) (mode={mode}, combo={model}, undo: `iishkorouter restore --all`):")
        for item in res["applied"]:
            print(f"  + {item['name']}: {item['path']}")
            if item.get("note"):
                print(f"      {item['note']}")
        for err in res["errors"]:
            print(f"  ! {err['error']}")
        print(KEYLESS_NOTE)
        return 1 if res["errors"] else 0

    if not args.tool:
        print("Specify a tool id (e.g. `claude-code`, `cursor-mcp`, `opencode`, `codex`) or pass `--all` / `--list`.")
        return 1

    tid = TOOL_ALIASES.get(args.tool.lower(), args.tool.lower())
    if args.write:
        res = mgr.apply(tid, combo=model)
        if res.get("ok"):
            print(f"[OK] Configured {res['name']} -> {res['path']} (undo: `iishkorouter restore {tid}`)")
            if res.get("note"):
                print(res["note"])
            print(KEYLESS_NOTE)
            return 0
        print(f"[ERR] {res['error']}")
        if res.get("snippet"):
            print(f"\n{res['snippet']}")
        return 1

    try:
        snip = mgr.snippet_for(tid, combo=model)
    except KeyError:
        print(f"[ERR] Unknown tool '{tid}'. Run `iishkorouter setup --list`.")
        return 1
    print(f"# Preview for {tid} (pass --write to merge it into your config, undo with `iishkorouter restore {tid}`):\n")
    print(snip)
    return 0


def cmd_restore(args: argparse.Namespace) -> int:
    from features import CLIToolManager

    mgr = CLIToolManager(port=args.port)
    if args.all:
        res = mgr.restore_all()
        print(f"[OK] Removed iishkoRouter from {res['restored_count']} config(s). Your own later edits were kept.")
        for err in res["errors"]:
            print(f"  ! {err['error']}")
        return 1 if res["errors"] else 0
    if not args.tool:
        print("Specify a tool id or pass `--all`.")
        return 1
    tid = TOOL_ALIASES.get(args.tool.lower(), args.tool.lower())
    res = mgr.restore(tid)
    if not res["ok"]:
        print(f"[ERR] {res['error']}")
        return 1
    print(f"[OK] {tid}: " + (f"restored {res['restored']}" if res.get("restored") else f"removed {res['removed']} (it did not exist before)"))
    if res.get("kept"):
        print(f"  Changed by you since, left as is: {', '.join(res['kept'])}")
    if res.get("edited_copy"):
        print(f"  Your edited version was saved to {res['edited_copy']}")
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    from v34_tools import run_authenticity_probe

    print(f"Running 7-Layer Forensic Authenticity Probe -> {args.base_url} (claimed: {args.model}) ...")
    res = asyncio.run(
        run_authenticity_probe(
            base_url=args.base_url,
            claimed_model=args.model,
            api_key=args.key or "",
            provider_id=args.base_url,
        )
    )
    print(f"\nVerdict : {res.get('verdict')} ({res.get('authenticity_score', 0)}/100)")
    print(f"Proto   : {str(res.get('protocol') or 'openai').upper()} | Returned: {res.get('returned_model') or '—'} | Vendor: {res.get('expected_vendor')}")
    print(f"Metrics : {res.get('avg_latency_ms', 0)}ms | ~{res.get('tokens_per_sec', 0)} tok/s | Bloat: +{res.get('wrapper_bloat_tokens', 0)} tok\n")
    for ch in res.get("checks", []):
        print(f"  [{ch.get('status','?').upper():4s}] {ch.get('signal')}: {ch.get('detail')}")
    return 0 if res.get("ok") else 1


def cmd_doctor(args: argparse.Namespace) -> int:
    url = f"http://127.0.0.1:{args.port}/health"
    try:
        with urllib.request.urlopen(url, timeout=4) as r:
            d = json.loads(r.read().decode("utf-8"))
        print(f"OK | iishkoRouter v{d.get('version', VERSION)} LIVE on http://127.0.0.1:{args.port}")
        print(f"   Providers total: {d.get('providers_total')} | Ready now: {d.get('providers_ready')}")
        print(f"   Combos ({len(d.get('combos', []))}): {', '.join(d.get('combos', []))}")
        return 0
    except Exception as exc:
        print(f"NOT RUNNING on http://127.0.0.1:{args.port} ({exc})")
        print("Start it with: iishkorouter start")
        return 1


def cmd_export(args: argparse.Namespace) -> int:
    presets = _load_presets()
    top = [p for p in presets.get("providers", []) if (p.get("api_base") or p.get("anthropic_base")) and p.get("audit_status") != "waf_403"][: args.limit]
    if args.target in ("nodes", "omniroute"):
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
        print(json.dumps({"format": "nodes-v1", "customProviderNodes": nodes, "combo": {"name": "iishko-free", "strategy": "fallback", "models": [f"{n['id']}/{n['models'][0]}" for n in nodes]}}, indent=2, ensure_ascii=False))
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
        print(json.dumps({"format": "pool-v1", "customProviders": provs, "combos": [{"name": "iishko-free", "mode": "fallback", "targets": [{"provider": p["id"], "model": p["models"][0]} for p in provs]}]}, indent=2, ensure_ascii=False))
    return 0


def cmd_chat(args: argparse.Namespace) -> int:
    """Interactive live streaming SSE terminal REPL against running iishkoRouter."""
    import httpx

    base = f"http://127.0.0.1:{args.port}"
    model = args.model
    history: list[dict[str, str]] = []
    if args.system:
        history.append({"role": "system", "content": args.system})

    print(f"\n  iishkoRouter v{VERSION} Live Chat REPL -> {base} (model: {model})")
    print("  Commands: /model <name> | /combos | /clear | /quit\n")

    with httpx.Client(timeout=httpx.Timeout(90.0, connect=8.0)) as client:
        while True:
            try:
                user_in = input(f"[{model}] > ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nBye.")
                return 0
            if not user_in:
                continue
            if user_in in ("/quit", "/exit", "exit", "quit"):
                return 0
            if user_in == "/clear":
                history = [{"role": "system", "content": args.system}] if args.system else []
                print("  (history cleared)\n")
                continue
            if user_in == "/combos":
                try:
                    d = client.get(f"{base}/api/combos", timeout=5.0).json()
                    for cname, cfg in (d.get("combos") or {}).items():
                        print(f"  - {cname:<18s} [{cfg.get('strategy','fallback'):13s}] {cfg.get('description','')[:60]}")
                except Exception as exc:
                    print(f"  [ERR] {exc}")
                print("")
                continue
            if user_in.startswith("/model "):
                model = user_in.split(" ", 1)[1].strip() or model
                print(f"  Switched model -> {model}\n")
                continue

            history.append({"role": "user", "content": user_in})
            t0 = time.perf_counter()
            ttft = 0
            acc: list[str] = []
            try:
                with client.stream(
                    "POST",
                    f"{base}/v1/chat/completions",
                    headers={"Authorization": "Bearer iishko-local", "Content-Type": "application/json"},
                    json={"model": model, "messages": history[-12:], "stream": True, "max_tokens": args.max_tokens},
                ) as resp:
                    if resp.status_code != 200:
                        err = resp.read().decode("utf-8", errors="ignore")[:220]
                        print(f"  [HTTP {resp.status_code}] {err}\n")
                        history.pop()
                        continue
                    prov = resp.headers.get("X-Iishko-Provider", "gateway")
                    used = resp.headers.get("X-Iishko-Model", model)
                    strat = resp.headers.get("X-Iishko-Strategy", "")
                    for raw in resp.iter_lines():
                        ln = raw.strip()
                        if not ln.startswith("data:"):
                            continue
                        ds = ln[5:].strip()
                        if ds == "[DONE]":
                            break
                        try:
                            ch = json.loads(ds)
                            delta = ((ch.get("choices") or [{}])[0].get("delta") or {})
                            tok = delta.get("content") or ""
                            if tok:
                                if not ttft:
                                    ttft = int((time.perf_counter() - t0) * 1000)
                                acc.append(tok)
                                sys.stdout.write(tok)
                                sys.stdout.flush()
                        except Exception:
                            pass
                wall = max(0.05, time.perf_counter() - t0)
                full = "".join(acc)
                tok_est = max(1, len(full) // 4)
                history.append({"role": "assistant", "content": full})
                print(f"\n  [{prov}/{used} · {strat or 'sse'} · TTFT {ttft}ms · ~{tok_est/wall:.1f} tok/s]\n")
            except Exception as exc:
                print(f"\n  [ERR] {exc}\n")
                if history and history[-1]["role"] == "user":
                    history.pop()


def cmd_bench(args: argparse.Namespace) -> int:
    """Run live parallel keyless gateway benchmark against running iishkoRouter."""
    url = f"http://127.0.0.1:{args.port}/api/providers/verify-keyless?limit={args.limit}"
    req = urllib.request.Request(url, data=b"{}", headers={"Content-Type": "application/json"}, method="POST")
    print(f"Benchmarking top {args.limit} keyless gateways via http://127.0.0.1:{args.port} ...")
    try:
        with urllib.request.urlopen(req, timeout=35) as r:
            d = json.loads(r.read().decode("utf-8"))
    except Exception as exc:
        print(f"[ERR] Is iishkoRouter running? ({exc})")
        return 1
    results = sorted(d.get("results") or [], key=lambda x: (0 if x.get("ok") else 1, x.get("latency_ms", 99999)))
    print(f"\nAlive: {d.get('alive', 0)} / {d.get('checked', 0)}\n")
    print(f"{'PROVIDER':<22s} {'STATUS':<8s} {'LATENCY':>9s}  {'MODEL':<26s} {'DETAIL'}")
    print("-" * 92)
    for row in results:
        st = f"200 OK" if row.get("ok") else f"ERR {row.get('status', 0)}"
        detail = (row.get("reply") or row.get("error") or "").replace("\n", " ")[:36]
        print(f"{str(row.get('provider','')):<22s} {st:<8s} {int(row.get('latency_ms',0)):>7d}ms  {str(row.get('model',''))[:26]:<26s} {detail}")
    return 0


def cmd_watch(args: argparse.Namespace) -> int:
    """Live tail of /api/events SSE telemetry stream in terminal."""
    import httpx

    url = f"http://127.0.0.1:{args.port}/api/events"
    print(f"Watching live iishkoRouter events on {url} (Ctrl+C to stop) ...\n")
    try:
        with httpx.Client(timeout=None) as client:
            with client.stream("GET", url) as resp:
                for raw in resp.iter_lines():
                    ln = raw.strip()
                    if not ln.startswith("data:"):
                        continue
                    try:
                        ev = json.loads(ln[5:].strip())
                    except Exception:
                        continue
                    if ev.get("type") == "hello":
                        print("  [CONNECTED] gateway SSE stream live")
                        continue
                    ts = time.strftime("%H:%M:%S", time.localtime(ev.get("ts") or time.time()))
                    if ev.get("type") in ("circuit_open", "health_degraded"):
                        print(f"  [{ts}] ALERT {ev.get('type')} | {ev.get('provider_id')} | {ev.get('error') or ev.get('status')}")
                    else:
                        ok_s = "OK " if ev.get("ok") else "ERR"
                        print(
                            f"  [{ts}] {ok_s} {ev.get('status_code',200):>3} | "
                            f"{str(ev.get('provider_id','')):<18s} | {str(ev.get('model',''))[:24]:<24s} | "
                            f"{int(ev.get('latency_ms',0)):>5d}ms | saved={int(ev.get('saved_tokens',0))} | {ev.get('decision','')[:40]}"
                        )
    except KeyboardInterrupt:
        print("\nStopped.")
        return 0
    except Exception as exc:
        print(f"[ERR] {exc}")
        return 1
    return 0


def cmd_sync(args: argparse.Namespace) -> int:
    """Export or import full iishkoRouter sync bundle (combos, aliases, settings, keys)."""
    base = f"http://127.0.0.1:{args.port}"
    target = Path(args.file)
    if args.action == "export":
        req = urllib.request.Request(f"{base}/api/sync/export")
        if args.secrets:  # the router gives keys only to somebody who can read its token file
            from engine import DB_PATH
            from security import AdminAuth

            req = urllib.request.Request(f"{base}/api/sync/export?include_secrets=true", headers={"X-Iishko-Admin-Token": AdminAuth(DB_PATH.parent).token})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                raw = r.read()
            from config_patch import write_atomic

            write_atomic(target, raw)  # a new file is 0600: there may be keys inside
            print(f"[OK] Exported sync bundle -> {target} (include_secrets={bool(args.secrets)})")
            return 0
        except Exception as exc:
            print(f"[ERR] Export failed: {exc}")
            return 1
    else:
        if not target.is_file():
            print(f"[ERR] File not found: {target}")
            return 1
        data = target.read_bytes()
        req = urllib.request.Request(f"{base}/api/sync/import", data=data, headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                res = json.loads(r.read().decode("utf-8"))
            print(f"[OK] Imported sync bundle: {res.get('applied')}")
            return 0
        except Exception as exc:
            print(f"[ERR] Import failed: {exc}")
            return 1


def cmd_cookies(args: argparse.Namespace) -> int:
    """Manage real Web-Cookie & Browser-Session providers (list, add from string/@file, live test)."""
    from cookie_adapters import HAS_CURL_CFFI, WEB_COOKIE_PROVIDERS, parse_cookie_blob
    from features import resolve_provider_id

    if args.action == "list":
        cfg = _load_user_cfg().get("providers") or {}
        print(f"Web-Cookie & Browser-Session Platforms ({len(WEB_COOKIE_PROVIDERS)} real protocol adapters · curl_cffi={'YES' if HAS_CURL_CFFI else 'no (pip install curl_cffi)'}):\n")
        for idx, wc in enumerate(WEB_COOKIE_PROVIDERS, 1):
            pid = wc["id"]
            n_keys = len((cfg.get(pid) or {}).get("api_keys") or [])
            st = f"SAVED({n_keys})" if n_keys else "ready-to-add"
            tools = " · TOOLS" if wc.get("supports_tools") else ""
            cf = " · CF-TLS" if wc.get("needs_cf_tls") else ""
            print(f"{idx:2d}. {pid:<24s} [{st:<12s}] adapter={wc['protocol_adapter']:<18s}{tools}{cf}")
            print(f"    {wc['name']} — {wc['cookie_hint']}")
        print("\nAdd a session:  iishkorouter cookies add claude-web 'sessionKey=sk-ant-sid01-...'")
        print("Or from file :  iishkorouter cookies add auto @cookies.txt   (supports EditThisCookie JSON, Netscape cookies.txt, DevTools cURL)")
        return 0

    if args.action == "add":
        if not args.cookie:
            print("Error: pass cookie string or @path/to/cookies.json|cookies.txt")
            return 1
        raw_val = args.cookie
        if raw_val.startswith("@"):
            p_file = Path(raw_val[1:]).expanduser()
            if not p_file.is_file():
                print(f"Error: file not found: {p_file}")
                return 1
            raw_val = p_file.read_text(encoding="utf-8", errors="ignore")
        builtin = _builtin_providers()
        hint_pid = "" if (not args.provider or args.provider.lower() == "auto") else (resolve_provider_id(args.provider, builtin) or args.provider.lower())
        parsed = parse_cookie_blob(raw_val, hint_pid)
        pid = hint_pid or str(parsed.get("provider_id") or "")
        if not pid or pid not in builtin or builtin[pid].get("protocol_adapter") is None:
            print(f"Error: could not determine Web-Cookie platform (parsed={parsed.get('format')}). Run `iishkorouter cookies list` and pass provider id explicitly.")
            return 1
        cookie_hdr = str(parsed.get("cookie") or raw_val).strip()
        cfg = _load_user_cfg()
        provs_cfg = cfg.setdefault("providers", {})
        entry = provs_cfg.setdefault(pid, {"name": builtin[pid].get("name", pid), "api_keys": [], "enabled": True})
        keys = entry.setdefault("api_keys", [])
        if cookie_hdr not in keys:
            keys.append(cookie_hdr)
        cbase = (args.base or parsed.get("api_base") or "").strip()
        if cbase:
            entry["api_base"] = cbase.rstrip("/")
        entry["enabled"] = True
        _save_user_cfg(cfg)
        names = ", ".join(parsed.get("cookie_names") or []) or "session-token"
        print(f"[OK] Saved {parsed.get('format', 'raw')} session to '{pid}' (cookies: {names}) -> {PROVIDERS_PATH}")
        if cbase:
            print(f"     Custom Base URL: {cbase}")
        print(f"Test live (with router running): iishkorouter cookies test {pid}")
        return 0

    if args.action == "test":
        if not args.provider:
            print("Error: specify provider id, e.g. `iishkorouter cookies test claude-web`")
            return 1
        payload = json.dumps({"provider_id": args.provider, "cookie": args.cookie or "", "custom_base": args.base or ""}).encode("utf-8")
        req = urllib.request.Request(
            f"http://127.0.0.1:{args.port}/api/cookies/test",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                d = json.loads(r.read().decode("utf-8"))
        except Exception as exc:
            print(f"[ERR] Failed to reach iishkoRouter on port {args.port}: {exc}")
            return 1
        ok = bool(d.get("ok"))
        print(f"[{'OK' if ok else 'FAIL'}] {d.get('provider_id', args.provider)} (adapter={d.get('adapter', '?')}) | HTTP {d.get('status', 0)} | {d.get('latency_ms', 0)}ms")
        if d.get("account"):
            print(f"  Account: {d['account']}")
        print(f"  Detail : {d.get('detail', '')}")
        if d.get("needs_curl_cffi"):
            print("  Tip    : Install Chrome TLS impersonation with `pip install curl_cffi`")
        return 0 if ok else 1
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=f"iishkoRouter v{VERSION} CLI — Gateway, Live Chat REPL, Web-Cookie Sessions, Bench, Watch, 16-Tool Auto-Config & 7L Forensic Verify")
    ap.add_argument("--port", type=int, default=20128)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_st = sub.add_parser("start", help=f"Launch iishkoRouter v{VERSION} gateway + Glyph-Dark Studio UI")
    p_st.add_argument("--host", default="127.0.0.1")
    p_st.add_argument("--open", action="store_true", help="Open Studio UI in default browser")
    p_st.set_defaults(func=cmd_start)

    p_ch = sub.add_parser("chat", help="Interactive live SSE streaming terminal chat REPL")
    p_ch.add_argument("--model", "-m", default="auto/fastest")
    p_ch.add_argument("--system", "-s", default="")
    p_ch.add_argument("--max-tokens", type=int, default=1024)
    p_ch.set_defaults(func=cmd_chat)

    p_bn = sub.add_parser("bench", help="Live parallel latency benchmark across $0 keyless gateways")
    p_bn.add_argument("--limit", "-n", type=int, default=6)
    p_bn.set_defaults(func=cmd_bench)

    p_wt = sub.add_parser("watch", help="Live terminal tail of /api/events SSE telemetry stream")
    p_wt.set_defaults(func=cmd_watch)

    p_sy = sub.add_parser("sync", help="Export or import full cross-device sync bundle JSON")
    p_sy.add_argument("action", choices=["export", "import"])
    p_sy.add_argument("file", help="Path to JSON bundle file")
    p_sy.add_argument("--secrets", action="store_true", help="Include raw API keys on export")
    p_sy.set_defaults(func=cmd_sync)

    p_k = sub.add_parser("keys", help="Manage multi-key pools in providers.json (add, list, remove)")
    p_k.add_argument("action", choices=["add", "list", "remove"])
    p_k.add_argument("provider", nargs="?", default="")
    p_k.add_argument("key", nargs="?", default="")
    p_k.set_defaults(func=cmd_keys)

    p_ck = sub.add_parser("cookies", help="Manage 44 real Web-Cookie & browser-session providers (list, add, test)")
    p_ck.add_argument("action", choices=["list", "add", "test"])
    p_ck.add_argument("provider", nargs="?", default="", help="Provider id (e.g. claude-web, chatgpt-web, gemini-web, or 'auto')")
    p_ck.add_argument("cookie", nargs="?", default="", help="Cookie header, DevTools cURL, token, or @path/to/cookies.json|txt")
    p_ck.add_argument("--base", default="", help="Custom Base URL (for openwebui-cookie / newapi-cookie-bridge)")
    p_ck.set_defaults(func=cmd_cookies)

    p_t = sub.add_parser("top", help="Show Top for Abuz 2.0 ranked pre-wired gateways")
    p_t.add_argument("--limit", "-n", type=int, default=15)
    p_t.add_argument("--keyless", "-k", action="store_true")
    p_t.add_argument("--anthropic", "-a", action="store_true")
    p_t.set_defaults(func=cmd_top)

    p_ts = sub.add_parser("test", help="Fire a live smoke test request against running iishkoRouter")
    p_ts.add_argument("--model", default="auto/fastest")
    p_ts.add_argument("--prompt", default="Reply with OK and your model name in 5 words.")
    p_ts.set_defaults(func=cmd_test)

    p_set = sub.add_parser("setup", help="1-click auto-configure 16 IDEs/CLIs with .iishko.bak backup")
    p_set.add_argument("tool", nargs="?", default="", help="Tool id (claude-code, cursor-mcp, codex, opencode, cline, windsurf-mcp, zed, continue, aider, ...)")
    p_set.add_argument("--model", default="auto/coding")
    p_set.add_argument("--write", action="store_true", help="Write directly to user config file (saves .iishko.bak)")
    p_set.add_argument("--all", action="store_true", help="Configure all detected IDEs/CLIs on this machine in 1 shot")
    p_set.add_argument("--force-all", action="store_true", help="With --all, write configs even for tools not yet installed")
    p_set.add_argument("--list", action="store_true", help="List all 16 auto-config targets and detection status")
    p_set.set_defaults(func=cmd_setup)

    p_res = sub.add_parser("restore", help="Rollback auto-configured IDE/CLI files from .iishko.bak backups")
    p_res.add_argument("tool", nargs="?", default="")
    p_res.add_argument("--all", action="store_true", help="Restore all backed-up tool configs")
    p_res.set_defaults(func=cmd_restore)

    p_ver = sub.add_parser("verify", help="Run 7-Layer Forensic Authenticity Probe against any OpenAI or Anthropic endpoint")
    p_ver.add_argument("base_url", help="Base URL (e.g. https://api.kilo.ai/api/gateway or https://api.anthropic.com)")
    p_ver.add_argument("model", help="Claimed model ID (e.g. claude-opus-5-6 or kilo-auto/free)")
    p_ver.add_argument("key", nargs="?", default="", help="Optional API key (leave empty for keyless)")
    p_ver.set_defaults(func=cmd_verify)

    p_doc = sub.add_parser("doctor", help="Check live iishkoRouter health")
    p_doc.set_defaults(func=cmd_doctor)

    p_exp = sub.add_parser("export", help="Export top free providers as JSON (nodes or pool format)")
    p_exp.add_argument("target", choices=["nodes", "pool"])
    p_exp.add_argument("--limit", type=int, default=12)
    p_exp.set_defaults(func=cmd_export)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
