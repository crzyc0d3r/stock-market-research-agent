"""Market data block: Alpha Vantage REST API, with a deterministic offline mode.

Online mode needs the ALPHAVANTAGE_API_KEY environment variable (free key from
https://www.alphavantage.co/support/#api-key). Alpha Vantage also exposes the
same data over MCP (https://mcp.alphavantage.co) for MCP-native hosts; this
block uses the plain REST API so the pipeline has no extra dependencies.
"""
from __future__ import annotations

import datetime as _dt
import math
import os
import random
from typing import Any, Dict, List

BASE_URL = "https://www.alphavantage.co/query"


def _fetch(params: Dict[str, str]) -> Dict[str, Any]:
    import requests

    key = os.environ.get("ALPHAVANTAGE_API_KEY")
    if not key:
        raise RuntimeError("ALPHAVANTAGE_API_KEY is not set (use --offline for demo data)")
    resp = requests.get(BASE_URL, params={**params, "apikey": key}, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    if "Error Message" in data or "Note" in data or "Information" in data:
        raise RuntimeError(f"Alpha Vantage refused the request: {data}")
    return data


def _online(ticker: str, config: Dict[str, Any]) -> Dict[str, Any]:
    quote = _fetch({"function": "GLOBAL_QUOTE", "symbol": ticker}).get("Global Quote", {})
    daily_raw = _fetch({"function": config.get("function", "TIME_SERIES_DAILY"), "symbol": ticker, "outputsize": "compact"})
    series_key = next((k for k in daily_raw if "Time Series" in k), None)
    series = [
        {"date": d, "close": float(v["4. close"]), "volume": float(v.get("5. volume", 0))}
        for d, v in sorted(daily_raw.get(series_key, {}).items())
    ]
    news_raw = _fetch({"function": "NEWS_SENTIMENT", "tickers": ticker, "limit": str(config.get("news_limit", 5))})
    news = [
        {
            "title": item.get("title", ""),
            "sentiment": float(item.get("overall_sentiment_score", 0.0)),
            "source": item.get("source", ""),
        }
        for item in news_raw.get("feed", [])[: config.get("news_limit", 5)]
    ]
    return {
        "ticker": ticker,
        "quote": {
            "price": float(quote.get("05. price", series[-1]["close"] if series else 0.0)),
            "change_pct": quote.get("10. change percent", "0%"),
        },
        "series": series,
        "news": news,
    }


def _offline(ticker: str, config: Dict[str, Any]) -> Dict[str, Any]:
    """Deterministic synthetic data so the whole workflow runs with no keys."""
    rng = random.Random(hash(ticker) % (2**32))
    n_days = 130
    price = 80.0 + (hash(ticker) % 120)
    today = _dt.date.today()
    series: List[Dict[str, Any]] = []
    for i in range(n_days):
        drift = 0.0006 + 0.0025 * math.sin(i / 21.0)
        price *= 1.0 + drift + rng.gauss(0, 0.014)
        series.append(
            {
                "date": (today - _dt.timedelta(days=n_days - i)).isoformat(),
                "close": round(price, 2),
                "volume": int(rng.uniform(1e6, 8e6)),
            }
        )
    prev, last = series[-2]["close"], series[-1]["close"]
    headlines = [
        ("{t} beats quarterly revenue estimates", 0.42),
        ("Analysts split on {t} valuation after run-up", 0.05),
        ("{t} announces expanded buyback program", 0.31),
        ("Supply chain worries weigh on {t} outlook", -0.28),
        ("{t} unveils new product line at annual event", 0.22),
    ]
    news = [
        {"title": h.format(t=ticker), "sentiment": s, "source": "demo-feed"}
        for h, s in headlines[: config.get("news_limit", 5)]
    ]
    return {
        "ticker": ticker,
        "quote": {"price": last, "change_pct": f"{(last / prev - 1) * 100:+.2f}%"},
        "series": series,
        "news": news,
    }


def run(inputs: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
    ticker = inputs.get("ticker", "NVDA").upper()
    if inputs.get("offline"):
        return _offline(ticker, config)
    return _online(ticker, config)
