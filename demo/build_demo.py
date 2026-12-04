#!/usr/bin/env python3
"""Build demo.mp4 frames + README screenshots for the Long Tail due-diligence agent.
Renders PIL frames at 2 fps; ffmpeg encodes them afterwards.
All content comes from real runs saved in demo/raw/."""
import json
import os
import textwrap

from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(BASE, "raw")
FRAMES = os.path.join(BASE, "frames")
os.makedirs(FRAMES, exist_ok=True)

W, H = 1920, 1080
BG = (13, 17, 23)
PANEL = (22, 27, 34)
BORDER = (48, 54, 61)
TEXT = (230, 237, 243)
MUTED = (139, 148, 158)
GREEN = (63, 185, 80)
BLUE = (88, 166, 255)
ORANGE = (210, 153, 34)
RED = (248, 81, 73)
PURPLE = (188, 140, 255)

FDIR = "/usr/share/fonts/truetype/dejavu"
MONO = os.path.join(FDIR, "DejaVuSansMono.ttf")
MONO_B = os.path.join(FDIR, "DejaVuSansMono-Bold.ttf")
SANS = os.path.join(FDIR, "DejaVuSans.ttf")
SANS_B = os.path.join(FDIR, "DejaVuSans-Bold.ttf")


def font(path, size):
    return ImageFont.truetype(path, size)


def read_lines(name):
    with open(os.path.join(RAW, name), encoding="utf-8") as f:
        return f.read().splitlines()


MEMO = read_lines("bonk-memo.md")
MINT = read_lines("mint-run.txt")
JSON_LINES = read_lines("bonk.json")


def wrap_lines(lines, width=112):
    out = []
    for ln in lines:
        if len(ln) <= width:
            out.append(ln)
        else:
            out.extend(textwrap.wrap(ln, width=width, subsequent_indent="    ",
                                     break_long_words=True, break_on_hyphens=False))
    return out


def line_color(ln):
    if ln.startswith("# "):
        return BLUE
    if ln.startswith("## "):
        return PURPLE
    if "[HIGH]" in ln:
        return RED
    if "[MEDIUM]" in ln:
        return ORANGE
    if "[OK]" in ln:
        return GREEN
    if "failed" in ln:
        return RED
    if ln.startswith("|"):
        return MUTED
    return TEXT


def base_canvas():
    img = Image.new("RGB", (W, H), BG)
    return img, ImageDraw.Draw(img)


def caption_bar(draw, text):
    if not text:
        return
    f = font(SANS_B, 34)
    lines = textwrap.wrap(text, width=88)
    bar_h = 36 + len(lines) * 44
    draw.rectangle([0, H - bar_h, W, H], fill=(0, 0, 0))
    y = H - bar_h + 20
    for ln in lines:
        tw = draw.textlength(ln, font=f)
        draw.text(((W - tw) / 2, y), ln, font=f, fill=(255, 255, 255))
        y += 44


def terminal_frame(cmd_typed, out_lines, caption, title="agent.py — zsh"):
    img, d = base_canvas()
    px, py, pw, ph = 70, 60, W - 140, H - 260
    d.rounded_rectangle([px, py, px + pw, py + ph], 14, fill=PANEL, outline=BORDER, width=2)
    # window chrome
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        d.ellipse([px + 22 + i * 34, py + 18, px + 42 + i * 34, py + 38], fill=c)
    tf = font(SANS, 24)
    d.text((px + 140, py + 16), title, font=tf, fill=MUTED)
    d.line([px, py + 56, px + pw, py + 56], fill=BORDER, width=2)
    mf = font(MONO, 25)
    mfb = font(MONO_B, 25)
    x = px + 30
    y = py + 76
    lh = 33
    d.text((x, y), "$ ", font=mfb, fill=GREEN)
    d.text((x + 32, y), cmd_typed, font=mf, fill=TEXT)
    y += lh + 6
    max_rows = (ph - 120) // lh
    view = out_lines[-max_rows:] if len(out_lines) > max_rows else out_lines
    for ln in view:
        f = mfb if ln.startswith("#") else mf
        d.text((x, y), ln, font=f, fill=line_color(ln))
        y += lh
    caption_bar(d, caption)
    return img


def center_text(d, text, y, f, fill):
    tw = d.textlength(text, font=f)
    d.text(((W - tw) / 2, y), text, font=f, fill=fill)
    return y + f.size + 14


frames = []


def add(img, n=1):
    for _ in range(n):
        frames.append(img)


# ---------- Scene 1: title ----------
img, d = base_canvas()
y = 300
y = center_text(d, "Long Tail Token Due-Diligence Agent", y, font(SANS_B, 72), TEXT)
y += 10
y = center_text(d, "CoinGecko market data  +  Solana onchain checks  ->  one sourced memo", y, font(SANS, 36), BLUE)
y += 40
y = center_text(d, "Superteam x CoinGecko \"Long Tail\" Hackathon — AI Agents track", y, font(SANS, 30), MUTED)
y = center_text(d, "Ticker or mint address in. Every figure traceable to its source.", y, font(SANS, 30), MUTED)
add(img, 16)

# ---------- Scene 2: BONK terminal ----------
CAP2 = "One command: ticker in, a sourced due-diligence memo out — CoinGecko market data plus Solana onchain checks."
cmd = "python3 agent.py BONK"
wrapped = wrap_lines(MEMO)
for i in range(0, len(cmd) + 1, 3):
    add(terminal_frame(cmd[:i], [], CAP2))
add(terminal_frame(cmd, [], CAP2), 4)
shown = []
for i in range(0, len(wrapped), 2):
    shown = wrapped[: i + 2]
    add(terminal_frame(cmd, shown, CAP2))
add(terminal_frame(cmd, wrapped, CAP2), 6)

# ---------- Scene 3: mint-address terminal ----------
CAP3 = "A mint address works too: CoinGecko resolves the listing, Solana RPC audits mint and freeze authority."
cmd3 = "python3 agent.py DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263 --days 7"
mint_wrapped = wrap_lines(MINT[:42])
for i in range(0, len(cmd3) + 1, 6):
    add(terminal_frame(cmd3[:i], [], CAP3))
add(terminal_frame(cmd3, [], CAP3), 4)
for i in range(0, len(mint_wrapped), 2):
    add(terminal_frame(cmd3, mint_wrapped[: i + 2], CAP3))
add(terminal_frame(cmd3, mint_wrapped, CAP3), 6)

# ---------- Scene 4: risk flags close-up ----------
CAP4 = "Automated risk flags with severity. A failed check degrades to an explicit 'unavailable' — never a guess."
flag_lines = [ln for ln in MEMO if ln.startswith("- **[")]
onchain = []
grab = False
for ln in MEMO:
    if ln.startswith("## Solana onchain"):
        grab = True
        continue
    if grab and ln.startswith("## "):
        break
    if grab and ln.strip():
        onchain.append(ln)


def flags_frame(n_cards):
    img, d = base_canvas()
    y = 90
    y = center_text(d, "Verdict flags — Bonk (BONK)", y, font(SANS_B, 52), TEXT)
    y += 30
    sev_color = {"OK": GREEN, "MEDIUM": ORANGE, "HIGH": RED, "INFO": BLUE}
    for i, ln in enumerate(flag_lines):
        if i >= n_cards:
            break
        sev = ln.split("**[")[1].split("]")[0]
        body = ln.split("]** ", 1)[1] if "]** " in ln else ln
        x0, x1 = 200, W - 200
        d.rounded_rectangle([x0, y, x1, y + 92], 12, fill=PANEL, outline=BORDER, width=2)
        d.rounded_rectangle([x0 + 24, y + 24, x0 + 170, y + 68], 8, fill=sev_color.get(sev, BLUE))
        sf = font(SANS_B, 26)
        tw = d.textlength(sev, font=sf)
        d.text((x0 + 97 - tw / 2, y + 32), sev, font=sf, fill=(10, 12, 16))
        d.text((x0 + 200, y + 30), body, font=font(SANS, 30), fill=TEXT)
        y += 116
    if n_cards > len(flag_lines):
        y += 10
        d.text((200, y), "Solana onchain checks (JSON-RPC):", font=font(SANS_B, 30), fill=PURPLE)
        y += 48
        for ln in onchain:
            c = RED if "unavailable" in ln else TEXT
            for wl in textwrap.wrap(ln, width=104, subsequent_indent="    "):
                d.text((200, y), wl, font=font(MONO, 25), fill=c)
                y += 34
    caption_bar(d, CAP4)
    return img


for n in range(1, len(flag_lines) + 2):
    add(flags_frame(n), 5)
add(flags_frame(len(flag_lines) + 1), 14)

# ---------- Scene 5: sources close-up ----------
CAP5 = "Every figure traces to its API call, URL and fetch timestamp — a judge can re-run and verify each number."
src_lines = []
grab = False
for ln in MEMO:
    if ln.startswith("## Sources"):
        grab = True
        continue
    if grab and ln.strip() and not ln.startswith("Data by"):
        src_lines.append(ln)
src_wrapped = wrap_lines(src_lines, width=118)


def sources_frame(n):
    img, d = base_canvas()
    y = 70
    y = center_text(d, "Sources — every call logged", y, font(SANS_B, 48), TEXT)
    y += 18
    avail = (H - 150) - y
    lh = max(22, min(32, avail // max(1, len(src_wrapped))))
    mf = font(MONO, lh - 7)
    for ln in src_wrapped[:n]:
        c = RED if "failed" in ln else (GREEN if ", ok)" in ln else TEXT)
        d.text((110, y), ln, font=mf, fill=c)
        y += lh
    caption_bar(d, CAP5)
    return img


for i in range(0, len(src_wrapped), 2):
    add(sources_frame(i + 2))
add(sources_frame(len(src_wrapped)), 12)

# ---------- Scene 6: JSON ----------
CAP6 = "--json emits the same report in machine-readable form, ready for other agents and bots."
cmd6 = "python3 agent.py BONK --json"
json_view = wrap_lines(JSON_LINES[:30], width=112)
for i in range(0, len(cmd6) + 1, 4):
    add(terminal_frame(cmd6[:i], [], CAP6))
add(terminal_frame(cmd6, [], CAP6), 3)
for i in range(0, len(json_view), 3):
    add(terminal_frame(cmd6, json_view[: i + 3], CAP6))
add(terminal_frame(cmd6, json_view, CAP6), 6)

# ---------- Scene 7: closing ----------
img, d = base_canvas()
y = 280
y = center_text(d, "Long Tail Token Due-Diligence Agent", y, font(SANS_B, 60), TEXT)
y += 20
y = center_text(d, "github.com/lengruxiang-hub/token-due-diligence-agent", y, font(MONO_B, 40), BLUE)
y += 30
y = center_text(d, "Data by CoinGecko  ·  Solana public JSON-RPC  ·  DexScreener", y, font(SANS, 30), MUTED)
y = center_text(d, "Automated research, not financial advice.", y, font(SANS, 30), MUTED)
add(img, 20)

# ---------- write frames ----------
for i, fr in enumerate(frames):
    fr.save(os.path.join(FRAMES, f"f{i:04d}.png"))
print(f"frames: {len(frames)}  duration_s: {len(frames)/2:.1f}")

# ---------- screenshots ----------
# shot-1: terminal run (command + memo head, no scroll)
s1 = terminal_frame("python3 agent.py BONK", wrap_lines(MEMO)[:21], "")
s1.save(os.path.join(BASE, "shot-1.png"))

# shot-2: flags + onchain (document style, no caption)
s2 = flags_frame(len(flag_lines) + 1)
# strip caption bar by repainting bottom strip with BG
d2 = ImageDraw.Draw(s2)
d2.rectangle([0, H - 130, W, H], fill=BG)
s2.save(os.path.join(BASE, "shot-2.png"))

# shot-3: sources
s3 = sources_frame(len(src_wrapped))
d3 = ImageDraw.Draw(s3)
d3.rectangle([0, H - 130, W, H], fill=BG)
s3.save(os.path.join(BASE, "shot-3.png"))
print("screenshots written")
