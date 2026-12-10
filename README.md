# Long Tail Diligence Agent

A Solana token due-diligence agent built on live CoinGecko data. Give it a
ticker (`SOL`, `BONK`) or a Solana contract address and it produces a short
memo — price history, liquidity, holder concentration, security flags and
same-category comparables — where **every figure links back to the CoinGecko
or GeckoTerminal page it came from**.

Built for the [Long Tail: AI Agents with CoinGecko Data](https://superteam.fun/earn/listing/long-tail-ai-agents-with-coingecko-data/)
track of the CoinGecko × Superteam Solana hackathon (1–15 Dec 2026).

## Quickstart

```bash
git clone https://github.com/lcl1833886813-ctrl/longtail-diligence-agent.git
cd longtail-diligence-agent
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Optional but recommended: a CoinGecko API key unlocks Analyst-plan limits.
# Without one the agent falls back to the free public API.
cp .env.example .env
# edit .env and set COINGECKO_API_KEY

python run.py SOL
python run.py BONK
python run.py DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263
```

Each run writes two files into `reports/`:

- `<symbol>-memo.md` — the diligence memo (Markdown)
- `<symbol>-report.html` — the same memo as a standalone, shareable HTML page
  with an inline 30-day price chart

Options: `python run.py --help`

```text
positional arguments:
  query          token ticker (e.g. SOL) or Solana contract address
options:
  --out DIR      output directory (default: reports)
  --days N       price-history window in days (default: 30)
  --no-html      skip the HTML report
```

## Example output

![BONK diligence report](screenshots/bonk-report.png)

![SOL diligence report](screenshots/sol-report.png)

Sample memos generated with the Analyst key are in
[`reports/sol-memo.md`](reports/sol-memo.md) and
[`reports/bonk-memo.md`](reports/bonk-memo.md).

## How CoinGecko API is used

CoinGecko data is the core of the product — every number in the memo comes
from the API, and the memo links each one to its source page.

| Endpoint | What it powers |
|---|---|
| `GET /ping` | Health check before a run |
| `GET /search` | Resolve a ticker to a CoinGecko coin id |
| `GET /coins/{id}` | Price, market cap, FDV, volume, rank, supply, ATH, categories |
| `GET /coins/{id}/market_chart` | 30-day price history (drives the chart and the 30-day range) |
| `GET /coins/markets?category=` | Same-category comparables (top 4 by market cap) |
| `GET /onchain/networks/solana/tokens/{address}` | Onchain price, market cap, FDV, 24h volume, total pooled liquidity |
| `GET /onchain/networks/solana/tokens/{address}/pools` | Top Solana pools: liquidity, volume, price change |
| `GET /onchain/networks/solana/tokens/{address}/info` | GeckoTerminal trust score, holder distribution, mint/freeze authority, honeypot flag, developer holding |

With a Pro API key the client uses `https://pro-api.coingecko.com/api/v3`
with the `x-cg-pro-api-key` header. A free Demo key also works
(`COINGECKO_DEMO_API_KEY`, `x-cg-demo-api-key` header on the public API).
Without any key the agent still runs on market data, but CoinGecko requires
a key for the onchain endpoints, so the pools / holder / security sections
are skipped and marked as such. The key is read from the
`COINGECKO_API_KEY` environment variable (see `.env.example`) and is **never
committed** — `.env` is git-ignored.

## How Solana is used

- All onchain data is fetched for network id **`solana`** via the CoinGecko
  Onchain API (`/onchain/networks/solana/...`).
- Input can be a native ticker or a raw Solana contract address (base58,
  32–44 chars). Native SOL resolves to its onchain twin, wrapped SOL
  (`So11111111111111111111111111111111111111112`).
- Pool and token links point to GeckoTerminal Solana pages
  (`geckoterminal.com/solana/pools/...`, `.../tokens/...`), so a judge can
  verify liquidity and holder data onchain in one click.
- Risk flags are grounded in Solana onchain facts: pooled liquidity,
  top-10 holder concentration, mint/freeze authority status, honeypot flag
  and developer holding percentage.

## Risk flags

Flags are rule-based and each cites the number behind it — no invented data:

- Thin / modest pooled liquidity (< $100k / < $1M)
- Holder concentration (top 10 > 50% / > 30%)
- Mint or freeze authority still live
- Honeypot flag
- Developer holding > 10%
- FDV > 3× market cap (unlock overhang)
- 30-day drawdown ≤ −50%
- GeckoTerminal trust score < 30

## Notes

- This memo is generated data, not investment advice.
- Figures are only as fresh as the CoinGecko API response at generation time.
- Requires Python 3.10+ and `requests` (see `requirements.txt`).
