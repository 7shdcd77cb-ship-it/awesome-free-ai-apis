"""iishkoRouter — Token Saver: shorter tool output without silent data loss.

What gets shortened:
  * noise over the limit: git diff context, grep hits, logs and progress output;
  * everything else (source code, tables, prose) only in old turns of a long conversation.
A fresh file is passed through as it is: the model has to see the code it is about to edit.

Whenever something is dropped, the text says how much, and the full version stays in SQLite for
6 hours under `[iishko-ref:<id>]` (MCP tool `recall_context` or GET /api/context/<id>). Blocks with
`cache_control` are never changed. Secrets are masked before this step, in `evaluate_guardrails`.
The same input always gives the same output, so the compactor does not invalidate prompt caches.
"""
from __future__ import annotations

import copy
import hashlib
import re
import time
from pathlib import Path
from typing import Any

try:
    from security import db_conn
except ImportError:
    from iishkorouter.security import db_conn

TERSE_DIRECTIVE = (
    "Be concise and direct. Skip filler, pleasantries, and restating the prompt. "
    "Answer with tight bullet points or code."
)
YAGNI_DIRECTIVE = (
    "Apply strict YAGNI engineering: minimal working change, zero speculative abstractions, "
    "zero unnecessary boilerplate."
)

MIN_CHARS = 800  # shorter texts are not worth touching
LONG_CONVERSATION_CHARS = 100_000  # about 25k tokens: from here on old source code is shortened too

RE_DIFF_START = re.compile(r"^(?:diff --git |--- |@@ -\d|commit [0-9a-f]{7,40}\b)")
RE_GREP_LINE = re.compile(r"^(?=[^:]*[A-Za-z/])([^:\s][^:]{0,180}):(\d+):(.*)$")
RE_LOG_LINE = re.compile(
    r"^\s*(?:#\d+ [\d.]+ )?\[?(?:"
    r"\d{4}-\d\d-\d\d[T ]\d\d:\d\d|\d\d:\d\d:\d\d|[A-Z][a-z]{2} [ \d]\d \d\d:\d\d:\d\d"
    r"|(?:TRACE|DEBUG|INFO|NOTICE|WARN(?:ING)?|ERROR|FATAL|CRITICAL)\b"
    r"|(?:Collecting|Download(?:ing|ed)|Installing|Fetch(?:ing|ed)|Compiling|Building|Linking|Unpacking|Preparing"
    r"|Extracting|Receiving|Resolving|Pulling)\b"
    r"|Get:\d|Hit:\d|npm (?:warn|notice|http)\b|=== RUN|--- (?:PASS|FAIL)|ok\s+\S+\s+\d"
    r")|\b(?:PASSED|FAILED|SKIPPED)\b"
)
RE_TROUBLE = re.compile(r"error|exception|traceback|fail|panic|fatal", re.I)

# The left boundary keeps `src/task-management-app` and `risk-assessment-v2` out.
RE_API_KEY = re.compile(
    r"(?<![A-Za-z0-9_\-])(?:sk-[A-Za-z0-9_\-]{16,}|gsk_[A-Za-z0-9]{16,}|nvapi-[A-Za-z0-9_\-]{16,}|hf_[A-Za-z0-9]{20,}"
    r"|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AIza[0-9A-Za-z_\-]{25,}|AKIA[0-9A-Z]{16})"
)
RE_BEARER = re.compile(r"(?i:(\bbearer\s+))([A-Za-z0-9_\-.=+/]{20,})")


def estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4) if text else 0


def estimate_payload_tokens(*parts: Any) -> int:
    """Rough token count of an API payload. An image counts as ~1,500 tokens, not as its base64 size."""

    def _chars(node: Any) -> int:
        if isinstance(node, str):
            return len(node)
        if isinstance(node, dict):
            if node.get("type") in ("image", "image_url"):
                return 6000
            return sum(len(str(k)) + _chars(v) for k, v in node.items())
        if isinstance(node, (list, tuple)):
            return sum(_chars(x) for x in node)
        return 0 if node is None else 4

    return max(1, _chars(parts) // 4)


def _looks_random(token: str) -> bool:
    """`sk-proj-Ab12…` is a key, `sk-learn-pipeline-v2` and `sk-SK-ViktoriaNeural` are names."""
    return bool(re.search(r"\d", token) and (re.search(r"[A-Z]", token) or re.search(r"[A-Za-z0-9]{16,}", token)))


def redact_keys(text: str, mark: str = "[REDACTED_SECRET]") -> tuple[str, int]:
    """Replace API keys and bearer tokens. Returns (text, number of replacements)."""
    count = 0

    def _key(m: re.Match[str]) -> str:
        nonlocal count
        if m.group(0).startswith("sk-") and not _looks_random(m.group(0)):
            return m.group(0)
        count += 1
        return mark

    def _bearer(m: re.Match[str]) -> str:
        nonlocal count
        if not _looks_random(m.group(2)):
            return m.group(0)
        count += 1
        return m.group(1) + mark

    return RE_BEARER.sub(_bearer, RE_API_KEY.sub(_key, text)), count


def scrub_secrets(text: str) -> str:
    return redact_keys(text)[0]


class ContextRecallStore:
    """6-hour SQLite WAL store backing Reversible Context Compaction."""

    def __init__(self, db_path: Path | str) -> None:
        self.db_path = Path(db_path)
        self._init()

    def _init(self) -> None:
        with db_conn(self.db_path, init_wal=True) as conn:
            conn.execute(
                """CREATE TABLE IF NOT EXISTS context_refs (
                    ref_id TEXT PRIMARY KEY,
                    content TEXT NOT NULL,
                    line_count INTEGER NOT NULL,
                    created_at REAL NOT NULL
                )"""
            )

    def park(self, text: str) -> str | None:
        """Store the text and return its id (the same text gets the same id), or None if that failed."""
        safe = scrub_secrets(text)
        ref_id = f"ref_{hashlib.sha256(safe.encode('utf-8')).hexdigest()[:10]}"
        lines = safe.splitlines()
        now = time.time()
        try:
            with db_conn(self.db_path) as conn:
                conn.execute("DELETE FROM context_refs WHERE created_at < ?", (now - 6 * 3600,))
                conn.execute(
                    "INSERT OR REPLACE INTO context_refs (ref_id, content, line_count, created_at) VALUES (?, ?, ?, ?)",
                    (ref_id, safe, len(lines), now),
                )
        except Exception:
            return None
        return ref_id

    def recall(self, ref_id: str, start_line: int = 1, end_line: int = 120) -> dict[str, Any] | None:
        with db_conn(self.db_path) as conn:
            row = conn.execute("SELECT content, line_count FROM context_refs WHERE ref_id=?", (ref_id,)).fetchone()
        if not row:
            return None
        lines = row[0].splitlines()
        s = max(1, int(start_line))
        e = min(len(lines), max(s, int(end_line)))
        return {
            "ref_id": ref_id,
            "total_lines": row[1],
            "start_line": s,
            "end_line": e,
            "excerpt": "\n".join(lines[s - 1 : e]),
        }


def _share(lines: list[str], pattern: re.Pattern[str]) -> float:
    sample = [ln for ln in lines if ln.strip()][:200]
    return sum(1 for ln in sample if pattern.search(ln)) / len(sample) if sample else 0.0


def _compact_git_diff(lines: list[str]) -> str:
    """Drop unchanged context inside hunks. Every header and every +/- line stays."""
    out: list[str] = []
    run: list[str] = []
    in_hunk = False

    def _flush() -> None:
        if len(run) > 4:
            out.extend([run[0], f"[... {len(run) - 2} unchanged lines ...]", run[-1]])
        else:
            out.extend(run)
        run.clear()

    for ln in lines:
        if in_hunk and (ln.startswith(" ") or not ln):
            run.append(ln)
            continue
        _flush()
        in_hunk = ln.startswith("@@ ") or (in_hunk and ln[:1] in "+-\\")
        out.append(ln)
    _flush()
    return "\n".join(out)


def _diff_summary(lines: list[str]) -> str:
    files: list[list[Any]] = []
    for ln in lines:
        if ln.startswith("diff --git "):
            files.append([ln.split(" b/", 1)[-1], 0, 0])
        elif files and ln.startswith("+") and not ln.startswith("+++ "):
            files[-1][1] += 1
        elif files and ln.startswith("-") and not ln.startswith("--- "):
            files[-1][2] += 1
    return "[... old diff reduced to a summary ...]\n" + "\n".join(f"{name} | +{add} -{rem}" for name, add, rem in files)


def _compact_grep(lines: list[str], max_chars: int) -> str:
    """Write every path once. Hits are dropped only when that is not enough."""
    groups: dict[str, list[str]] = {}
    other: list[str] = []
    for ln in lines:
        m = RE_GREP_LINE.match(ln)
        if m:
            hit = m.group(3).strip()
            groups.setdefault(m.group(1), []).append(f"{m.group(2)}: {hit[:200]}{'…' if len(hit) > 200 else ''}")
        elif ln.strip():
            other.append(ln)
    blocks: list[tuple[int, str]] = []
    for per_file in (len(lines), 10, 3, 1):
        blocks = []
        for path, hits in groups.items():
            more = f"\n  [... +{len(hits) - per_file} more in this file ...]" if len(hits) > per_file else ""
            blocks.append((len(hits), f"{path}:{hits[0]}" if len(hits) == 1 else f"{path}\n  " + "\n  ".join(hits[:per_file]) + more))
        if sum(len(b) + 1 for _, b in blocks) <= max_chars:
            break
    out: list[str] = []
    used = 0
    for i, (_, block) in enumerate(blocks):
        if used + len(block) > max_chars and i:
            out.append(f"[... {sum(n for n, _ in blocks[i:])} more hits in {len(blocks) - i} files ...]")
            break
        out.append(block)
        used += len(block) + 1
    return "\n".join([*out, *other[:8]])


def _head_tail(lines: list[str], max_chars: int, keep: re.Pattern[str] | None = None) -> str:
    """Start and end of the text, plus the lines matching `keep` from the part in between."""
    text = "\n".join(lines)
    head, tail = text[: int(max_chars * 0.6)], text[-int(max_chars * 0.3) :]
    head = head.rsplit("\n", 1)[0]
    tail = tail.split("\n", 1)[-1]
    gap = text[len(head) : len(text) - len(tail)].strip("\n")
    note = f"[... {gap.count(chr(10)) + 1} lines, {len(gap):,} characters dropped here ...]"
    kept: list[str] = []
    for ln in gap.split("\n") if keep else []:
        if keep.search(ln) and sum(map(len, kept)) < max_chars // 4:
            kept.append(ln[:300])
    if kept:
        note += "\n" + "\n".join(kept) + "\n[... the lines above are the ones that mention errors ...]"
    return f"{head}\n{note}\n{tail}"


def _compact_log(lines: list[str], max_chars: int) -> str:
    """Collapse runs of lines that differ only in numbers, then fall back to head, tail and errors."""
    out: list[str] = []
    run: list[str] = []
    prev = ""

    def _flush() -> None:
        if len(run) > 5:
            kind = "identical" if len(set(run)) == 1 else "similar (only numbers differ)"
            out.extend([run[0], f"[... {len(run) - 2} {kind} lines ...]", run[-1]])
        else:
            out.extend(run)
        run.clear()

    for ln in lines:
        norm = re.sub(r"\d+", "#", ln.strip())
        if norm != prev:
            _flush()
            prev = norm
        run.append(ln)
    _flush()
    res = "\n".join(out)
    return res if len(res) <= max_chars else _head_tail(out, max_chars, keep=RE_TROUBLE)


def compact_text(
    text: str,
    *,
    max_chars: int = 12_000,
    recall_store: ContextRecallStore | None = None,
    scrub: bool = True,
    cut_any: bool = False,
) -> tuple[str, int]:
    """Shorten one tool result that is over `max_chars`. Returns (text, saved tokens).

    Only recognisable noise is shortened; `cut_any` allows it for source code and prose as well.
    """
    src = scrub_secrets(text) if scrub and text else text
    if not src or len(src) <= max(MIN_CHARS, max_chars):
        return src, 0
    lines = src.splitlines()
    if any(RE_DIFF_START.match(ln) for ln in lines[:2]):
        out = _compact_git_diff(lines)
        if cut_any and len(out) > max_chars:
            out = _diff_summary(lines)
    elif _share(lines, RE_LOG_LINE) >= 0.5:
        out = _compact_log(lines, max_chars)
    elif _share(lines, RE_GREP_LINE) >= 0.8:
        out = _compact_grep(lines, max_chars)
    elif cut_any:
        out = _head_tail(lines, max_chars)
    else:
        return src, 0

    ref_id = recall_store.park(src) if recall_store else None
    if ref_id:
        out += (
            f"\n[iishko-ref:{ref_id} | shortened by Token Saver, {len(lines)} lines in full. "
            f"Need the rest? Run the tool again for that part or call recall_context (GET /api/context/{ref_id}), kept 6h]"
        )
    if len(out) >= len(src):
        return src, 0
    return out, estimate_tokens(src) - estimate_tokens(out)


def _text_len(content: Any) -> int:
    if isinstance(content, str):
        return len(content)
    if isinstance(content, list):
        return sum(_text_len(b.get("text") or b.get("content")) for b in content if isinstance(b, dict))
    return 0


def _limits(messages: list[dict[str, Any]], max_tool_chars: int) -> list[dict[str, Any]]:
    """`compact_text` options for every message: tighter for old turns, `cut_any` only in long conversations."""
    n = len(messages)
    long_talk = sum(_text_len(m.get("content")) for m in messages) > LONG_CONVERSATION_CHARS
    old_limit = min(1200, max(600, max_tool_chars // 4))
    return [
        {"max_chars": old_limit if n >= 6 and i < n - 3 else max_tool_chars, "cut_any": long_talk and i < n - 10}
        for i in range(n)
    ]


def compact_openai_messages(
    messages: list[dict[str, Any]],
    *,
    enable_tool_compact: bool = True,
    terse: bool = False,
    yagni: bool = False,
    recall_store: ContextRecallStore | None = None,
    max_tool_chars: int = 12_000,
) -> tuple[list[dict[str, Any]], int]:
    msgs = copy.deepcopy(messages)
    total_saved = 0

    if enable_tool_compact:
        for m, lim in zip(msgs, _limits(msgs, max_tool_chars)):
            # Cache-Aware Guard: never mutate messages carrying prompt-cache breakpoints
            if m.get("cache_control"):
                continue
            content = m.get("content")
            if m.get("role") == "tool" and isinstance(content, str):
                m["content"], saved = compact_text(content, recall_store=recall_store, scrub=False, **lim)
                total_saved += saved
            elif m.get("role") == "user" and isinstance(content, list):
                # Some clients send tool output as user text. The user's own words are never cut.
                for part in content:
                    if isinstance(part, dict) and part.get("type") == "text" and isinstance(part.get("text"), str) and not part.get("cache_control"):
                        part["text"], saved = compact_text(part["text"], recall_store=recall_store, scrub=False, max_chars=max_tool_chars)
                        total_saved += saved

    directives = [d for d, on in ((TERSE_DIRECTIVE, terse), (YAGNI_DIRECTIVE, yagni)) if on]
    if directives:
        add_txt = "\n".join(directives)
        if msgs and msgs[0].get("role") == "system" and isinstance(msgs[0].get("content"), str) and not msgs[0].get("cache_control"):
            if add_txt not in msgs[0]["content"]:
                msgs[0]["content"] = msgs[0]["content"].rstrip() + "\n\n" + add_txt
        else:
            msgs.insert(0, {"role": "system", "content": add_txt})

    return msgs, total_saved


def compact_anthropic_payload(
    payload: dict[str, Any],
    *,
    enable_tool_compact: bool = True,
    terse: bool = False,
    yagni: bool = False,
    extra_system: str = "",
    recall_store: ContextRecallStore | None = None,
    max_tool_chars: int = 12_000,
) -> tuple[dict[str, Any], int]:
    body = copy.deepcopy(payload)
    total_saved = 0

    if enable_tool_compact:
        messages = body.get("messages") or []
        for m, lim in zip(messages, _limits(messages, max_tool_chars)):
            for blk in m["content"] if isinstance(m.get("content"), list) else []:
                if not isinstance(blk, dict) or blk.get("cache_control") or blk.get("type") != "tool_result":
                    continue
                if isinstance(blk.get("content"), str):
                    blk["content"], saved = compact_text(blk["content"], recall_store=recall_store, scrub=False, **lim)
                    total_saved += saved
                for sub in blk["content"] if isinstance(blk.get("content"), list) else []:
                    if isinstance(sub, dict) and sub.get("type") == "text" and isinstance(sub.get("text"), str) and not sub.get("cache_control"):
                        sub["text"], saved = compact_text(sub["text"], recall_store=recall_store, scrub=False, **lim)
                        total_saved += saved

    extra = "\n".join(d for d in (extra_system, TERSE_DIRECTIVE if terse else "", YAGNI_DIRECTIVE if yagni else "") if d)
    if extra:
        sys_val = body.get("system")
        if isinstance(sys_val, list):
            body["system"] = [*sys_val, {"type": "text", "text": extra}]
        elif extra not in (sys_val or ""):
            body["system"] = f"{sys_val.rstrip()}\n\n{extra}" if sys_val else extra

    return body, total_saved
