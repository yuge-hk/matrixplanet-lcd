#!/usr/bin/env python3
"""Live system monitor (CPU / memory / network) — no extra dependencies."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import re
import subprocess
import time

from PIL import Image, ImageDraw

from _ui import BLUE, FG, GREEN, MUTED, RED, YELLOW, bar, font, footer, header, human_bytes, new
from mplcd import LCD

REGION = (0, 36, 480, 250)  # part that changes every sample
CPU_MAX, MEM_MAX = 100.0, 100.0


def _run(cmd: str) -> str:
    return subprocess.run(cmd, shell=True, capture_output=True, text=True).stdout


class Sampler:
    def __init__(self) -> None:
        self.cores = int(_run("sysctl -n hw.ncpu").strip() or 8)
        self.total_mem = int(_run("sysctl -n hw.memsize").strip() or 0)
        self.page = int(re.search(r"page size of (\d+)", _run("vm_stat")).group(1))
        self._net = self._read_net()
        self._t = time.time()

    def cpu(self) -> float:
        m = re.search(r"([\d.]+)% user,\s*([\d.]+)% sys", _run("top -l 1 -n 0"))
        return float(m.group(1)) + float(m.group(2)) if m else 0.0

    def mem(self) -> float:
        out = _run("vm_stat")
        vals = {}
        for line in out.splitlines():
            m = re.match(r"(.+?):\s+(\d+)\.", line)
            if m:
                vals[m.group(1).strip()] = int(m.group(2))
        used = vals.get("Pages active", 0) + vals.get("Pages wired down", 0) + \
            vals.get("Pages occupied by compressor", 0)
        return 100.0 * used * self.page / self.total_mem if self.total_mem else 0.0

    def _read_net(self):
        out = _run("netstat -ibn")
        down = up = 0
        for line in out.splitlines()[1:]:
            f = line.split()
            if len(f) < 10 or not f[2].startswith("<Link") or f[0].startswith("lo"):
                continue
            down += int(f[6])
            up += int(f[9])
        return down, up

    def net(self):
        down, up = self._read_net()
        now = time.time()
        dt = max(0.2, now - self._t)
        pd, pu = self._net
        self._net, self._t = (down, up), now
        return max(0, down - pd) / dt, max(0, up - pu) / dt

    def sample(self) -> dict:
        d, u = self.net()
        return {"cpu": self.cpu(), "mem": self.mem(), "down": d, "up": u, "t": time.time()}


def render(s: dict, host: str = "macOS") -> Image.Image:
    img = new()
    d = ImageDraw.Draw(img)
    header(d, "SYSTEM", time.strftime("%H:%M:%S"))

    cpu = s["cpu"]
    mem = s["mem"]
    d.text((16, 42), "CPU", font=font(17), fill=MUTED)
    v = f"{cpu:.0f}%"
    d.text((464 - d.textlength(v, font=font(44)), 30), v, font=font(44), fill=FG)
    bar(d, 16, 88, 448, 10, cpu / CPU_MAX, GREEN if cpu < 60 else YELLOW if cpu < 85 else RED)

    d.text((16, 108), "MEMORY", font=font(17), fill=MUTED)
    v = f"{mem:.0f}%"
    d.text((464 - d.textlength(v, font=font(44)), 96), v, font=font(44), fill=FG)
    bar(d, 16, 154, 448, 10, mem / MEM_MAX, GREEN if mem < 60 else YELLOW if mem < 85 else RED)

    d.text((16, 176), "NETWORK", font=font(17), fill=MUTED)
    d.text((16, 198), f"↓ {human_bytes(s['down'])}/s", font=font(30), fill=GREEN)
    d.text((270, 198), f"↑ {human_bytes(s['up'])}/s", font=font(30), fill=BLUE)

    footer(d, f"{host} · {os.cpu_count()} cores", "live · 1s")
    return img


def main() -> None:
    sampler = Sampler()
    with LCD() as lcd:
        lcd.brightness(80)
        img = render(sampler.sample())
        lcd.show_landscape(img)
        lcd.start_keepalive(1.0)
        while True:
            time.sleep(1.5)
            img = render(sampler.sample())
            lcd.update_landscape(img, REGION)


if __name__ == "__main__":
    main()
