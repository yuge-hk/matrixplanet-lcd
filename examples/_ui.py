"""Shared look & feel for the example screens (480x320 landscape)."""
import os
from PIL import Image, ImageDraw, ImageFont

W, H = 480, 320
BG = (8, 10, 16)
FG = (255, 255, 255)
MUTED = (150, 150, 160)
DIM = (90, 90, 100)
ACCENT = (228, 67, 50)
GREEN = (120, 255, 170)
RED = (255, 90, 90)
YELLOW = (255, 200, 60)
BLUE = (90, 170, 255)

_FONT = "/Library/Fonts/Arial Unicode.ttf"
_cache = {}


def font(size: int):
    if size not in _cache:
        try:
            _cache[size] = ImageFont.truetype(_FONT, size)
        except OSError:
            _cache[size] = ImageFont.load_default()
    return _cache[size]


def new() -> Image.Image:
    return Image.new("RGB", (W, H), BG)


def header(d: ImageDraw.ImageDraw, title: str, right: str = "", color=ACCENT) -> None:
    d.rectangle([0, 0, W - 1, 4], fill=color)
    d.text((16, 12), title, font=font(22), fill=FG)
    if right:
        tw = d.textlength(right, font=font(16))
        d.text((W - 16 - tw, 18), right, font=font(16), fill=MUTED)


def footer(d: ImageDraw.ImageDraw, left: str, right: str = "") -> None:
    d.line([16, H - 34, W - 16, H - 34], fill=(40, 40, 48))
    d.text((16, H - 26), left, font=font(15), fill=DIM)
    if right:
        tw = d.textlength(right, font=font(15))
        d.text((W - 16 - tw, H - 26), right, font=font(15), fill=DIM)


def bar(d: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, pct: float, color) -> None:
    d.rounded_rectangle([x, y, x + w, y + h], radius=h // 2, fill=(32, 34, 42))
    fill_w = max(h, int(w * max(0.0, min(1.0, pct))))
    d.rounded_rectangle([x, y, x + fill_w, y + h], radius=h // 2, fill=color)


def human_bytes(n: float) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if abs(n) < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit in ("B", "KB") else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} GB"
