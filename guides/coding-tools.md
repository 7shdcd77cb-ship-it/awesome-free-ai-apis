# Coding Tools Setup (Cursor, OpenCode, Cline, Roo Code, Codex CLI, Aider)

Plug any OpenAI- or Anthropic-compatible free gateway from this catalog straight into your favorite coding tool.

## OpenCode (`~/.config/opencode/opencode.json`)

```json
{
  "$schema": "https://opencode.ai/config.json",
  "provider": {
    "wowrouter": {
      "npm": "@ai-sdk/openai-compatible",
      "options": {
        "baseURL": "https://wowrouter.org/api/v1",
        "apiKey": "{env:WOWROUTER_API_KEY}"
      },
      "models": {
        "deepseek/deepseek-v4.1-flash:free": { "name": "DeepSeek V4.1 Flash (Free)" },
        "moonshotai/kimi-k3.1-pro:free": { "name": "Kimi K3.1 Pro (Free)" }
      }
    }
  }
}
```

## Cline & Roo Code (VS Code)

1. Open Cline / Roo Code Settings → **API Provider** → choose **OpenAI Compatible**.
2. Set **Base URL** to any verified `/v1` endpoint:
   - `https://wowrouter.org/api/v1` (244 `:free` models)
   - `https://unorouter.com/v1` (128 `:free` models)
   - `https://aetherapi.dev/v1` (16 `-free` models)
   - `https://openrouter.ai/api/v1` (`openrouter/free`)
   - `https://api.groq.com/openai/v1` (`openai/gpt-oss-120b`)
   - `https://generativelanguage.googleapis.com/v1beta/openai/` (Gemini Flash)
3. Paste your free key and pick a `:free` / `-free` model ID.

## Aider

```bash
export OPENAI_API_BASE="https://openrouter.ai/api/v1"
export OPENAI_API_KEY="sk-or-..."
aider --model openai/openrouter/free
```

## Codex CLI / OpenAI SDK Tools

```bash
export OPENAI_BASE_URL="https://wowrouter.org/api/v1"
export OPENAI_API_KEY="your-free-key"
```

## Zero-Config Free Coding Agents (No API Key Setup)

- **[Google Gemini CLI](../providers/google-gemini-cli-code-assist.md)** — `npm i -g @google/gemini-cli`, 1,000 req/day free via Google login.
- **[Windsurf](../providers/windsurf.md)** — unlimited free Tab autocomplete + free monthly Cascade credits.
- **[GitHub Copilot Free](../providers/github-copilot-free.md)** — built directly into VS Code & JetBrains.
- **[CodeRabbit](../providers/coderabbit-oss-free-tier.md)** — forever-free PR reviews on public open-source repos.

Browse all **91** coding agents, IDEs, and CLIs in [`categories/02-coding-agents-and-ides.md`](../categories/02-coding-agents-and-ides.md).
