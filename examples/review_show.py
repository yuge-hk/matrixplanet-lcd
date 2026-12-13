#!/usr/bin/env python3
"""Auto-cycling demo for photos: card -> clock -> system -> todo -> stock."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import time
from PIL import ImageDraw

import review_card
import stats
import stock
import todo_demo
from _ui import BG, FG, GREEN, MUTED, font, footer, header, new
from mplcd import LCD

CLOCK_REGION = (0, 34, 480, 260)
WEEKDAYS = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]


def clock_image():
    img = new()
    d = ImageDraw.Draw(img)
    header(d, "CLOCK", time.strftime("%Y/%m/%d"))
    t = time.strftime("%H:%M:%S")
    d.text(((480 - d.textlength(t, font=font(108))) / 2, 70), t, font=font(108), fill=FG)
    d.text((24, 208), WEEKDAYS[time.localtime().tm_wday], font=font(26), fill=GREEN)
    d.text((24, 246), "Mac 副屏 · 480×320", font=font(20), fill=MUTED)
    footer(d, "USB 2.0 · 12 Mb/s", "mplcd")
    return img


def main() -> None:
    dwell = float(sys.argv[1]) if len(sys.argv) > 1 else 10.0
    sampler = stats.Sampler()
    quote = stock.Quote()

    scenes = [
        ("card", review_card.build_card, None),
        ("clock", clock_image, CLOCK_REGION),
        ("stats", lambda: stats.render(sampler.sample()), (0, 36, 480, 250)),
        ("todo", todo_demo.render, None),
        ("stock", lambda: stock.render(quote), (0, 40, 480, 280)),
    ]

    with LCD() as lcd:
        lcd.brightness(80)
        lcd.start_keepalive(1.0)
        i = 0
        while True:
            name, build, region = scenes[i % len(scenes)]
            lcd.show_landscape(build())
            print(f"[{time.strftime('%H:%M:%S')}] scene: {name}", flush=True)
            i += 1
            t0 = time.time()
            while time.time() - t0 < dwell:
                time.sleep(1.0)
                if name == "stock":
                    quote.tick()
                if region:
                    lcd.update_landscape(build(), region)


if __name__ == "__main__":
    main()
