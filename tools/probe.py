#!/usr/bin/env python3
"""Probe the screen: presence, heartbeat, status bytes, optional brightness.

    python3 tools/probe.py            # ping only
    python3 tools/probe.py 40         # ping + set brightness to 40%
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import sys

from mplcd import LCD, STATUS_HBT, list_devices


def main() -> int:
    devs = list_devices()
    if not devs:
        print("no MatrixPlanet device found (expecting VID 1209)")
        return 1
    print("found:", ", ".join(f"{d['vid']:04x}:{d['pid']:04x}" for d in devs))

    with LCD() as lcd:
        print(f"opened {lcd.vid:04x}:{lcd.pid:04x}")
        status = lcd.heartbeat()
        print(f"HBT0 -> 0x{status:02x} (want 0x{STATUS_HBT:02x})")
        if len(sys.argv) > 1:
            pct = int(sys.argv[1])
            lcd.brightness(pct)
            print(f"brightness {pct}% -> ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
