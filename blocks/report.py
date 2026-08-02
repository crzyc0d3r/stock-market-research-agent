"""Report block: composes the final Markdown research briefing."""
from __future__ import annotations

import datetime as _dt
from typing import Any, Dict


def run(inputs: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
    ind = inputs["indicators"]
    news_lines = [
        f"- {n['title']} ({n['sentiment']:+.2f})" for n in inputs.get("news", [])
    ] or ["- no recent headlines"]
    report = "\n".join(
        [
            f"*{config.get('title', 'Stock Research Briefing')}: {inputs['ticker']}*",
            f"_{_dt.datetime.now().strftime('%Y-%m-%d %H:%M')}_",
            "",
            f"*Price*: {inputs['quote']['price']} ({inputs['quote']['change_pct']})",
            f"*Trend*: {ind.get('trend', 'n/a')} | *RSI(14)*: {ind.get('rsi')} | "
            f"*SMA20/50*: {ind.get('sma20')}/{ind.get('sma50')}",
            f"*~6-month range*: {ind.get('period_low')} - {ind.get('period_high')} "
            f"(now at {ind.get('range_position_pct')}%)",
            "",
            "*Analyst note*",
            inputs["analysis"],
            "",
            "*Headlines*",
            *news_lines,
        ]
    )
    return {"report": report}
