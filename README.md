# mplcd

A small, dependency-light **userspace driver for the MatrixPlanet / CH552
320×480 USB secondary screen** (“矩阵星球 3.5 寸副屏”), with the USB protocol
reverse engineered from the vendor's Windows client.

> 如果你手上是 **MatrixPlanet / 矩阵星球 3.5 寸 USB 副屏**（官方软件叫
> `MatrixPlanet-3.5.x-Setup.exe`，淘宝上几十块的那款“免装 AIDA64 机箱副屏”），
> 这个项目就是给它的：不用装厂商软件、不用 Windows，Mac/Linux 直接推画面。
>
> Keywords: MatrixPlanet, 矩阵星球, 3.5寸副屏, 机箱副屏, CH552, USB LCD,
> USB secondary screen, 1209:0001, reverse engineering, libusb, macOS.

No kernel driver, no Windows, no vendor app: a few lines of Python push
RGB565 frames over USB from macOS, Linux or Windows.

```python
from PIL import Image
from mplcd import LCD

with LCD() as lcd:
    lcd.brightness(70)
    lcd.show_landscape(Image.open("todo.png"))   # 480x320 image
    lcd.keepalive(seconds=60)
```

## Features

* 🔌 pure `libusb` (via `ctypes`) — nothing to compile
* 🖼 full frames (`IMF0`) and **partial updates** (`RCF0`), so a clock or a
  todo list only ships the pixels that changed
* 💡 backlight control (`DIM0`, 0–100 %)
* ❤️ keep-alive thread (`HBT0`) so the panel does not blank
* 🧭 landscape helpers that hide the panel's 90° rotation
* 📄 protocol documented byte-for-byte in [`docs/protocol.md`](docs/protocol.md)

## Install

```bash
# macOS
brew install libusb
python3 -m pip install pillow

# Debian/Ubuntu
sudo apt install libusb-1.0-0
python3 -m pip install pillow
```

Linux also needs the udev rule so a normal user can open the device:

```bash
sudo cp udev/99-matrixplanet.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules && sudo udevadm trigger
```

## Quick start

```bash
python3 tools/probe.py          # is it there? HBT0 -> 0xB1
python3 examples/test_pattern.py
python3 examples/hello.py
python3 examples/clock.py       # partial-update demo
python3 examples/repo_card.py   # QR code + URL card
python3 examples/review_card.py # review-friendly card: repo name only (no QR/URL)
python3 examples/stats.py       # live CPU / memory / network monitor
python3 examples/todo_demo.py   # Todoist-style list (mock data)
python3 examples/stock.py       # virtual stock ticker (simulated)
python3 examples/review_show.py # cycle all of the above, for demo photos
```

Create your own UI with Pillow on a 480×320 canvas and call
`show_landscape()`. For incremental redraws:

```python
lcd.update_landscape(img, (120, 90, 240, 120))   # only this box is sent
```

## How it works

The screen is a CH552 USB MCU with a 320×480 RGB565 framebuffer. The
device exposes two bulk endpoints and speaks four 4-byte ASCII commands:

| Command | Header | Reply | Payload |
|---|---|---|---|
| full frame | `IMF0` | `0xA0` | 320·480·2 bytes, then `0xAF` |
| region | `RCF0` + x,y,w,h (u16 LE) | `0xA0` | w·h·2 bytes, then `0xAF` |
| brightness | `DIM0` + duty | `0xB0` | — |
| heartbeat | `HBT0` | `0xB1` | — |

Pixels are **big-endian RGB565**, and the panel displays the buffer rotated
90° counter-clockwise (the glass is mounted landscape). Full details,
including how the protocol was recovered from the vendor binary, are in
[`docs/protocol.md`](docs/protocol.md).

## Supported hardware

Tested with:

* “矩阵星球 3.5 寸副屏” (MatrixPlanet 3.5" USB secondary screen),
  `1209:0001`, firmware 1.36, CH552.

Likely compatible with other screens advertising
`1209:0002` (the vendor app's log shows that PID) and with clones built on
the same CH552 reference design. Run `tools/probe.py` first: if `HBT0`
answers `0xB1`, you are probably good.

`0x1209` is the [pid.codes](https://pid.codes) shared vendor ID and `0x0001`
is its “Test PID”, so the VID/PID is not a reliable model identifier.

## Caveats

* Unofficial, reverse engineered, **not affiliated** with the vendor.
* The driver only writes the framebuffer and the backlight; no flash or
  firmware-update command was found. Still, use at your own risk.
* The panel blanks when the host goes quiet — keep sending `HBT0`
  (`keepalive()` does it for you).
* Full frames take ~0.5–0.9 s over 12 Mb/s; prefer `RCF0` for updates.

## 中文说明

这是一个 **矩阵星球 3.5 寸 USB 副屏（CH552 方案）的逆向驱动**，在 macOS 上
不需要装任何厂商软件或内核驱动，用 Python + libusb 就能直接往屏幕上推画面。

* 屏幕是 320×480、RGB565（大端），外壳是横屏使用（480×320），设备会把
  缓冲区逆时针转 90° 显示——`show_landscape()` 已经帮你处理了。
* 四条命令：`IMF0` 整帧、`RCF0` 局部刷新、`DIM0` 亮度、`HBT0` 心跳。
* 不推流时屏幕会熄，记得定时发 `HBT0`（`keepalive()` 已封装）。
* 协议细节和逆向过程见 [`docs/protocol.md`](docs/protocol.md)。

## License

MIT — see [LICENSE](LICENSE).
