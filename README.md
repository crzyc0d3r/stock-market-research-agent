# stock-market-research-agent

An agentic stock market research workflow: it pulls market data and news for a
ticker, computes technical indicators, has an analyst step (LLM or
deterministic rules) write a research note, composes a Markdown briefing, and
delivers it to a Telegram chat.

The workflow is defined declaratively in `workflow.json` and executed by a
small DAG engine — the same node-and-edge model used by visual drag-and-drop
workflow builders such as [Sim](https://github.com/simstudioai/sim), where this
kind of stock-research agent can be assembled from blocks in minutes. This
repo is the code-first equivalent: every block is a plain Python function, so
the whole pipeline runs locally (or in Docker) with zero external services.

## Architecture

```mermaid
flowchart LR
    W[workflow.json] --> E[engine.py<br/>DAG executor]
    E --> MD[market_data<br/>Alpha Vantage / offline demo]
    MD --> IN[indicators<br/>SMA - RSI - range]
    MD --> AN[analyst<br/>rules - OpenAI - Ollama]
    IN --> AN
    MD --> RP[report<br/>Markdown briefing]
    IN --> RP
    AN --> RP
    RP --> TG[telegram<br/>Bot API / dry run]
```

## Code map

| File | Responsibility |
| --- | --- |
| `workflow.json` | Declarative workflow: nodes (typed blocks + config) and edges (data flow). |
| `engine.py` | Loads the workflow, validates it, topologically sorts nodes, runs each block with the merged outputs of its upstream nodes. |
| `blocks/__init__.py` | Registry mapping block type names to their `run(inputs, config)` functions. |
| `blocks/market_data.py` | Fetches quote, daily price series, and news sentiment from [Alpha Vantage](https://www.alphavantage.co/documentation/) (REST; the same data is available via their [MCP server](https://mcp.alphavantage.co)); `--offline` generates deterministic synthetic data instead. |
| `blocks/indicators.py` | SMA(20/50) trend, RSI(14), ~6-month range position, 1-month return. |
| `blocks/analyst.py` | Writes the research note. Backends: deterministic rules (default), any OpenAI-compatible endpoint, or a local model via [Ollama](https://github.com/ollama/ollama). |
| `blocks/report.py` | Assembles the final Markdown briefing. |
| `blocks/telegram.py` | Sends the briefing with the [Telegram Bot API](https://core.telegram.org/bots/api); dry-runs (prints to stdout) unless `--send` and bot credentials are set. |
| `main.py` | CLI entry point. |
| `Dockerfile` | Container image for hosting the workflow locally. |

Blocks communicate through plain dicts: each block returns a dict that is
merged into the inputs of every downstream block, so adding a node = writing
one function and two lines of JSON.

## Run it

```bash
pip install -r requirements.txt

# no keys needed - synthetic data + dry-run delivery
python main.py --ticker NVDA --offline

# live data (free key: https://www.alphavantage.co/support/#api-key)
export ALPHAVANTAGE_API_KEY=your_key_here
python main.py --ticker NVDA

# LLM-written analyst note (optional)
export LLM_BACKEND=openai OPENAI_API_KEY=your_key_here   # or LLM_BACKEND=ollama
python main.py --ticker NVDA

# real Telegram delivery (create a bot with @BotFather)
export TELEGRAM_BOT_TOKEN=your_bot_token TELEGRAM_CHAT_ID=your_chat_id
python main.py --ticker NVDA --send
```

Docker:

```bash
docker build -t stock-research-agent .
docker run --rm stock-research-agent                       # offline demo
docker run --rm -e ALPHAVANTAGE_API_KEY=... -e TELEGRAM_BOT_TOKEN=... \
  -e TELEGRAM_CHAT_ID=... stock-research-agent python main.py --ticker AAPL --send
```

All credentials are read from environment variables; nothing is stored in the
repo.
