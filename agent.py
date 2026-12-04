#!/usr/bin/env python3
"""
Long Tail Token Due-Diligence Agent
====================================
Give it a ticker (e.g. BONK) or a Solana mint address. It gathers price
history, liquidity, holder concentration, security flags and same-category
comparables, then writes a short memo in which every figure is traceable to
its source and fetch timestamp.

Data sources (all free/public by default):
  * CoinGecko public API  - search, markets, market_chart, coin detail,
                            contract lookup, categories. If COINGECKO_API_KEY
                            is set, the Pro/Analyst base URL is used instead.
  * Solana JSON-RPC       - getAccountInfo (mint/freeze authority, supply),
                            getTokenSupply, getTokenLargestAccounts
                            (holder concentration). Default endpoint is the
                            public mainnet-beta RPC; override with
                            SOLANA_RPC_URL.
  * DexScreener public API - DEX pool liquidity / volume for Solana tokens.

No third-party packages: Python 3.9+ standard library only.

Usage:
  python3 agent.py BONK
  python3 agent.py DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263 --days 90
  python3 agent.py SOL --out memo.md
  python3 agent.py BONK --json
"""

import argparse
import json
import math
import os
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

# --------------------------------------------------------------------------
# Config
# --------------------------------------------------------------------------

CG_PUBLIC = "https://api.coingecko.com/api/v3"
CG_PRO = "https://pro-api.coingecko.com/api/v3"
DEXSCREENER = "https://api.dexscreener.com/latest/dex/tokens"
DEFAULT_RPC = "https://api.mainnet-beta.solana.com"
USER_AGENT = "longtail-due-diligence-agent/0.1 (+https://superteam.fun/earn/hackathon/long-tail)"

SOURCES = []  # (label, url, fetched_at_iso, status)


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def http_json(url, payload=None, headers=None, retries=3, timeout=25):
    """GET (or POST if payload) JSON with small retry/backoff. Returns parsed
    JSON or raises RuntimeError with a readable reason."""
    last_err = None
    for attempt in range(retries):
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode() if payload is not None else None,
            headers={"User-Agent": USER_AGENT, "Accept": "application/json",
                     **({"Content-Type": "application/json"} if payload is not None else {}),
                     **(headers or {})},
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8", "replace"))
        except urllib.error.HTTPError as e:
            last_err = f"HTTP {e.code} {e.reason}"
            if e.code in (401, 403, 404):
                break
        except Exception as e:  # timeouts, resets
            last_err = f"{type(e).__name__}: {e}"
        time.sleep(2.5 * (attempt + 1))
    raise RuntimeError(last_err or "request failed")


# --------------------------------------------------------------------------
# CoinGecko client
# --------------------------------------------------------------------------

class CoinGecko:
    def __init__(self):
        self.key = os.environ.get("COINGECKO_API_KEY", "").strip()
        self.base = CG_PRO if self.key else CG_PUBLIC
        self.headers = {"x-cg-pro-api-key": self.key} if self.key else {}

    def get(self, path, params=None):
        qs = ("?" + urllib.parse.urlencode(params)) if params else ""
        url = f"{self.base}{path}{qs}"
        try:
            data = http_json(url, headers=self.headers)
            SOURCES.append((f"CoinGecko {path}", url, now_iso(), "ok"))
            return data
        except RuntimeError as e:
            SOURCES.append((f"CoinGecko {path}", url, now_iso(), f"failed: {e}"))
            raise

    def search(self, query):
        return self.get("/search", {"query": query})

    def markets(self, ids=None, category=None, per_page=10):
        params = {"vs_currency": "usd", "order": "market_cap_desc",
                  "per_page": per_page, "page": 1,
                  "price_change_percentage": "24h,7d,30d"}
        if ids:
            params["ids"] = ",".join(ids)
        if category:
            params["category"] = category
        return self.get("/coins/markets", params)

    def market_chart(self, coin_id, days):
        return self.get(f"/coins/{coin_id}/market_chart",
                        {"vs_currency": "usd", "days": days})

    def coin(self, coin_id):
        return self.get(f"/coins/{coin_id}",
                        {"localization": "false", "tickers": "false",
                         "market_data": "true", "community_data": "false",
                         "developer_data": "false", "sparkline": "false"})

    def coin_by_contract(self, platform, address):
        return self.get(f"/coins/{platform}/contract/{address}")

    def categories_list(self):
        return self.get("/coins/categories/list")


# --------------------------------------------------------------------------
# Solana RPC client
# --------------------------------------------------------------------------

class SolanaRPC:
    def __init__(self):
        self.url = os.environ.get("SOLANA_RPC_URL", DEFAULT_RPC)
        self._id = 0

    def call(self, method, params):
        self._id += 1
        payload = {"jsonrpc": "2.0", "id": self._id, "method": method, "params": params}
        try:
            # Public RPC rate-limits heavy calls (getTokenLargestAccounts);
            # retry longer with backoff.
            data = http_json(self.url, payload=payload, retries=6, timeout=30)
            SOURCES.append((f"Solana RPC {method}", self.url, now_iso(), "ok"))
        except RuntimeError as e:
            SOURCES.append((f"Solana RPC {method}", self.url, now_iso(), f"failed: {e}"))
            raise
        if "error" in data:
            raise RuntimeError(f"RPC error: {data['error']}")
        return data.get("result")

    def mint_info(self, mint):
        res = self.call("getAccountInfo", [mint, {"encoding": "jsonParsed"}])
        value = (res or {}).get("value")
        if not value:
            return None
        parsed = value.get("data", {}).get("parsed", {})
        return {"owner_program": value.get("owner"),
                "lamports": value.get("lamports"),
                "parsed_type": parsed.get("type"),
                "info": parsed.get("info", {})}

    def token_supply(self, mint):
        res = self.call("getTokenSupply", [mint])
        return (res or {}).get("value")

    def largest_accounts(self, mint):
        # getTokenLargestAccounts is the most rate-limited method on public
        # RPCs; walk a small fallback chain before giving up.
        endpoints = [self.url,
                     "https://solana.drpc.org",
                     "https://solana-mainnet.g.alchemy.com/v2/demo",
                     "https://solana-rpc.publicnode.com"]
        seen, last_err = set(), None
        for ep in endpoints:
            if ep in seen:
                continue
            seen.add(ep)
            try:
                payload = {"jsonrpc": "2.0", "id": 1,
                           "method": "getTokenLargestAccounts", "params": [mint]}
                data = http_json(ep, payload=payload, retries=2, timeout=30)
                if "error" in data:
                    raise RuntimeError(f"RPC error: {data['error']}")
                SOURCES.append(("Solana RPC getTokenLargestAccounts", ep, now_iso(), "ok"))
                return (data.get("result") or {}).get("value", [])
            except RuntimeError as e:
                last_err = e
                SOURCES.append(("Solana RPC getTokenLargestAccounts", ep, now_iso(), f"failed: {e}"))
        raise RuntimeError(f"all RPC endpoints rate-limited/failed (last: {last_err}); "
                           "set SOLANA_RPC_URL to a dedicated endpoint")


# --------------------------------------------------------------------------
# DexScreener (DEX liquidity for Solana tokens)
# --------------------------------------------------------------------------

def dexscreener_pairs(mint):
    url = f"{DEXSCREENER}/{mint}"
    try:
        data = http_json(url)
        SOURCES.append(("DexScreener token pairs", url, now_iso(), "ok"))
        return data.get("pairs") or []
    except RuntimeError as e:
        SOURCES.append(("DexScreener token pairs", url, now_iso(), f"failed: {e}"))
        return []


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------

BASE58 = set("123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz")


def looks_like_solana_address(s):
    return 32 <= len(s) <= 44 and all(c in BASE58 for c in s)


def fmt_usd(x, digits=2):
    if x is None:
        return "n/a"
    if abs(x) >= 1e9:
        return f"${x/1e9:,.{digits}f}B"
    if abs(x) >= 1e6:
        return f"${x/1e6:,.{digits}f}M"
    if abs(x) >= 1e3:
        return f"${x/1e3:,.{digits}f}K"
    if abs(x) >= 1:
        return f"${x:,.{digits}f}"
    return f"${x:.8f}".rstrip("0").rstrip(".")


def fmt_pct(x, digits=2):
    return "n/a" if x is None else f"{x:+.{digits}f}%"


def fmt_num(x):
    if x is None:
        return "n/a"
    return f"{x:,.0f}" if abs(x) >= 100 else f"{x:,.4f}"


def price_stats(prices):
    """prices: list of [ms, price]. Returns dict of window stats."""
    if not prices:
        return {}
    vals = [p[1] for p in prices]
    first, last = vals[0], vals[-1]
    daily = []
    step = max(1, len(vals) // 30)
    sampled = vals[::step]
    for a, b in zip(sampled, sampled[1:]):
        if a > 0:
            daily.append(math.log(b / a))
    vol = (statistics.pstdev(daily) * math.sqrt(365) * 100) if len(daily) > 2 else None
    return {
        "points": len(vals),
        "first": first, "last": last,
        "change_pct": (last / first - 1) * 100 if first else None,
        "min": min(vals), "max": max(vals),
        "drawdown_from_window_high_pct": (last / max(vals) - 1) * 100 if max(vals) else None,
        "annualised_volatility_pct": vol,
        "window_start": datetime.fromtimestamp(prices[0][0] / 1000, timezone.utc).strftime("%Y-%m-%d"),
        "window_end": datetime.fromtimestamp(prices[-1][0] / 1000, timezone.utc).strftime("%Y-%m-%d"),
    }


# --------------------------------------------------------------------------
# Agent pipeline
# --------------------------------------------------------------------------

def resolve_coin(cg, rpc, query):
    """Returns (coin_id, mint_or_None, resolution_note)."""
    if looks_like_solana_address(query):
        mint = query
        try:
            detail = cg.coin_by_contract("solana", mint)
            return detail["id"], mint, f"mint address resolved via CoinGecko contract lookup -> {detail['id']}"
        except RuntimeError:
            return None, mint, "mint address not listed on CoinGecko; onchain-only report"
    data = cg.search(query)
    coins = data.get("coins", [])
    exact = [c for c in coins if c.get("symbol", "").lower() == query.lower()]
    pool = exact or coins
    if not pool:
        raise RuntimeError(f"no CoinGecko coin found for '{query}'")
    pool.sort(key=lambda c: (c.get("market_cap_rank") is None, c.get("market_cap_rank") or 10**9))
    chosen = pool[0]
    mint = None
    try:
        detail = cg.coin(chosen["id"])
        platforms = detail.get("platforms") or {}
        mint = platforms.get("solana") or None
    except RuntimeError:
        detail = {}
    return chosen["id"], mint, f"ticker resolved via CoinGecko search -> {chosen['id']} ({chosen.get('name')})"


def peer_comparison(cg, coin_id, categories):
    """Same-category peers by market cap; falls back to BTC/ETH/SOL benchmarks."""
    peers, basis = [], None
    if categories:
        try:
            cat_list = cg.categories_list()
            name_to_id = {c["name"].lower(): c["category_id"] for c in cat_list}
            # Prefer thematic categories (Meme, Dog-Themed, DeFi...) over
            # chain-ecosystem / index buckets, which make poor peers.
            def cat_rank(cat):
                low = cat.lower()
                if "ecosystem" in low or "index" in low:
                    return 2
                if "solana" in low:
                    return 1
                return 0
            for cat in sorted(categories, key=cat_rank):
                cid = name_to_id.get(cat.lower())
                if cid:
                    rows = cg.markets(category=cid, per_page=8)
                    peers = [r for r in rows if r["id"] != coin_id][:5]
                    basis = f"CoinGecko category '{cat}' (id: {cid}), top by market cap"
                    break
        except RuntimeError:
            peers = []
    if not peers:
        rows = cg.markets(ids=["bitcoin", "ethereum", "solana"])
        peers = [r for r in rows if r["id"] != coin_id]
        basis = "benchmark fallback (BTC/ETH/SOL) - no usable category"
    return peers, basis


def build_report(query, days):
    cg = CoinGecko()
    rpc = SolanaRPC()
    report = {"query": query, "generated_at": now_iso(), "days": days,
              "flags": [], "sections": {}}

    coin_id, mint, note = resolve_coin(cg, rpc, query)
    report["resolution"] = note
    report["coin_id"] = coin_id
    report["mint"] = mint

    market = {}
    if coin_id:
        rows = cg.markets(ids=[coin_id])
        market = rows[0] if rows else {}
    report["sections"]["market"] = market

    # --- price history -----------------------------------------------------
    hist = {}
    if coin_id:
        try:
            chart = cg.market_chart(coin_id, days)
            hist = price_stats(chart.get("prices", []))
            vols = chart.get("total_volumes", [])
            if vols:
                hist["avg_daily_volume_usd"] = statistics.mean(v[1] for v in vols[-24:]) \
                    if days <= 1 else statistics.mean(v[1] for v in vols)
        except RuntimeError as e:
            hist = {"error": str(e)}
    report["sections"]["price_history"] = hist

    # --- Solana onchain ------------------------------------------------------
    onchain = {}
    if mint:
        try:
            info = rpc.mint_info(mint)
            if info and info.get("parsed_type") == "mint":
                mi = info["info"]
                onchain["mint_authority"] = mi.get("mintAuthority")
                onchain["freeze_authority"] = mi.get("freezeAuthority")
                onchain["decimals"] = mi.get("decimals")
                onchain["is_initialized"] = mi.get("isInitialized")
                onchain["owner_program"] = info.get("owner_program")
                supply = rpc.token_supply(mint)
                if supply:
                    onchain["supply_ui"] = supply.get("uiAmount")
                    onchain["supply_raw"] = supply.get("amount")
                try:
                    largest = rpc.largest_accounts(mint)
                    total = float(supply["uiAmount"]) if supply and supply.get("uiAmount") else None
                    top = []
                    for acc in largest[:10]:
                        ui = acc.get("uiAmount")
                        top.append({"address": acc.get("address"), "ui_amount": ui,
                                    "pct_of_supply": (ui / total * 100) if (ui and total) else None})
                    onchain["largest_accounts"] = top
                    if top and total:
                        onchain["top1_pct"] = top[0]["pct_of_supply"]
                        onchain["top5_pct"] = sum(t["pct_of_supply"] or 0 for t in top[:5])
                        onchain["top10_pct"] = sum(t["pct_of_supply"] or 0 for t in top[:10])
                except RuntimeError as e:
                    onchain["largest_accounts_error"] = str(e)
            else:
                onchain["error"] = "address is not an SPL mint account"
        except RuntimeError as e:
            onchain["error"] = str(e)
    report["sections"]["solana_onchain"] = onchain

    # --- DEX liquidity --------------------------------------------------------
    dex = {}
    if mint:
        pairs = dexscreener_pairs(mint)
        sol_pairs = [p for p in pairs if p.get("chainId") == "solana"]
        if sol_pairs:
            total_liq = sum((p.get("liquidity") or {}).get("usd") or 0 for p in sol_pairs)
            total_vol = sum((p.get("volume") or {}).get("h24") or 0 for p in sol_pairs)
            top_pairs = sorted(sol_pairs, key=lambda p: (p.get("liquidity") or {}).get("usd") or 0,
                               reverse=True)[:5]
            dex = {"pairs_found": len(sol_pairs),
                   "total_liquidity_usd": total_liq,
                   "total_volume_24h_usd": total_vol,
                   "top_pairs": [{"dex": p.get("dexId"), "pair": p.get("pairAddress"),
                                  "liquidity_usd": (p.get("liquidity") or {}).get("usd"),
                                  "volume_24h_usd": (p.get("volume") or {}).get("h24"),
                                  "url": p.get("url")} for p in top_pairs]}
    report["sections"]["dex_liquidity"] = dex

    # --- peers -----------------------------------------------------------------
    categories = []
    if coin_id:
        try:
            detail = cg.coin(coin_id)
            categories = detail.get("categories") or []
        except RuntimeError:
            categories = []
    report["categories"] = categories
    peers, basis = peer_comparison(cg, coin_id, categories) if coin_id else ([], "no CoinGecko listing")
    report["sections"]["peers"] = {"basis": basis, "rows": peers}

    # --- security flags ---------------------------------------------------------
    flags = report["flags"]
    if onchain.get("mint_authority"):
        flags.append(("HIGH", f"Mint authority is still live ({onchain['mint_authority']}): supply can be inflated."))
    elif mint and onchain.get("parsed_type") != "error" and "mint_authority" in onchain:
        flags.append(("OK", "Mint authority revoked (null): supply cannot be inflated via mint."))
    if onchain.get("freeze_authority"):
        flags.append(("HIGH", f"Freeze authority is still live ({onchain['freeze_authority']}): holder accounts can be frozen."))
    elif mint and "freeze_authority" in onchain:
        flags.append(("OK", "Freeze authority revoked (null)."))
    top10 = onchain.get("top10_pct")
    if top10 is not None:
        if top10 >= 50:
            flags.append(("HIGH", f"Top 10 token accounts hold {top10:.1f}% of supply (includes LP vaults / exchange wallets; verify owners before concluding)."))
        elif top10 >= 25:
            flags.append(("MEDIUM", f"Top 10 token accounts hold {top10:.1f}% of supply."))
        else:
            flags.append(("OK", f"Top 10 token accounts hold {top10:.1f}% of supply."))
    liq = dex.get("total_liquidity_usd")
    if liq is not None:
        if liq < 50_000:
            flags.append(("HIGH", f"Total DEX liquidity is only {fmt_usd(liq)}: thin exit liquidity."))
        elif liq < 250_000:
            flags.append(("MEDIUM", f"Total DEX liquidity is {fmt_usd(liq)}: modest depth."))
        else:
            flags.append(("OK", f"Total DEX liquidity {fmt_usd(liq)} across {dex.get('pairs_found')} Solana pools."))
    mcap = market.get("market_cap")
    vol24 = market.get("total_volume")
    if mcap and vol24:
        ratio = vol24 / mcap
        if ratio < 0.01:
            flags.append(("MEDIUM", f"24h volume / market cap is {ratio:.3f}: low turnover."))
    ath_dd = market.get("ath_change_percentage")
    if ath_dd is not None and ath_dd < -90:
        flags.append(("MEDIUM", f"Price is {ath_dd:.1f}% below all-time high."))
    if not mint and coin_id == "solana":
        flags.append(("INFO", "Native SOL: no SPL mint to audit; mint/freeze checks not applicable."))
    if not coin_id:
        flags.append(("HIGH", "Token is not listed on CoinGecko: no independent market data; treat as unverified."))

    report["sources"] = [{"label": l, "url": u, "fetched_at": t, "status": s}
                         for (l, u, t, s) in SOURCES]
    return report


# --------------------------------------------------------------------------
# Memo rendering
# --------------------------------------------------------------------------

def render_memo(r):
    m = r["sections"].get("market", {})
    h = r["sections"].get("price_history", {})
    oc = r["sections"].get("solana_onchain", {})
    dex = r["sections"].get("dex_liquidity", {})
    peers = r["sections"].get("peers", {})
    name = m.get("name") or r["query"]
    sym = (m.get("symbol") or "").upper()
    ts = r["generated_at"]

    out = []
    out.append(f"# Token Due-Diligence Memo: {name} ({sym})")
    out.append("")
    out.append(f"- Generated: {ts} (UTC) by Long Tail Due-Diligence Agent")
    out.append(f"- Query: `{r['query']}` - {r['resolution']}")
    if r.get("mint"):
        out.append(f"- Solana mint: `{r['mint']}`")
    if r.get("categories"):
        out.append(f"- CoinGecko categories: {', '.join(r['categories'])}")
    out.append("")

    out.append("## Verdict flags")
    out.append("")
    if r["flags"]:
        for sev, msg in r["flags"]:
            out.append(f"- **[{sev}]** {msg}")
    else:
        out.append("- No flags raised by automated checks (not a safety guarantee).")
    out.append("")

    out.append("## Market snapshot (CoinGecko)")
    out.append("")
    if m:
        out.append(f"- Price: {fmt_usd(m.get('current_price'))} "
                   f"(24h {fmt_pct(m.get('price_change_percentage_24h'))}, "
                   f"7d {fmt_pct(m.get('price_change_percentage_7d_in_currency'))}, "
                   f"30d {fmt_pct(m.get('price_change_percentage_30d_in_currency'))})")
        out.append(f"- Market cap: {fmt_usd(m.get('market_cap'))} (rank #{m.get('market_cap_rank')}); "
                   f"FDV: {fmt_usd(m.get('fully_diluted_valuation'))}")
        out.append(f"- 24h volume: {fmt_usd(m.get('total_volume'))}; "
                   f"volume/mcap: {(m['total_volume']/m['market_cap']):.3f}" if m.get("market_cap") and m.get("total_volume") else "- 24h volume: n/a")
        out.append(f"- Circulating supply: {fmt_num(m.get('circulating_supply'))}; "
                   f"total supply: {fmt_num(m.get('total_supply'))}; max supply: {fmt_num(m.get('max_supply'))}")
        out.append(f"- ATH: {fmt_usd(m.get('ath'))} ({fmt_pct(m.get('ath_change_percentage'))} from ATH, "
                   f"ATH date {str(m.get('ath_date'))[:10]})")
        out.append(f"- Last updated by source: {m.get('last_updated')}")
    else:
        out.append("- No CoinGecko market data (token unlisted or lookup failed).")
    out.append("")

    out.append(f"## Price history, last {r['days']} days (CoinGecko market_chart)")
    out.append("")
    if h and "error" not in h:
        out.append(f"- Window: {h.get('window_start')} -> {h.get('window_end')} ({h.get('points')} points)")
        out.append(f"- Change over window: {fmt_pct(h.get('change_pct'))} "
                   f"({fmt_usd(h.get('first'))} -> {fmt_usd(h.get('last'))})")
        out.append(f"- Range: low {fmt_usd(h.get('min'))}, high {fmt_usd(h.get('max'))}; "
                   f"drawdown from window high: {fmt_pct(h.get('drawdown_from_window_high_pct'))}")
        if h.get("annualised_volatility_pct") is not None:
            out.append(f"- Annualised volatility (sampled log returns): {h['annualised_volatility_pct']:.1f}%")
        if h.get("avg_daily_volume_usd"):
            out.append(f"- Average volume in window: {fmt_usd(h['avg_daily_volume_usd'])}")
    else:
        out.append(f"- Unavailable: {h.get('error', 'no data')}")
    out.append("")

    out.append("## Solana onchain checks (Solana JSON-RPC)")
    out.append("")
    if oc.get("error"):
        out.append(f"- Unavailable: {oc['error']}")
    elif oc:
        out.append(f"- Mint authority: {oc.get('mint_authority') or 'revoked (null)'}")
        out.append(f"- Freeze authority: {oc.get('freeze_authority') or 'revoked (null)'}")
        out.append(f"- Decimals: {oc.get('decimals')}; initialized: {oc.get('is_initialized')}; "
                   f"token program: `{oc.get('owner_program')}`")
        out.append(f"- Onchain supply: {fmt_num(oc.get('supply_ui'))}")
        if oc.get("top10_pct") is not None:
            out.append(f"- Holder concentration: top 1 = {oc['top1_pct']:.2f}%, "
                       f"top 5 = {oc['top5_pct']:.2f}%, top 10 = {oc['top10_pct']:.2f}% of supply")
            out.append("")
            out.append("| # | Token account | Balance | % of supply |")
            out.append("|---|---|---|---|")
            for i, t in enumerate(oc.get("largest_accounts", []), 1):
                out.append(f"| {i} | `{t['address']}` | {fmt_num(t['ui_amount'])} | "
                           f"{t['pct_of_supply']:.2f}% |" if t.get("pct_of_supply") is not None
                           else f"| {i} | `{t['address']}` | {fmt_num(t['ui_amount'])} | n/a |")
            out.append("")
            out.append("Note: largest token accounts typically include DEX pool vaults and "
                       "exchange wallets; concentration alone does not prove insider control.")
        if oc.get("largest_accounts_error"):
            out.append(f"- Largest accounts unavailable: {oc['largest_accounts_error']}")
    else:
        out.append("- Not applicable (no Solana mint resolved).")
    out.append("")

    out.append("## DEX liquidity (DexScreener, Solana pools)")
    out.append("")
    if dex:
        out.append(f"- Pools found: {dex.get('pairs_found')}; total liquidity: "
                   f"{fmt_usd(dex.get('total_liquidity_usd'))}; 24h DEX volume: "
                   f"{fmt_usd(dex.get('total_volume_24h_usd'))}")
        for p in dex.get("top_pairs", []):
            out.append(f"- {p['dex']} pool `{p['pair']}`: liquidity {fmt_usd(p['liquidity_usd'])}, "
                       f"24h volume {fmt_usd(p['volume_24h_usd'])} ({p['url']})")
        out.append("- LP lock/burn status is not exposed by the public DexScreener API; "
                   "verify LP token ownership onchain before trusting a pool.")
    else:
        out.append("- No Solana DEX pool data found (token may trade only on CEXes, or lookup failed).")
    out.append("")

    out.append("## Peer comparison (CoinGecko)")
    out.append("")
    out.append(f"Basis: {peers.get('basis')}")
    out.append("")
    rows = peers.get("rows", [])
    if rows or m:
        out.append("| Token | Price | MCap | 24h | 7d | 30d | 24h vol |")
        out.append("|---|---|---|---|---|---|---|")
        def row(x, bold=False):
            n = f"**{x.get('name')} ({(x.get('symbol') or '').upper()})**" if bold else \
                f"{x.get('name')} ({(x.get('symbol') or '').upper()})"
            return (f"| {n} | {fmt_usd(x.get('current_price'))} | {fmt_usd(x.get('market_cap'))} | "
                    f"{fmt_pct(x.get('price_change_percentage_24h'))} | "
                    f"{fmt_pct(x.get('price_change_percentage_7d_in_currency'))} | "
                    f"{fmt_pct(x.get('price_change_percentage_30d_in_currency'))} | "
                    f"{fmt_usd(x.get('total_volume'))} |")
        if m:
            out.append(row(m, bold=True))
        for p in rows:
            out.append(row(p))
    else:
        out.append("- No peer data available.")
    out.append("")

    out.append("## Sources")
    out.append("")
    for s in r["sources"]:
        out.append(f"- {s['label']}: {s['url']} (fetched {s['fetched_at']}, {s['status']})")
    out.append("")
    out.append("Data by CoinGecko (https://www.coingecko.com). Solana onchain data via public "
               "JSON-RPC. DEX pool data via DexScreener. This memo is automated research, "
               "not financial advice; every figure above links to the source that produced it.")
    out.append("")
    return "\n".join(out)


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(description="Token due-diligence agent (CoinGecko + Solana).")
    ap.add_argument("query", help="ticker (e.g. BONK) or Solana mint address")
    ap.add_argument("--days", type=int, default=30, help="price-history window in days (default 30)")
    ap.add_argument("--out", help="write memo to this file instead of stdout")
    ap.add_argument("--json", action="store_true", help="print raw JSON report instead of memo")
    args = ap.parse_args(argv)

    try:
        report = build_report(args.query, args.days)
    except RuntimeError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1

    if args.json:
        text = json.dumps(report, indent=2, ensure_ascii=False)
    else:
        text = render_memo(report)

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"memo written to {args.out}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
