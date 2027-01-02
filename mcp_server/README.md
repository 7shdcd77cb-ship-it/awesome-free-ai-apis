# 🔌 iishko MCP Server — Let Your AI Agent Find Your Exact `$0` Stack Automatically

Connect **Claude Code, Cursor, OpenCode, Codex, Cline, Windsurf, or Claude Desktop** directly to our live-audited catalog of **4,450+ free AI, photo, video, parsing, OCR, sandbox, and cloud APIs** — zero external Python packages required for `stdio` mode!

Ask your AI agent directly:
> *"Find me a $0 no-card stack for web scraping + PDF OCR + FLUX image generation + Claude Code routing, verify all endpoints live, and generate my iishkoRouter config."*

---

## 🛠️ 7 Standalone Tools (+ 4 Router Control Tools via `iishkoRouter /mcp`)

| Tool | What Your Agent Can Do |
|---|---|
| **`recommend_stack`** | Analyzes your task & builds a complete multi-layer `$0` stack (LLM + Parsing/SERP/OCR + Photo/Video/Voice + VPS/Sandbox + Backend + HF Spaces) ranked by live **Abuz Score (0–100)** with **zero 403/WAF** + ready router config |
| **`find_abuz`** | Deep search across all **4,450+ APIs** by keyword, model (`opus`, `deepseek`, `gemini`, `qwen`, `flux`, `whisper`), department, `keyless_only`, `no_card_only`, and `min_score` |
| **`get_top_abuz`** | Instant **Top for Abuz 2.0** S/A-tier leaderboard (`all`, `llm`, `keyless`, `anthropic`, `parsing`, `media`, `compute`, `grants`, `hf_spaces`, `tg_bots`) |
| **`live_validate_api`** | Real-time **Truth Validator v2** check on ANY URL: HTTP 200 vs 403 WAF, latency, `/v1/models` catalog count, parked domains, and QQ/Linux.do-only NewAPI trap detection |
| **`generate_router_config`** | Generates ready configs for **iishkoRouter**, **Claude Code**, **OpenCode**, **Codex CLI**, **OmniRoute**, or **9Router** |
| **`list_hf_spaces`** | Returns verified `RUNNING` zero-auth HuggingFace ZeroGPU Spaces (`FLUX.2`, `Wan 2.2`, `Kokoro TTS`, `DeepSeek-OCR`, `Hunyuan3D`) with copy-paste `gradio_client` Python snippets |
| **`get_provider_details`** | Full audited card + copy-paste `curl`, Python `openai`, and `Claude Code` snippets for any provider |

> When connected to a running **`iishkoRouter`** at `http://127.0.0.1:20128/mcp`, you ALSO get **`router_health`**, **`list_combos`**, **`test_provider`**, and **`recall_context`** (**11 tools total**).

---

## ⚡ 1-Command Setup

### Option A — Stdio (Zero Dependencies, No Server Needed)

**Claude Code:**
```bash
claude mcp add iishko-abuz -- python3 /absolute/path/to/awesome-free-ai-apis/mcp_server/iishko_mcp.py
```
*(Or simply open this repo in Claude Code / Cursor — `.mcp.json` in the repo root is auto-discovered!)*

**Cursor / Windsurf / Claude Desktop (`mcp.json` / `claude_desktop_config.json`):**
```json
{
  "mcpServers": {
    "iishko-abuz": {
      "command": "python3",
      "args": ["/absolute/path/to/awesome-free-ai-apis/mcp_server/iishko_mcp.py"]
    }
  }
}
```

### Option B — Streamable HTTP (`/mcp`)

```bash
# Standalone HTTP MCP (zero extra deps):
python3 mcp_server/iishko_mcp.py --http --port 20129
# Endpoint: http://127.0.0.1:20129/mcp

# OR built right into iishkoRouter (all 11 tools):
python3 iishkorouter/cli.py start
# Endpoint: http://127.0.0.1:20128/mcp
```

---

[← Home](../README.md) · [🏆 Top for Abuz 2.0](../TOP-FOR-ABUZ.md) · [⚡ iishkoRouter v2.0](../iishkorouter/README.md) · [🤖 @Iishkorouterbot](https://t.me/Iishkorouterbot) · [🖤 @AlStack](https://t.me/AlStack)
