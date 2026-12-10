#!/usr/bin/env python3
"""PricePulse AI MCP Server (zero external dependencies, Python 3 stdlib only).
Queries live Dec-2026 LLM API pricing from https://ai.exactfeecalc.com/api/live-prices
over Model Context Protocol (MCP) JSON-RPC 2.0 stdio transport.
"""
import json
import sys
import time
import urllib.request

LIVE_API_URL = "https://ai.exactfeecalc.com/api/live-prices"
_CACHE = {"ts": 0.0, "data": None}


def fetch_live_data(max_age_sec: int = 300) -> dict:
    now = time.time()
    if _CACHE["data"] is not None and (now - _CACHE["ts"]) < max_age_sec:
        return _CACHE["data"]
    req = urllib.request.Request(LIVE_API_URL, headers={"User-Agent": "PricePulseMCP/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    _CACHE["ts"] = now
    _CACHE["data"] = data
    return data


TOOLS = [
    {
        "name": "search_live_llm_prices",
        "description": "Search live 2026 LLM API pricing across 15 upstream feeds (GPT-6.2, Claude Opus 5.5, Gemini 4, DeepSeek V4.1, Grok 4.7, and free $0 endpoints) from ai.exactfeecalc.com.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Model keyword filter, e.g. 'gpt-6.2', 'opus-5', 'gemini-4', 'deepseek-v4', or 'free'"},
                "limit": {"type": "integer", "description": "Maximum models to return (default 15, max 50)", "default": 15},
            },
        },
    },
    {
        "name": "estimate_monthly_llm_cost",
        "description": "Estimate exact monthly USD and CNY API cost with Prompt Cache hit rate across matching live 2026 models.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Model keyword filter (e.g. 'opus-5', 'gpt-6.2', 'gemini-4')"},
                "input_millions": {"type": "number", "description": "Monthly input tokens in millions (default 50)", "default": 50},
                "output_millions": {"type": "number", "description": "Monthly output tokens in millions (default 10)", "default": 10},
                "cache_hit_pct": {"type": "number", "description": "Prompt cache hit rate 0-95 (default 75)", "default": 75},
            },
            "required": ["query"],
        },
    },
    {
        "name": "compare_coding_plan_vs_api",
        "description": "Compare AI coding subscriptions (Claude Max, Cursor Pro, Codex) against raw Claude Opus 5.5 and GPT-6.2 Sol / Sonnet 5.5 API cost.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "days_per_month": {"type": "integer", "default": 22},
                "turns_per_day": {"type": "integer", "default": 45},
                "avg_input_tokens_per_turn": {"type": "integer", "default": 60000},
                "avg_output_tokens_per_turn": {"type": "integer", "default": 2500},
                "cache_hit_pct": {"type": "number", "default": 80},
            },
        },
    },
]


def handle_tool_call(name: str, args: dict) -> str:
    data = fetch_live_data()
    models = data.get("models") or []
    fx = float(data.get("usd_cny") or 6.685)

    if name == "search_live_llm_prices":
        q = str(args.get("query") or "").strip().lower()
        limit = max(1, min(50, int(args.get("limit") or 15)))
        if q == "free":
            matched = [m for m in models if m.get("is_free")]
        elif q:
            matched = [m for m in models if q in m.get("id", "").lower() or q in m.get("name", "").lower()]
        else:
            matched = models
        matched.sort(key=lambda m: (float(m.get("in_1m") or 999), float(m.get("out_1m") or 999)))
        out = {
            "source": "https://ai.exactfeecalc.com/api/live-prices",
            "usd_cny": fx,
            "matched_count": len(matched),
            "results": [
                {
                    "id": m["id"],
                    "name": m.get("name"),
                    "in_1m_usd": m.get("in_1m"),
                    "cache_1m_usd": m.get("cache_1m"),
                    "out_1m_usd": m.get("out_1m"),
                    "context": m.get("ctx"),
                    "source": m.get("source"),
                }
                for m in matched[:limit]
            ],
        }
        return json.dumps(out, ensure_ascii=False, indent=2)

    if name == "estimate_monthly_llm_cost":
        q = str(args.get("query") or "").strip().lower()
        in_m = max(0.0, float(args.get("input_millions", 50)))
        out_m = max(0.0, float(args.get("output_millions", 10)))
        ch = max(0.0, min(0.95, float(args.get("cache_hit_pct", 75)) / 100.0))
        matched = [m for m in models if q in m.get("id", "").lower() or q in m.get("name", "").lower()]
        rows = []
        for m in matched:
            usd = in_m * (1 - ch) * float(m.get("in_1m") or 0) + in_m * ch * float(m.get("cache_1m") or 0) + out_m * float(m.get("out_1m") or 0)
            rows.append({
                "id": m["id"],
                "source": m.get("source"),
                "monthly_usd": round(usd, 2),
                "monthly_cny": round(usd * fx),
                "in_1m": m.get("in_1m"),
                "cache_1m": m.get("cache_1m"),
                "out_1m": m.get("out_1m"),
            })
        rows.sort(key=lambda r: r["monthly_usd"])
        return json.dumps({
            "usage": {"input_millions": in_m, "output_millions": out_m, "cache_hit_pct": round(ch * 100, 1)},
            "usd_cny": fx,
            "calculator_url": "https://exactfeecalc.com/llm-api-cost-calculator",
            "estimates": rows[:15],
        }, ensure_ascii=False, indent=2)

    if name == "compare_coding_plan_vs_api":
        days = max(1, int(args.get("days_per_month", 22)))
        turns = max(1, int(args.get("turns_per_day", 45)))
        ctx_in = max(1000, int(args.get("avg_input_tokens_per_turn", 60000)))
        ctx_out = max(100, int(args.get("avg_output_tokens_per_turn", 2500)))
        ch = max(0.0, min(0.95, float(args.get("cache_hit_pct", 80)) / 100.0))
        total_turns = days * turns
        in_m = (total_turns * ctx_in) / 1e6
        out_m = (total_turns * ctx_out) / 1e6
        opus_usd = in_m * ((1 - ch) * 4.0 + ch * 0.20) + out_m * 20.0
        sol_usd = in_m * ((1 - ch) * 2.0 + ch * 0.10) + out_m * 10.0
        return json.dumps({
            "total_turns": total_turns,
            "input_millions": round(in_m, 2),
            "output_millions": round(out_m, 2),
            "direct_opus_5_5_usd": round(opus_usd, 2),
            "direct_sonnet_5_5_or_gpt_6_2_sol_usd": round(sol_usd, 2),
            "usd_cny": fx,
            "interactive_calculator": "https://ai.exactfeecalc.com/ai-coding-plans.html",
        }, ensure_ascii=False, indent=2)

    raise ValueError(f"Unknown tool: {name}")


def send(msg: dict):
    sys.stdout.write(json.dumps(msg, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except Exception:
            continue
        rid = req.get("id")
        method = req.get("method", "")
        if method == "initialize":
            send({
                "jsonrpc": "2.0",
                "id": rid,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "pricepulse-ai-mcp", "version": "1.0.0"},
                },
            })
        elif method == "tools/list":
            send({"jsonrpc": "2.0", "id": rid, "result": {"tools": TOOLS}})
        elif method == "tools/call":
            params = req.get("params") or {}
            try:
                text = handle_tool_call(params.get("name", ""), params.get("arguments") or {})
                send({"jsonrpc": "2.0", "id": rid, "result": {"content": [{"type": "text", "text": text}]}})
            except Exception as exc:
                send({"jsonrpc": "2.0", "id": rid, "result": {"isError": True, "content": [{"type": "text", "text": str(exc)}]}})
        elif rid is not None:
            send({"jsonrpc": "2.0", "id": rid, "result": {}})


if __name__ == "__main__":
    main()
