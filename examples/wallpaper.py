#!/usr/bin/env python3
"""Show a picture full-screen on the panel (16:9 wallpapers welcome).

    python3 examples/wallpaper.py ~/Downloads/xxx.jpg
    python3 examples/wallpaper.py pic.png --fit contain --brightness 90
    python3 examples/wallpaper.py pic.png --anchor 0.6,0.35   # keep the subject
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import argparse

from PIL import Image, ImageOps

from mplcd import LCD, LANDSCAPE_WIDTH, LANDSCAPE_HEIGHT


def fit_image(img: Image.Image, mode: str, anchor) -> Image.Image:
    img = img.convert("RGB")
    size = (LANDSCAPE_WIDTH, LANDSCAPE_HEIGHT)
    if mode == "contain":
        canvas = Image.new("RGB", size, (0, 0, 0))
        scaled = ImageOps.contain(img, size, Image.LANCZOS)
        canvas.paste(scaled, ((size[0] - scaled.width) // 2, (size[1] - scaled.height) // 2))
        return canvas
    return ImageOps.fit(img, size, Image.LANCZOS, centering=anchor)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("--fit", choices=["cover", "contain"], default="cover")
    ap.add_argument("--anchor", default="0.5,0.5", help="crop anchor x,y in 0..1")
    ap.add_argument("--brightness", type=int, default=80)
    ap.add_argument("--seconds", type=float, default=1800)
    args = ap.parse_args()

    anchor = tuple(float(v) for v in args.anchor.split(","))
    img = fit_image(Image.open(args.image), args.fit, anchor)

    with LCD() as lcd:
        lcd.brightness(args.brightness)
        lcd.show_landscape(img)
        print(f"sent {args.image} -> {img.size}", flush=True)
        lcd.keepalive(seconds=args.seconds)


if __name__ == "__main__":
    main()
