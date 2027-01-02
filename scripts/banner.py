#!/usr/bin/env python3
"""Generate dark, light, and GitHub social-preview banners from live data/catalog.json counts.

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
N_PARSING = sum(p.get("department") == "02-parsing-scraping-search" for p in PROVIDERS)
N_DEPTS = len({p["department"] for p in PROVIDERS})
VERIFIED = CATALOG.get("verified_at", "2027-01-01")

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONT_MONO_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

THEMES = {
    "dark": {
        "bg": (0, 0, 0),
        "bg_grad": (10, 10, 13),
        "dot": (34, 34, 40),
        "ink": (255, 255, 255),
        "sub": (161, 161, 170),
        "accent": (255, 255, 255),
        "accent2": (212, 212, 216),
        "accent_bg": (22, 22, 26),
        "card": (14, 14, 17),
        "card_border": (48, 48, 56),
        "term": (7, 7, 9),
        "term_bar": (18, 18, 22),
        "term_txt": (244, 244, 245),
        "term_dim": (132, 132, 142),
        "term_str": (228, 228, 231),
        "term_accent": (255, 255, 255),
        "term_accent2": (212, 212, 216),
    },
    "light": {
        "bg": (255, 255, 255),
        "bg_grad": (244, 244, 246),
        "dot": (212, 212, 216),
        "ink": (9, 9, 11),
        "sub": (82, 82, 91),
        "accent": (9, 9, 11),
        "accent2": (63, 63, 70),
        "accent_bg": (244, 244, 245),
        "card": (250, 250, 250),
        "card_border": (212, 212, 216),
        "term": (9, 9, 11),
        "term_bar": (24, 24, 27),
        "term_txt": (244, 244, 245),
        "term_dim": (161, 161, 170),
        "term_str": (228, 228, 231),
        "term_accent": (255, 255, 255),
        "term_accent2": (228, 228, 231),
    },
}


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, max(8, size))


def draw_banner(out_path: Path, width: int, height: int, theme_name: str) -> None:
    scale = 2
    W, H = width * scale, height * scale
    th = THEMES[theme_name]
    img = Image.new("RGB", (W, H), th["bg"])
    d = ImageDraw.Draw(img)

    for y in range(0, H, 4):
        t = y / H
        c = tuple(int(th["bg"][i] * (1 - t) + th["bg_grad"][i] * t) for i in range(3))
        d.rectangle([0, y, W, y + 4], fill=c)

    step = int(28 * scale)
    r_dot = max(1, int(1.3 * scale))
    for gx in range(step, W, step):
        for gy in range(step, H, step):
            d.ellipse([gx - r_dot, gy - r_dot, gx + r_dot, gy + r_dot], fill=th["dot"])

    d.rectangle([0, 0, W, int(6 * scale)], fill=th["accent"])

    k = H / 1120.0
    L = int(130 * k)

    pill_txt = f"V2.0 HONEST AUDIT {VERIFIED}  ·  iishkoRouter  ·  ABUZ SCORE 0-100"
    f_pill = font(FONT_BOLD, int(23 * k))
    pb = d.textbbox((0, 0), pill_txt, font=f_pill)
    pw = (pb[2] - pb[0]) + int(56 * k)
    ph = int(58 * k)
    d.rounded_rectangle([L, int(112 * k), L + pw, int(112 * k) + ph], radius=int(29 * k), fill=th["accent_bg"], outline=th["accent"], width=max(1, int(2 * k)))
    d.text((L + int(28 * k), int(127 * k)), pill_txt, font=f_pill, fill=th["accent"])

    f_title = font(FONT_BOLD, int(122 * k))
    y_t1 = int(210 * k)
    t_part1 = "Awesome "
    d.text((L, y_t1), t_part1, font=f_title, fill=th["ink"])
    w_p1 = d.textbbox((0, 0), t_part1, font=f_title)[2]
    d.text((L + w_p1, y_t1), "Free", font=f_title, fill=th["accent"])
    d.text((L, int(350 * k)), "AI & Dev APIs", font=f_title, fill=th["ink"])

    f_sub = font(FONT_REG, int(38 * k))
    d.text((L, int(510 * k)), f"{N_TOTAL:,}+ live-verified free LLM, photo/video, parsing & dev APIs", font=f_sub, fill=th["sub"])
    d.text((L, int(565 * k)), "with honest Abuz Score (0-100), iishkoRouter & @Iishkorouterbot.", font=f_sub, fill=th["sub"])

    chips = [
        (f"{N_TOTAL:,}", "verified free"),
        (f"{N_NOCARD:,}", "no card"),
        (f"{N_PARSING:,}", "parsing & SERP"),
        (f"{N_KEYLESS:,}", "keyless $0"),
    ]
    f_big = font(FONT_BOLD, int(48 * k))
    f_sm = font(FONT_REG, int(23 * k))
    cx = L
    cy = int(670 * k)
    ch = int(152 * k)
    for big, small in chips:
        bw = d.textbbox((0, 0), big, font=f_big)[2]
        sw = d.textbbox((0, 0), small, font=f_sm)[2]
        cw = max(bw, sw) + int(62 * k)
        d.rounded_rectangle([cx, cy, cx + cw, cy + ch], radius=int(24 * k), fill=th["card"], outline=th["card_border"], width=max(1, int(2.5 * k)))
        d.text((cx + int(31 * k), cy + int(24 * k)), big, font=f_big, fill=th["accent"])
        d.text((cx + int(31 * k), cy + int(96 * k)), small, font=f_sm, fill=th["sub"])
        cx += cw + int(22 * k)

    f_foot = font(FONT_MONO, int(25 * k))
    d.text((L, int(920 * k)), "t.me/AlStack  ·  t.me/Iishkorouterbot  ·  iishkoRouter v2.0", font=f_foot, fill=th["sub"])

    term_w = int(1040 * k if width >= 1400 else 860 * k)
    term_h = int(640 * k if width >= 1400 else 590 * k)
    tx = W - term_w - int(110 * k if width >= 1400 else 75 * k)
    ty = int(215 * k)
    d.rounded_rectangle(
        [tx + int(24 * k), ty - int(24 * k), tx + term_w + int(24 * k), ty + term_h - int(24 * k)],
        radius=int(28 * k),
        fill=th["card"],
        outline=th["accent"],
        width=max(1, int(2 * k)),
    )
    d.rounded_rectangle(
        [tx, ty, tx + term_w, ty + term_h],
        radius=int(28 * k),
        fill=th["term"],
        outline=th["card_border"],
        width=max(1, int(2.5 * k)),
    )
    bar_h = int(76 * k)
    d.rounded_rectangle([tx, ty, tx + term_w, ty + bar_h], radius=int(28 * k), fill=th["term_bar"])
    d.rectangle([tx, ty + bar_h - int(20 * k), tx + term_w, ty + bar_h], fill=th["term_bar"])
    for i, col in enumerate([(63, 63, 70), (113, 113, 122), (228, 228, 231)]):
        bx = tx + int((38 + i * 38) * k)
        by = ty + int(38 * k)
        br = int(11 * k)
        d.ellipse([bx - br, by - br, bx + br, by + br], fill=col)
    f_tbar = font(FONT_MONO, int(22 * k))
    d.text((tx + int(165 * k), ty + int(25 * k)), "iishkoRouter v2.0 — 127.0.0.1:20128 ($0.00)", font=f_tbar, fill=th["term_dim"])

    f_code = font(FONT_MONO, int(27 * k if width >= 1400 else 22 * k))
    f_code_b = font(FONT_MONO_B, int(27 * k if width >= 1400 else 22 * k))
    ly = ty + bar_h + int(42 * k)
    lx = tx + int(38 * k)
    lh = int(58 * k if width >= 1400 else 50 * k)

    rows = [
        [("$ ", th["term_accent"], f_code_b), ("python3 iishkorouter/server.py", th["term_txt"], f_code)],
        [("$ ", th["term_accent"], f_code_b), ("python3 iishkorouter/cli.py setup claude", th["term_txt"], f_code)],
        [("", th["term_txt"], f_code)],
        [("✓ ", th["term_accent"], f_code_b), ("Gateway  ", th["term_txt"], f_code_b), ("204+ providers · 7 combo modes", th["term_dim"], f_code)],
        [("✓ ", th["term_accent"], f_code_b), ("Forge    ", th["term_txt"], f_code_b), ("-38% tokens · 6h recall + /mcp", th["term_dim"], f_code)],
        [("✓ ", th["term_accent"], f_code_b), ("Failover ", th["term_txt"], f_code_b), ("429 auto-hop · cost ", th["term_dim"], f_code), ("$0.00", th["term_accent2"], f_code_b)],
        [("✓ ", th["term_accent"], f_code_b), ("Audit v2 ", th["term_txt"], f_code_b), (f"{N_TOTAL:,} live · Abuz Score 0-100", th["term_dim"], f_code)],
        [("✓ ", th["term_accent"], f_code_b), ("TG Bot   ", th["term_txt"], f_code_b), ("@Iishkorouterbot live 24/7", th["term_dim"], f_code)],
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
    print(f"Generated banners for {N_TOTAL} providers ({N_NOCARD} no-card, {N_PARSING} parsing, {N_KEYLESS} keyless) in {assets}")
