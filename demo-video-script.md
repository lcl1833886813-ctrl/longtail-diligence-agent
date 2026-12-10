# Demo video script — Long Tail Diligence Agent

Target: ~2 min 30 sec, English narration, 5 sections.
Visuals use only the project's real report screenshots
(`screenshots/bonk-report.png`, `screenshots/sol-report.png`) and title cards.
No AI-generated interface images. No API key anywhere.

## 1 — Opening (title card)

> Meet the Long Tail Diligence Agent — a Solana token due-diligence agent.
> Give it a ticker or a contract address, and in seconds it hands you a short
> memo: price, liquidity, holders, and security flags — every number linked
> to its source.

## 2 — Demo: BONK (report bands, slow zoom)

> Let's run it on BONK. One command: python run dot py BONK. And here's the
> memo it writes. The verdict comes first: a medium flag — the top ten
> holders own forty-one percent of the supply. Then the snapshot: price, a
> market cap of about a hundred and sixty-five million dollars, twenty-four
> hour volume near nineteen million, and a GeckoTerminal trust score of
> fifty-nine out of a hundred. The thirty-day chart shows the token down
> about thirty-four percent. Scroll down to liquidity: five Solana pools,
> about one point three million dollars pooled in total. And holders: just
> over a million wallets, with the top ten holding forty-one percent.
> Security: mint and freeze authority are both off, no honeypot flag,
> developer holding zero. Finally, comparables — BONK next to the biggest
> tokens in the Solana ecosystem.

On-screen callouts (burned in, matching the visible band):
- "Market cap $164.74M · Trust score 59/100"
- "30-day change: -33.5%"
- "Top 10 holders: 41.0%"
- "Mint authority: off · Developer holding: 0%"

## 3 — Second run: SOL (report bands, slow zoom)

> Same run, different token — SOL. The agent flags a high concentration: the
> top ten holders own fifty-nine point four percent. Market cap thirty-five
> billion dollars, sixteen billion dollars of pooled liquidity across
> Solana, and a trust score of ninety out of a hundred.

On-screen callouts:
- "Top 10 holders: 59.4% · Trust score 90/100"
- "Pooled liquidity: $16.06B"

## 4 — Three points (one card each)

> Three things make this work. First, CoinGecko data drives everything —
> prices, pools, holders, security — pulled live from the CoinGecko API.
> Second, it's Solana-native: every onchain check runs on the Solana
> network, from wrapped SOL to the newest pools. And third, every number is
> traceable — click any figure and you land on the CoinGecko or
> GeckoTerminal page it came from. Nothing invented, nothing hidden.

Cards:
1. "CoinGecko data drives everything" — prices, pools, holders, security, live from the API
2. "Solana-native onchain data" — every check runs on the Solana network
3. "Every number traceable" — each figure links to its CoinGecko / GeckoTerminal source

## 5 — Closing (end card)

> The code is open source — the GitHub link is on screen now. Built for the
> Long Tail hackathon: CoinGecko data, Solana, and one command to diligence
> any token.

End card: https://github.com/lcl1833886813-ctrl/longtail-diligence-agent
