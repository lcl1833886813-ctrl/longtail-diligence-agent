"""Render a diligence memo as Markdown and as a standalone HTML report.

Every figure in the memo links back to the CoinGecko / GeckoTerminal page
it came from, so a reader can verify each number in one click.
"""

from datetime import datetime, timezone


def _usd(value, digits=2):
    if value is None:
        return "n/a"
    try:
        value = float(value)
    except (TypeError, ValueError):
        return "n/a"
    if value == 0:
        return "$0"
    av = abs(value)
    if av >= 1_000_000_000:
        return f"${value / 1_000_000_000:.2f}B"
    if av >= 1_000_000:
        return f"${value / 1_000_000:.2f}M"
    if av >= 1_000:
        return f"${value / 1_000:.2f}K"
    if av >= 1:
        return f"${value:,.{digits}f}"
    if av >= 0.01:
        return f"${value:,.4f}"
    # Sub-cent tokens (e.g. BONK): show up to 8 decimals, trim trailing zeros.
    return "$" + f"{value:.8f}".rstrip("0").rstrip(".")


def _pct(value):
    if value is None:
        return "n/a"
    try:
        return f"{float(value):+.1f}%"
    except (TypeError, ValueError):
        return "n/a"


def _fmt(value):
    if value is None:
        return "n/a"
    try:
        return f"{float(value):,.0f}"
    except (TypeError, ValueError):
        return str(value)


def _price_chart_svg(prices, width=720, height=180):
    """Minimal inline SVG line chart from [[ms, price], ...] points."""
    if not prices or len(prices) < 2:
        return ""
    xs = [p[0] for p in prices]
    ys = [p[1] for p in prices]
    lo, hi = min(ys), max(ys)
    span = (hi - lo) or 1
    pts = []
    for x, y in prices:
        px = 8 + (x - xs[0]) / (xs[-1] - xs[0] or 1) * (width - 16)
        py = height - 24 - (y - lo) / span * (height - 48)
        pts.append(f"{px:.1f},{py:.1f}")
    color = "#16a34a" if ys[-1] >= ys[0] else "#dc2626"
    return (
        f'<svg viewBox="0 0 {width} {height}" width="100%" role="img" '
        f'aria-label="30-day price chart">'
        f'<polyline points="{" ".join(pts)}" fill="none" stroke="{color}" '
        f'stroke-width="2"/>'
        f'<text x="8" y="14" font-size="11" fill="#666">30-day price (USD) — '
        f'low {_usd(lo)} · high {_usd(hi)}</text></svg>'
    )


def build_sections(d):
    """Shared content model used by both renderers."""
    from .agent import DiligenceAgent

    coin = d.get("coin") or {}
    md = coin.get("market_data") or {}
    oc = d.get("onchain") or {}
    info = d.get("info") or {}
    links = DiligenceAgent.links(d)
    coin_url = links.get("coingecko_coin", "#")
    token_url = links.get("geckoterminal_token", "#")

    price = (md.get("current_price") or {}).get("usd") or _num(oc.get("price_usd"))
    mcap = (md.get("market_cap") or {}).get("usd") or _num(oc.get("market_cap_usd"))
    fdv = (md.get("fully_diluted_valuation") or {}).get("usd") or _num(oc.get("fdv_usd"))
    vol24 = (md.get("total_volume") or {}).get("usd") or _num((oc.get("volume_usd") or {}).get("h24"))

    chart = (d.get("chart") or {}).get("prices") or []
    chg7 = _pct(md.get("price_change_percentage_7d"))
    chg30 = _pct(md.get("price_change_percentage_30d"))
    ath = (md.get("ath") or {}).get("usd")
    ath_chg_val = (md.get("ath_change_percentage") or {}).get("usd")
    if ath_chg_val is None and ath and price:
        ath_chg_val = (price - ath) / ath * 100
    ath_chg = _pct(ath_chg_val)

    holders = (info.get("holders") or {}).get("distribution_percentage") or {}
    gt_score = info.get("gt_score")
    return {
        "coin_url": coin_url, "token_url": token_url,
        "price": price, "mcap": mcap, "fdv": fdv, "vol24": vol24,
        "rank": coin.get("market_cap_rank"),
        "chg7": chg7, "chg30": chg30, "ath": ath, "ath_chg": ath_chg,
        "chart": chart, "holders": holders, "gt_score": gt_score,
        "circ": md.get("circulating_supply"),
        "total_supply": md.get("total_supply") or _num(oc.get("total_supply")),
        "max_supply": md.get("max_supply"),
    }


def _num(value, default=None):
    try:
        return None if value is None else float(value)
    except (TypeError, ValueError):
        return default


def render_markdown(d):
    from .agent import DiligenceAgent

    s = build_sections(d)
    coin = d.get("coin") or {}
    oc = d.get("onchain") or {}
    info = d.get("info") or {}
    L = []
    A = L.append
    A(f"# Diligence Memo: {d['name']} ({d['symbol']})")
    A("")
    A(f"Generated {d['generated_at']} · CoinGecko API plan: {d['api_plan']} · "
      f"Solana network: `solana`")
    if d.get("address"):
        A(f"Contract: [`{d['address']}`]({s['token_url']})")
    A("")
    if d["flags"]:
        A("## Verdict")
        A("")
        for level, title, detail in d["flags"]:
            A(f"- **[{level.upper()}] {title}** — {detail}")
        A("")
    else:
        A("## Verdict")
        A("")
        A("No material risk flags from the checks below. This is a data summary, "
          "not investment advice.")
        A("")

    A("## Snapshot")
    A("")
    A("| Metric | Value | Source |")
    A("|---|---|---|")
    A(f"| Price | {_usd(s['price'], 4)} | [CoinGecko]({s['coin_url']}) |")
    A(f"| Market cap | {_usd(s['mcap'])} | [CoinGecko]({s['coin_url']}) |")
    A(f"| FDV | {_usd(s['fdv'])} | [CoinGecko]({s['coin_url']}) |")
    A(f"| 24h volume | {_usd(s['vol24'])} | [CoinGecko]({s['coin_url']}) |")
    A(f"| Market-cap rank | {s['rank'] or 'n/a'} | [CoinGecko]({s['coin_url']}) |")
    A(f"| GeckoTerminal trust score | "
      f"{f'{s['gt_score']:.0f}/100' if s['gt_score'] is not None else 'n/a'} | "
      f"[GeckoTerminal]({s['token_url']}) |")
    A("")

    A("## Price & momentum")
    A("")
    A(f"- 7-day change: **{s['chg7']}** · 30-day change: **{s['chg30']}**")
    if s["ath"]:
        A(f"- All-time high: {_usd(s['ath'])} ({s['ath_chg']} from ATH)")
    if s["chart"]:
        lo = min(p[1] for p in s["chart"])
        hi = max(p[1] for p in s["chart"])
        A(f"- 30-day range: {_usd(lo, 4)} – {_usd(hi, 4)}")
    A(f"- Source: [CoinGecko market chart]({s['coin_url']})")
    A("")

    A("## Liquidity & trading (Solana pools)")
    A("")
    if d["pools"]:
        A("| Pool | Liquidity | 24h volume | 24h change |")
        A("|---|---|---|---|")
        for p in d["pools"][:3]:
            reserve = _num(p.get("reserve_in_usd"))
            vol = _num((p.get("volume_usd") or {}).get("h24"))
            chg = _pct((p.get("price_change_percentage") or {}).get("h24"))
            A(f"| [{p.get('name')}]({DiligenceAgent.pool_link(p)}) | "
              f"{_usd(reserve)} | {_usd(vol)} | {chg} |")
        total_reserve = _num(oc.get("total_reserve_in_usd"))
        if total_reserve:
            A(f"- Total pooled liquidity across Solana: **{_usd(total_reserve)}**")
    else:
        if d.get("onchain_unavailable"):
            A("Onchain data needs a CoinGecko API key — set COINGECKO_API_KEY "
              "in `.env` (see README).")
        else:
            A("No Solana pool data returned by CoinGecko for this token.")
    A("")

    A("## Supply & holders")
    A("")
    A(f"- Circulating supply: {_fmt(s['circ'])}")
    A(f"- Total supply: {_fmt(s['total_supply'])}")
    A(f"- Max supply: {_fmt(s['max_supply'])}")
    if s["holders"]:
        A("- Holder distribution "
          f"([GeckoTerminal]({s['token_url']})):")
        for k in ("top_10", "11_20", "21_40", "rest"):
            if k in s["holders"]:
                A(f"  - {k.replace('_', '–')}: {s['holders'][k]}%")
        count = (info.get("holders") or {}).get("count")
        if count:
            A(f"  - Holder wallets: {_fmt(count)}")
    A("")

    A("## Security flags")
    A("")
    if info:
        A(f"- GeckoTerminal verified: {info.get('gt_verified')}")
        A(f"- Mint authority: {info.get('mint_authority')}")
        A(f"- Freeze authority: {info.get('freeze_authority')}")
        A(f"- Honeypot: {info.get('is_honeypot')}")
        dev = info.get("developer_holding_percentage")
        A(f"- Developer holding: {f'{dev}%' if dev is not None else 'n/a'}")
        A(f"- Source: [GeckoTerminal token info]({s['token_url']})")
    else:
        if d.get("onchain_unavailable"):
            A("Onchain security data needs a CoinGecko API key — set "
              "COINGECKO_API_KEY in `.env` (see README).")
        else:
            A("No onchain security data returned by CoinGecko for this token.")
    A("")

    if d["peers"]:
        A(f"## Comparables — {d.get('category', 'same category')}")
        A("")
        A("| Token | Price | Market cap | 24h change |")
        A("|---|---|---|---|")
        for p in d["peers"]:
            A(f"| [{p['name']} ({p['symbol'].upper()})]"
              f"(https://www.coingecko.com/en/coins/{p['id']}) | "
              f"{_usd(p.get('current_price'))} | {_usd(p.get('market_cap'))} | "
              f"{_pct(p.get('price_change_percentage_24h'))} |")
        A("")

    A("## Sources")
    A("")
    if s["coin_url"] != "#":
        A(f"- CoinGecko coin page: {s['coin_url']}")
    if s["token_url"] != "#":
        A(f"- GeckoTerminal token page: {s['token_url']}")
    A("- Price history, pools, holder distribution and security flags all come "
      "from the CoinGecko API (see README, “How CoinGecko API is used”).")
    A("")
    A("_This memo is generated data, not investment advice. Figures are only as "
      "fresh as the CoinGecko API response at generation time._")
    return "\n".join(L)


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>Diligence Memo: {name} ({symbol})</title>
<style>
body{{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;max-width:820px;
margin:32px auto;padding:0 20px;color:#1a1a1a;line-height:1.55}}
h1{{font-size:26px}}h2{{border-bottom:1px solid #ddd;padding-bottom:4px}}
table{{border-collapse:collapse;width:100%}}th,td{{border:1px solid #ddd;
padding:6px 10px;text-align:left}}th{{background:#f4f4f4}}
.flag-high{{color:#b91c1c;font-weight:700}}.flag-medium{{color:#b45309;font-weight:700}}
.muted{{color:#666;font-size:13px}}a{{color:#0369a1}}
.verdict{{background:#fffbeb;border:1px solid #fcd34d;border-radius:8px;padding:12px 16px}}
</style></head><body>
<h1>Diligence Memo: {name} ({symbol})</h1>
<p class="muted">Generated {generated_at} · CoinGecko API plan: {api_plan} ·
Solana network: <code>solana</code>{address_line}</p>
{verdict}
<h2>Snapshot</h2>
<table><tr><th>Metric</th><th>Value</th><th>Source</th></tr>
<tr><td>Price</td><td>{price}</td><td><a href="{coin_url}">CoinGecko</a></td></tr>
<tr><td>Market cap</td><td>{mcap}</td><td><a href="{coin_url}">CoinGecko</a></td></tr>
<tr><td>FDV</td><td>{fdv}</td><td><a href="{coin_url}">CoinGecko</a></td></tr>
<tr><td>24h volume</td><td>{vol24}</td><td><a href="{coin_url}">CoinGecko</a></td></tr>
<tr><td>Market-cap rank</td><td>{rank}</td><td><a href="{coin_url}">CoinGecko</a></td></tr>
<tr><td>GeckoTerminal trust score</td><td>{gt_score}</td><td><a href="{token_url}">GeckoTerminal</a></td></tr>
</table>
<h2>Price &amp; momentum</h2>
<p>7-day change: <b>{chg7}</b> · 30-day change: <b>{chg30}</b>{ath_line}</p>
{chart_svg}
<h2>Liquidity &amp; trading (Solana pools)</h2>
{pools_html}
<h2>Supply &amp; holders</h2>
<p>Circulating: {circ} · Total: {total_supply} · Max: {max_supply}</p>
{holders_html}
<h2>Security flags</h2>
{security_html}
{peers_html}
<h2>Sources</h2>
<p class="muted">{sources}<br>Figures come from the CoinGecko API at generation
time. This memo is generated data, not investment advice.</p>
</body></html>"""


def render_html(d):
    from .agent import DiligenceAgent

    s = build_sections(d)
    oc = d.get("onchain") or {}
    info = d.get("info") or {}

    if d["flags"]:
        items = "".join(
            f'<li><span class="flag-{lv}">{lv.upper()}</span> <b>{t}</b> — {x}</li>'
            for lv, t, x in d["flags"]
        )
        verdict = f'<div class="verdict"><ul>{items}</ul></div>'
    else:
        verdict = ('<div class="verdict">No material risk flags from the checks '
                   'below. This is a data summary, not investment advice.</div>')

    address_line = (
        f' · Contract: <a href="{s["token_url"]}"><code>{d["address"]}</code></a>'
        if d.get("address") else ""
    )
    ath_line = (
        f' · ATH: { _usd(s["ath"])} ({s["ath_chg"]} from ATH)'
        if s["ath"] else ""
    )
    chart_svg = _price_chart_svg(s["chart"])

    if d["pools"]:
        rows = "".join(
            f"<tr><td><a href=\"{DiligenceAgent.pool_link(p)}\">{p.get('name')}</a></td>"
            f"<td>{_usd(_num(p.get('reserve_in_usd')))}</td>"
            f"<td>{_usd(_num((p.get('volume_usd') or {}).get('h24')))}</td>"
            f"<td>{_pct((p.get('price_change_percentage') or {}).get('h24'))}</td></tr>"
            for p in d["pools"][:3]
        )
        total = _num(oc.get("total_reserve_in_usd"))
        pools_html = (
            "<table><tr><th>Pool</th><th>Liquidity</th><th>24h volume</th>"
            f"<th>24h change</th></tr>{rows}</table>"
            + (f"<p>Total pooled liquidity across Solana: <b>{_usd(total)}</b></p>"
               if total else "")
        )
    else:
        note = ("Onchain data needs a CoinGecko API key — set COINGECKO_API_KEY "
                "in <code>.env</code> (see README)." if d.get("onchain_unavailable")
                else "No Solana pool data returned by CoinGecko for this token.")
        pools_html = f"<p>{note}</p>"

    if s["holders"]:
        lis = "".join(
            f"<li>{k.replace('_', '–')}: {v}%</li>"
            for k, v in s["holders"].items()
        )
        count = (info.get("holders") or {}).get("count")
        holders_html = f"<ul>{lis}</ul>" + (
            f"<p>Holder wallets: {_fmt(count)}</p>" if count else "")
    else:
        holders_html = "<p>No holder distribution data returned.</p>"

    if info:
        dev = info.get("developer_holding_percentage")
        security_html = (
            "<ul>"
            f"<li>GeckoTerminal verified: {info.get('gt_verified')}</li>"
            f"<li>Mint authority: {info.get('mint_authority')}</li>"
            f"<li>Freeze authority: {info.get('freeze_authority')}</li>"
            f"<li>Honeypot: {info.get('is_honeypot')}</li>"
            f"<li>Developer holding: {f'{dev}%' if dev is not None else 'n/a'}</li>"
            f"</ul><p class=\"muted\">Source: <a href=\"{s['token_url']}\">"
            "GeckoTerminal token info</a></p>"
        )
    else:
        note = ("Onchain security data needs a CoinGecko API key — set "
                "COINGECKO_API_KEY in <code>.env</code> (see README)."
                if d.get("onchain_unavailable")
                else "No onchain security data returned by CoinGecko.")
        security_html = f"<p>{note}</p>"

    if d["peers"]:
        rows = "".join(
            f"<tr><td><a href=\"https://www.coingecko.com/en/coins/{p['id']}\">"
            f"{p['name']} ({p['symbol'].upper()})</a></td>"
            f"<td>{_usd(p.get('current_price'))}</td>"
            f"<td>{_usd(p.get('market_cap'))}</td>"
            f"<td>{_pct(p.get('price_change_percentage_24h'))}</td></tr>"
            for p in d["peers"]
        )
        peers_html = (
            f"<h2>Comparables — {d.get('category', 'same category')}</h2>"
            "<table><tr><th>Token</th><th>Price</th><th>Market cap</th>"
            f"<th>24h change</th></tr>{rows}</table>"
        )
    else:
        peers_html = ""

    sources = " · ".join(
        f'<a href="{u}">{u}</a>' for u in
        [s["coin_url"], s["token_url"]] if u != "#"
    )
    return HTML_TEMPLATE.format(
        name=d["name"], symbol=d["symbol"], generated_at=d["generated_at"],
        api_plan=d["api_plan"], address_line=address_line, verdict=verdict,
        price=_usd(s["price"], 4), mcap=_usd(s["mcap"]), fdv=_usd(s["fdv"]),
        vol24=_usd(s["vol24"]), rank=s["rank"] or "n/a",
        gt_score=(f"{s['gt_score']:.0f}/100" if s["gt_score"] is not None else "n/a"),
        coin_url=s["coin_url"], token_url=s["token_url"],
        chg7=s["chg7"], chg30=s["chg30"], ath_line=ath_line, chart_svg=chart_svg,
        pools_html=pools_html, circ=_fmt(s["circ"]),
        total_supply=_fmt(s["total_supply"]), max_supply=_fmt(s["max_supply"]),
        holders_html=holders_html, security_html=security_html,
        peers_html=peers_html, sources=sources,
    )
