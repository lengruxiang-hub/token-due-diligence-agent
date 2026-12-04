# Demo video & screenshots — notes

Built 2026-12-04 from real local runs of the agent (public endpoints only,
no API keys used or shown). Raw run outputs are kept in `demo/raw/`
(`bonk-memo.md`, `mint-run.txt`, `bonk.json`) so every number on screen can
be traced to the run that produced it. Rebuild any time with
`python3 demo/build_demo.py` + the ffmpeg command in that script's header
(frames render at 2 fps, encoded to 30 fps H.264).

## demo.mp4 specs

- Duration: **121.5 s** (limit 180 s)
- Resolution: 1920×1080, 30 fps, H.264 (yuv420p), silent AAC audio track
  (added for platform compatibility; narration is on-screen captions)
- Size: ~8 MB
- No voiceover; each segment carries an English caption bar.

## Segment timestamps

| Time | Segment | On-screen caption |
|---|---|---|
| 0:00–0:08 | Title card — "Long Tail Token Due-Diligence Agent — CoinGecko + Solana" | — |
| 0:08–0:43 | Terminal: `python3 agent.py BONK`, full memo scrolls (flags, market snapshot, price history, onchain checks, DEX liquidity, peers, sources) | One command: ticker in, a sourced due-diligence memo out — CoinGecko market data plus Solana onchain checks. |
| 0:43–1:06 | Terminal: mint-address run (`DezXAZ8…PB263 --days 7`) resolving to BONK | A mint address works too: CoinGecko resolves the listing, Solana RPC audits mint and freeze authority. |
| 1:06–1:25 | Risk-flags close-up (severity cards + Solana onchain checks, incl. the honest "Largest accounts unavailable" line) | Automated risk flags with severity. A failed check degrades to an explicit 'unavailable' — never a guess. |
| 1:25–1:38 | Sources close-up (every API call, ok/failed) | Every figure traces to its API call, URL and fetch timestamp — a judge can re-run and verify each number. |
| 1:38–1:51 | Terminal: `python3 agent.py BONK --json` excerpt | --json emits the same report in machine-readable form, ready for other agents and bots. |
| 1:51–2:01 | Closing card with GitHub repo URL and data credits | — |

## Screenshots (also embedded in README.md)

- `demo/shot-1.png` — terminal run, memo head (flags + market snapshot)
- `demo/shot-2.png` — verdict-flag cards + Solana onchain checks
- `demo/shot-3.png` — sources section

## Honesty notes

- Holder-concentration (`getTokenLargestAccounts`) shows as unavailable in
  the captured run: all public RPC endpoints rate-limited the build
  machine's IP (429/400/403). The video and screenshots show that real
  output; with a dedicated `SOLANA_RPC_URL` the same code path returns the
  top-10 table (unit-tested rendering).
- All prices/figures are the 2026-12-04 run's values, timestamped in the
  memo itself.

## Remaining steps for submission (parent agent / Leng)

1. Upload `demo/demo.mp4` to YouTube (unlisted is fine) or Loom; copy the
   public link. Suggested title: "Long Tail Token Due-Diligence Agent —
   CoinGecko + Solana (Superteam Long Tail hackathon demo)". Suggested
   description first line: repo link
   https://github.com/lengruxiang-hub/token-due-diligence-agent
2. Push the updated `README.md` and the `demo/` assets (shot-1..3.png,
   DEMO-NOTES.md; demo.mp4 optional — the submission takes the video link)
   to the GitHub repo so the README images render.
3. In the Superteam Earn submission form for "Long Tail: AI Agents with
   Coingecko Data", paste: GitHub repo URL, the video link, project name,
   CoinGecko API usage summary, Solana usage summary, X handle
   `@ruxiangleng`. Submit before **2026-12-15 23:59 UTC** (submissions
   cannot be edited after sending).
4. Optional: post the video link on X tagging @coingecko_api and
   @superteam (build-in-public bonus).
