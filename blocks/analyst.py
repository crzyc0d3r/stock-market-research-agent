"""Analyst block: turns raw data + indicators into a research note.

Backends (LLM_BACKEND env var):
- "rules"  (default) deterministic heuristic analyst; runs with no keys.
- "openai" any OpenAI-compatible chat endpoint (OPENAI_API_KEY, optional
  OPENAI_BASE_URL / OPENAI_MODEL).
- "ollama" a local model served by Ollama (https://github.com/ollama/ollama),
  optional OLLAMA_HOST / OLLAMA_MODEL.
"""
from __future__ import annotations

import json
import os
from typing import Any, Dict

PROMPT = """You are an equity research analyst. Using the data below, write a
concise research note (<= 180 words) with: current stance (bullish/neutral/
bearish), the 2-3 strongest drivers, and one risk to the thesis. Data:
{data}"""


def _llm_openai(prompt: str) -> str:
    import requests

    base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    resp = requests.post(
        f"{base}/chat/completions",
        headers={"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"},
        json={
            "model": os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.4,
        },
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"].strip()


def _llm_ollama(prompt: str) -> str:
    import requests

    host = os.environ.get("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
    resp = requests.post(
        f"{host}/api/generate",
        json={"model": os.environ.get("OLLAMA_MODEL", "llama3.2"), "prompt": prompt, "stream": False},
        timeout=120,
    )
    resp.raise_for_status()
    return resp.json()["response"].strip()


def _rules(inputs: Dict[str, Any]) -> str:
    ind = inputs["indicators"]
    news = inputs.get("news", [])
    avg_sent = sum(n["sentiment"] for n in news) / len(news) if news else 0.0
    score = 0
    drivers = []
    if ind.get("trend") == "uptrend":
        score += 1
        drivers.append(f"20-day SMA ({ind.get('sma20')}) is above the 50-day ({ind.get('sma50')}), confirming an uptrend")
    elif ind.get("trend") == "downtrend":
        score -= 1
        drivers.append(f"20-day SMA ({ind.get('sma20')}) is below the 50-day ({ind.get('sma50')}), confirming a downtrend")
    rsi = ind.get("rsi")
    if rsi is not None:
        if rsi >= 70:
            score -= 1
            drivers.append(f"RSI at {rsi} signals overbought conditions")
        elif rsi <= 30:
            score += 1
            drivers.append(f"RSI at {rsi} signals oversold conditions")
        else:
            drivers.append(f"RSI at {rsi} is in neutral territory")
    if avg_sent > 0.15:
        score += 1
        drivers.append(f"news flow is net positive (avg sentiment {avg_sent:+.2f})")
    elif avg_sent < -0.15:
        score -= 1
        drivers.append(f"news flow is net negative (avg sentiment {avg_sent:+.2f})")
    stance = "bullish" if score > 0 else "bearish" if score < 0 else "neutral"
    risk = (
        "a reversal in news sentiment"
        if abs(avg_sent) > 0.15
        else "a break of the 50-day moving average"
    )
    lines = [f"Stance: {stance} (score {score:+d})", "Drivers:"]
    lines += [f"- {d}" for d in drivers[:3]]
    lines += [
        f"Positioning: price sits at {ind.get('range_position_pct')}% of its ~6-month range "
        f"({ind.get('period_low')}-{ind.get('period_high')}); 1-month return {ind.get('return_1m_pct')}%.",
        f"Key risk: {risk}.",
    ]
    return "\n".join(lines)


def run(inputs: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
    backend = os.environ.get("LLM_BACKEND", "rules").lower()
    if backend in ("openai", "ollama"):
        data = json.dumps(
            {
                "ticker": inputs["ticker"],
                "quote": inputs["quote"],
                "indicators": inputs["indicators"],
                "news": inputs.get("news", []),
            },
            indent=2,
        )
        text = (_llm_openai if backend == "openai" else _llm_ollama)(PROMPT.format(data=data))
    else:
        text = _rules(inputs)
    return {"analysis": text, "analyst_backend": backend}
