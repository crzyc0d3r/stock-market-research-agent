"""Delivery block: sends the briefing to a Telegram chat via the Bot API.

Needs TELEGRAM_BOT_TOKEN (from @BotFather) and TELEGRAM_CHAT_ID. Without them,
or without --send, it dry-runs and prints the report to stdout instead.
Bot API reference: https://core.telegram.org/bots/api#sendmessage
"""
from __future__ import annotations

import os
from typing import Any, Dict


def run(inputs: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")
    if not inputs.get("send") or not token or not chat_id:
        print("\n----- report (dry run, not sent) -----\n")
        print(inputs["report"])
        print("\n--------------------------------------")
        return {"delivery": {"status": "dry-run", "sent": False}}

    import requests

    resp = requests.post(
        f"https://api.telegram.org/bot{token}/sendMessage",
        json={
            "chat_id": chat_id,
            "text": inputs["report"],
            "parse_mode": config.get("parse_mode", "Markdown"),
        },
        timeout=30,
    )
    resp.raise_for_status()
    return {"delivery": {"status": "sent", "sent": True, "message_id": resp.json()["result"]["message_id"]}}
