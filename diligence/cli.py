"""CLI for the Solana token due-diligence agent."""

import argparse
import os
import sys

from .agent import DiligenceAgent
from .client import CoinGeckoClient
from .report import render_html, render_markdown


def load_dotenv(path=".env"):
    """Minimal .env loader (no extra dependency)."""
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip())


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Solana token due-diligence agent (CoinGecko data).")
    parser.add_argument("query", help="token ticker (e.g. SOL) or Solana contract address")
    parser.add_argument("--out", default="reports", help="output directory (default: reports)")
    parser.add_argument("--days", type=int, default=30, help="price-history window in days (default: 30)")
    parser.add_argument("--no-html", action="store_true", help="skip the HTML report")
    args = parser.parse_args(argv)

    load_dotenv()
    client = CoinGeckoClient()
    if client.ping() is None:
        print("error: CoinGecko API ping failed", file=sys.stderr)
        return 1
    print(f"CoinGecko API: ok (plan: {client.plan})")

    agent = DiligenceAgent(client)
    try:
        data = agent.gather(args.query, days=args.days)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    os.makedirs(args.out, exist_ok=True)
    slug = (data["symbol"] or "token").lower()
    md_path = os.path.join(args.out, f"{slug}-memo.md")
    with open(md_path, "w", encoding="utf-8") as fh:
        fh.write(render_markdown(data))
    print(f"memo: {md_path}")
    if not args.no_html:
        html_path = os.path.join(args.out, f"{slug}-report.html")
        with open(html_path, "w", encoding="utf-8") as fh:
            fh.write(render_html(data))
        print(f"report: {html_path}")

    print(f"{data['name']} ({data['symbol']}) — "
          f"{len(data['flags'])} risk flag(s), "
          f"{len(data['pools'])} pool(s), {len(data['peers'])} peer(s)")
    for level, title, detail in data["flags"]:
        print(f"  [{level.upper()}] {title}: {detail}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
