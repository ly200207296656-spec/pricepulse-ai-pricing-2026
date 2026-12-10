# PricePulse AI — Live 2026 LLM API Pricing Dataset & MCP Server

[![Live Radar](https://img.shields.io/badge/Live%20Radar-ai.exactfeecalc.com-15803d?style=flat-square)](https://ai.exactfeecalc.com/)
[![Open JSON API](https://img.shields.io/badge/Edge%20API-%2Fapi%2Flive--prices-1d4ed8?style=flat-square)](https://ai.exactfeecalc.com/api/live-prices)
[![Fee Calculators](https://img.shields.io/badge/158%20Calculators-exactfeecalc.com-141413?style=flat-square)](https://exactfeecalc.com/llm-api-cost-calculator)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg?style=flat-square)](LICENSE)

Real-time **Dec-2026 frontier LLM API pricing dataset**, **free Cloudflare Edge JSON feed** (`15` live upstream feeds · `1,150+` models · `128` probed API gateways), and a lightweight **Model Context Protocol (MCP) Server** so Claude Code, Cursor, Windsurf, and AI agents can query live model prices and estimate monthly token/cache bills directly in chat.

- **Interactive Live Radar (128 Relays + 15 Live Feeds)**: https://ai.exactfeecalc.com/
- **Free Open JSON API (refreshed every 15 min at Cloudflare Edge)**: https://ai.exactfeecalc.com/api/live-prices
- **158 Free Financial, Cross-Border & LLM Cost Calculators**: https://exactfeecalc.com/

---

## Dec-2026 Verified Official Flagship Pricing Benchmark (USD / 1M Tokens)

| Model | Input | Prompt Cache Read | Output | Context Window | Live Relay Comparison |
| :--- | ---: | ---: | ---: | ---: | :--- |
| **GPT-6.2 Astra** | $8.00 | $0.40 | $40.00 | 1.05M | [GPT-6.2 Relay Rankings](https://ai.exactfeecalc.com/gpt-6-api.html) |
| **GPT-6.2 Sol** | $2.00 | $0.10 | $10.00 | 1.05M | [GPT-6.2 Relay Rankings](https://ai.exactfeecalc.com/gpt-6-api.html) |
| **GPT-6.1 Terra** | $1.00 | $0.05 | $5.00 | 1.05M | [GPT-6.2 Relay Rankings](https://ai.exactfeecalc.com/gpt-6-api.html) |
| **Claude Fable / Mythos 5.2** | $8.00 | $0.20 | $40.00 | 1.00M | [Claude Opus 5.5 Rankings](https://ai.exactfeecalc.com/claude-opus-api.html) |
| **Claude Opus 5.5** | $4.00 | $0.20 | $20.00 | 1.00M | [Claude Opus 5.5 Rankings](https://ai.exactfeecalc.com/claude-opus-api.html) |
| **Claude Sonnet 5.5** | $2.00 | $0.10 | $10.00 | 1.00M | [Claude Opus 5.5 Rankings](https://ai.exactfeecalc.com/claude-opus-api.html) |
| **Claude Haiku 5.5** | $0.10 | $0.01 | $0.50 | 1.00M | [Claude Opus 5.5 Rankings](https://ai.exactfeecalc.com/claude-opus-api.html) |
| **Gemini 4 Carbon / Argon** | $4.00 | $0.20 | $20.00 | 1.05M | [Gemini 4 Rankings](https://ai.exactfeecalc.com/gemini-4-api.html) |
| **Gemini 4 Neon** | $3.00 | $0.15 | $15.00 | 1.05M | [Gemini 4 Rankings](https://ai.exactfeecalc.com/gemini-4-api.html) |
| **Gemini 4 Hydrogen** | $1.50 | $0.075 | $7.50 | 1.05M | [Gemini 4 Rankings](https://ai.exactfeecalc.com/gemini-4-api.html) |
| **DeepSeek V4.1 Flash** | $0.02 | $0.002 | $0.33 | 1.00M | [DeepSeek V4 Rankings](https://ai.exactfeecalc.com/deepseek-v4-api.html) |
| **Grok 4.7** | $2.00 | $0.20 | $6.00 | 256K | [Live Model Calculator](https://ai.exactfeecalc.com/?tab=llm) |

---

## Quick Start: Query Live Prices via Open JSON API

No API key required. Updated every 15 minutes at Cloudflare Edge across 15 upstream feeds (`openrouter`, `packyapi`, `laozhang`, `apiyi`, `burncloud`, `poloai`, `novita`, `ppio`, `deepinfra`, `aihubmix`, `routeeasy`, `aigcbest`, `bianxie`, `yunwu`, `zenmux`) + live `USD/CNY` FX rate.

```bash
curl -sS "https://ai.exactfeecalc.com/api/live-prices" | jq '{usd_cny, total_models: (.models | length), flagships: [.models[] | select(.id | test("gpt-6|opus-5|gemini-4")) | {id, in_1m, cache_1m, out_1m, source}][:8]}'
```

```python
import urllib.request, json

data = json.loads(urllib.request.urlopen("https://ai.exactfeecalc.com/api/live-prices").read())
print(f"Live models: {len(data['models'])} | USD/CNY: {data['usd_cny']}")
for m in data["models"]:
    if "opus-5" in m["id"].lower() or "gpt-6.2" in m["id"].lower():
        print(f"{m['id']:42s} in=${m['in_1m']}/1M  out=${m['out_1m']}/1M  [{m['source']}]")
```

---

## Run as an MCP Server (Zero Third-Party Dependencies!)

`mcp_server.py` implements standard **MCP JSON-RPC 2.0 over stdio** using only the Python 3 standard library (`urllib`, `json`, `sys`).

### Exposed Tools
1. **`search_live_llm_prices`**: Filter live 2026 models by keyword (`gpt-6.2`, `opus-5.5`, `gemini-4`, `deepseek-v4`, `free`) and sort by price or context window.
2. **`estimate_monthly_llm_cost`**: Calculate exact monthly USD & CNY spend for any model given monthly input tokens, output tokens, and Prompt Cache hit rate (`0–95%`).
3. **`compare_coding_plan_vs_api`**: Compare monthly coding subscriptions (Claude Max, Cursor Pro, Codex, Windsurf) against raw Opus 5.5 / Sonnet 5.5 / GPT-6.2 Sol API spend.

### Add to Claude Desktop / Cursor / Claude Code

```json
{
  "mcpServers": {
    "pricepulse-ai": {
      "command": "python3",
      "args": ["/path/to/pricepulse-ai-pricing-2026/mcp_server.py"]
    }
  }
}
```

---

## Companion Interactive Web Tools

- **AI Relay & Model Pricing Radar**: https://ai.exactfeecalc.com/
- **Free `$0` AI API Pool**: https://ai.exactfeecalc.com/free-ai-api.html
- **AI Coding Plans vs Raw API**: https://ai.exactfeecalc.com/ai-coding-plans.html
- **AI Video & Image Cost Estimator**: https://ai.exactfeecalc.com/ai-video-api.html
- **LLM API + Prompt Caching Calculator**: https://exactfeecalc.com/llm-api-cost-calculator
- **AI Coding Subscription Calculator**: https://exactfeecalc.com/ai-coding-subscription-calculator
- **Cross-Border Payout & SaaS Fee Suite (158 Tools)**: https://exactfeecalc.com/

## License
MIT © 2026 PricePulse AI / ExactFeeCalc
