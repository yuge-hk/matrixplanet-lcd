#!/usr/bin/env python3
"""Draw a gradient + text on the panel and keep it alive for a minute."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import time
from PIL import Image, ImageDraw, ImageFont

from mplcd import LCD, Panel

FONT = "/Library/Fonts/Arial Unicode.ttf"  # swap for any TTF with your glyphs


def main() -> None:
    img = Panel.new((10, 10, 14))
    d = ImageDraw.Draw(img)

    # vertical gradient
    for y in range(img.height):
        d.line([(0, y), (img.width, y)], fill=(y * 255 // img.height, 40, 180 - y * 120 // img.height))

    try:
        font = ImageFont.truetype(FONT, 48)
        small = ImageFont.truetype(FONT, 22)
    except OSError:
        font = small = ImageFont.load_default()

    d.text((24, 40), "Hello, panel!", font=font, fill=(255, 255, 255))
    d.text((24, 110), "320x480 RGB565 over 12 Mb/s USB", font=small, fill=(230, 230, 230))
    d.text((24, 150), time.strftime("%Y-%m-%d %H:%M:%S"), font=small, fill=(230, 230, 230))

    with LCD() as lcd:
        lcd.brightness(70)
        lcd.show_landscape(img)
        print("frame sent")
        lcd.keepalive(seconds=float(sys.argv[1]) if len(sys.argv) > 1 else 60)


if __name__ == "__main__":
    main()
