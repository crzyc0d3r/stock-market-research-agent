"""Technical indicators block: SMA crossover, RSI, range position, momentum."""
from __future__ import annotations

from typing import Any, Dict, List


def _sma(closes: List[float], window: int) -> float | None:
    if len(closes) < window:
        return None
    return sum(closes[-window:]) / window


def _rsi(closes: List[float], period: int = 14) -> float | None:
    if len(closes) <= period:
        return None
    gains, losses = [], []
    for prev, cur in zip(closes[-period - 1 : -1], closes[-period:]):
        delta = cur - prev
        gains.append(max(delta, 0.0))
        losses.append(max(-delta, 0.0))
    avg_gain, avg_loss = sum(gains) / period, sum(losses) / period
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return 100.0 - 100.0 / (1.0 + rs)


def run(inputs: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
    closes = [p["close"] for p in inputs["series"]]
    smas = {f"sma{w}": _sma(closes, w) for w in config.get("sma_windows", [20, 50])}
    rsi = _rsi(closes, config.get("rsi_period", 14))
    high, low = max(closes), min(closes)
    last = closes[-1]
    ind: Dict[str, Any] = {
        **{k: round(v, 2) for k, v in smas.items() if v is not None},
        "rsi": round(rsi, 1) if rsi is not None else None,
        "period_high": round(high, 2),
        "period_low": round(low, 2),
        "range_position_pct": round(100 * (last - low) / (high - low), 1) if high > low else 50.0,
        "return_1m_pct": round((last / closes[-22] - 1) * 100, 2) if len(closes) >= 22 else None,
    }
    sma_short = smas.get("sma20")
    sma_long = smas.get("sma50")
    if sma_short and sma_long:
        ind["trend"] = "uptrend" if sma_short > sma_long else "downtrend"
    return {"indicators": ind}
