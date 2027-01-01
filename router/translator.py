"""AlStack Router — Bidirectional Protocol Translator (Anthropic Messages <-> OpenAI Chat <-> Responses API).

Allows Claude Code (ANTHROPIC_BASE_URL), Codex CLI (/v1/responses), Cursor, Cline, OpenCode,
and any OpenAI-SDK app to route transparently through any free OpenAI or Anthropic upstream.
"""
from __future__ import annotations

import json
import time
import uuid
from typing import Any, AsyncIterator


def anthropic_to_openai_request(payload: dict[str, Any], target_model: str) -> dict[str, Any]:
    """Translate Anthropic POST /v1/messages payload -> OpenAI /v1/chat/completions payload."""
    messages: list[dict[str, Any]] = []

    sys_val = payload.get("system")
    if isinstance(sys_val, str) and sys_val.strip():
        messages.append({"role": "system", "content": sys_val})
    elif isinstance(sys_val, list):
        sys_txt = "\n".join(b.get("text", "") for b in sys_val if isinstance(b, dict) and b.get("type") == "text").strip()
        if sys_txt:
            messages.append({"role": "system", "content": sys_txt})

    for msg in payload.get("messages", []):
        role = msg.get("role", "user")
        content = msg.get("content", "")

        if isinstance(content, str):
            messages.append({"role": role, "content": content})
            continue

        if not isinstance(content, list):
            messages.append({"role": role, "content": str(content)})
            continue

        if role == "assistant":
            text_parts: list[str] = []
            tool_calls: list[dict[str, Any]] = []
            for blk in content:
                if not isinstance(blk, dict):
                    continue
                btype = blk.get("type")
                if btype == "text":
                    text_parts.append(blk.get("text", ""))
                elif btype == "tool_use":
                    tool_calls.append({
                        "id": blk.get("id") or f"call_{uuid.uuid4().hex[:12]}",
                        "type": "function",
                        "function": {
                            "name": blk.get("name", "tool"),
                            "arguments": json.dumps(blk.get("input", {}), ensure_ascii=False),
                        },
                    })
            amsg: dict[str, Any] = {"role": "assistant", "content": "\n".join(text_parts) if text_parts else None}
            if tool_calls:
                amsg["tool_calls"] = tool_calls
            messages.append(amsg)
        else:
            user_parts: list[dict[str, Any]] = []
            for blk in content:
                if not isinstance(blk, dict):
                    continue
                btype = blk.get("type")
                if btype == "tool_result":
                    raw_c = blk.get("content", "")
                    if isinstance(raw_c, list):
                        raw_c = "\n".join(x.get("text", "") for x in raw_c if isinstance(x, dict))
                    messages.append({
                        "role": "tool",
                        "tool_call_id": blk.get("tool_use_id", ""),
                        "content": str(raw_c),
                    })
                elif btype == "text":
                    user_parts.append({"type": "text", "text": blk.get("text", "")})
                elif btype == "image":
                    src = blk.get("source", {})
                    if src.get("type") == "base64":
                        mt = src.get("media_type", "image/png")
                        user_parts.append({
                            "type": "image_url",
                            "image_url": {"url": f"data:{mt};base64,{src.get('data', '')}"},
                        })
            if user_parts:
                if all(p["type"] == "text" for p in user_parts):
                    messages.append({"role": role, "content": "\n".join(p["text"] for p in user_parts)})
                else:
                    messages.append({"role": role, "content": user_parts})

    req: dict[str, Any] = {
        "model": target_model,
        "messages": messages,
        "stream": bool(payload.get("stream", False)),
    }
    if payload.get("max_tokens") is not None:
        req["max_tokens"] = int(payload["max_tokens"])
    if payload.get("temperature") is not None:
        req["temperature"] = float(payload["temperature"])
    if payload.get("top_p") is not None:
        req["top_p"] = float(payload["top_p"])
    if payload.get("stop_sequences"):
        req["stop"] = payload["stop_sequences"]

    if payload.get("tools"):
        oai_tools = []
        for t in payload["tools"]:
            if not isinstance(t, dict):
                continue
            oai_tools.append({
                "type": "function",
                "function": {
                    "name": t.get("name", "tool"),
                    "description": t.get("description", ""),
                    "parameters": t.get("input_schema") or {"type": "object", "properties": {}},
                },
            })
        if oai_tools:
            req["tools"] = oai_tools

    return req


def openai_to_anthropic_response(oai: dict[str, Any], requested_model: str) -> dict[str, Any]:
    """Translate OpenAI chat completion JSON -> Anthropic Messages API response JSON."""
    choice = (oai.get("choices") or [{}])[0]
    msg = choice.get("message") or {}
    content_blocks: list[dict[str, Any]] = []

    reasoning = msg.get("reasoning_content") or msg.get("reasoning")
    if reasoning:
        content_blocks.append({"type": "thinking", "thinking": str(reasoning)})

    text = msg.get("content")
    if text:
        content_blocks.append({"type": "text", "text": str(text)})

    for tc in msg.get("tool_calls") or []:
        fn = tc.get("function") or {}
        args_raw = fn.get("arguments", "{}")
        try:
            parsed_args = json.loads(args_raw) if isinstance(args_raw, str) else args_raw
        except Exception:
            parsed_args = {"raw": args_raw}
        content_blocks.append({
            "type": "tool_use",
            "id": tc.get("id") or f"toolu_{uuid.uuid4().hex[:12]}",
            "name": fn.get("name", "tool"),
            "input": parsed_args if isinstance(parsed_args, dict) else {"value": parsed_args},
        })

    if not content_blocks:
        content_blocks.append({"type": "text", "text": ""})

    finish = choice.get("finish_reason") or "stop"
    stop_map = {
        "stop": "end_turn",
        "length": "max_tokens",
        "tool_calls": "tool_use",
        "function_call": "tool_use",
        "content_filter": "end_turn",
    }
    usage = oai.get("usage") or {}
    return {
        "id": f"msg_{uuid.uuid4().hex[:20]}",
        "type": "message",
        "role": "assistant",
        "model": requested_model,
        "content": content_blocks,
        "stop_reason": stop_map.get(finish, "end_turn"),
        "stop_sequence": None,
        "usage": {
            "input_tokens": int(usage.get("prompt_tokens") or 0),
            "output_tokens": int(usage.get("completion_tokens") or 0),
        },
    }


async def openai_sse_to_anthropic_sse(
    lines: AsyncIterator[str],
    requested_model: str,
) -> AsyncIterator[bytes]:
    """Stream-translate OpenAI SSE chunks into native Anthropic Messages SSE events."""
    msg_id = f"msg_{uuid.uuid4().hex[:20]}"

    def _ev(name: str, data: dict[str, Any]) -> bytes:
        return f"event: {name}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n".encode("utf-8")

    yield _ev(
        "message_start",
        {
            "type": "message_start",
            "message": {
                "id": msg_id,
                "type": "message",
                "role": "assistant",
                "model": requested_model,
                "content": [],
                "stop_reason": None,
                "stop_sequence": None,
                "usage": {"input_tokens": 0, "output_tokens": 0},
            },
        },
    )

    text_block_open = False
    block_idx = 0
    tool_blocks: dict[int, int] = {}
    stop_reason = "end_turn"
    out_tokens = 0

    async for raw in lines:
        line = raw.strip()
        if not line or not line.startswith("data:"):
            continue
        data_str = line[5:].strip()
        if data_str == "[DONE]":
            break
        try:
            chunk = json.loads(data_str)
        except Exception:
            continue

        choice = (chunk.get("choices") or [{}])[0]
        delta = choice.get("delta") or {}

        if delta.get("content"):
            if not text_block_open:
                yield _ev(
                    "content_block_start",
                    {"type": "content_block_start", "index": block_idx, "content_block": {"type": "text", "text": ""}},
                )
                text_block_open = True
            txt = str(delta["content"])
            out_tokens += max(1, len(txt) // 4)
            yield _ev(
                "content_block_delta",
                {"type": "content_block_delta", "index": block_idx, "delta": {"type": "text_delta", "text": txt}},
            )

        for tc in delta.get("tool_calls") or []:
            tc_i = int(tc.get("index", 0))
            if tc_i not in tool_blocks:
                if text_block_open:
                    yield _ev("content_block_stop", {"type": "content_block_stop", "index": block_idx})
                    block_idx += 1
                    text_block_open = False
                tool_blocks[tc_i] = block_idx
                fn = tc.get("function") or {}
                yield _ev(
                    "content_block_start",
                    {
                        "type": "content_block_start",
                        "index": block_idx,
                        "content_block": {
                            "type": "tool_use",
                            "id": tc.get("id") or f"toolu_{uuid.uuid4().hex[:12]}",
                            "name": fn.get("name", "tool"),
                            "input": {},
                        },
                    },
                )
                block_idx += 1
            fn = tc.get("function") or {}
            if fn.get("arguments"):
                yield _ev(
                    "content_block_delta",
                    {
                        "type": "content_block_delta",
                        "index": tool_blocks[tc_i],
                        "delta": {"type": "input_json_delta", "partial_json": fn["arguments"]},
                    },
                )

        fr = choice.get("finish_reason")
        if fr:
            stop_reason = {"stop": "end_turn", "length": "max_tokens", "tool_calls": "tool_use"}.get(fr, "end_turn")

    if text_block_open:
        yield _ev("content_block_stop", {"type": "content_block_stop", "index": block_idx})
    for idx in sorted(tool_blocks.values()):
        yield _ev("content_block_stop", {"type": "content_block_stop", "index": idx})

    yield _ev(
        "message_delta",
        {
            "type": "message_delta",
            "delta": {"stop_reason": stop_reason, "stop_sequence": None},
            "usage": {"output_tokens": out_tokens},
        },
    )
    yield _ev("message_stop", {"type": "message_stop"})


def responses_to_chat_request(payload: dict[str, Any]) -> dict[str, Any]:
    """Translate OpenAI Responses API (/v1/responses) -> /v1/chat/completions payload."""
    messages: list[dict[str, Any]] = []
    if payload.get("instructions"):
        messages.append({"role": "system", "content": str(payload["instructions"])})

    inp = payload.get("input", "")
    if isinstance(inp, str):
        messages.append({"role": "user", "content": inp})
    elif isinstance(inp, list):
        for item in inp:
            if isinstance(item, str):
                messages.append({"role": "user", "content": item})
            elif isinstance(item, dict):
                role = item.get("role", "user")
                c = item.get("content", "")
                if isinstance(c, list):
                    c = "\n".join(x.get("text", "") for x in c if isinstance(x, dict))
                messages.append({"role": role, "content": str(c)})

    req: dict[str, Any] = {
        "model": payload.get("model", "auto/coding"),
        "messages": messages,
        "stream": bool(payload.get("stream", False)),
    }
    if payload.get("max_output_tokens"):
        req["max_tokens"] = int(payload["max_output_tokens"])
    if payload.get("temperature") is not None:
        req["temperature"] = float(payload["temperature"])
    return req


def chat_to_responses_response(oai: dict[str, Any], requested_model: str) -> dict[str, Any]:
    choice = (oai.get("choices") or [{}])[0]
    text = (choice.get("message") or {}).get("content") or ""
    usage = oai.get("usage") or {}
    return {
        "id": f"resp_{uuid.uuid4().hex[:20]}",
        "object": "response",
        "created_at": int(time.time()),
        "status": "completed",
        "model": requested_model,
        "output": [
            {
                "type": "message",
                "id": f"msg_{uuid.uuid4().hex[:16]}",
                "role": "assistant",
                "status": "completed",
                "content": [{"type": "output_text", "text": str(text)}],
            }
        ],
        "output_text": str(text),
        "usage": {
            "input_tokens": int(usage.get("prompt_tokens") or 0),
            "output_tokens": int(usage.get("completion_tokens") or 0),
            "total_tokens": int(usage.get("total_tokens") or 0),
        },
    }
