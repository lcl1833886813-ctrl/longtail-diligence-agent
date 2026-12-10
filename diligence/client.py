"""CoinGecko API client.

Uses the Pro API (https://pro-api.coingecko.com/api/v3) with the
``x-cg-pro-api-key`` header when COINGECKO_API_KEY is set, and falls back to
the free public API (https://api.coingecko.com/api/v3) without a key.
"""

import os
import time

import requests

PRO_BASE = "https://pro-api.coingecko.com/api/v3"
PUBLIC_BASE = "https://api.coingecko.com/api/v3"


class CoinGeckoError(Exception):
    """Raised when the CoinGecko API cannot serve a request."""


class CoinGeckoClient:
    """Thin wrapper around the CoinGecko REST + Onchain APIs."""

    def __init__(self, api_key=None, timeout=25):
        self.api_key = (api_key or os.environ.get("COINGECKO_API_KEY") or "").strip()
        self.demo_key = (os.environ.get("COINGECKO_DEMO_API_KEY") or "").strip()
        self.base = PRO_BASE if self.api_key else PUBLIC_BASE
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"Accept": "application/json"})
        if self.api_key:
            self.session.headers.update({"x-cg-pro-api-key": self.api_key})
        elif self.demo_key:
            self.session.headers.update({"x-cg-demo-api-key": self.demo_key})

    @property
    def plan(self):
        if self.api_key:
            return "Analyst (Pro)"
        if self.demo_key:
            return "Demo"
        return "Public (no key)"

    def get(self, path, params=None):
        """GET ``path``; returns parsed JSON, ``None`` on 404, raises otherwise."""
        url = self.base + path
        for attempt in range(4):
            resp = self.session.get(url, params=params, timeout=self.timeout)
            if resp.status_code == 429:
                wait = int(resp.headers.get("Retry-After", "10"))
                time.sleep(min(max(wait, 5), 60))
                continue
            if resp.status_code == 404:
                return None
            try:
                resp.raise_for_status()
            except requests.HTTPError as exc:
                raise CoinGeckoError(f"GET {path} -> HTTP {resp.status_code}: {resp.text[:200]}") from exc
            return resp.json()
        raise CoinGeckoError(f"GET {path} -> rate limited after retries")

    # -- discovery ------------------------------------------------------
    def ping(self):
        return self.get("/ping")

    def search(self, query):
        return self.get("/search", params={"query": query})

    # -- market data ----------------------------------------------------
    def coin(self, coin_id):
        return self.get(
            f"/coins/{coin_id}",
            params={
                "localization": "false",
                "tickers": "false",
                "market_data": "true",
                "community_data": "false",
                "developer_data": "false",
                "sparkline": "false",
            },
        )

    def market_chart(self, coin_id, days=30):
        return self.get(
            f"/coins/{coin_id}/market_chart",
            params={"vs_currency": "usd", "days": days, "interval": "daily"},
        )

    def markets_by_category(self, category, per_page=5):
        return self.get(
            "/coins/markets",
            params={
                "vs_currency": "usd",
                "category": category,
                "order": "market_cap_desc",
                "per_page": per_page,
                "page": 1,
                "sparkline": "false",
            },
        )

    def coin_categories(self):
        return self.get("/coins/categories/list")

    # -- onchain (Solana) ----------------------------------------------
    def onchain_token(self, address):
        return self.get(f"/onchain/networks/solana/tokens/{address}")

    def onchain_pools(self, address):
        return self.get(f"/onchain/networks/solana/tokens/{address}/pools")

    def onchain_token_info(self, address):
        return self.get(f"/onchain/networks/solana/tokens/{address}/info")
