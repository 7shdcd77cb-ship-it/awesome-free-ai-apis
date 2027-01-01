"""AlStack Router — Built-in Token Compactor & Context Optimizer.

Detects and compacts noisy tool outputs (git diffs, grep/find listings, repetitive log walls,
oversized JSON/text dumps) BEFORE format translation so savings apply uniformly across
OpenAI, Anthropic (Claude Code), and Responses API clients.
"""
from __future__ import annotations

import copy
import re
from typing import Any

TERSE_DIRECTIVE = (
    "Respond concisely and directly. Skip filler, pleasantries, and restating the question. "
    "Use compact bullet points or code directly."
)

RE_GIT_DIFF = re.compile(r"(?:^diff --git |^@@ -\d+,\d+ \+\d+,\d+ @@)", re.M)
RE_GREP_LINE = re.compile(r"^([^:\s][^:]{1,180}):(\d+):(.*)$")


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    return max(1, len(text) // 4)


def _compact_git_diff(text: str, max_chars: int) -> str:
    lines = text.splitlines()
    out: list[str] = []
    unchanged_run = 0
    for line in lines:
        if line.startswith(("diff --git", "--- ", "+++ ", "@@ ", "+", "-")):
            if unchanged_run > 2:
                out.append(f"  [... {unchanged_run} unchanged context lines omitted ...]")
            unchanged_run = 0
            out.append(line)
        else:
            unchanged_run += 1
            if unchanged_run <= 2:
                out.append(line)
    res = "\n".join(out)
    if len(res) > max_chars:
        head = res[: int(max_chars * 0.7)]
        tail = res[-int(max_chars * 0.25) :]
        res = f"{head}\n\n[... git diff truncated ({len(res) - max_chars:,} chars saved) ...]\n\n{tail}"
    return res


def _compact_grep_or_logs(text: str, max_chars: int) -> str:
    lines = text.splitlines()
    if len(lines) < 12:
        return text

    # Group grep-like file:line:content matches by file path
    grep_hits = sum(1 for ln in lines[:30] if RE_GREP_LINE.match(ln))
    if grep_hits >= min(8, len(lines) // 2):
        grouped: dict[str, list[str]] = {}
        other: list[str] = []
        for ln in lines:
            m = RE_GREP_LINE.match(ln)
            if m:
                fpath, lno, content = m.group(1), m.group(2), m.group(3).strip()
                grouped.setdefault(fpath, []).append(f"L{lno}: {content[:160]}")
            else:
                other.append(ln)
        parts: list[str] = []
        for fp, matches in list(grouped.items())[:60]:
            parts.append(f"{fp} ({len(matches)} matches):")
            for item in matches[:12]:
                parts.append(f"  {item}")
            if len(matches) > 12:
                parts.append(f"  ... +{len(matches) - 12} more matches")
        if len(grouped) > 60:
            parts.append(f"[... +{len(grouped) - 60} more files omitted ...]")
        parts.extend(other[:10])
        res = "\n".join(parts)
        return res if len(res) <= max_chars else res[:max_chars] + "\n[... truncated ...]"

    # Fold repeated / near-identical log lines
    deduped: list[str] = []
    prev_norm = ""
    repeat_cnt = 0
    for ln in lines:
        norm = re.sub(r"\b\d{2,}\b", "#", ln.strip())
        if norm == prev_norm and norm:
            repeat_cnt += 1
        else:
            if repeat_cnt > 0:
                deduped.append(f"  [... repeated {repeat_cnt} more time(s) ...]")
                repeat_cnt = 0
            deduped.append(ln)
            prev_norm = norm
    if repeat_cnt > 0:
        deduped.append(f"  [... repeated {repeat_cnt} more time(s) ...]")

    res = "\n".join(deduped)
    if len(res) > max_chars:
        head = res[: int(max_chars * 0.65)]
        tail = res[-int(max_chars * 0.25) :]
        res = f"{head}\n\n[... {len(lines)} lines compacted ({len(res) - max_chars:,} chars trimmed) ...]\n\n{tail}"
    return res


def compact_text(text: str, max_chars: int = 6000) -> tuple[str, int]:
    if not text or len(text) < 800:
        return text, 0
    orig_tok = estimate_tokens(text)
    if RE_GIT_DIFF.search(text):
        new_text = _compact_git_diff(text, max_chars)
    else:
        new_text = _compact_grep_or_logs(text, max_chars)

    if len(new_text) >= len(text):
        if len(text) > max_chars:
            head = text[: int(max_chars * 0.7)]
            tail = text[-int(max_chars * 0.25) :]
            new_text = f"{head}\n\n[... trimmed {len(text) - max_chars:,} chars ...]\n\n{tail}"
        else:
            return text, 0

    saved = max(0, orig_tok - estimate_tokens(new_text))
    return new_text, saved


def compact_openai_messages(
    messages: list[dict[str, Any]],
    *,
    enable_tool_compact: bool = True,
    terse: bool = False,
    max_tool_chars: int = 5500,
) -> tuple[list[dict[str, Any]], int]:
    """Compact tool outputs in OpenAI message format and optionally inject terse mode."""
    msgs = copy.deepcopy(messages)
    total_saved = 0

    if enable_tool_compact:
        for m in msgs:
            role = m.get("role", "")
            content = m.get("content")
            if role == "tool" and isinstance(content, str):
                new_c, saved = compact_text(content, max_chars=max_tool_chars)
                m["content"] = new_c
                total_saved += saved
            elif role == "user" and isinstance(content, list):
                for part in content:
                    if isinstance(part, dict) and part.get("type") == "text" and len(part.get("text", "")) > 8000:
                        new_t, saved = compact_text(part["text"], max_chars=8000)
                        part["text"] = new_t
                        total_saved += saved

    if terse:
        if msgs and msgs[0].get("role") == "system" and isinstance(msgs[0].get("content"), str):
            if TERSE_DIRECTIVE not in msgs[0]["content"]:
                msgs[0]["content"] = msgs[0]["content"].rstrip() + "\n\n" + TERSE_DIRECTIVE
        else:
            msgs.insert(0, {"role": "system", "content": TERSE_DIRECTIVE})

    return msgs, total_saved


def compact_anthropic_payload(
    payload: dict[str, Any],
    *,
    enable_tool_compact: bool = True,
    terse: bool = False,
    max_tool_chars: int = 5500,
) -> tuple[dict[str, Any], int]:
    """Compact tool_result blocks in native Anthropic Messages payloads before translation/forwarding."""
    body = copy.deepcopy(payload)
    total_saved = 0

    if enable_tool_compact:
        for m in body.get("messages", []):
            content = m.get("content")
            if isinstance(content, list):
                for blk in content:
                    if isinstance(blk, dict) and blk.get("type") == "tool_result":
                        c = blk.get("content")
                        if isinstance(c, str):
                            new_c, saved = compact_text(c, max_chars=max_tool_chars)
                            blk["content"] = new_c
                            total_saved += saved
                        elif isinstance(c, list):
                            for sub in c:
                                if isinstance(sub, dict) and sub.get("type") == "text" and isinstance(sub.get("text"), str):
                                    new_t, saved = compact_text(sub["text"], max_chars=max_tool_chars)
                                    sub["text"] = new_t
                                    total_saved += saved

    if terse:
        sys_val = body.get("system")
        if isinstance(sys_val, str):
            if TERSE_DIRECTIVE not in sys_val:
                body["system"] = sys_val.rstrip() + "\n\n" + TERSE_DIRECTIVE
        elif isinstance(sys_val, list):
            body["system"] = [*sys_val, {"type": "text", "text": TERSE_DIRECTIVE}]
        else:
            body["system"] = TERSE_DIRECTIVE

    return body, total_saved
