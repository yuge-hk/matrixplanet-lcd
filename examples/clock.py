#!/usr/bin/env python3
"""Clock demo: full frame once, then only the changing region is redrawn.

Shows how RCF0 partial updates keep USB traffic (and flicker) tiny: each
second only the clock box is sent instead of the whole 307 KB frame.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import time
from PIL import Image, ImageDraw, ImageFont

from mplcd import LCD, Panel

FONT = "/Library/Fonts/Arial Unicode.ttf"
BOX = (40, 110, 400, 96)  # landscape rect that contains the clock text
BG = (8, 10, 16)


def draw_clock(img: Image.Image, font) -> None:
    d = ImageDraw.Draw(img)
    x, y, w, h = BOX
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=BG)
    d.text((x + 8, y + 4), time.strftime("%H:%M:%S"), font=font, fill=(120, 255, 170))


def main() -> None:
    font = ImageFont.truetype(FONT, 68)

    img = Panel.new(BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, img.width - 1, 3], fill=(228, 67, 50))
    d.text((42, 30), "CLOCK DEMO", font=ImageFont.truetype(FONT, 24), fill=(150, 150, 165))
    draw_clock(img, font)

    with LCD() as lcd:
        lcd.brightness(70)
        lcd.show_landscape(img)
        lcd.start_keepalive(1.0)
        last = None
        try:
            while True:
                now = time.strftime("%H:%M:%S")
                if now != last:
                    draw_clock(img, font)
                    lcd.update_landscape(img, BOX)
                    last = now
                time.sleep(0.1)
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
