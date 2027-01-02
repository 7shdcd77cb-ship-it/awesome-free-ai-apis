#!/usr/bin/env python3
"""Instant zero-dependency CLI search across the whole catalog + Deep Model & Quota Search + Gateway Config Exporter.

Examples:
    python3 scripts/find.py flux
    python3 scripts/find.py --model deepseek
    python3 scripts/find.py --model "opus 5.6" --no-card
    python3 scripts/find.py --families
    python3 scripts/find.py --model qwen --export alstack
    python3 scripts/find.py --model claude --anthropic --export omniroute
    python3 scripts/find.py --model gemini --export 9router
    python3 scripts/find.py --dept 02 --keyless
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOG_PATH = ROOT / "data/catalog.json"
MODELS_INDEX_PATH = ROOT / "data/models_index.json"


def export_configs(kind: str, items: list[dict], combo_name: str = "free-stack") -> str:
    usable = [p for p in items if p.get("api_base") or p.get("anthropic_base")][:12]
    if not usable:
        usable = items[:8]

    if kind in ("alstack", "iishkorouter"):
        cfg = {
            "gateway": "iishkoRouter",
            "listen": "http://127.0.0.1:20128/v1",
            "combos": {
                combo_name: {
                    "strategy": "abuz-rank",
                    "token_saver": True,
                    "members": [
                        {
                            "provider": p["id"],
                            "model": (p.get("models_sample") or ["auto"])[0],
                        }
                        for p in usable
                    ],
                }
            },
            "providers": {
                p["id"]: {
                    "name": p["name"],
                    "api_base": p.get("api_base", ""),
                    "anthropic_base": p.get("anthropic_base", ""),
                    "api_keys": [] if p.get("signup") == "no_account" else ["PASTE_YOUR_FREE_KEY_HERE"],
                    "keyless": p.get("signup") == "no_account",
                    "abuz_score": p.get("abuz_score", 70),
                    "quota_summary": (p.get("quota") or {}).get("summary", p.get("limits", "")),
                    "enabled": True,
                }
                for p in usable
            },
        }
        return json.dumps(cfg, ensure_ascii=False, indent=2)

    if kind == "omniroute":
        nodes = []
        combo_members = []
        for p in usable:
            is_anth = bool(p.get("anthropic_compatible") and p.get("anthropic_base") and not p.get("api_base"))
            node_id = f"{'anthropic' if is_anth else 'openai'}-compatible-{p['id']}"
            model_id = (p.get("models_sample") or ["auto"])[0]
            nodes.append({
                "id": node_id,
                "name": p["name"],
                "apiType": "anthropic-compatible" if is_anth else "openai-compatible",
                "baseUrl": p.get("anthropic_base") if is_anth else (p.get("api_base") or p.get("url")),
                "apiKey": "" if p.get("signup") == "no_account" else f"${{{p['id'].upper().replace('-', '_')}_API_KEY}}",
                "models": p.get("models_sample") or [model_id],
                "notes": (p.get("quota") or {}).get("summary", p.get("limits", "")),
            })
            combo_members.append(f"{node_id}/{model_id}")
        return json.dumps(
            {
                "target": "OmniRoute (http://localhost:20128/v1)",
                "customProviderNodes": nodes,
                "combo": {"name": combo_name, "strategy": "fallback", "models": combo_members},
                "opencode_snippet": {
                    "$schema": "https://opencode.ai/config.json",
                    "provider": {
                        "omniroute": {
                            "npm": "@ai-sdk/openai-compatible",
                            "options": {"baseURL": "http://localhost:20128/v1", "apiKey": "sk_omniroute"},
                            "models": {combo_name: {"name": f"OmniRoute {combo_name}"}},
                        }
                    },
                    "model": f"omniroute/{combo_name}",
                },
            },
            ensure_ascii=False,
            indent=2,
        )

    if kind == "9router":
        custom = []
        chain = []
        for p in usable:
            proto = "anthropic" if (p.get("anthropic_compatible") and p.get("anthropic_base") and not p.get("api_base")) else "openai"
            model_id = (p.get("models_sample") or ["auto"])[0]
            custom.append({
                "id": p["id"],
                "name": p["name"],
                "protocol": proto,
                "baseUrl": p.get("anthropic_base") if proto == "anthropic" else (p.get("api_base") or p.get("url")),
                "apiKey": "free" if p.get("signup") == "no_account" else "PASTE_FREE_API_KEY",
                "models": p.get("models_sample") or [model_id],
                "limits": (p.get("quota") or {}).get("summary", p.get("limits", "")),
            })
            chain.append({"provider": p["id"], "model": model_id})
        return json.dumps(
            {
                "target": "9Router (http://localhost:20128/v1)",
                "customProviders": custom,
                "combos": [{"name": combo_name, "mode": "fallback", "targets": chain}],
            },
            ensure_ascii=False,
            indent=2,
        )

    # claudecode shell snippet
    first = next((p for p in usable if p.get("anthropic_base")), usable[0])
    base = first.get("anthropic_base") or "http://127.0.0.1:20128"
    model = (first.get("models_sample") or ["auto/coding"])[0]
    return "\n".join([
        f"# Direct Claude Code env ({first['name']} — or point to local iishkoRouter http://127.0.0.1:20128)",
        f'export ANTHROPIC_BASE_URL="{base}"',
        'export ANTHROPIC_AUTH_TOKEN="YOUR_FREE_KEY_OR_LOCAL"',
        f'export ANTHROPIC_MODEL="{model}"',
        "claude",
    ])


def main() -> int:
    ap = argparse.ArgumentParser(description="Search 4,000+ live-verified APIs, inspect Abuz Scores & model quotas, and export router configs")
    ap.add_argument("query", nargs="*", help="Keyword(s) to match across name, offer, models, limits & URL")
    ap.add_argument("--model", "-m", help="Search specifically by model name/family (e.g. opus, deepseek, gemini, qwen, flux)")
    ap.add_argument("--families", action="store_true", help="List all indexed model families & provider counts")
    ap.add_argument("--dept", "-d", help="Department prefix or slug (e.g. 01, 02, 04, parsing, llm)")
    ap.add_argument("--keyless", "-k", action="store_true", help="Only zero-signup keyless endpoints ($0)")
    ap.add_argument("--no-card", action="store_true", help="Only no-credit-card providers")
    ap.add_argument("--no-403", action="store_true", help="Hide Cloudflare/WAF 403 and 401-gated endpoints")
    ap.add_argument("--min-score", type=int, default=0, help="Minimum Abuz Score (0-100)")
    ap.add_argument("--anthropic", "-a", action="store_true", help="Only native Anthropic / Claude Code APIs")
    ap.add_argument("--openai", "-o", action="store_true", help="Only OpenAI-compatible /v1 endpoints")
    ap.add_argument("--flagship", "-f", action="store_true", help="Only hand-audited flagship providers")
    ap.add_argument("--tier", "-t", choices=["keyless", "permanent", "renewable", "trial", "grant", "oss"])
    ap.add_argument("--sort", choices=["default", "abuz", "credits", "models", "latency"], default="default")
    ap.add_argument("--export", choices=["iishkorouter", "alstack", "omniroute", "9router", "claudecode"], help="Export matching providers as gateway config")
    ap.add_argument("--limit", "-n", type=int, default=20, help="Max results to display (default 20)")
    ap.add_argument("--json", action="store_true", help="Output raw JSON for scripts/agents")
    args = ap.parse_args()

    models_data = json.loads(MODELS_INDEX_PATH.read_text(encoding="utf-8")) if MODELS_INDEX_PATH.exists() else None
    if args.families and models_data:
        print(f"Model Families Indexed ({models_data['total_model_providers']:,} providers across {len(models_data['families'])} families):\n")
        for f in models_data["families"]:
            top = ", ".join(f["top_providers"][:4])
            print(f"  {f['id']:18s} [{f['category']:5s}]  {f['count']:4d} providers  |  {f['label']}  (e.g. {top})")
        return 0

    if args.model and models_data:
        items = models_data["entries"]
        total_pool = len(items)
        q_terms = [t.lower() for t in args.model.split()] + [q.lower() for q in args.query]
    else:
        cat = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
        items = cat["providers"]
        total_pool = len(items)
        if models_data:
            qmap = {e["id"]: e for e in models_data["entries"]}
            for p in items:
                if p["id"] in qmap:
                    p["quota"] = qmap[p["id"]].get("quota")
                    p["api_models_count"] = qmap[p["id"]].get("api_models_count")
                    p["latency_ms"] = qmap[p["id"]].get("latency_ms")
                    p["model_families"] = qmap[p["id"]].get("model_families")
        q_terms = [q.lower() for q in args.query]

    out = []
    for p in items:
        if args.dept and args.dept.lower() not in p.get("department", "").lower():
            continue
        if args.keyless and p.get("signup") != "no_account":
            continue
        if args.no_card and p.get("card_required", False):
            continue
        if args.no_403 and p.get("audit_status") in ("waf_403", "api_401_needs_key"):
            continue
        if args.min_score and (p.get("abuz_score") or 0) < args.min_score:
            continue
        if args.anthropic and not p.get("anthropic_compatible"):
            continue
        if args.openai and not p.get("openai_compatible"):
            continue
        if args.flagship and not p.get("flagship"):
            continue
        if args.tier and p.get("tier") != args.tier:
            continue
        if q_terms:
            hay = " ".join([
                p.get("name", ""),
                p.get("free_offer", ""),
                p.get("free_offer_ru", ""),
                p.get("limits", ""),
                p.get("url", ""),
                p.get("api_base", ""),
                p.get("department", ""),
                p.get("subcat", ""),
                " ".join(p.get("models_sample") or []),
                " ".join(p.get("model_families") or []),
            ]).lower()
            if not all(t in hay for t in q_terms):
                continue
        out.append(p)

    if args.sort == "abuz":
        out.sort(key=lambda x: (-(x.get("abuz_score") or 0), x.get("latency_ms") or 999999))
    elif args.sort == "credits":
        out.sort(key=lambda x: -((x.get("quota") or {}).get("credits_usd") or 0))
    elif args.sort == "models":
        out.sort(key=lambda x: -(x.get("api_models_count") or 0))
    elif args.sort == "latency":
        out.sort(key=lambda x: (x.get("latency_ms") or 999999))

    if args.export:
        print(export_configs(args.export, out[: args.limit], combo_name=(args.model or "free-stack").replace(" ", "-")))
        return 0

    if args.json:
        print(json.dumps(out[: args.limit], ensure_ascii=False, indent=2))
        return 0

    label = f"model '{args.model}'" if args.model else "catalog"
    print(f"Found {len(out):,} / {total_pool:,} live-verified entries ({label}, showing top {min(len(out), args.limit)}):\n")
    for idx, p in enumerate(out[: args.limit], 1):
        tags = []
        if p.get("abuz_score") is not None:
            tags.append(f"ABUZ {p['abuz_score']}/100 ({p.get('abuz_grade', '?')})")
        if p.get("signup") == "no_account":
            tags.append("KEYLESS")
        if not p.get("card_required", False):
            tags.append("NO-CARD")
        if p.get("anthropic_compatible"):
            tags.append("CLAUDE-CODE")
        if p.get("openai_compatible"):
            tags.append("OPENAI")
        if p.get("api_models_count"):
            tags.append(f"{p['api_models_count']} LIVE MODELS")
        if p.get("flagship"):
            tags.append("★")
        q = p.get("quota") or {}
        print(f"{idx:2d}. {p['name']} [{' · '.join(tags)}]")
        print(f"    Free:   {p['free_offer']}")
        if q.get("summary") or p.get("limits"):
            lat = f" · {p['latency_ms']}ms" if p.get("latency_ms") else ""
            print(f"    Limits: {q.get('summary') or p.get('limits')}{lat}")
        if p.get("models_sample"):
            print(f"    Models: {', '.join(p['models_sample'][:6])}")
        print(f"    URL:    {p['url']}" + (f"  |  API: {p['api_base']}" if p.get("api_base") else ""))
        if p.get("anthropic_base"):
            print(f"    Anth:   {p['anthropic_base']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
