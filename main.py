"""CLI entry point for the stock research workflow."""
from __future__ import annotations

import argparse

from engine import Workflow


def main() -> None:
    ap = argparse.ArgumentParser(description="Run the agentic stock research workflow")
    ap.add_argument("--ticker", default="NVDA", help="stock symbol to research")
    ap.add_argument("--workflow", default="workflow.json", help="workflow definition file")
    ap.add_argument("--offline", action="store_true", help="use deterministic demo data (no API keys)")
    ap.add_argument("--send", action="store_true", help="actually deliver to Telegram (needs bot env vars)")
    args = ap.parse_args()

    wf = Workflow.from_file(args.workflow)
    results = wf.run({"ticker": args.ticker, "offline": args.offline, "send": args.send})
    delivery = results["telegram"]["delivery"]
    print(f"\n[done] delivery status: {delivery['status']}")


if __name__ == "__main__":
    main()
