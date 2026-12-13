#!/usr/bin/env python3
"""Orientation / colour test pattern.

Sends four corner squares (TL red, TR green, BL blue, BR yellow in *buffer*
coordinates) plus colour bars.  Use it to confirm:

* colours look right  -> RGB565 big-endian is correct
* which corner appears where -> the panel's rotation relative to your design
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import time
from PIL import ImageDraw, ImageFont

from mplcd import LCD, Panel

FONT = "/Library/Fonts/Arial Unicode.ttf"


def main() -> None:
    img = Panel.new((0, 0, 0))
    d = ImageDraw.Draw(img)

    # landscape design, so map the "buffer corners" through the rotation:
    # buffer TL -> landscape BL, TR -> TL, BL -> BR, BR -> TR
    d.rectangle([0, img.height - 70, 69, img.height - 1], fill=(255, 0, 0))       # buffer TL
    d.rectangle([0, 0, 69, 69], fill=(0, 255, 0))                                 # buffer TR
    d.rectangle([img.width - 70, 0, img.width - 1, 69], fill=(255, 255, 0))       # buffer BL
    d.rectangle([img.width - 70, img.height - 70, img.width - 1, img.height - 1], fill=(0, 0, 255))

    for i, c in enumerate([(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 255)]):
        d.rectangle([120 + i * 60, 140, 170 + i * 60, 200], fill=c)

    d.text((150, 230), "mplcd test", font=ImageFont.truetype(FONT, 30), fill=(200, 200, 200))

    with LCD() as lcd:
        lcd.brightness(70)
        lcd.show_landscape(img)
        print("pattern sent")
        lcd.keepalive(seconds=float(sys.argv[1]) if len(sys.argv) > 1 else 120)


if __name__ == "__main__":
    main()
