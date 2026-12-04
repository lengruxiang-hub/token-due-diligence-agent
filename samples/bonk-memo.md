# Token Due-Diligence Memo: Bonk (BONK)

- Generated: 2026-12-04T06:06:12Z (UTC) by Long Tail Due-Diligence Agent
- Query: `BONK` - ticker resolved via CoinGecko search -> bonk (Bonk)
- Solana mint: `DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263`
- CoinGecko categories: BNB Chain Ecosystem, Solana Ecosystem, Polygon Ecosystem, Meme, Arbitrum Ecosystem, Ethereum Ecosystem, Aptos Ecosystem, Dog-Themed, Solana Meme, Neon Ecosystem, GMCI Meme Index, GMCI Index, Made in USA, Unichain Ecosystem, Coinbase 50 Index, 4chan-Themed

## Verdict flags

- **[OK]** Mint authority revoked (null): supply cannot be inflated via mint.
- **[OK]** Freeze authority revoked (null).
- **[OK]** Total DEX liquidity $710.80K across 30 Solana pools.
- **[MEDIUM]** Price is -96.6% below all-time high.

## Market snapshot (CoinGecko)

- Price: $0.000002 (24h -3.21%, 7d -8.63%, 30d -30.93%)
- Market cap: $176.06M (rank #160); FDV: $176.06M
- 24h volume: $32.16M; volume/mcap: 0.183
- Circulating supply: 87,994,263,572,814; total supply: 87,994,263,572,814; max supply: 87,995,282,867,001
- ATH: $0.00005825 (-96.56% from ATH, ATH date 2024-11-19)
- Last updated by source: 2026-12-04T06:05:58.000Z

## Price history, last 30 days (CoinGecko market_chart)

- Window: 2026-11-04 -> 2026-12-04 (721 points)
- Change over window: -32.05% ($0.00000295 -> $0.000002)
- Range: low $0.00000198, high $0.00000314; drawdown from window high: -36.17%
- Annualised volatility (sampled log returns): 85.4%
- Average volume in window: $23.93M

## Solana onchain checks (Solana JSON-RPC)

- Mint authority: revoked (null)
- Freeze authority: revoked (null)
- Decimals: 5; initialized: True; token program: `TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA`
- Onchain supply: 87,994,263,572,814
- Largest accounts unavailable: all RPC endpoints rate-limited/failed (last: HTTP 403 Forbidden); set SOLANA_RPC_URL to a dedicated endpoint

## DEX liquidity (DexScreener, Solana pools)

- Pools found: 30; total liquidity: $710.80K; 24h DEX volume: $901.75K
- orca pool `5zpyutJu9ee6jFymDGoK7F6S5Kczqtc9FomP3ueKuyA9`: liquidity $198.81K, 24h volume $331.22K (https://dexscreener.com/solana/5zpyutju9ee6jfymdgok7f6s5kczqtc9fomp3uekuya9)
- meteora pool `31p1hptjhFo6ZD8oBqkfutNXQKGGPyi7YcEAfsyKW777`: liquidity $187.07K, 24h volume $503.01K (https://dexscreener.com/solana/31p1hptjhfo6zd8obqkfutnxqkggpyi7yceafsykw777)
- orca pool `BqnpCdDLPV2pFdAaLnVidmn3G93RP2p5oRdGEY2sJGez`: liquidity $86.51K, 24h volume $1.26K (https://dexscreener.com/solana/bqnpcddlpv2pfdaalnvidmn3g93rp2p5ordgey2sjgez)
- orca pool `3ne4mWqdYuNiYrYZC9TrA3FcfuFdErghH97vNPbjicr1`: liquidity $51.43K, 24h volume $9.43K (https://dexscreener.com/solana/3ne4mwqdyuniyryzc9tra3fcfufderghh97vnpbjicr1)
- meteora pool `AtcGozT6i1GR3wJAjVwRwmt7qbHqZrBUqKs2DcMAKoVe`: liquidity $46.57K, 24h volume $17.47K (https://dexscreener.com/solana/atcgozt6i1gr3wjajvwrwmt7qbhqzrbuqks2dcmakove)
- LP lock/burn status is not exposed by the public DexScreener API; verify LP token ownership onchain before trusting a pool.

## Peer comparison (CoinGecko)

Basis: CoinGecko category 'Meme' (id: meme-token), top by market cap

| Token | Price | MCap | 24h | 7d | 30d | 24h vol |
|---|---|---|---|---|---|---|
| **Bonk (BONK)** | $0.000002 | $176.06M | -3.21% | -8.63% | -30.93% | $32.16M |
| Dogecoin (DOGE) | $0.055353 | $8.69B | -1.15% | -4.31% | -25.66% | $1.11B |
| Shiba Inu (SHIB) | $0.00000344 | $2.03B | -2.28% | -6.49% | -25.43% | $83.11M |
| MemeCore (M) | $0.631447 | $1.46B | -13.63% | -24.77% | -24.97% | $5.95M |
| Pepe (PEPE) | $0.00000325 | $1.37B | -1.53% | -9.16% | -33.79% | $685.08M |
| 币安人生 (BinanceLife) (币安人生) | $0.438906 | $438.66M | -2.28% | -4.05% | -15.90% | $6.04M |

## Sources

- CoinGecko /search: https://api.coingecko.com/api/v3/search?query=BONK (fetched 2026-12-04T06:06:13Z, ok)
- CoinGecko /coins/bonk: https://api.coingecko.com/api/v3/coins/bonk?localization=false&tickers=false&market_data=true&community_data=false&developer_data=false&sparkline=false (fetched 2026-12-04T06:06:13Z, ok)
- CoinGecko /coins/markets: https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&order=market_cap_desc&per_page=10&page=1&price_change_percentage=24h%2C7d%2C30d&ids=bonk (fetched 2026-12-04T06:06:14Z, ok)
- CoinGecko /coins/bonk/market_chart: https://api.coingecko.com/api/v3/coins/bonk/market_chart?vs_currency=usd&days=30 (fetched 2026-12-04T06:06:14Z, ok)
- Solana RPC getAccountInfo: https://api.mainnet-beta.solana.com (fetched 2026-12-04T06:06:14Z, ok)
- Solana RPC getTokenSupply: https://api.mainnet-beta.solana.com (fetched 2026-12-04T06:06:15Z, ok)
- Solana RPC getTokenLargestAccounts: https://api.mainnet-beta.solana.com (fetched 2026-12-04T06:06:24Z, failed: RemoteDisconnected: Remote end closed connection without response)
- Solana RPC getTokenLargestAccounts: https://solana.drpc.org (fetched 2026-12-04T06:06:32Z, failed: HTTP 400 Bad Request)
- Solana RPC getTokenLargestAccounts: https://solana-mainnet.g.alchemy.com/v2/demo (fetched 2026-12-04T06:06:41Z, failed: RemoteDisconnected: Remote end closed connection without response)
- Solana RPC getTokenLargestAccounts: https://solana-rpc.publicnode.com (fetched 2026-12-04T06:06:45Z, failed: HTTP 403 Forbidden)
- DexScreener token pairs: https://api.dexscreener.com/latest/dex/tokens/DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263 (fetched 2026-12-04T06:06:45Z, ok)
- CoinGecko /coins/bonk: https://api.coingecko.com/api/v3/coins/bonk?localization=false&tickers=false&market_data=true&community_data=false&developer_data=false&sparkline=false (fetched 2026-12-04T06:06:45Z, ok)
- CoinGecko /coins/categories/list: https://api.coingecko.com/api/v3/coins/categories/list (fetched 2026-12-04T06:06:46Z, ok)
- CoinGecko /coins/markets: https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&order=market_cap_desc&per_page=8&page=1&price_change_percentage=24h%2C7d%2C30d&category=meme-token (fetched 2026-12-04T06:06:47Z, ok)

Data by CoinGecko (https://www.coingecko.com). Solana onchain data via public JSON-RPC. DEX pool data via DexScreener. This memo is automated research, not financial advice; every figure above links to the source that produced it.
