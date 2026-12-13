#!/usr/bin/env python3
"""Todoist-style task list (mock data for now; see docs for the real API note)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import time
from PIL import ImageDraw

from _ui import BG, BLUE, FG, GREEN, MUTED, RED, YELLOW, font, footer, header, new
from mplcd import LCD

PRIO = {1: RED, 2: YELLOW, 3: BLUE, 4: (110, 110, 120)}

TASKS = [
    ("回复客户邮件", "工作", "10:00", 1, False),
    ("整理 USB 协议文档", "开源项目", "今天", 2, False),
    ("买一根 USB-C 延长线", "生活", "明天", 3, False),
    ("跑步 5 km", "健康", "18:30", 3, False),
    ("把屏装进机箱", "折腾", "已完成", 4, True),
]


def ellipsize(d: ImageDraw.ImageDraw, text: str, max_w: float, f) -> str:
    if d.textlength(text, font=f) <= max_w:
        return text
    while text and d.textlength(text + "…", font=f) > max_w:
        text = text[:-1]
    return text + "…"


def render(tasks=TASKS) -> "object":
    img = new()
    d = ImageDraw.Draw(img)
    done = sum(1 for t in tasks if t[4])
    header(d, "TODAY", time.strftime("%m/%d · ") + f"{len(tasks) - done} 项")

    y = 62
    for text, project, when, prio, is_done in tasks:
        r = 9
        cx, cy = 30, y + 14
        color = PRIO[prio]
        if is_done:
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(40, 42, 50))
            d.line([cx - 5, cy, cx - 1, cy + 5], fill=GREEN, width=2)
            d.line([cx - 1, cy + 5, cx + 6, cy - 5], fill=GREEN, width=2)
        else:
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color, width=2)

        meta = f"{project} · {when}"
        mw = d.textlength(meta, font=font(14))
        f = font(23)
        label = ellipsize(d, text, 448 - 60 - mw - 16, f)
        if is_done:
            d.text((52, y), label, font=f, fill=(120, 120, 130))
            w = d.textlength(label, font=f)
            d.line([52, y + 15, 52 + w, y + 15], fill=(120, 120, 130), width=2)
        else:
            d.text((52, y), label, font=f, fill=FG)
        d.text((464 - mw, y + 5), meta, font=font(14), fill=MUTED)
        if (text, project, when, prio, is_done) != tasks[-1]:
            d.line([16, y + 38, 464, y + 38], fill=(26, 28, 34))
        y += 46

    footer(d, "Todoist 演示", "同步 1 分钟前")
    return img


def main() -> None:
    with LCD() as lcd:
        lcd.brightness(80)
        lcd.show_landscape(render())
        print("todo sent", flush=True)
        lcd.keepalive(seconds=float(sys.argv[1]) if len(sys.argv) > 1 else 1800)


if __name__ == "__main__":
    main()
