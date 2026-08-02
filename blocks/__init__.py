"""Block registry: maps block type names to callables run(inputs, config) -> dict."""
from .market_data import run as market_data
from .indicators import run as indicators
from .analyst import run as analyst
from .report import run as report
from .telegram import run as telegram

REGISTRY = {
    "market_data": market_data,
    "indicators": indicators,
    "analyst": analyst,
    "report": report,
    "telegram": telegram,
}
