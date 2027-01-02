#!/usr/bin/env python3
"""Automatic multi-provider free AI failover router.

Rotates seamlessly across free providers when a host hits HTTP 429 (rate limit),
5xx server errors, or timeouts, placing failed endpoints on temporary cooldown.
Keyless providers at the end act as a zero-config safety net.

Install:
    pip install openai

Run:
    export GROQ_API_KEY="..."
    export GEMINI_API_KEY="..."
    export OPENROUTER_API_KEY="..."
    export WOWROUTER_API_KEY="..."
    python3 examples/python/failover_router.py "Explain consistent hashing in 4 lines"
"""
from __future__ import annotations

import os
import sys
import time
from dataclasses import dataclass

from openai import APIConnectionError, APIStatusError, APITimeoutError, OpenAI


@dataclass(frozen=True)
class Route:
    name: str
    base_url: str
    key_env: str | None  # None = keyless fallback
    model: str


ROUTES: list[Route] = [
    Route("Groq", "https://api.groq.com/openai/v1", "GROQ_API_KEY", "openai/gpt-oss-120b"),
    Route("Google AI Studio", "https://generativelanguage.googleapis.com/v1beta/openai/", "GEMINI_API_KEY", "gemini-3-flash-preview"),
    Route("OpenRouter", "https://openrouter.ai/api/v1", "OPENROUTER_API_KEY", "openrouter/free"),
    Route("WowRouter", "https://wowrouter.org/api/v1", "WOWROUTER_API_KEY", "deepseek/deepseek-v4.1-flash:free"),
    Route("UnoRouter", "https://unorouter.com/v1", "UNOROUTER_API_KEY", "deepseek-v4.1-flash-1214:free"),
    Route("AetherAPI", "https://aetherapi.dev/v1", "AETHER_API_KEY", "kimi-k3.1-pro-free"),
    Route("NVIDIA NIM", "https://integrate.api.nvidia.com/v1", "NVIDIA_API_KEY", "z-ai/glm-5.3-flash"),
    Route("Z.AI", "https://api.z.ai/api/paas/v4", "ZAI_API_KEY", "glm-4.7-flash"),
    Route("Free.ai (keyless)", "https://api.free.ai/v1", None, "auto"),
    Route("BlockRun (keyless)", "https://blockrun.ai/api/v1", None, "auto"),
]

DEFAULT_COOLDOWN_SEC = 60.0
_cooldowns: dict[str, float] = {}


def complete(messages: list[dict[str, str]], timeout: float = 45.0) -> tuple[str, str]:
    """Return (provider_name, response_text) from the first healthy route."""
    now = time.time()
    errors: list[str] = []

    for route in ROUTES:
        api_key = os.environ.get(route.key_env) if route.key_env else "free"
        if route.key_env and not api_key:
            continue
        if _cooldowns.get(route.name, 0.0) > now:
            continue

        client = OpenAI(base_url=route.base_url, api_key=api_key or "free", timeout=timeout, max_retries=0)
        try:
            resp = client.chat.completions.create(model=route.model, messages=messages)
            content = resp.choices[0].message.content or ""
            return route.name, content
        except APIStatusError as exc:
            errors.append(f"{route.name}: HTTP {exc.status_code}")
            if exc.status_code == 429 or exc.status_code >= 500:
                retry_hdr = exc.response.headers.get("retry-after") if exc.response else None
                wait = float(retry_hdr) if retry_hdr and retry_hdr.isdigit() else DEFAULT_COOLDOWN_SEC
                _cooldowns[route.name] = time.time() + min(wait, 300.0)
                continue
            if exc.status_code in (400, 401, 402, 403, 404):
                _cooldowns[route.name] = time.time() + 300.0
                continue
            raise
        except (APIConnectionError, APITimeoutError) as exc:
            errors.append(f"{route.name}: {type(exc).__name__}")
            _cooldowns[route.name] = time.time() + DEFAULT_COOLDOWN_SEC

    raise RuntimeError("All configured routes failed: " + "; ".join(errors or ["no keys found"]))


if __name__ == "__main__":
    prompt = " ".join(sys.argv[1:]) or "Explain why HTTP 429 failover matters in 3 sentences."
    provider, reply = complete([{"role": "user", "content": prompt}])
    print(f"[{provider}]\n{reply}")
