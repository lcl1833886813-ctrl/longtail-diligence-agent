"""Token due-diligence agent.

Input: a ticker (e.g. ``SOL``, ``BONK``) or a Solana contract address.
Output: a structured diligence memo — price history, liquidity, holder
concentration, security flags and same-category comparables — where every
figure links back to the CoinGecko / GeckoTerminal page it came from.
"""

from datetime import datetime, timezone

from .client import CoinGeckoClient, CoinGeckoError

BASE58 = set("123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz")
WRAPPED_SOL = "So11111111111111111111111111111111111111112"


def is_solana_address(text):
    return 32 <= len(text) <= 44 and all(c in BASE58 for c in text)


def _num(value, default=None):
    try:
        if value is None:
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _pct(value):
    return None if value is None else round(value, 2)


class DiligenceAgent:
    def __init__(self, client=None):
        self.client = client or CoinGeckoClient()

    # -- input resolution ----------------------------------------------
    def resolve(self, query):
        """Return (coin_id, solana_address) for a ticker or an address."""
        query = query.strip()
        if is_solana_address(query):
            token = self.client.onchain_token(query)
            coin_id = None
            if token:
                coin_id = token["data"]["attributes"].get("coingecko_coin_id")
            return coin_id, query
        result = self.client.search(query)
        coins = (result or {}).get("coins", [])
        if not coins:
            raise ValueError(f"No CoinGecko coin found for '{query}'")
        exact = [c for c in coins if c["symbol"].upper() == query.upper()]
        coin = exact[0] if exact else coins[0]
        coin_id = coin["id"]
        detail = self.client.coin(coin_id) or {}
        address = (detail.get("platforms") or {}).get("solana")
        if not address and coin_id == "solana":
            # Native SOL has no contract address; wrapped SOL is its onchain twin.
            address = WRAPPED_SOL
        return coin_id, address

    # -- data gathering -------------------------------------------------
    def gather(self, query, days=30):
        coin_id, address = self.resolve(query)
        data = {
            "query": query,
            "coin_id": coin_id,
            "address": address,
            "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
            "api_plan": self.client.plan,
            "coin": None,
            "chart": None,
            "onchain": None,
            "pools": [],
            "info": None,
            "peers": [],
            "flags": [],
        }
        if coin_id:
            data["coin"] = self.client.coin(coin_id)
            data["chart"] = self.client.market_chart(coin_id, days=days)
        if address:
            # Onchain endpoints need an API key (401 without one). Without a
            # key the memo still runs on market data; onchain sections are
            # skipped and marked as such instead of crashing.
            try:
                token = self.client.onchain_token(address)
                if token:
                    data["onchain"] = token["data"]["attributes"]
                pools = self.client.onchain_pools(address)
                if pools:
                    data["pools"] = [p["attributes"] for p in pools["data"]][:5]
                info = self.client.onchain_token_info(address)
                if info:
                    data["info"] = info["data"]["attributes"]
            except CoinGeckoError:
                data["onchain_unavailable"] = True
            if not coin_id and data["onchain"]:
                data["coin_id"] = data["onchain"].get("coingecko_coin_id")
                if data["coin_id"]:
                    data["coin"] = self.client.coin(data["coin_id"])
                    data["chart"] = self.client.market_chart(data["coin_id"], days=days)
        coin = data["coin"] or {}
        categories = coin.get("categories") or []
        if categories:
            # Prefer the Solana peer group: CoinGecko sometimes lists a Solana
            # token under another chain first (e.g. BONK under "BNB Chain Ecosystem").
            preferred = ("Solana Ecosystem", "Meme")
            chosen = next((c for c in preferred if c in categories), categories[0])
            # /coins/markets wants the category *slug* (e.g. smart-contract-platform),
            # while /coins returns display names (e.g. "Smart Contract Platform").
            slug_by_name = self._category_slugs()
            slug = slug_by_name.get(chosen) or chosen.lower().replace(" ", "-")
            peers = self.client.markets_by_category(slug, per_page=5) or []
            data["peers"] = [p for p in peers if p["id"] != coin_id][:4]
            data["category"] = chosen

        data["flags"] = self._risk_flags(data)
        data["name"] = coin.get("name") or (data["onchain"] or {}).get("name") or query
        data["symbol"] = (coin.get("symbol") or "").upper() or (data["onchain"] or {}).get("symbol") or query.upper()
        return data

    def _category_slugs(self):
        if not hasattr(self, "_slug_cache"):
            mapping = {}
            for item in self.client.coin_categories() or []:
                mapping[item.get("name")] = item.get("category_id")
            self._slug_cache = mapping
        return self._slug_cache

    # -- risk flags (rule-based, each cites the number behind it) ------
    def _risk_flags(self, d):
        flags = []
        oc = d.get("onchain") or {}
        info = d.get("info") or {}
        coin = d.get("coin") or {}
        md = coin.get("market_data") or {}

        reserve = _num(oc.get("total_reserve_in_usd"))
        if reserve is not None and reserve < 100_000:
            flags.append(("high", "Thin liquidity",
                          f"total pooled liquidity is ${reserve:,.0f} (< $100k)."))
        elif reserve is not None and reserve < 1_000_000:
            flags.append(("medium", "Modest liquidity",
                          f"total pooled liquidity is ${reserve:,.0f} (< $1M)."))

        holders = (info.get("holders") or {}).get("distribution_percentage") or {}
        top10 = _num(holders.get("top_10"))
        if top10 is not None and top10 > 50:
            flags.append(("high", "Concentrated holders",
                          f"top 10 holders own {top10:.1f}% of supply."))
        elif top10 is not None and top10 > 30:
            flags.append(("medium", "Fairly concentrated holders",
                          f"top 10 holders own {top10:.1f}% of supply."))

        if str(info.get("mint_authority", "")).lower() == "yes":
            flags.append(("medium", "Mint authority still live",
                          "new tokens can still be minted by the mint authority."))
        if str(info.get("freeze_authority", "")).lower() == "yes":
            flags.append(("medium", "Freeze authority still live",
                          "token accounts can still be frozen by the freeze authority."))
        if str(info.get("is_honeypot", "")).lower() in ("yes", "true"):
            flags.append(("high", "Honeypot flag",
                          "CoinGecko flags this token as a honeypot."))

        dev_pct = _num(info.get("developer_holding_percentage"))
        if dev_pct is not None and dev_pct > 10:
            flags.append(("medium", "Large developer holding",
                          f"developer wallets hold {dev_pct:.1f}% of supply."))

        mcap = _num(md.get("market_cap", {}).get("usd"))
        fdv = _num(md.get("fully_diluted_valuation", {}).get("usd"))
        if mcap and fdv and fdv / mcap > 3:
            flags.append(("medium", "Large unlock overhang",
                          f"FDV (${fdv:,.0f}) is {fdv / mcap:.1f}x market cap — "
                          "most supply is not circulating yet."))

        chg30 = _pct(md.get("price_change_percentage_30d"))
        if chg30 is not None and chg30 <= -50:
            flags.append(("medium", "Sharp 30-day drawdown",
                          f"price is down {chg30:.1f}% over the last 30 days."))

        score = _num(info.get("gt_score"))
        if score is not None and score < 30:
            flags.append(("medium", "Low GeckoTerminal trust score",
                          f"GT score is {score:.0f}/100."))
        return flags

    # -- links ----------------------------------------------------------
    @staticmethod
    def links(d):
        out = {}
        if d.get("coin_id"):
            out["coingecko_coin"] = f"https://www.coingecko.com/en/coins/{d['coin_id']}"
        if d.get("address"):
            out["geckoterminal_token"] = (
                f"https://www.geckoterminal.com/solana/tokens/{d['address']}"
            )
        return out

    @staticmethod
    def pool_link(pool):
        return f"https://www.geckoterminal.com/solana/pools/{pool.get('address')}"
