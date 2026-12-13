# Protocol

This is an unofficial description of the USB protocol used by the
MatrixPlanet 3.5" USB secondary screen (matrix planet / 矩阵星球,
[诸暨得悟智能科技](https://www.juzhenxingqiu.com/)), and by other
screens built on the same **CH552 + custom firmware** design.

Everything below was verified on real hardware (macOS, Apple Silicon) by
disassembling the vendor's Windows client (`矩阵星球扩展屏.exe`,
`UsbClient.cpp`) and by exercising the device with libusb.

## USB identity

| Field | Value | Notes |
|---|---|---|
| VID:PID | `1209:0001` | also seen: `1209:0002` (vendor app log) |
| Manufacturer | `MatrixPlanet` | string descriptor |
| Product | `MatrixPlanet WinUSB` | "WinUSB" is the expected Windows driver |
| Serial | `MP001` | placeholder, not unique |
| bcdUSB | `0x0200` | full speed |
| bcdDevice | `0x0136` | firmware 1.36 |
| Power | 100 mA | bus powered |
| Class | `0x00`, interface `0xFF/0x00/0x00` | vendor specific |
| Endpoints | `0x02` bulk OUT, `0x83` bulk IN | 64-byte max packet |
| MCU | **CH552** (WCH, 8051 core) | per vendor app log: `connected to CH552 LCD` |

`1209` belongs to [pid.codes](https://pid.codes). PID `0x0001` is the
"Test PID" (in-house use only), which tells you the firmware never got a
properly assigned USB-IF VID/PID.

## Framing

Two bulk pipes, no HID reports:

* Host → device: **bulk OUT** `0x02`
* Device → host: **bulk IN** `0x83`

Every command is a short ASCII header written to `0x02`, followed (for
image commands) by pixel data. The device answers on `0x83` with a single
status byte. Reading 1 byte is enough; libusb/WinUSB drops the rest of the
packet, so read 64 and take byte 0 if that is easier.

| Command | Bytes to OUT `0x02` | Device replies | Meaning |
|---|---|---|---|
| Full frame | `"IMF0"` (4) | `0xA0` | ready for `320*480*2` bytes |
| | pixel data (307200) | `0xAF` | frame displayed |
| Region | `"RCF0"` + `x,y,w,h` as 4×u16 LE (12 total) | `0xA0` | ready for `w*h*2` bytes |
| | pixel data | `0xAF` | region displayed |
| Brightness | `"DIM0"` + `duty` (5) | `0xB0` | duty = `round(percent*255/100)` |
| Heartbeat | `"HBT0"` (4) | `0xB1` | keep-alive |

Status bytes must match exactly. The vendor code retries a command up to
three times on timeout; a mismatched byte is a protocol error (the vendor
app logs `expected 0x.. got 0x..`).

### Pixel format

* **RGB565, big-endian**: first byte = high byte of the 16-bit value.
  A pure red pixel is `F8 00`, pure blue is `00 1F`.
* Framebuffer is **320 wide × 480 high**, row-major, no padding, no headers.
* Full frame = 307200 bytes. At full speed (~1 MB/s usable) this takes
  roughly 0.3–0.9 s, so full frames are for initial paint only; use
  `RCF0` for updates (a 120×80 region is ~19 KB, a few tens of ms).
* Out-of-range rectangles are rejected by the host code
  (`x+w <= 320`, `y+h <= 480`); the device itself is not consulted.

## Orientation

The glass is mounted so the screen is normally **viewed in landscape
(480×320)**, while the device framebuffer stays portrait (320×480). The
device scans the buffer out rotated **90° counter-clockwise**.

Consequence, verified with a four-corner colour test:

```
design (landscape)        buffer sent to device      what the user sees
  R . . G                     B R                     (rot90 ccw of buffer)
  .  .  .        rotate CW    . .          rotate CW
  B . . Y      ---------->    . .        <----------  = original design
                              Y G
```

* To show a 480×320 image: `buffer = design.rotate(-90, expand=True)`
  (Pillow: negative angle = clockwise).
* Landscape rect `(x, y, w, h)` maps to buffer rect
  `(320 - y - h, x, h, w)`.

## Keep-alive

The panel blanks if the host stops talking to it. The vendor app sends
`HBT0` on a timer; about one heartbeat per second keeps the picture on.
Exact timeout was not measured.

## Throughput / timing notes

Measured on a MacBook (full-speed bus, hub in between):

| Action | Time |
|---|---|
| `HBT0` round trip | < 2 ms |
| full 320×480 frame | ~0.5–0.9 s |
| 120×80 region | ~10–20 ms |
| vendor app | 30 fps request, dirty-rect updates, "fps=17–20" in practice |

Host code should write in chunks (16 KB is a good size) — a single
307200-byte transfer also works with libusb, but chunking keeps error
handling and latency sane.

## Reverse-engineering notes

Reproduction, in case you want to check a different firmware:

```bash
strings -a -n 4 矩阵星球扩展屏.exe | grep -E 'IMF0|RCF0|DIM0|HBT0'
objdump -d --no-show-raw-insn 矩阵星球扩展屏.exe > dis.txt
grep -n '# 0x140038a' dis.txt     # xrefs to the command literals
```

The four command strings sit back-to-back in `.rdata` at VA `0x140038AE0`
(`IMF0`, `RCF0`, `DIM0`, `HBT0`). The send routine loads them as a 32-bit
immediate, and the code around it contains:

* `x + w <= 0x140` (320) and `y + h <= 0x1E0` (480) checks;
* full-frame path: `"IMF0"`, expect `0xA0`, write `w*h*2`, expect `0xAF`;
* region path: `"RCF0"` + u16 LE x/y/w/h, same handshake;
* brightness: `duty = percent * 255 / 100` (compiled as
  `imul 0xff` + magic-number division by 100), expect `0xB0`;
* heartbeat: `"HBT0"`, expect `0xB1`;
* status read = `WinUsb_ReadPipe(0x83, 1 byte)` and compare.

The vendor app also exposes a local HTTP server on `127.0.0.1:8080`
(`/api/settings`, `/api/themes/*`) and uses a virtual display driver
(`MttVDD`) to create a 480×320 monitor which it captures and streams.

## Compatibility / risk

* Only tested with `1209:0001` (and the vendor app's `1209:0002`).
  Firmware revisions may change status bytes or geometry — always run
  `HBT0` first and check for `0xB1`.
* No firmware-update, flash or erase command was found in the vendor
  binary; this driver only writes the framebuffer and the backlight PWM.
* The device is a "test" PID: unrelated future hardware could reuse
  `1209:0001`. Match on the product string if you care.
* Not affiliated with the vendor. Use at your own risk.
