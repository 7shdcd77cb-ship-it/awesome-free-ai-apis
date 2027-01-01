#!/usr/bin/env python3
"""Generate crisp dark, light, and GitHub social-preview banners from live data/catalog.json counts.

Usage:
    python3 scripts/banner.py
"""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
CATALOG = json.loads((ROOT / "data/catalog.json").read_text(encoding="utf-8"))
PROVIDERS = CATALOG["providers"]

N_TOTAL = len(PROVIDERS)
N_NOCARD = sum(not p.get("card_required", False) for p in PROVIDERS)
N_KEYLESS = sum(p.get("signup") == "no_account" for p in PROVIDERS)
N_ANTH = sum(bool(p.get("anthropic_compatible")) for p in PROVIDERS)
N_CATS = len({p["category"] for p in PROVIDERS})
VERIFIED = CATALOG.get("verified_at", "2027-01-01")

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONT_MONO_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

THEMES = {
    "dark": {
        "bg": (11, 15, 20),
        "bg_grad": (15, 23, 32),
        "dot": (30, 41, 54),
        "ink": (244, 247, 250),
        "sub": (148, 163, 184),
        "accent": (16, 185, 129),       # emerald
        "accent2": (34, 211, 238),      # cyan
        "accent_bg": (16, 48, 42),
        "card": (20, 27, 36),
        "card_border": (40, 52, 68),
        "term": (8, 11, 16),
        "term_bar": (22, 29, 39),
        "term_txt": (226, 232, 240),
        "term_dim": (100, 116, 139),
        "term_str": (110, 231, 183),
    },
    "light": {
        "bg": (248, 250, 252),
        "bg_grad": (240, 247, 244),
        "dot": (209, 219, 228),
        "ink": (15, 23, 42),
        "sub": (71, 85, 105),
        "accent": (5, 150, 105),
        "accent2": (8, 145, 178),
        "accent_bg": (209, 250, 229),
        "card": (255, 255, 255),
        "card_border": (203, 213, 225),
        "term": (15, 23, 42),
        "term_bar": (30, 41, 59),
        "term_txt": (226, 232, 240),
        "term_dim": (148, 163, 184),
        "term_str": (110, 231, 183),
    },
}


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, max(8, size))


def draw_banner(out_path: Path, width: int, height: int, theme_name: str) -> None:
    # Supersample 2x for ultra-clean curves and crisp typography
    scale = 2
    W, H = width * scale, height * scale
    th = THEMES[theme_name]
    img = Image.new("RGB", (W, H), th["bg"])
    d = ImageDraw.Draw(img)

    # Subtle diagonal ambient gradient band
    for y in range(0, H, 4):
        t = y / H
        c = tuple(int(th["bg"][i] * (1 - t) + th["bg_grad"][i] * t) for i in range(3))
        d.rectangle([0, y, W, y + 4], fill=c)

    # Subtle technical dot grid
    step = int(28 * scale)
    r_dot = max(1, int(1.3 * scale))
    for gx in range(step, W, step):
        for gy in range(step, H, step):
            d.ellipse([gx - r_dot, gy - r_dot, gx + r_dot, gy + r_dot], fill=th["dot"])

    # Top subtle accent bar
    d.rectangle([0, 0, W, int(6 * scale)], fill=th["accent"])

    k = H / 1120.0  # normalized to 2x of 560px height
    L = int(140 * k)

    # Top pill badge
    pill_txt = f"LIVE VERIFIED {VERIFIED}  ·  {N_CATS} CATEGORIES  ·  BY @AlStack"
    f_pill = font(FONT_BOLD, int(24 * k))
    pb = d.textbbox((0, 0), pill_txt, font=f_pill)
    pw = (pb[2] - pb[0]) + int(56 * k)
    ph = int(58 * k)
    d.rounded_rectangle([L, int(115 * k), L + pw, int(115 * k) + ph], radius=int(29 * k), fill=th["accent_bg"], outline=th["accent"], width=max(1, int(2 * k)))
    d.text((L + int(28 * k), int(129 * k)), pill_txt, font=f_pill, fill=th["accent"])

    # Main Title
    f_title = font(FONT_BOLD, int(124 * k))
    y_t1 = int(215 * k)
    t_part1 = "Awesome "
    d.text((L, y_t1), t_part1, font=f_title, fill=th["ink"])
    w_p1 = d.textbbox((0, 0), t_part1, font=f_title)[2]
    d.text((L + w_p1, y_t1), "Free", font=f_title, fill=th["accent"])
    d.text((L, int(355 * k)), "AI APIs", font=f_title, fill=th["ink"])

    # Subtitle
    f_sub = font(FONT_REG, int(40 * k))
    d.text((L, int(515 * k)), f"{N_TOTAL:,}+ live-verified free LLM APIs, keyless gateways,", font=f_sub, fill=th["sub"])
    d.text((L, int(570 * k)), "coding agents, sandboxes, GPU credits & cloud grants.", font=f_sub, fill=th["sub"])

    # Stat Chips Row
    chips = [
        (f"{N_TOTAL:,}", "verified free"),
        (f"{N_NOCARD:,}", "no credit card"),
        (f"{N_KEYLESS}", "keyless $0"),
        (f"{N_ANTH}", "Claude Code"),
    ]
    f_big = font(FONT_BOLD, int(50 * k))
    f_sm = font(FONT_REG, int(24 * k))
    cx = L
    cy = int(675 * k)
    ch = int(152 * k)
    for big, small in chips:
        bw = d.textbbox((0, 0), big, font=f_big)[2]
        sw = d.textbbox((0, 0), small, font=f_sm)[2]
        cw = max(bw, sw) + int(68 * k)
        d.rounded_rectangle([cx, cy, cx + cw, cy + ch], radius=int(24 * k), fill=th["card"], outline=th["card_border"], width=max(1, int(2.5 * k)))
        d.text((cx + int(34 * k), cy + int(24 * k)), big, font=f_big, fill=th["accent"])
        d.text((cx + int(34 * k), cy + int(96 * k)), small, font=f_sm, fill=th["sub"])
        cx += cw + int(24 * k)

    # Bottom footer line
    f_foot = font(FONT_MONO, int(26 * k))
    d.text((L, int(920 * k)), "t.me/AlStack  ·  t.me/iishkoai  ·  EN + RU  ·  JSON + llms.txt", font=f_foot, fill=th["sub"])

    # Right side terminal showcase (only if aspect ratio has room)
    term_w = int(1060 * k)
    term_h = int(640 * k)
    tx = W - term_w - int(120 * k)
    ty = int(215 * k)
    if tx > cx - int(40 * k) or width >= 1280:
        if width < 1400:
            # Slightly compact right terminal for 1280x640 social preview
            term_w = int(900 * k)
            tx = W - term_w - int(80 * k)
            ty = int(225 * k)
            term_h = int(600 * k)
        # Back glow card offset
        d.rounded_rectangle(
            [tx + int(24 * k), ty - int(24 * k), tx + term_w + int(24 * k), ty + term_h - int(24 * k)],
            radius=int(28 * k),
            fill=th["card"],
            outline=th["accent"],
            width=max(1, int(2 * k)),
        )
        # Main terminal window
        d.rounded_rectangle(
            [tx, ty, tx + term_w, ty + term_h],
            radius=int(28 * k),
            fill=th["term"],
            outline=th["card_border"],
            width=max(1, int(2.5 * k)),
        )
        # Window top bar
        bar_h = int(76 * k)
        d.rounded_rectangle([tx, ty, tx + term_w, ty + bar_h], radius=int(28 * k), fill=th["term_bar"])
        d.rectangle([tx, ty + bar_h - int(20 * k), tx + term_w, ty + bar_h], fill=th["term_bar"])
        for i, col in enumerate([(239, 68, 68), (245, 158, 11), (16, 185, 129)]):
            bx = tx + int((38 + i * 38) * k)
            by = ty + int(38 * k)
            br = int(11 * k)
            d.ellipse([bx - br, by - br, bx + br, by + br], fill=col)
        f_tbar = font(FONT_MONO, int(23 * k))
        d.text((tx + int(165 * k), ty + int(25 * k)), "failover_router.py — $0.00 stack", font=f_tbar, fill=th["term_dim"])

        # Terminal code lines
        f_code = font(FONT_MONO, int(28 * k if width >= 1400 else 23 * k))
        f_code_b = font(FONT_MONO_B, int(28 * k if width >= 1400 else 23 * k))
        ly = ty + bar_h + int(42 * k)
        lx = tx + int(40 * k)
        lh = int(58 * k if width >= 1400 else 50 * k)

        rows = [
            [("$ ", th["accent"], f_code_b), ("curl https://api.free.ai/v1/chat \\", th["term_txt"], f_code)],
            [("  -H ", th["term_dim"], f_code), ('"Authorization: Bearer free"', th["term_str"], f_code)],
            [("  -d ", th["term_dim"], f_code), ('\'{"model":"auto","messages":[...]}\'', th["term_str"], f_code)],
            [("", th["term_txt"], f_code)],
            [("✓ ", th["accent"], f_code_b), ("200 OK   ", th["term_txt"], f_code_b), ("latency: 340ms   cost: ", th["term_dim"], f_code), ("$0.00", th["accent2"], f_code_b)],
            [("✓ ", th["accent"], f_code_b), ("429?     ", th["term_txt"], f_code_b), ("auto-failover -> WowRouter / Groq", th["term_dim"], f_code)],
            [("✓ ", th["accent"], f_code_b), ("Claude   ", th["term_txt"], f_code_b), ("ANTHROPIC_BASE_URL ready (41)", th["term_dim"], f_code)],
            [("✓ ", th["accent"], f_code_b), ("Catalog  ", th["term_txt"], f_code_b), (f"{N_TOTAL:,} live endpoints checked", th["term_dim"], f_code)],
        ]
        for segs in rows:
            xx = lx
            for txt, col, fnt in segs:
                if txt:
                    d.text((xx, ly), txt, font=fnt, fill=col)
                    xx += d.textbbox((0, 0), txt, font=fnt)[2]
            ly += lh

    out = img.resize((width, height), Image.Resampling.LANCZOS)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out.save(out_path, "PNG", optimize=True)


if __name__ == "__main__":
    assets = ROOT / "assets"
    draw_banner(assets / "banner-dark.png", 1600, 560, "dark")
    draw_banner(assets / "banner-light.png", 1600, 560, "light")
    draw_banner(assets / "social-preview.png", 1280, 640, "dark")
    print(f"Generated banners for {N_TOTAL} providers ({N_NOCARD} no-card, {N_KEYLESS} keyless, {N_ANTH} Claude Code) in {assets}")
