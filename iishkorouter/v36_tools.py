"""iishkoRouter Studio Power Tools (v4.1).

1. Eval Matrix (multi-case LLM regression & /regex/ assertion runner)
2. Heuristic Token & Cost Estimator (char/script ratios + RTK preview + 10 models)
3. Bulk API Key & Quota Checker (SSRF-guarded concurrent multi-provider verifier)
4. Structured JSON Auto-Repair & Recursive JSON Schema Validator
5. Lexical TF-IDF & Subword Similarity Debugger ($0 local, non-neural)
6. Function / Tool-Calling Support Tester (native tool_calls verifier)
7. Concurrency & Rate-Limit Stress Tester (RPM / 429 threshold probe)
8. Prompt A/B Diff & Optimization Lab (side-by-side parallel comparison)
"""

from __future__ import annotations

import asyncio
import difflib
import json
import math
import re
import time
from collections import Counter
from typing import Any

import httpx

try:
    from security import validate_external_url  # type: ignore
except ImportError:
    from iishkorouter.security import validate_external_url  # type: ignore


# ---------------------------------------------------------------------------
# 1. Heuristic Token Estimator, Context Window & Cost Calculator (+ RTK)
# ---------------------------------------------------------------------------

MODEL_PRICING_2027: list[dict[str, Any]] = [
    {"id": "claude-opus-5-6", "name": "Claude Opus 5.6", "ctx": 1_000_000, "in_1m": 15.0, "out_1m": 75.0, "tok_ratio": 3.7},
    {"id": "claude-sonnet-5-6", "name": "Claude Sonnet 5.6", "ctx": 1_000_000, "in_1m": 3.0, "out_1m": 15.0, "tok_ratio": 3.7},
    {"id": "gpt-6.3-astra", "name": "GPT-6.3 Astra", "ctx": 1_000_000, "in_1m": 5.0, "out_1m": 20.0, "tok_ratio": 3.9},
    {"id": "gpt-6.2-sol", "name": "GPT-6.2 Sol", "ctx": 400_000, "in_1m": 1.25, "out_1m": 5.0, "tok_ratio": 3.9},
    {"id": "gemini-4-carbon", "name": "Gemini 4 Carbon", "ctx": 2_000_000, "in_1m": 2.5, "out_1m": 10.0, "tok_ratio": 4.0},
    {"id": "deepseek-v4.1-pro", "name": "DeepSeek V4.1 Pro", "ctx": 256_000, "in_1m": 0.55, "out_1m": 2.19, "tok_ratio": 3.5},
    {"id": "kimi-k3.1-pro", "name": "Kimi K3.1 Pro", "ctx": 256_000, "in_1m": 0.60, "out_1m": 2.40, "tok_ratio": 3.5},
    {"id": "glm-5.4", "name": "GLM-5.4", "ctx": 200_000, "in_1m": 0.50, "out_1m": 2.00, "tok_ratio": 3.5},
    {"id": "grok-4.7", "name": "Grok 4.7", "ctx": 256_000, "in_1m": 3.0, "out_1m": 15.0, "tok_ratio": 3.8},
    {"id": "venice-uncensored-1.2", "name": "Venice Uncensored 1.2", "ctx": 128_000, "in_1m": 0.40, "out_1m": 1.20, "tok_ratio": 3.8},
]


def _estimate_tokens_for_family(text: str, ratio: float) -> int:
    if not text:
        return 0
    cyr = len(re.findall(r"[А-Яа-яЁё]", text))
    code_sym = len(re.findall(r"[{}\[\]();=<>/*_\\|]", text))
    non_cyr = max(0, len(text) - cyr)
    # Approximate heuristic: Cyrillic uses ~1.6x tokens/char vs English; code symbols add slight overhead
    eff = (non_cyr / ratio) + (cyr / (ratio * 0.58)) + (code_sym * 0.18)
    return max(1, int(round(eff)))


def analyze_tokens_and_cost(text: str, expected_output_tokens: int = 800, calls_per_day: int = 100) -> dict[str, Any]:
    chars = len(text)
    words = len(re.findall(r"\S+", text))
    lines = text.count("\n") + (1 if text else 0)
    # Lightweight RTK compaction estimate (whitespace collapse + duplicate log lines)
    dedup_lines: list[str] = []
    seen_l: set[str] = set()
    for ln in text.splitlines():
        s = re.sub(r"[ \t]{2,}", " ", ln.strip())
        if not s:
            continue
        if len(s) > 24 and s in seen_l:
            continue
        seen_l.add(s)
        dedup_lines.append(s)
    compacted = "\n".join(dedup_lines)

    base_tok = _estimate_tokens_for_family(text, 3.8)
    comp_tok = _estimate_tokens_for_family(compacted, 3.8)
    rtk_saved_pct = round(100.0 * max(0, base_tok - comp_tok) / max(1, base_tok), 1)

    rows = []
    for m in MODEL_PRICING_2027:
        in_tok = _estimate_tokens_for_family(text, m["tok_ratio"])
        per_call = (in_tok / 1_000_000) * m["in_1m"] + (expected_output_tokens / 1_000_000) * m["out_1m"]
        monthly = per_call * calls_per_day * 30
        rows.append({
            "model": m["name"],
            "id": m["id"],
            "input_tokens": in_tok,
            "context_limit": m["ctx"],
            "ctx_pct": round(100.0 * in_tok / m["ctx"], 3),
            "cost_per_call_usd": round(per_call, 5),
            "monthly_usd": round(monthly, 2),
            "iishkorouter_usd": 0.0,
        })

    return {
        "ok": True,
        "estimator": "char-script-heuristic (approximate, non-BPE)",
        "chars": chars,
        "words": words,
        "lines": lines,
        "base_tokens": base_tok,
        "compacted_tokens": comp_tok,
        "rtk_saved_pct": rtk_saved_pct,
        "calls_per_day": calls_per_day,
        "expected_output_tokens": expected_output_tokens,
        "models": rows,
    }


# ---------------------------------------------------------------------------
# 2. Bulk API Key & Quota Checker (Concurrent Multi-Provider Verifier)
# ---------------------------------------------------------------------------

KEY_PATTERNS: list[tuple[str, str, str, str]] = [
    (r"^sk-or-v1-", "openrouter", "OpenRouter", "https://openrouter.ai/api/v1"),
    (r"^gsk_", "groq", "Groq Cloud", "https://api.groq.com/openai/v1"),
    (r"^nvapi-", "nvidia-nim", "NVIDIA NIM", "https://integrate.api.nvidia.com/v1"),
    (r"^AIza[0-9A-Za-z_-]{20,}", "google-ai-studio", "Google AI Studio", "https://generativelanguage.googleapis.com/v1beta/openai"),
    (r"^sk-ant-", "anthropic", "Anthropic", "https://api.anthropic.com/v1"),
    (r"^xai-", "xai", "xAI Grok", "https://api.x.ai/v1"),
    (r"^csk-", "cerebras", "Cerebras", "https://api.cerebras.ai/v1"),
    (r"^tgp_v1_", "together", "Together AI", "https://api.together.xyz/v1"),
    (r"^fw_", "fireworks", "Fireworks AI", "https://api.fireworks.ai/inference/v1"),
    (r"^sk-proj-|^sk-[A-Za-z0-9]{20,}", "openai", "OpenAI / Compatible", "https://api.openai.com/v1"),
]


def _parse_key_line(line: str) -> dict[str, str] | None:
    s = line.strip()
    if not s or s.startswith("#"):
        return None
    if "|" in s:
        parts = [p.strip() for p in s.split("|")]
        if len(parts) >= 2 and parts[0].startswith("http"):
            base = parts[0].rstrip("/")
            host = re.sub(r"^https?://", "", base).split("/")[0]
            return {"provider_id": re.sub(r"[^a-z0-9]+", "-", host.lower()).strip("-"), "provider": host, "base_url": base, "key": parts[1]}
    # Strip VAR=value prefix
    if "=" in s and not s.startswith("http"):
        s = s.split("=", 1)[1].strip().strip("'\"")
    for pat, pid, pname, burl in KEY_PATTERNS:
        if re.match(pat, s):
            return {"provider_id": pid, "provider": pname, "base_url": burl, "key": s}
    return {"provider_id": "custom", "provider": "Unknown Key", "base_url": "", "key": s}


async def _check_one_key(client: httpx.AsyncClient, item: dict[str, str]) -> dict[str, Any]:
    key = item["key"]
    masked = (key[:7] + "…" + key[-4:]) if len(key) > 14 else (key[:4] + "…")
    base = item["base_url"]
    if not base:
        return {**item, "key_masked": masked, "alive": False, "status": 0, "models_count": 0, "quota": "Unknown prefix — use URL | key format", "latency_ms": 0}

    ok_url, reason = validate_external_url(base, allow_local=False)
    if not ok_url:
        return {
            "provider_id": item["provider_id"],
            "provider": item["provider"],
            "base_url": base,
            "key_masked": masked,
            "alive": False,
            "status": 0,
            "models_count": 0,
            "quota": f"SSRF blocked: {reason}",
            "latency_ms": 0,
        }

    t0 = time.perf_counter()
    try:
        headers: dict[str, str] = {"User-Agent": "iishkoRouter-KeyCheck/4.1"}
        if item["provider_id"] == "anthropic":
            headers["x-api-key"] = key
            headers["anthropic-version"] = "2023-06-01"
        else:
            headers["Authorization"] = f"Bearer {key}"

        url = f"{base}/models"
        r = await client.get(url, headers=headers)
        lat = int((time.perf_counter() - t0) * 1000)
        models_cnt = 0
        quota_note = ""
        if r.status_code == 200:
            try:
                j = r.json()
                data = j.get("data") if isinstance(j, dict) else (j if isinstance(j, list) else [])
                models_cnt = len(data) if isinstance(data, list) else 0
            except Exception:
                pass
            # Bonus balance check on OpenRouter
            if item["provider_id"] == "openrouter":
                try:
                    rk = await client.get("https://openrouter.ai/api/v1/auth/key", headers=headers)
                    if rk.status_code == 200:
                        kd = (rk.json() or {}).get("data") or {}
                        lim = kd.get("limit")
                        usg = kd.get("usage", 0)
                        quota_note = f"usage=${usg:.3f}" + (f" / limit=${lim}" if lim is not None else " (free/unlimited)")
                except Exception:
                    pass
            return {
                "provider_id": item["provider_id"],
                "provider": item["provider"],
                "base_url": base,
                "key_masked": masked,
                "key_raw": key,
                "alive": True,
                "status": 200,
                "models_count": models_cnt,
                "quota": quota_note or f"{models_cnt} models ready",
                "latency_ms": lat,
            }
        return {
            "provider_id": item["provider_id"],
            "provider": item["provider"],
            "base_url": base,
            "key_masked": masked,
            "alive": False,
            "status": r.status_code,
            "models_count": 0,
            "quota": "Invalid / expired (401)" if r.status_code == 401 else ("Rate limited (429)" if r.status_code == 429 else f"HTTP {r.status_code}"),
            "latency_ms": lat,
        }
    except Exception as exc:
        return {
            "provider_id": item["provider_id"],
            "provider": item["provider"],
            "base_url": base,
            "key_masked": masked,
            "alive": False,
            "status": 0,
            "models_count": 0,
            "quota": str(exc)[:90],
            "latency_ms": int((time.perf_counter() - t0) * 1000),
        }


async def run_bulk_key_check(raw_text: str) -> dict[str, Any]:
    parsed = [x for ln in raw_text.splitlines() if (x := _parse_key_line(ln)) is not None][:30]
    if not parsed:
        return {"ok": False, "error": "Paste at least one API key or `https://base/v1 | key` line", "results": []}
    async with httpx.AsyncClient(timeout=10.0, follow_redirects=False) as client:
        res = await asyncio.gather(*(_check_one_key(client, it) for it in parsed))
    alive = sum(1 for r in res if r.get("alive"))
    return {"ok": True, "checked": len(res), "alive": alive, "dead": len(res) - alive, "results": res}


# ---------------------------------------------------------------------------
# 3. Structured JSON Auto-Repair & Recursive JSON Schema Validator
# ---------------------------------------------------------------------------

def _matches_json_type(val: Any, expected: str) -> bool:
    if expected == "null":
        return val is None
    if expected == "boolean":
        return isinstance(val, bool)
    if expected == "integer":
        return isinstance(val, int) and not isinstance(val, bool)
    if expected == "number":
        return isinstance(val, (int, float)) and not isinstance(val, bool)
    if expected == "string":
        return isinstance(val, str)
    if expected == "array":
        return isinstance(val, list)
    if expected == "object":
        return isinstance(val, dict)
    return True


def _validate_schema_node(val: Any, schema: dict[str, Any], path: str = "$") -> list[str]:
    if not isinstance(schema, dict):
        return []
    violations: list[str] = []

    expected_type = schema.get("type")
    if isinstance(expected_type, str):
        if not _matches_json_type(val, expected_type):
            violations.append(f"{path}: expected {expected_type}, got {type(val).__name__}")
            return violations
    elif isinstance(expected_type, list):
        if not any(_matches_json_type(val, str(t)) for t in expected_type):
            violations.append(f"{path}: expected one of {expected_type}, got {type(val).__name__}")
            return violations

    if "const" in schema and val != schema["const"]:
        violations.append(f"{path}: expected const {schema['const']!r}, got {val!r}")
    if "enum" in schema and isinstance(schema["enum"], list) and val not in schema["enum"]:
        violations.append(f"{path}: value {val!r} not in enum {schema['enum']!r}")

    if isinstance(schema.get("anyOf"), list):
        sub_results = [_validate_schema_node(val, s, path) for s in schema["anyOf"] if isinstance(s, dict)]
        if sub_results and not any(len(r) == 0 for r in sub_results):
            violations.append(f"{path}: value did not satisfy anyOf subschemas")
    if isinstance(schema.get("oneOf"), list):
        sub_results = [_validate_schema_node(val, s, path) for s in schema["oneOf"] if isinstance(s, dict)]
        matched = sum(1 for r in sub_results if len(r) == 0)
        if sub_results and matched != 1:
            violations.append(f"{path}: expected exactly 1 oneOf match, got {matched}")

    if isinstance(val, str):
        if isinstance(schema.get("minLength"), int) and len(val) < schema["minLength"]:
            violations.append(f"{path}: string length {len(val)} < minLength {schema['minLength']}")
        if isinstance(schema.get("maxLength"), int) and len(val) > schema["maxLength"]:
            violations.append(f"{path}: string length {len(val)} > maxLength {schema['maxLength']}")
        if isinstance(schema.get("pattern"), str):
            try:
                if not re.search(schema["pattern"], val):
                    violations.append(f"{path}: string does not match pattern {schema['pattern']!r}")
            except re.error:
                pass

    if isinstance(val, (int, float)) and not isinstance(val, bool):
        if isinstance(schema.get("minimum"), (int, float)) and val < schema["minimum"]:
            violations.append(f"{path}: value {val} < minimum {schema['minimum']}")
        if isinstance(schema.get("maximum"), (int, float)) and val > schema["maximum"]:
            violations.append(f"{path}: value {val} > maximum {schema['maximum']}")

    if isinstance(val, dict):
        for req in schema.get("required") or []:
            if req not in val:
                violations.append(f"{path}: missing required key '{req}'")
        props = schema.get("properties") if isinstance(schema.get("properties"), dict) else {}
        for k, spec in props.items():
            if k in val and isinstance(spec, dict):
                violations.extend(_validate_schema_node(val[k], spec, f"{path}.{k}"))
        if schema.get("additionalProperties") is False:
            extra = [k for k in val if k not in props]
            for ek in extra:
                violations.append(f"{path}: unexpected additional property '{ek}'")

    if isinstance(val, list):
        if isinstance(schema.get("minItems"), int) and len(val) < schema["minItems"]:
            violations.append(f"{path}: array length {len(val)} < minItems {schema['minItems']}")
        if isinstance(schema.get("maxItems"), int) and len(val) > schema["maxItems"]:
            violations.append(f"{path}: array length {len(val)} > maxItems {schema['maxItems']}")
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for idx, elem in enumerate(val):
                violations.extend(_validate_schema_node(elem, item_schema, f"{path}[{idx}]"))

    return violations


def extract_and_validate_json(raw_text: str, schema: dict[str, Any] | None = None) -> dict[str, Any]:
    txt = (raw_text or "").strip()
    repaired = False
    # Strip markdown fences
    m = re.search(r"```(?:json)?\s*([\s\S]*?)```", txt, re.I)
    if m:
        txt = m.group(1).strip()
        repaired = True
    # Locate outer JSON object/array if surrounded by prose
    if txt and txt[0] not in "{[":
        m2 = re.search(r"(\{[\s\S]*\}|\[[\s\S]*\])", txt)
        if m2:
            txt = m2.group(1).strip()
            repaired = True
    # Strip trailing commas before } or ]
    cleaned = re.sub(r",\s*([}\]])", r"\1", txt)
    if cleaned != txt:
        repaired = True
        txt = cleaned

    try:
        parsed = json.loads(txt)
    except Exception as exc:
        return {"ok": False, "valid_json": False, "schema_valid": False, "repaired": repaired, "error": f"JSON parse error: {exc}", "parsed": None, "violations": [str(exc)]}

    violations = _validate_schema_node(parsed, schema, "$") if isinstance(schema, dict) else []

    return {
        "ok": True,
        "valid_json": True,
        "schema_valid": len(violations) == 0,
        "repaired": repaired,
        "parsed": parsed,
        "violations": violations,
    }


# ---------------------------------------------------------------------------
# 4. Lexical TF-IDF & Subword Similarity Debugger ($0 Local, Non-Neural)
# ---------------------------------------------------------------------------

_RAG_STOPWORDS: set[str] = {
    "как", "что", "где", "для", "при", "без", "под", "над", "про", "или", "это", "все", "всё", "его",
    "она", "они", "так", "уже", "еще", "ещё", "нет", "был", "быть", "чтобы", "если", "через",
    "the", "and", "for", "with", "how", "from", "that", "this", "are", "was", "not", "can", "into",
}

_RU_ENDINGS = (
    "иями", "ями", "ами", "ого", "его", "ому", "ему", "ыми", "ими", "ение", "ание", "ость",
    "ить", "ать", "ять", "еть", "уть", "ают", "яют", "ите", "ете", "ный", "ная", "ное", "ные",
    "ией", "ов", "ев", "ей", "ой", "ий", "ый", "ая", "ое", "ые", "ие", "ом", "ем",
    "ам", "ям", "ах", "ях", "ую", "юю", "ся", "сь", "ы", "и", "а", "я", "у", "ю", "е", "о",
)
_EN_ENDINGS = ("ation", "tion", "ment", "ness", "ing", "ed", "es", "er", "ly", "s")


def _stem_word(w: str) -> str:
    if len(w) <= 3:
        return w
    if re.search(r"[а-яё]", w):
        for suf in _RU_ENDINGS:
            if w.endswith(suf) and len(w) - len(suf) >= 3:
                return w[: -len(suf)]
        return w
    for suf in _EN_ENDINGS:
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            return w[: -len(suf)]
    return w


def _rag_terms(text: str) -> tuple[list[str], list[str], dict[str, str]]:
    raw = re.findall(r"[a-zA-Zа-яА-ЯёЁ0-9]{2,}", text.lower())
    stems: list[str] = []
    stem_to_orig: dict[str, str] = {}
    ngrams: list[str] = []
    for w in raw:
        if w in _RAG_STOPWORDS:
            continue
        st = _stem_word(w)
        stems.append(st)
        stem_to_orig.setdefault(st, w)
        if len(st) >= 4:
            for i in range(len(st) - 2):
                ngrams.append("g3:" + st[i : i + 3])
        else:
            ngrams.append("g3:" + st)
    return stems, ngrams, stem_to_orig


def _tfidf_cosine(q_toks: list[str], doc_toks_list: list[list[str]]) -> list[float]:
    all_toks = [q_toks] + doc_toks_list
    n_docs = len(all_toks)
    df: Counter[str] = Counter()
    for toks in all_toks:
        for t in set(toks):
            df[t] += 1

    def vec(toks: list[str]) -> dict[str, float]:
        tf = Counter(toks)
        return {t: (1.0 + math.log(c)) * (math.log((n_docs + 1) / (df[t] + 0.5)) + 1.0) for t, c in tf.items()}

    qv = vec(q_toks)
    q_norm = math.sqrt(sum(v * v for v in qv.values())) or 1.0
    out: list[float] = []
    for dtoks in doc_toks_list:
        dv = vec(dtoks)
        d_norm = math.sqrt(sum(v * v for v in dv.values())) or 1.0
        dot = sum(qv[t] * dv[t] for t in qv if t in dv)
        out.append(dot / (q_norm * d_norm))
    return out


def compute_cosine_ranking(query: str, documents: list[str]) -> dict[str, Any]:
    docs = [d.strip() for d in documents if d.strip()][:20]
    if not query.strip() or not docs:
        return {"ok": False, "error": "Provide a query and at least 1 document", "rankings": []}
    q_stems, q_grams, q_map = _rag_terms(query)
    d_parsed = [_rag_terms(d) for d in docs]
    stem_sims = _tfidf_cosine(q_stems, [p[0] for p in d_parsed])
    gram_sims = _tfidf_cosine(q_grams, [p[1] for p in d_parsed])

    q_stem_set = set(q_stems)
    rankings = []
    for idx, doc in enumerate(docs):
        d_stems, _, d_map = d_parsed[idx]
        overlap_stems = sorted(q_stem_set & set(d_stems))
        coverage = len(overlap_stems) / max(1, min(len(q_stem_set), len(set(d_stems))))
        raw_sim = 0.52 * stem_sims[idx] + 0.28 * gram_sims[idx] + 0.20 * coverage
        sim = round(min(1.0, max(0.0, raw_sim)), 4)
        overlap_words = [d_map.get(st) or q_map.get(st) or st for st in overlap_stems][:6]
        rankings.append({"index": idx + 1, "score": sim, "pct": round(sim * 100, 1), "overlap": overlap_words, "text": doc[:220]})

    rankings.sort(key=lambda x: -x["score"])
    return {"ok": True, "engine": "lexical-tfidf-subword ($0, non-neural)", "query": query, "rankings": rankings}


# ---------------------------------------------------------------------------
# 5. Text Diff Helper for Prompt A/B Lab
# ---------------------------------------------------------------------------

def compute_ab_diff(text_a: str, text_b: str) -> dict[str, Any]:
    lines_a = (text_a or "").splitlines()
    lines_b = (text_b or "").splitlines()
    ratio = round(difflib.SequenceMatcher(None, text_a or "", text_b or "").ratio() * 100, 1)
    diff_lines = list(difflib.unified_diff(lines_a, lines_b, fromfile="Prompt A", tofile="Prompt B", lineterm=""))[:80]
    return {
        "similarity_pct": ratio,
        "chars_a": len(text_a or ""),
        "chars_b": len(text_b or ""),
        "diff": "\n".join(diff_lines) if diff_lines else "(Идентичный вывод)",
    }
