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
                    raw_c = blk.get("content", "")
                    if isinstance(raw_c, list):
                        raw_c = "\n".join(x.get("text", "") for x in raw_c if isinstance(x, dict) and x.get("type") == "text")
                    tmsg: dict[str, Any] = {
                        "role": "tool",
                        "tool_call_id": blk.get("tool_use_id", ""),
                        "content": str(raw_c),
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


def openai_to_anthropic_response(oai: dict[str, Any], requested_model: str) -> dict[str, Any]:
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
        "stop_reason": stop_map.get(finish, "end_turn"),
        "stop_sequence": None,
        "usage": {
            "input_tokens": int(usage.get("prompt_tokens") or 0),
            "output_tokens": int(usage.get("completion_tokens") or 0),
        },
    }


async def openai_sse_to_anthropic_sse(lines: AsyncIterator[str], requested_model: str) -> AsyncIterator[bytes]:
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

    thinking_block_open = False
    text_block_open = False
    block_idx = 0
    tool_blocks: dict[int, int] = {}
    stop_reason = "end_turn"
    out_tokens = 0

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

        choice = (chunk.get("choices") or [{}])[0]
        delta = choice.get("delta") or {}

        reasoning_tok = delta.get("reasoning_content") or delta.get("reasoning")
        if reasoning_tok:
            if not thinking_block_open and not text_block_open and not tool_blocks:
                yield _ev("content_block_start", {"type": "content_block_start", "index": block_idx, "content_block": {"type": "thinking", "thinking": ""}})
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

    yield _ev("message_delta", {"type": "message_delta", "delta": {"stop_reason": stop_reason, "stop_sequence": None}, "usage": {"output_tokens": out_tokens}})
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
                if itype == "function_call":
                    messages.append({
                        "role": "assistant",
                        "content": None,
                        "tool_calls": [{
                            "id": item.get("call_id") or item.get("id") or f"call_{uuid.uuid4().hex[:10]}",
                            "type": "function",
                            "function": {
                                "name": str(item.get("name") or "tool"),
                                "arguments": item.get("arguments") if isinstance(item.get("arguments"), str) else json.dumps(item.get("arguments") or {}),
                            },
                        }],
                    })
                    continue
                if itype == "function_call_output":
                    messages.append({
                        "role": "tool",
                        "tool_call_id": str(item.get("call_id") or item.get("id") or "call_0"),
                        "content": item.get("output") if isinstance(item.get("output"), str) else json.dumps(item.get("output") or ""),
                    })
                    continue
                c = item.get("content", "")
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
            if payload.get("tool_choice") is not None:
                req["tool_choice"] = payload["tool_choice"]
    return req


def chat_to_responses_response(oai: dict[str, Any], requested_model: str) -> dict[str, Any]:
    choice = (oai.get("choices") or [{}])[0]
    msg = choice.get("message") or {}
    text = str(msg.get("content") or "")
    usage = oai.get("usage") or {}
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
        "usage": {
            "input_tokens": int(usage.get("prompt_tokens") or 0),
            "output_tokens": int(usage.get("completion_tokens") or 0),
            "total_tokens": int(usage.get("total_tokens") or 0),
        },
    }


async def openai_sse_to_responses_sse(lines: AsyncIterator[str], requested_model: str) -> AsyncIterator[bytes]:
    """Translate OpenAI Chat Completions SSE chunks into native Codex CLI Responses API SSE events."""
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
            "usage": {"input_tokens": 0, "output_tokens": max(1, len(full_text) // 4), "total_tokens": max(1, len(full_text) // 4)},
        },
    })


async def openai_sse_to_gemini_sse(lines: AsyncIterator[Any]) -> AsyncIterator[bytes]:
    """Translate OpenAI Chat Completions SSE chunks into Gemini v1beta :streamGenerateContent SSE."""
    sent_finish = False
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
            choice = (chunk.get("choices") or [{}])[0]
            delta = choice.get("delta") or {}
            tok = delta.get("content")
            fr = choice.get("finish_reason")
            if tok:
                ev = {"candidates": [{"content": {"role": "model", "parts": [{"text": str(tok)}]}, "index": 0}]}
                yield f"data: {json.dumps(ev, ensure_ascii=False)}\n\n".encode("utf-8")
            if fr:
                sent_finish = True
                ev = {"candidates": [{"content": {"role": "model", "parts": [{"text": ""}]}, "finishReason": "STOP", "index": 0}]}
                yield f"data: {json.dumps(ev, ensure_ascii=False)}\n\n".encode("utf-8")
    if not sent_finish:
        ev = {"candidates": [{"content": {"role": "model", "parts": [{"text": ""}]}, "finishReason": "STOP", "index": 0}]}
        yield f"data: {json.dumps(ev, ensure_ascii=False)}\n\n".encode("utf-8")
