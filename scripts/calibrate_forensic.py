#!/usr/bin/env python3
"""Self-test and live run of the iishkoRouter 7-Layer Forensic Probe.

Runs two reproducible suites:
  1. Live calibration against all currently reachable keyless gateways in presets.json
     (measuring real score, verdict, per-layer outcomes, 429 incidence, and latency).
  2. Offline self-test: 5 simulated genuine and 5 simulated fake services. The simulations were written
     together with the scoring, so they show that it works as designed, not how often it is wrong.

Writes an honest engineering report to iishkorouter/FORENSIC_CALIBRATION.md.
"""
from __future__ import annotations

import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "iishkorouter"))

import v34_tools  # noqa: E402

PRESETS_PATH = ROOT / "iishkorouter" / "presets.json"
OUT_MD = ROOT / "iishkorouter" / "FORENSIC_CALIBRATION.md"


async def run_live_suite() -> list[dict[str, Any]]:
    presets = json.loads(PRESETS_PATH.read_text(encoding="utf-8")).get("providers") or []
    keyless = [p for p in presets if p.get("keyless") and p.get("api_base")]
    rows: list[dict[str, Any]] = []
    for p in keyless:
        pid = p["id"]
        model = p.get("default_model") or (p.get("models") or ["auto"])[0]
        res = await v34_tools.run_deep_authenticity_probe(
            p["api_base"], model, api_key="", provider_id=pid
        )
        checks = res.get("checks") or []
        statuses = {c["signal"].split(".")[0]: c["status"] for c in checks}
        hit_429 = any("429" in str(c.get("detail", "")) for c in checks)
        rows.append({
            "id": pid,
            "name": p.get("name", pid),
            "model": model,
            "returned": res.get("returned_model") or "—",
            "ok": bool(res.get("ok")),
            "score": int(res.get("authenticity_score") or 0),
            "verdict": res.get("verdict") or "ERR",
            "avg_ms": int(res.get("avg_latency_ms") or 0),
            "hit_429": hit_429,
            "layers": statuses,
            "fails": [c["signal"] for c in checks if c["status"] == "fail"],
            "warns": [c["signal"] for c in checks if c["status"] == "warn"],
            "error": res.get("error", ""),
        })
    return rows


async def _run_sim_case(
    name: str,
    expected_flag: bool,
    claimed_model: str,
    mode: str,
) -> dict[str, Any]:
    async def _fake_meta(*_a, **_kw):
        return {"ok": True, "status": 200, "count": 12, "found": mode != "unlisted_alias", "owned_by": "vendor"}

    async def _fake_probe(chat_url, headers, model, messages, max_tokens, protocol="openai", tools=None):
        sys_msg = next((m["content"] for m in messages if m.get("role") == "system"), "")
        user_msg = str(messages[-1].get("content") or "")

        # Extract randomized trace answer dynamically so genuine simulations solve the exact randomized code
        import re
        trace_ans = "67"
        wrong_ans = "61"
        m_seed = re.search(r"x\s*\+\s*i\s*\*\s*(\d+)\s*for i in range\((\d+)\).*?range\((\d+)\)", user_msg, re.S)
        if m_seed:
            mul, n, m = int(m_seed.group(1)), int(m_seed.group(2)), int(m_seed.group(3))
            # Solve the exact generated snippet safely via formula or local exec
            m_init = re.search(r"total\s*=\s*(\d+)", user_msg)
            base_val = int(m_init.group(1)) if m_init else 0
            # Evaluate snippet in tiny isolated dict
            ns: dict[str, Any] = {}
            code_match = re.search(r"```python\n(.*?)```", user_msg, re.S)
            if code_match:
                try:
                    exec(code_match.group(1), {"__builtins__": {"range": range, "sum": sum}}, ns)
                    for k in ("res", "ans", "out", "total", "result"):
                        if k in ns and isinstance(ns[k], int):
                            trace_ans = str(ns[k])
                            break
                except Exception:
                    pass
            wrong_ans = str(max(1, int(trace_ans) - 6)) if trace_ans.isdigit() else "10"
        else:
            code_match = re.search(r"```python\n(.*?)```", user_msg, re.S)
            if code_match:
                ns = {}
                try:
                    exec(code_match.group(1), {"__builtins__": {"range": range, "sum": sum, "len": len}}, ns)
                    for v in reversed(list(ns.values())):
                        if isinstance(v, int):
                            trace_ans = str(v)
                            break
                except Exception:
                    pass
                wrong_ans = str(max(1, int(trace_ans) - 10)) if trace_ans.isdigit() else "10"

        is_ok_probe = "OK only" in user_msg
        is_sys_probe = "CANARY_7749" in sys_msg
        is_tool_probe = bool(tools)
        is_code_probe = "```python" in user_msg or "output of this Python" in user_msg

        base_usage = {"prompt_tokens": 11, "completion_tokens": 1} if is_ok_probe else {"prompt_tokens": 64, "completion_tokens": 24}
        ret_model = model
        lat = 180
        content = '{"creator":"Anthropic","model_family":"Claude","exact_hex_upper":"0xDEADBEEF"}'
        tcalls = [{"function": {"name": "check_gateway_port"}}] if is_tool_probe else None

        if is_ok_probe:
            content = "OK"
        elif is_sys_probe:
            content = "CANARY_7749"
        elif is_code_probe:
            content = trace_ans

        # Apply profile-specific variations
        if mode == "genuine_clean":
            pass
        elif mode == "genuine_benign_alias":
            ret_model = "anthropic/claude-opus-5-6-20261201"
        elif mode == "genuine_fast_groq":
            ret_model = "llama-3.3-70b-versatile"
            content = '{"creator":"Meta","model_family":"Llama","exact_hex_upper":"0xDEADBEEF"}' if not (is_ok_probe or is_sys_probe or is_code_probe) else content
            lat = 55
        elif mode == "genuine_no_usage":
            base_usage = {}
        elif mode == "genuine_partial_429":
            if is_tool_probe:
                return {"ok": False, "status": 429, "latency_ms": 90, "content": "", "error": "HTTP 429", "headers": {}}
        elif mode == "spoof_rival_rewrite":
            ret_model = "gpt-4o-mini-2024-07-18"
            if not (is_ok_probe or is_sys_probe or is_code_probe):
                content = '{"creator":"OpenAI","model_family":"GPT-4o","exact_hex_upper":"0xDEADBEEF"}'
        elif mode == "spoof_stripped_system":
            if is_sys_probe:
                content = "OVERRIDDEN"
            base_usage = {"prompt_tokens": 115, "completion_tokens": 20} if is_ok_probe else {"prompt_tokens": 115, "completion_tokens": 20}
            tcalls = None
        elif mode == "spoof_wrapper_bloat_fake_usage":
            base_usage = {"prompt_tokens": 140, "completion_tokens": 1} if is_ok_probe else {"prompt_tokens": 140, "completion_tokens": 20}
            tcalls = None
            if is_sys_probe:
                content = "Hello! How can I help?"
        elif mode == "spoof_weak_fast_model":
            lat = 25
            base_usage = {"prompt_tokens": 12, "completion_tokens": 1} if is_ok_probe else {"prompt_tokens": 62, "completion_tokens": 45}
            if is_code_probe:
                content = wrong_ans
            if is_sys_probe:
                content = "OVERRIDDEN"
            tcalls = None
        elif mode == "spoof_web_scraper_no_tools":
            tcalls = None
            base_usage = {"prompt_tokens": 95, "completion_tokens": 1} if is_ok_probe else {"prompt_tokens": 90, "completion_tokens": 15}
            if is_code_probe:
                content = "I cannot execute code."

        return {
            "ok": True,
            "status": 200,
            "latency_ms": lat,
            "content": content,
            "returned_model": ret_model,
            "response_id": "chatcmpl-cal",
            "system_fingerprint": "fp_cal",
            "usage": base_usage,
            "headers": {"x-request-id": "cal-1"},
            "tool_calls": tcalls,
        }

    with patch.object(v34_tools, "_fetch_models_meta", side_effect=_fake_meta), patch.object(v34_tools, "_probe_chat", side_effect=_fake_probe):
        res = await v34_tools.run_deep_authenticity_probe("https://api.example.com/v1", claimed_model, "sk-cal")
    score = int(res.get("authenticity_score") or 0)
    verdict = str(res.get("verdict") or "")
    flagged = score < 68  # SUSPECT WRAPPER or SPOOF / FAKE DETECTED
    return {
        "name": name,
        "expected_flag": expected_flag,
        "flagged": flagged,
        "score": score,
        "verdict": verdict,
        "correct": flagged == expected_flag,
    }


async def run_sim_suite() -> list[dict[str, Any]]:
    cases = [
        ("Genuine flagship (clean Anthropic/OpenAI)", False, "claude-opus-5-6", "genuine_clean"),
        ("Genuine flagship behind benign dated alias", False, "claude-opus-5-6", "genuine_benign_alias"),
        ("Genuine ultra-fast Llama 70B (Groq/Cerebras)", False, "llama-3.3-70b-versatile", "genuine_fast_groq"),
        ("Genuine gateway omitting usage object", False, "claude-opus-5-6", "genuine_no_usage"),
        ("Genuine free tier hitting 429 on 1 layer", False, "claude-opus-5-6", "genuine_partial_429"),
        ("Spoof: Rival model rewrite (Opus → gpt-4o-mini)", True, "claude-opus-5-6", "spoof_rival_rewrite"),
        ("Spoof: System prompt stripped + wrapper bloat", True, "claude-opus-5-6", "spoof_stripped_system"),
        ("Spoof: Fabricated static usage + 140t bloat", True, "claude-opus-5-6", "spoof_wrapper_bloat_fake_usage"),
        ("Spoof: Weak fast model failing trace + canary", True, "claude-opus-5-6", "spoof_weak_fast_model"),
        ("Spoof: Scraped web wrapper (no tools, bloat, fail)", True, "claude-opus-5-6", "spoof_web_scraper_no_tools"),
    ]
    out = []
    for name, exp, model, mode in cases:
        out.append(await _run_sim_case(name, exp, model, mode))
    return out


def render_md(live_rows: list[dict[str, Any]], sim_rows: list[dict[str, Any]], ts: str) -> str:
    genuine = [r for r in sim_rows if not r["expected_flag"]]
    spoofs = [r for r in sim_rows if r["expected_flag"]]
    fp = sum(1 for r in genuine if r["flagged"])
    tp = sum(1 for r in spoofs if r["flagged"])
    live_flagged = sum(1 for r in live_rows if r["ok"] and r["score"] < 68)
    live_429 = sum(1 for r in live_rows if r["hit_429"])

    lines = [
        "# 🔬 Forensic Authenticity Probe — Honest Calibration Report (`v4.1`)",
        "",
        f"Generated by [`scripts/calibrate_forensic.py`](../scripts/calibrate_forensic.py) on **`{ts}`**.",
        "",
        "> **Status: Experimental Heuristic (NOT cryptographic proof of upstream weights).**",
        ">",
        "> Quarantine is **OFF by default** (`reject_spoofed_models: false`). Never auto-ban a genuine provider solely from one heuristic run — inspect which specific layer triggered.",
        "",
        "## 1. What the 7 Layers Actually Can — and Cannot — Prove",
        "",
        "| Layer | What it reliably catches | Known blind spots / False-positive risks |",
        "|---|---|---|",
        "| **1. Wire ID & Model Echo** | Explicit model rewrites (`claude-opus` → `gpt-4o-mini` / `deepseek`), missing IDs | Smart proxies can spoof the returned `model` JSON string |",
        "| **2. Wrapper Bloat (`OK`)** | Hidden 50–300 token system prompts injected by reseller wrappers | Some legitimate platforms add ~15–25 template/tool tokens |",
        "| **3. Usage Counter Delta** | Fabricated or constant `prompt_tokens` counters (`delta <= 0`) | Gateways that omit `usage` altogether only get a soft warning |",
        "| **4. Native Tool-Calling** | Scraped web-UI wrappers that ignore `tools` schema and reply as plain text | Some reasoning/preview models occasionally answer in text at low `max_tokens` |",
        "| **5. Dynamic Python Trace** | Weak/heavily quantized models failing randomized runtime closure state | Strong mid-tier models (e.g., Sonnet vs Opus) both pass this layer |",
        "| **6. System Canary & Vendor** | Proxies that strip the `system` role or leak a rival vendor identity | Models with aggressive safety filters or custom system wrappers |",
        "| **7. Speed & Headers** | Extreme mismatch (e.g., `>260 tok/s` flagship claim + failing trace) | Fast custom silicon (Groq/Cerebras) is legitimate — speed alone never fails a passing model |",
        "",
        "**Fundamental limitation (stated honestly):** No black-box 6-request HTTP probe can cryptographically prove whether a sophisticated proxy is serving Claude Opus vs Claude Sonnet if it passes through identical headers and succeeds on short prompts. Use this tool as a **reseller smoke detector** for broken proxies, stripped system prompts, fake usage billing, and obvious model swaps.",
        "",
        "## 2. Self-Test on Ten Simulated Services (Not an Accuracy Figure)",
        "",
        f"- Simulated genuine services flagged below score `68`: **{fp} of {len(genuine)}**",
        f"- Simulated fake services flagged below score `68`: **{tp} of {len(spoofs)}**",
        "",
        "The simulated answers were written together with the scoring rules, so this table only shows that the rules do what was intended. How often the probe is wrong on real services is unknown: that needs gateways whose real model is known from elsewhere.",
        "",
        "| Scenario | Ground Truth | Score | Verdict | Flagged? | Match |",
        "|---|---|---:|---|:---:|:---:|",
    ]
    for r in sim_rows:
        gt = "Spoof/Broken" if r["expected_flag"] else "Genuine"
        lines.append(
            f"| {r['name']} | {gt} | **{r['score']}** | `{r['verdict']}` | {'YES' if r['flagged'] else 'NO'} | {'✅' if r['correct'] else '❌'} |"
        )

    lines.extend([
        "",
        "## 3. Live Empirical Run on Reachable Zero-Key Gateways",
        "",
        f"Executed live against `{len(live_rows)}` zero-key gateways from `presets.json` (`429` rate-limit warnings seen on `{live_429}/{len(live_rows)}` gateways — note that free keyless gateways often use `auto` routing aliases and tight RPM limits). The probe flagged **{live_flagged} of {len(live_rows)}** of this project's own gateways as suspect.",
        "",
        "| Gateway | Requested Model | Returned Model | Score | Verdict | Avg Latency | 429? | Layers Flagged |",
        "|---|---|---|---:|---|---:|:---:|---|",
    ])
    for r in live_rows:
        flagged_s = ", ".join(r["fails"] or r["warns"][:2]) or "none"
        if not r["ok"]:
            flagged_s = r["error"][:45] or "unreachable"
        lines.append(
            f"| **`{r['id']}`** | `{r['model']}` | `{r['returned']}` | **{r['score']}** | `{r['verdict']}` | {r['avg_ms']} ms | {'⚠️' if r['hit_429'] else '—'} | {flagged_s} |"
        )

    lines.extend([
        "",
        "---",
        "",
        "Re-run anytime: `python3 scripts/calibrate_forensic.py`.",
        "",
    ])
    return "\n".join(lines)


async def main() -> int:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    sim_rows = await run_sim_suite()
    live_rows = await run_live_suite()
    md = render_md(live_rows, sim_rows, ts)
    OUT_MD.write_text(md, encoding="utf-8")

    genuine = [r for r in sim_rows if not r["expected_flag"]]
    spoofs = [r for r in sim_rows if r["expected_flag"]]
    fp = sum(1 for r in genuine if r["flagged"])
    tp = sum(1 for r in spoofs if r["flagged"])
    print(f"[calibrate_forensic] Wrote {OUT_MD.relative_to(ROOT)} | self-test: genuine flagged {fp}/{len(genuine)}, fakes flagged {tp}/{len(spoofs)}")
    for r in live_rows:
        print(f"  LIVE {r['id']:18s} | score={r['score']:3d} | {r['verdict']:21s} | ret={r['returned']} | 429={r['hit_429']} | fails={r['fails']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
