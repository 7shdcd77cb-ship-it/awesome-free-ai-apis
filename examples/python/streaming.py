#!/usr/bin/env python3
"""Streaming SSE completion example for free OpenAI-compatible APIs.

    pip install openai
    export AI_BASE_URL="https://api.groq.com/openai/v1"
    export AI_API_KEY="gsk_..."
    export AI_MODEL="openai/gpt-oss-120b"
    python3 examples/python/streaming.py "Write a 4-line poem about $0 inference"
"""
from __future__ import annotations

import os
import sys

from openai import OpenAI


def main() -> None:
    client = OpenAI(
        base_url=os.environ.get("AI_BASE_URL", "https://api.free.ai/v1"),
        api_key=os.environ.get("AI_API_KEY", "free"),
        timeout=60.0,
    )
    model = os.environ.get("AI_MODEL", "auto")
    prompt = " ".join(sys.argv[1:]) or "Write a short 4-line poem about free APIs."

    stream = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        stream=True,
    )
    for chunk in stream:
        delta = chunk.choices[0].delta.content if chunk.choices else None
        if delta:
            print(delta, end="", flush=True)
    print()


if __name__ == "__main__":
    main()
