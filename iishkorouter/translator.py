"""iishkoRouter — Bidirectional Protocol Translator (Anthropic Messages <-> OpenAI Chat <-> Responses API).

Includes in-transit malformed tool-call JSON repair, thinking-block mapping, token estimation
for `/v1/messages/count_tokens`, and full OpenAI -> Anthropic SSE streaming translation.
"""
from __future__ import annotations

import json
import re
import time
import uuid
from typing import Any, AsyncIterator


def repair_tool_json(raw: Any) -> dict[str, Any]:
    """Repair common malformed JSON arguments emitted by open-weight models."""
    if isinstance(raw, dict):
        return raw
    if not isinstance(raw, str):
        return {"value": raw}
    s = raw.strip()
    if s.startswith("```"):
        s = re.sub(r"^```(?:json)?\s*|\s*```$", "", s, flags=re.S).strip()
    try:
        parsed = json.loads(s)
        return parsed if isinstance(parsed, dict) else {"value": parsed}
    except Exception:
        pass
    # Fix trailing commas & unclosed braces
    s2 = re.sub(r",\s*([}\]])", r"\1", s)
    if s2.count("{") > s2.count("}"):
        s2 += "}" * (s2.count("{") - s2.count("}"))
    try:
        parsed = json.loads(s2)
        return parsed if isinstance(parsed, dict) else {"value": parsed}
    except Exception:
        return {"raw": raw}


def without_cache_marks(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Messages or tools without `cache_control`, and with plain text where only the marks needed a list of parts."""
    out = []
    for item in items:
        item = {k: v for k, v in item.items() if k != "cache_control"}
        if isinstance(item.get("content"), list):
            parts = [{k: v for k, v in p.items() if k != "cache_control"} if isinstance(p, dict) else p for p in item["content"]]
            only_text = parts and all(isinstance(p, dict) and p.get("type") == "text" for p in parts)
            item["content"] = "\n".join(str(p.get("text", "")) for p in parts) if only_text else parts
        out.append(item)
    return out


def without_unsigned_thinking(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Thoughts of a translated gateway have no signature, and Anthropic refuses a history that contains them."""
    out = []
    for m in messages:
        if m.get("role") == "assistant" and isinstance(m.get("content"), list):
            kept = [b for b in m["content"] if not (isinstance(b, dict) and b.get("type") == "thinking" and not b.get("signature"))]
            if not kept:
                continue
            m = {**m, "content": kept}
        out.append(m)
    return out


def _tool_result_text(content: Any) -> str:
    """An OpenAI tool message holds only text. A picture is at least named, so the model does not make up what was on it."""
    if not isinstance(content, list):
        return str(content or "")
    notes = {"image": "[a picture that this model cannot be shown]", "document": "[a document that this model cannot be shown]"}
    texts = (x.get("text", "") if x.get("type") == "text" else notes.get(str(x.get("type")), "") for x in content if isinstance(x, dict))
    return "\n".join(t for t in texts if t)


def chunk_error(line: str) -> str:
    """What went wrong, if this line of an OpenAI stream is an error report, else ""."""
    if '"error"' not in line:
        return ""
    try:
        err = json.loads(line.removeprefix("data:")).get("error")
    except (ValueError, AttributeError):
        return ""
    return str(err.get("message") or err) if isinstance(err, dict) else str(err or "")


def anthropic_error_event(message: str) -> bytes:
    data = {"type": "error", "error": {"type": "api_error", "message": message}}
    return f"event: error\ndata: {json.dumps(data, ensure_ascii=False)}\n\n".encode("utf-8")


def anthropic_to_openai_request(payload: dict[str, Any], target_model: str) -> dict[str, Any]:
    messages: list[dict[str, Any]] = []
    sys_val = payload.get("system")
    if isinstance(sys_val, str) and sys_val.strip():
        messages.append({"role": "system", "content": sys_val})
    elif isinstance(sys_val, list):
        has_cc = any(isinstance(b, dict) and b.get("cache_control") for b in sys_val)
        if has_cc:
            sys_parts: list[dict[str, Any]] = []
            for b in sys_val:
                if isinstance(b, dict) and b.get("type") == "text":
                    part: dict[str, Any] = {"type": "text", "text": b.get("text", "")}
                    if b.get("cache_control"):
                        part["cache_control"] = b["cache_control"]
                    sys_parts.append(part)
            if sys_parts:
                messages.append({"role": "system", "content": sys_parts})
        else:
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
                bt = blk.get("type")
                if bt == "text":
                    text_parts.append(blk.get("text", ""))
                elif bt == "tool_use":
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
                bt = blk.get("type")
                if bt == "tool_result":
                    tmsg: dict[str, Any] = {
                        "role": "tool",
                        "tool_call_id": blk.get("tool_use_id", ""),
                        "content": _tool_result_text(blk.get("content")),
                    }
                    if blk.get("cache_control"):
                        tmsg["cache_control"] = blk["cache_control"]
                    messages.append(tmsg)
                elif bt == "text":
                    tp: dict[str, Any] = {"type": "text", "text": blk.get("text", "")}
                    if blk.get("cache_control"):
                        tp["cache_control"] = blk["cache_control"]
                    user_parts.append(tp)
                elif bt == "image":
                    src = blk.get("source", {})
                    if src.get("type") == "base64":
                        mt = src.get("media_type", "image/png")
                        ip: dict[str, Any] = {"type": "image_url", "image_url": {"url": f"data:{mt};base64,{src.get('data', '')}"}}
                        if blk.get("cache_control"):
                            ip["cache_control"] = blk["cache_control"]
                        user_parts.append(ip)
                    elif src.get("type") == "url" and src.get("url"):
                        ip = {"type": "image_url", "image_url": {"url": str(src["url"])}}
                        if blk.get("cache_control"):
                            ip["cache_control"] = blk["cache_control"]
                        user_parts.append(ip)
            if user_parts:
                has_cc_u = any("cache_control" in p for p in user_parts)
                if all(p["type"] == "text" for p in user_parts) and not has_cc_u:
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
            tool_obj: dict[str, Any] = {
                "type": "function",
                "function": {
                    "name": t.get("name", "tool"),
                    "description": t.get("description", ""),
                    "parameters": t.get("input_schema") or {"type": "object", "properties": {}},
                },
            }
            if t.get("cache_control"):
                tool_obj["cache_control"] = t["cache_control"]
            oai_tools.append(tool_obj)
        if oai_tools:
            req["tools"] = oai_tools
            tc = payload.get("tool_choice")
            if isinstance(tc, dict):
                tct = tc.get("type")
                if tct == "auto":
                    req["tool_choice"] = "auto"
                elif tct == "any":
                    req["tool_choice"] = "required"
                elif tct == "none":
                    req["tool_choice"] = "none"
                elif tct == "tool" and tc.get("name"):
                    req["tool_choice"] = {"type": "function", "function": {"name": tc["name"]}}

    return req


def openai_to_anthropic_response(oai: dict[str, Any], requested_model: str, input_tokens: int = 0) -> dict[str, Any]:
    """`input_tokens` is our estimate, used if the gateway reports no usage."""
    choice = (oai.get("choices") or [{}])[0]
    msg = choice.get("message") or {}
    content_blocks: list[dict[str, Any]] = []

    reasoning = msg.get("reasoning_content") or msg.get("reasoning")
    if reasoning:
        content_blocks.append({"type": "thinking", "thinking": str(reasoning), "signature": ""})

    text = msg.get("content")
    if text:
        content_blocks.append({"type": "text", "text": str(text)})

    for tc in msg.get("tool_calls") or []:
        fn = tc.get("function") or {}
        content_blocks.append({
            "type": "tool_use",
            "id": tc.get("id") or f"toolu_{uuid.uuid4().hex[:12]}",
            "name": fn.get("name", "tool"),
            "input": repair_tool_json(fn.get("arguments", "{}")),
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
        "stop_reason": "tool_use" if msg.get("tool_calls") and finish == "stop" else stop_map.get(finish, "end_turn"),
        "stop_sequence": None,
        "usage": {
            "input_tokens": int(usage.get("prompt_tokens") or input_tokens),
            "output_tokens": int(usage.get("completion_tokens") or 0),
        },
    }


async def openai_sse_to_anthropic_sse(lines: AsyncIterator[str], requested_model: str, input_tokens: int = 0) -> AsyncIterator[bytes]:
    """`input_tokens` is our estimate: Claude Code compacts a long session by this number, so it must not be 0."""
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
                "usage": {"input_tokens": input_tokens, "output_tokens": 0},
            },
        },
    )

    thinking_block_open = False
    text_block_open = False
    block_idx = 0
    tool_blocks: dict[int, int] = {}
    stop_reason = "end_turn"
    out_tokens = 0
    usage: dict[str, Any] = {}

    async for raw in lines:
        line = (raw.decode("utf-8", errors="ignore") if isinstance(raw, (bytes, bytearray)) else str(raw)).strip()
        if not line or not line.startswith("data:"):
            continue
        data_str = line[5:].strip()
        if data_str == "[DONE]":
            break
        try:
            chunk = json.loads(data_str)
        except Exception:
            continue

        if chunk.get("error"):
            yield anthropic_error_event(chunk_error(line))
            return
        usage = chunk.get("usage") or usage
        choice = (chunk.get("choices") or [{}])[0]
        delta = choice.get("delta") or {}

        reasoning_tok = delta.get("reasoning_content") or delta.get("reasoning")
        if reasoning_tok:
            if not thinking_block_open and not text_block_open and not tool_blocks:
                yield _ev("content_block_start", {"type": "content_block_start", "index": block_idx, "content_block": {"type": "thinking", "thinking": "", "signature": ""}})
                thinking_block_open = True
            if thinking_block_open:
                rt = str(reasoning_tok)
                out_tokens += max(1, len(rt) // 4)
                yield _ev("content_block_delta", {"type": "content_block_delta", "index": block_idx, "delta": {"type": "thinking_delta", "thinking": rt}})

        if delta.get("content"):
            if thinking_block_open:
                yield _ev("content_block_stop", {"type": "content_block_stop", "index": block_idx})
                block_idx += 1
                thinking_block_open = False
            if not text_block_open:
                yield _ev("content_block_start", {"type": "content_block_start", "index": block_idx, "content_block": {"type": "text", "text": ""}})
                text_block_open = True
            txt = str(delta["content"])
            out_tokens += max(1, len(txt) // 4)
            yield _ev("content_block_delta", {"type": "content_block_delta", "index": block_idx, "delta": {"type": "text_delta", "text": txt}})

        for tc in delta.get("tool_calls") or []:
            tc_i = int(tc.get("index", 0))
            if tc_i not in tool_blocks:
                if thinking_block_open:
                    yield _ev("content_block_stop", {"type": "content_block_stop", "index": block_idx})
                    block_idx += 1
                    thinking_block_open = False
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
                    {"type": "content_block_delta", "index": tool_blocks[tc_i], "delta": {"type": "input_json_delta", "partial_json": fn["arguments"]}},
                )

        fr = choice.get("finish_reason")
        if fr:
            stop_reason = {"stop": "end_turn", "length": "max_tokens", "tool_calls": "tool_use"}.get(fr, "end_turn")

    if thinking_block_open:
        yield _ev("content_block_stop", {"type": "content_block_stop", "index": block_idx})
    if text_block_open:
        yield _ev("content_block_stop", {"type": "content_block_stop", "index": block_idx})
    for idx in sorted(tool_blocks.values()):
        yield _ev("content_block_stop", {"type": "content_block_stop", "index": idx})

    if tool_blocks and stop_reason == "end_turn":  # some gateways finish a tool call with "stop"
        stop_reason = "tool_use"
    total = {"input_tokens": int(usage.get("prompt_tokens") or input_tokens), "output_tokens": int(usage.get("completion_tokens") or out_tokens)}
    yield _ev("message_delta", {"type": "message_delta", "delta": {"stop_reason": stop_reason, "stop_sequence": None}, "usage": total})
    yield _ev("message_stop", {"type": "message_stop"})


def responses_to_chat_request(payload: dict[str, Any]) -> dict[str, Any]:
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
                itype = item.get("type", "")
                if itype not in ("", "message", "function_call", "function_call_output"):  # reasoning, calls of OpenAI's own tools
                    continue
                if itype == "function_call":
                    # Several calls in a row are one turn: all of them have to come before the first answer
                    if not messages or messages[-1]["role"] != "assistant":
                        messages.append({"role": "assistant", "content": None})
                    messages[-1].setdefault("tool_calls", []).append({
                        "id": item.get("call_id") or item.get("id") or f"call_{uuid.uuid4().hex[:10]}",
                        "type": "function",
                        "function": {
                            "name": str(item.get("name") or "tool"),
                            "arguments": item.get("arguments") if isinstance(item.get("arguments"), str) else json.dumps(item.get("arguments") or {}),
                        },
                    })
                    continue
                if itype == "function_call_output":
                    messages.append({
                        "role": "tool",
                        "tool_call_id": str(item.get("call_id") or item.get("id") or "call_0"),
                        "content": item.get("output") if isinstance(item.get("output"), str) else json.dumps(item.get("output") or ""),
                    })
                    continue
                c = item.get("content") or ""
                role = item.get("role", "user")
                if role == "developer":
                    role = "system"
                if isinstance(c, list):
                    mm_parts: list[dict[str, Any]] = []
                    has_img = False
                    for x in c:
                        if not isinstance(x, dict):
                            continue
                        xt = x.get("type", "")
                        if xt in ("input_image", "image_url", "image"):
                            raw_img = x.get("image_url") or x.get("url") or ""
                            url_val = raw_img.get("url") if isinstance(raw_img, dict) else str(raw_img)
                            if url_val:
                                mm_parts.append({"type": "image_url", "image_url": {"url": url_val}})
                                has_img = True
                        else:
                            txt_v = str(x.get("text") or x.get("output_text") or x.get("input_text") or "")
                            if txt_v:
                                mm_parts.append({"type": "text", "text": txt_v})
                    if has_img:
                        messages.append({"role": role, "content": mm_parts})
                    else:
                        messages.append({"role": role, "content": "\n".join(p["text"] for p in mm_parts)})
                else:
                    messages.append({"role": role, "content": str(c)})
    req: dict[str, Any] = {
        "model": payload.get("model", "auto/coding"),
        "messages": messages or [{"role": "user", "content": "Hello"}],
        "stream": bool(payload.get("stream", False)),
    }
    if payload.get("max_output_tokens"):
        req["max_tokens"] = int(payload["max_output_tokens"])
    if payload.get("temperature") is not None:
        req["temperature"] = float(payload["temperature"])
    if isinstance(payload.get("tools"), list) and payload["tools"]:
        oai_tools = []
        for t in payload["tools"]:
            if not isinstance(t, dict):
                continue
            if t.get("type") == "function" and "function" in t:
                oai_tools.append(t)
            elif t.get("type") == "function" and t.get("name"):
                oai_tools.append({
                    "type": "function",
                    "function": {
                        "name": t["name"],
                        "description": t.get("description", ""),
                        "parameters": t.get("parameters") or {"type": "object", "properties": {}},
                    },
                })
        if oai_tools:
            req["tools"] = oai_tools
            choice = payload.get("tool_choice")
            if isinstance(choice, dict) and choice.get("name"):  # the Responses API has no inner "function"
                choice = {"type": "function", "function": {"name": choice["name"]}}
            if choice is not None:
                req["tool_choice"] = choice
    return req


def chat_to_responses_response(oai: dict[str, Any], requested_model: str, input_tokens: int = 0) -> dict[str, Any]:
    """`input_tokens` is our estimate, used if the gateway reports no usage."""
    choice = (oai.get("choices") or [{}])[0]
    msg = choice.get("message") or {}
    text = str(msg.get("content") or "")
    usage = oai.get("usage") or {}
    tok_in, tok_out = int(usage.get("prompt_tokens") or input_tokens), int(usage.get("completion_tokens") or 0)
    output: list[dict[str, Any]] = []
    if text or not msg.get("tool_calls"):
        output.append({
            "type": "message",
            "id": f"msg_{uuid.uuid4().hex[:16]}",
            "role": "assistant",
            "status": "completed",
            "content": [{"type": "output_text", "text": text, "annotations": []}],
        })
    for tc in msg.get("tool_calls") or []:
        fn = tc.get("function") or {}
        cid = tc.get("id") or f"call_{uuid.uuid4().hex[:12]}"
        output.append({
            "type": "function_call",
            "id": f"fc_{uuid.uuid4().hex[:14]}",
            "call_id": cid,
            "name": str(fn.get("name") or "tool"),
            "arguments": fn.get("arguments") if isinstance(fn.get("arguments"), str) else json.dumps(fn.get("arguments") or {}),
            "status": "completed",
        })
    return {
        "id": f"resp_{uuid.uuid4().hex[:20]}",
        "object": "response",
        "created_at": int(time.time()),
        "status": "completed",
        "model": requested_model,
        "output": output,
        "output_text": text,
        "usage": {"input_tokens": tok_in, "output_tokens": tok_out, "total_tokens": tok_in + tok_out},
    }


async def openai_sse_to_responses_sse(lines: AsyncIterator[str], requested_model: str, input_tokens: int = 0) -> AsyncIterator[bytes]:
    """Translate OpenAI Chat Completions SSE chunks into native Codex CLI Responses API SSE events.

    `input_tokens` is our estimate: Codex compacts a long session by this number, so it must not be 0.
    """
    resp_id = f"resp_{uuid.uuid4().hex[:20]}"
    msg_item_id = f"msg_{uuid.uuid4().hex[:16]}"
    created_at = int(time.time())

    def _ev(name: str, data: dict[str, Any]) -> bytes:
        return f"event: {name}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n".encode("utf-8")

    base_resp = {"id": resp_id, "object": "response", "created_at": created_at, "status": "in_progress", "model": requested_model, "output": []}
    yield _ev("response.created", {"type": "response.created", "response": base_resp})
    yield _ev("response.in_progress", {"type": "response.in_progress", "response": base_resp})

    text_buf: list[str] = []
    msg_started = False
    fc_items: dict[int, dict[str, Any]] = {}
    usage: dict[str, Any] = {}

    async for raw in lines:
        chunk_txt = raw.decode("utf-8", errors="ignore") if isinstance(raw, (bytes, bytearray)) else str(raw)
        for sub in chunk_txt.splitlines():
            line = sub.strip()
            if not line or not line.startswith("data:"):
                continue
            data_str = line[5:].strip()
            if data_str == "[DONE]":
                break
            try:
                chunk = json.loads(data_str)
            except Exception:
                continue
            if chunk.get("error"):
                failed = {**base_resp, "status": "failed", "error": {"code": "server_error", "message": chunk_error(line)}}
                yield _ev("response.failed", {"type": "response.failed", "response": failed})
                return
            usage = chunk.get("usage") or usage
            delta = ((chunk.get("choices") or [{}])[0].get("delta") or {})

            if delta.get("content"):
                if not msg_started:
                    msg_started = True
                    yield _ev("response.output_item.added", {
                        "type": "response.output_item.added",
                        "output_index": 0,
                        "item": {"id": msg_item_id, "type": "message", "role": "assistant", "status": "in_progress", "content": []},
                    })
                    yield _ev("response.content_part.added", {
                        "type": "response.content_part.added",
                        "item_id": msg_item_id,
                        "output_index": 0,
                        "content_index": 0,
                        "part": {"type": "output_text", "text": "", "annotations": []},
                    })
                tok = str(delta["content"])
                text_buf.append(tok)
                yield _ev("response.output_text.delta", {
                    "type": "response.output_text.delta",
                    "item_id": msg_item_id,
                    "output_index": 0,
                    "content_index": 0,
                    "delta": tok,
                })

            for tc in delta.get("tool_calls") or []:
                idx = int(tc.get("index", 0))
                fn = tc.get("function") or {}
                if idx not in fc_items:
                    out_idx = (1 if msg_started else 0) + len(fc_items)
                    fc_id = f"fc_{uuid.uuid4().hex[:14]}"
                    call_id = tc.get("id") or f"call_{uuid.uuid4().hex[:12]}"
                    fc_items[idx] = {"id": fc_id, "call_id": call_id, "name": str(fn.get("name") or "tool"), "args": [], "output_index": out_idx}
                    yield _ev("response.output_item.added", {
                        "type": "response.output_item.added",
                        "output_index": out_idx,
                        "item": {"id": fc_id, "type": "function_call", "call_id": call_id, "name": fc_items[idx]["name"], "arguments": "", "status": "in_progress"},
                    })
                if fn.get("arguments"):
                    fc_items[idx]["args"].append(str(fn["arguments"]))
                    yield _ev("response.function_call_arguments.delta", {
                        "type": "response.function_call_arguments.delta",
                        "item_id": fc_items[idx]["id"],
                        "output_index": fc_items[idx]["output_index"],
                        "delta": str(fn["arguments"]),
                    })

    full_text = "".join(text_buf)
    final_output: list[dict[str, Any]] = []
    if msg_started:
        yield _ev("response.output_text.done", {"type": "response.output_text.done", "item_id": msg_item_id, "output_index": 0, "content_index": 0, "text": full_text})
        msg_done = {"id": msg_item_id, "type": "message", "role": "assistant", "status": "completed", "content": [{"type": "output_text", "text": full_text, "annotations": []}]}
        yield _ev("response.output_item.done", {"type": "response.output_item.done", "output_index": 0, "item": msg_done})
        final_output.append(msg_done)
    for idx in sorted(fc_items.keys()):
        fc = fc_items[idx]
        full_args = "".join(fc["args"])
        yield _ev("response.function_call_arguments.done", {"type": "response.function_call_arguments.done", "item_id": fc["id"], "output_index": fc["output_index"], "arguments": full_args})
        fc_done = {"id": fc["id"], "type": "function_call", "call_id": fc["call_id"], "name": fc["name"], "arguments": full_args, "status": "completed"}
        yield _ev("response.output_item.done", {"type": "response.output_item.done", "output_index": fc["output_index"], "item": fc_done})
        final_output.append(fc_done)

    tok_in = int(usage.get("prompt_tokens") or input_tokens)
    tok_out = int(usage.get("completion_tokens") or max(1, (len(full_text) + sum(len(a) for fc in fc_items.values() for a in fc["args"])) // 4))
    yield _ev("response.completed", {
        "type": "response.completed",
        "response": {
            "id": resp_id,
            "object": "response",
            "created_at": created_at,
            "status": "completed",
            "model": requested_model,
            "output": final_output,
            "output_text": full_text,
            "usage": {"input_tokens": tok_in, "output_tokens": tok_out, "total_tokens": tok_in + tok_out},
        },
    })


def _either(node: dict[str, Any], camel: str) -> Any:
    """Gemini's JSON allows both `functionCall` and `function_call`."""
    return node.get(camel) or node.get(re.sub("[A-Z]", lambda m: "_" + m.group().lower(), camel))


def _json_schema(node: Any) -> Any:
    """Gemini writes types in capitals ("OBJECT"), JSON Schema has only small letters."""
    if isinstance(node, dict):
        return {k: v.lower() if k == "type" and isinstance(v, str) else _json_schema(v) for k, v in node.items()}
    return [_json_schema(x) for x in node] if isinstance(node, list) else node


def gemini_to_openai_request(payload: dict[str, Any], target_model: str, stream: bool) -> dict[str, Any]:
    messages: list[dict[str, Any]] = []
    sys_parts = (_either(payload, "systemInstruction") or {}).get("parts") or []
    if sys_txt := "\n".join(str(p["text"]) for p in sys_parts if isinstance(p, dict) and p.get("text")):
        messages.append({"role": "system", "content": sys_txt})

    waiting: list[tuple[str, str, str]] = []  # calls with no answer yet: (id from the client, tool, id we gave)
    calls_seen = 0
    for turn in payload.get("contents") or []:
        parts: list[dict[str, Any]] = []
        tool_calls: list[dict[str, Any]] = []
        for p in turn.get("parts") or []:
            if not isinstance(p, dict) or p.get("thought"):
                continue
            inline, file, call, answer = (_either(p, k) or {} for k in ("inlineData", "fileData", "functionCall", "functionResponse"))
            uri = str(_either(file, "fileUri") or "")
            if p.get("text"):
                parts.append({"type": "text", "text": str(p["text"])})
            elif inline.get("data"):
                parts.append({"type": "image_url", "image_url": {"url": f"data:{_either(inline, 'mimeType') or 'image/png'};base64,{inline['data']}"}})
            elif uri.startswith(("http://", "https://")):
                parts.append({"type": "image_url", "image_url": {"url": uri}})
            elif call:
                calls_seen += 1
                # Nine letters and digits: Mistral takes only such ids, and the long ones of Gemini CLI are over OpenAI's limit
                waiting.append((str(call.get("id") or ""), str(call.get("name") or "tool"), f"call{calls_seen:05d}"))
                function = {"name": waiting[-1][1], "arguments": json.dumps(call.get("args") or {}, ensure_ascii=False)}
                tool_calls.append({"id": waiting[-1][2], "type": "function", "function": function})
            elif answer:
                name, text = str(answer.get("name") or "tool"), json.dumps(answer.get("response") or {}, ensure_ascii=False)
                asked = next((w for w in waiting if answer.get("id") and w[0] == answer["id"]), None)
                asked = asked or min((w for w in waiting if w[1] == name), key=lambda w: bool(w[0]), default=None)  # those without an id first
                if asked:
                    waiting.remove(asked)
                    messages.append({"role": "tool", "tool_call_id": asked[2], "content": text})
                else:  # its call was cut from the history, and a tool message without a call is not allowed
                    parts.append({"type": "text", "text": f"Result of {name}: {text}"})
        content: Any = parts if any(p["type"] != "text" for p in parts) else "\n".join(p["text"] for p in parts)
        if tool_calls:
            messages.append({"role": "assistant", "content": content or None, "tool_calls": tool_calls})
        elif parts:
            messages.append({"role": "assistant" if turn.get("role") == "model" else "user", "content": content})

    req: dict[str, Any] = {"model": target_model, "messages": messages or [{"role": "user", "content": "Hello"}], "stream": stream}
    cfg = _either(payload, "generationConfig") or {}
    for ours, theirs, kind in (("max_tokens", "maxOutputTokens", int), ("temperature", "temperature", float), ("top_p", "topP", float), ("stop", "stopSequences", list)):
        value = cfg.get(theirs, _either(cfg, theirs))
        if value is not None and value != []:
            req[ours] = kind(value)

    declared = [fd for t in payload.get("tools") or [] if isinstance(t, dict) for fd in _either(t, "functionDeclarations") or [] if isinstance(fd, dict) and fd.get("name")]
    if declared:
        req["tools"] = [
            {
                "type": "function",
                "function": {
                    "name": str(fd["name"]),
                    "description": str(fd.get("description") or ""),
                    # Gemini CLI sends ready JSON Schema in `parametersJsonSchema`
                    "parameters": _either(fd, "parametersJsonSchema") or _json_schema(fd.get("parameters")) or {"type": "object", "properties": {}},
                },
            }
            for fd in declared
        ]
        mode = str((_either(_either(payload, "toolConfig") or {}, "functionCallingConfig") or {}).get("mode") or "").upper()
        if mode in ("ANY", "NONE"):
            req["tool_choice"] = {"ANY": "required", "NONE": "none"}[mode]
    return req


def gemini_call_parts(tool_calls: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """OpenAI tool calls as Gemini `functionCall` parts."""
    parts = []
    for tc in tool_calls:
        fn = tc.get("function") or {}
        call = {"name": str(fn.get("name") or "tool"), "args": repair_tool_json(fn.get("arguments") or "{}")}
        parts.append({"functionCall": {"id": tc["id"], **call} if tc.get("id") else call})
    return parts


async def openai_sse_to_gemini_sse(lines: AsyncIterator[Any], input_tokens: int = 0) -> AsyncIterator[bytes]:
    """Translate OpenAI Chat Completions SSE chunks into Gemini v1beta :streamGenerateContent SSE.

    Gemini has no partial tool calls, so they are collected and sent whole at the end. `input_tokens` is our estimate,
    used if the gateway reports no usage.
    """
    calls: dict[int, dict[str, Any]] = {}
    usage: dict[str, Any] = {}
    finish, out_chars = "stop", 0

    def _ev(parts: list[dict[str, Any]], **more: Any) -> bytes:
        ev = {"candidates": [{"content": {"role": "model", "parts": parts}, **more.pop("candidate", {}), "index": 0}], **more}
        return f"data: {json.dumps(ev, ensure_ascii=False)}\n\n".encode("utf-8")

    async for raw in lines:
        chunk_txt = raw.decode("utf-8", errors="ignore") if isinstance(raw, (bytes, bytearray)) else str(raw)
        for sub in chunk_txt.splitlines():
            line = sub.strip()
            if not line or not line.startswith("data:"):
                continue
            data_str = line[5:].strip()
            if data_str == "[DONE]":
                break
            try:
                chunk = json.loads(data_str)
            except Exception:
                continue
            if chunk.get("error"):
                failed = {"error": {"code": 502, "message": chunk_error(line), "status": "UNAVAILABLE"}}
                yield f"data: {json.dumps(failed, ensure_ascii=False)}\n\n".encode("utf-8")
                return
            usage = chunk.get("usage") or usage
            choice = (chunk.get("choices") or [{}])[0]
            finish = choice.get("finish_reason") or finish
            delta = choice.get("delta") or {}
            if delta.get("content"):
                out_chars += len(str(delta["content"]))
                yield _ev([{"text": str(delta["content"])}])
            for tc in delta.get("tool_calls") or []:
                fn = tc.get("function") or {}
                call = calls.setdefault(int(tc.get("index", 0)), {"id": "", "function": {"name": "", "arguments": ""}})
                call["id"] = call["id"] or tc.get("id") or ""
                call["function"]["name"] = call["function"]["name"] or fn.get("name") or ""
                call["function"]["arguments"] += fn.get("arguments") or ""
                out_chars += len(fn.get("arguments") or "")

    tok_in, tok_out = int(usage.get("prompt_tokens") or input_tokens), int(usage.get("completion_tokens") or max(1, out_chars // 4))
    yield _ev(
        gemini_call_parts([calls[i] for i in sorted(calls)]) or [{"text": ""}],
        candidate={"finishReason": "MAX_TOKENS" if finish == "length" else "STOP"},
        usageMetadata={"promptTokenCount": tok_in, "candidatesTokenCount": tok_out, "totalTokenCount": tok_in + tok_out},
    )
