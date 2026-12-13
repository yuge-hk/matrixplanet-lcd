#!/usr/bin/env python3
"""Virtual stock ticker (simulated random walk — not real market data)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import math
import random
import time
from PIL import Image, ImageDraw

from _ui import BG, FG, GREEN, MUTED, RED, font, footer, header, new
from mplcd import LCD

REGION = (0, 40, 480, 280)
SYMBOL, NAME = "600519", "贵州茅台"
OPEN = 1661.90


class Quote:
    def __init__(self) -> None:
        self.price = OPEN * 1.0124
        self.hist = [OPEN + (self.price - OPEN) * i / 60 for i in range(60)]

    def tick(self) -> None:
        self.price *= 1 + random.gauss(0.0002, 0.0018)
        self.price = max(OPEN * 0.9, min(OPEN * 1.1, self.price))
        self.hist.append(self.price)
        del self.hist[:-90]


def sparkline(d: ImageDraw.ImageDraw, box, values, color) -> None:
    x0, y0, x1, y1 = box
    lo, hi = min(values), max(values)
    span = max(1e-9, hi - lo)
    pts = []
    for i, v in enumerate(values):
        x = x0 + (x1 - x0) * i / max(1, len(values) - 1)
        y = y1 - (y1 - y0) * (v - lo) / span
        pts.append((x, y))
    d.line([x0, y1, x1, y1], fill=(40, 42, 50))
    for i in range(len(pts) - 1):
        d.line([pts[i], pts[i + 1]], fill=color, width=2)
    if pts:
        d.ellipse([pts[-1][0] - 3, pts[-1][1] - 3, pts[-1][0] + 3, pts[-1][1] + 3], fill=color)


def render(q: Quote) -> "object":
    img = new()
    d = ImageDraw.Draw(img)
    up = q.price >= OPEN
    color = RED if up else GREEN   # A-share convention: red = up
    header(d, "MARKET", "模拟行情 · 非真实数据")

    d.text((16, 52), SYMBOL, font=font(20), fill=MUTED)
    d.text((110, 50), NAME, font=font(22), fill=FG)

    price = f"{q.price:,.2f}"
    d.text((14, 78), price, font=font(66), fill=FG)

    chg = q.price - OPEN
    pct = chg / OPEN * 100
    arrow = "▲" if up else "▼"
    d.text((18, 158), f"{arrow} {chg:+.2f}   {pct:+.2f}%", font=font(28), fill=color)

    sparkline(d, (16, 205, 464, 268), q.hist, color)

    footer(d, "600519 · 模拟数据", time.strftime("%H:%M:%S"))
    return img


def main() -> None:
    q = Quote()
    with LCD() as lcd:
        lcd.brightness(80)
        lcd.show_landscape(render(q))
        lcd.start_keepalive(1.0)
        while True:
            time.sleep(1.0)
            q.tick()
            lcd.update_landscape(render(q), REGION)


if __name__ == "__main__":
    main()
