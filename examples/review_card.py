#!/usr/bin/env python3
"""Review-friendly card: shows only the repo *name* (no QR, no URL scheme)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import ImageDraw, ImageFont

from mplcd import LCD, Panel, LANDSCAPE_WIDTH

FONT = "/Library/Fonts/Arial Unicode.ttf"
TITLE = "MatrixPlanet 3.5\" 副屏"
REPO = "matrixplanet-lcd"


def font(size: int):
    try:
        return ImageFont.truetype(FONT, size)
    except OSError:
        return ImageFont.load_default()


def build_card():
    img = Panel.new((0, 0, 0))
    d = ImageDraw.Draw(img)

    d.rectangle([0, 0, LANDSCAPE_WIDTH - 1, 4], fill=(228, 67, 50))

    d.text((24, 26), TITLE, font=font(26), fill=(255, 255, 255))
    d.text((24, 62), "开源驱动 · 不用装厂商软件", font=font(18), fill=(150, 150, 160))

    d.text((24, 110), REPO, font=font(52), fill=(255, 255, 255))

    d.text((26, 178), "GitHub 搜索这个仓库名", font=font(22), fill=(120, 255, 170))

    d.line([24, 232, LANDSCAPE_WIDTH - 24, 232], fill=(45, 45, 52))
    d.text((24, 248), "MIT License  ·  Mac / Linux / Windows", font=font(17), fill=(200, 200, 210))
    d.text((24, 274), "Python + libusb  ·  协议文档已公开", font=font(17), fill=(200, 200, 210))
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
