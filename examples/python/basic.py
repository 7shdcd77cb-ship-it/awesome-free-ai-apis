#!/usr/bin/env python3
"""Minimal OpenAI-compatible client for any free AI API in this catalog.

Install:
    pip install openai

Run (example with Groq, OpenRouter, WowRouter, Google AI Studio, or AetherAPI):
    export AI_BASE_URL="https://api.groq.com/openai/v1"
    export AI_API_KEY="gsk_..."
    export AI_MODEL="openai/gpt-oss-120b"
    python3 examples/python/basic.py "Give me 3 sharp tips for faster SQL queries"
"""
from __future__ import annotations

import os
import sys

from openai import OpenAI


def main() -> None:
    base_url = os.environ.get("AI_BASE_URL", "https://api.free.ai/v1")
    api_key = os.environ.get("AI_API_KEY", "free")
    model = os.environ.get("AI_MODEL", "auto")
    prompt = " ".join(sys.argv[1:]) or "Say hello in five crisp words."

    client = OpenAI(base_url=base_url, api_key=api_key, timeout=45.0)
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
    )
    print(f"[{base_url} | {model}]\n")
    print(resp.choices[0].message.content)


if __name__ == "__main__":
    main()
