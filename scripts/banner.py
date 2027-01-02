#!/usr/bin/env python3
"""Draw the dark, light and GitHub social-preview banners from live data/catalog.json counts.

The look is the one of the router's dashboard: a metro map where every line ends at a number.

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
VERIFIED = CATALOG.get("verified_at", "2027-01-01")

LINES = [
    (len(PROVIDERS), "free services"),
    (sum(not p.get("card_required", False) for p in PROVIDERS), "without a card"),
    (sum(p.get("signup") == "no_account" for p in PROVIDERS), "without an account"),
    (sum(p.get("department") == "02-parsing-scraping-search" for p in PROVIDERS), "for scraping and search"),
]

# The same colors as in iishkorouter/dashboard.html
THEMES = {
    "dark": {"bg": "#1d1c1b", "river": "#22343a", "ink": "#f5f2ec", "sub": "#c2bcb2", "lines": ["#f2693a", "#5b9dff", "#2bb598", "#f2c53d"]},
    "light": {"bg": "#ffffff", "river": "#dbe8f1", "ink": "#1d1c1b", "sub": "#4d4a46", "lines": ["#c93a12", "#2f6fdb", "#0c9478", "#d9a000"]},
}
SCALE = 3  # drawn larger and then reduced, for smooth edges


def font(weight: int, size: float) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(ROOT / f"assets/fonts/Geologica-{weight}.ttf"), round(size * SCALE))


def curve(points: list[tuple[float, float]], steps: int = 60) -> list[tuple[float, float]]:
    """A cubic Bezier curve through its four control points."""
    a, b, c, d = points
    out = []
    for i in range(steps + 1):
        t = i / steps
        k = ((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t**3)
        out.append((sum(w * p[0] for w, p in zip(k, (a, b, c, d))), sum(w * p[1] for w, p in zip(k, (a, b, c, d)))))
    return out


def draw_banner(out_path: Path, width: int, height: int, theme_name: str) -> None:
    th = THEMES[theme_name]
    img = Image.new("RGB", (width * SCALE, height * SCALE), th["bg"])
    d = ImageDraw.Draw(img)

    def stroke(points: list[tuple[float, float]], color: str, w: float) -> None:
        pts = [(x * SCALE, y * SCALE) for x, y in points]
        d.line(pts, fill=color, width=round(w * SCALE), joint="curve")
        r = w * SCALE / 2
        for x, y in pts:
            d.ellipse([x - r, y - r, x + r, y + r], fill=color)

    def station(x: float, y: float, r: float) -> None:
        for radius, color in ((r, th["ink"]), (r * 0.56, th["bg"])):
            d.ellipse([(x - radius) * SCALE, (y - radius) * SCALE, (x + radius) * SCALE, (y + radius) * SCALE], fill=color)

    def text(x: float, y: float, s: str, weight: int, size: float, color: str) -> None:
        d.text((x * SCALE, y * SCALE), s, font=font(weight, size), fill=color, anchor="ls")

    u = min(height / 560, width / 1600)
    left, hub, end = width * 0.05, width * 0.555, width * 0.72
    stroke(curve([(width * 0.50, -60), (width * 0.60, height * 0.42), (width * 0.86, height * 0.40), (width * 0.93, height + 60)]), th["river"], 104 * u)

    gap, mid, pitch = height * 0.2, height / 2, 17 * u
    for i, ((number, caption), color) in enumerate(zip(LINES, th["lines"])):
        y, y0 = mid + (i - 1.5) * gap, mid + (i - 1.5) * pitch
        rise = abs(y - y0)
        bend = hub + 46 * u - abs(i - 1.5) * 12 * u
        stroke([(hub, y0), (bend, y0), (bend + rise, y), (end, y)], color, 12 * u)
        station(end, y, 17 * u)
        text(end + 38 * u, y + 9 * u, f"{number:,}", 600, 52 * u, th["ink"])
        text(end + 38 * u, y + 37 * u, caption, 400, 20 * u, th["sub"])
    half, top = 17 * u, mid - 1.5 * pitch - 24 * u
    for grow, color in ((0, th["ink"]), (7 * u, th["bg"])):
        d.rounded_rectangle([(hub - half + grow) * SCALE, (top + grow) * SCALE, (hub + half - grow) * SCALE, (2 * mid - top - grow) * SCALE], radius=(half - grow) * SCALE, fill=color)

    text(left, mid - 62 * u, "Awesome Free", 600, 78 * u, th["ink"])
    text(left, mid + 24 * u, "AI & Dev APIs", 600, 78 * u, th["ink"])
    text(left, mid + 82 * u, "Checked live, with iishkoRouter: one address,", 400, 24 * u, th["sub"])
    text(left, mid + 116 * u, "and the first gateway that works answers.", 400, 24 * u, th["sub"])
    text(left, height - 52 * u, f"t.me/AlStack     t.me/Iishkorouterbot     {VERIFIED}", 400, 19 * u, th["sub"])

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.resize((width, height), Image.Resampling.LANCZOS).save(out_path, "PNG", optimize=True)


if __name__ == "__main__":
    assets = ROOT / "assets"
    draw_banner(assets / "banner-dark.png", 1600, 560, "dark")
    draw_banner(assets / "banner-light.png", 1600, 560, "light")
    draw_banner(assets / "social-preview.png", 1280, 640, "dark")
    print("Generated banners: " + ", ".join(f"{n:,} {caption}" for n, caption in LINES))
