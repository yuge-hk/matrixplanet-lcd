#!/usr/bin/env python3
"""Show a "scan me" card with this repo's URL (handy for product reviews)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import qrcode
from PIL import Image, ImageDraw, ImageFont

from mplcd import LCD, Panel, LANDSCAPE_WIDTH

URL = "https://github.com/yuge-hk/matrixplanet-lcd"
FONT = "/Library/Fonts/Arial Unicode.ttf"
LINE1 = "github.com/yuge-hk/"
LINE2 = "matrixplanet-lcd"


def font(size: int):
    try:
        return ImageFont.truetype(FONT, size)
    except OSError:
        return ImageFont.load_default()


def build_card() -> Image.Image:
    img = Panel.new((0, 0, 0))
    d = ImageDraw.Draw(img)

    # header
    d.rectangle([0, 0, LANDSCAPE_WIDTH - 1, 4], fill=(228, 67, 50))
    d.text((14, 12), "MatrixPlanet 3.5\" 副屏", font=font(26), fill=(255, 255, 255))
    d.text((14, 44), "开源驱动 · 不用装厂商软件", font=font(18), fill=(150, 150, 160))

    # QR (border=2 + a white frame gives scanners enough quiet zone)
    qr = qrcode.QRCode(border=2, box_size=6, error_correction=qrcode.constants.ERROR_CORRECT_M)
    qr.add_data(URL)
    qr.make(fit=True)
    code = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    w, h = code.size
    pad = 6
    d.rectangle([14 - pad, 72 - pad, 14 + w + pad, 72 + h + pad], fill=(255, 255, 255))
    img.paste(code, (14, 72))

    # URL text
    x = 258
    d.text((x, 86), "扫码打开 / scan", font=font(17), fill=(150, 150, 160))
    d.text((x, 116), LINE1, font=font(20), fill=(255, 255, 255))
    d.text((x, 142), LINE2, font=font(20), fill=(255, 255, 255))
    d.text((x, 178), "MIT License", font=font(16), fill=(120, 255, 170))
    d.text((x, 236), "Mac / Linux / Windows", font=font(15), fill=(200, 200, 210))
    d.text((x, 258), "Python + libusb", font=font(15), fill=(200, 200, 210))
    return img


def main() -> None:
    img = build_card()
    with LCD() as lcd:
        lcd.brightness(80)
        lcd.show_landscape(img)
        print("card sent", flush=True)
        lcd.keepalive(seconds=float(sys.argv[1]) if len(sys.argv) > 1 else 1800)


if __name__ == "__main__":
    main()
