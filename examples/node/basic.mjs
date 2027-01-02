#!/usr/bin/env node
/**
 * Zero-dependency Node.js 18+ client for any OpenAI-compatible free AI API.
 *
 * Usage:
 *   AI_BASE_URL="https://api.free.ai/v1" AI_MODEL="auto" node examples/node/basic.mjs "Hi!"
 */

const baseUrl = (process.env.AI_BASE_URL || "https://api.free.ai/v1").replace(/\/$/, "");
const apiKey = process.env.AI_API_KEY || "free";
const model = process.env.AI_MODEL || "auto";
const prompt = process.argv.slice(2).join(" ") || "Say hello in five words.";

const res = await fetch(`${baseUrl}/chat/completions`, {
  method: "POST",
  headers: {
    "Content-Type": "application/json",
    Authorization: `Bearer ${apiKey}`,
  },
  body: JSON.stringify({
    model,
    messages: [{ role: "user", content: prompt }],
  }),
});

if (!res.ok) {
  console.error(`HTTP ${res.status}: ${await res.text()}`);
  process.exit(1);
}

const data = await res.json();
console.log(data.choices?.[0]?.message?.content ?? JSON.stringify(data, null, 2));
