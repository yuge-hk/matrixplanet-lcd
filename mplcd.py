"""mplcd — userspace driver for MatrixPlanet / CH552 USB LCDs (320x480).

The protocol was reverse engineered from the vendor's Windows application
(``UsbClient.cpp``).  See ``docs/protocol.md`` for the full write-up.

    from mplcd import LCD
    with LCD() as lcd:
        lcd.brightness(70)
        lcd.show_landscape(img_480x320)
        lcd.keepalive(seconds=60)

Requires libusb-1.0 and Pillow.
"""

from __future__ import annotations

import ctypes
import ctypes.util
import threading
import time
from typing import Iterable, Optional, Tuple

from PIL import Image

__all__ = ["LCD", "Panel", "list_devices", "WIDTH", "HEIGHT"]

# Panel is a 320x480 portrait framebuffer.  The enclosure is normally viewed
# in landscape, so the device displays the buffer rotated 90 degrees CCW.
WIDTH, HEIGHT = 320, 480
LANDSCAPE_WIDTH, LANDSCAPE_HEIGHT = HEIGHT, WIDTH

VID = 0x1209
KNOWN_PIDS = (0x0001, 0x0002)  # 0x0002 seen in the vendor app's log
EP_OUT = 0x02
EP_IN = 0x83

CHUNK = 16384          # bytes per bulk transfer
STATUS_READY = 0xA0    # device is ready for pixel data
STATUS_DONE = 0xAF     # frame / region accepted
STATUS_DIM = 0xB0      # brightness accepted
STATUS_HBT = 0xB1      # heartbeat accepted


# --------------------------------------------------------------------------
# libusb bindings
# --------------------------------------------------------------------------
def _load_libusb() -> ctypes.CDLL:
    candidates = [
        ctypes.util.find_library("usb-1.0"),
        "/opt/homebrew/lib/libusb-1.0.dylib",   # Apple Silicon Homebrew
        "/usr/local/lib/libusb-1.0.dylib",      # Intel Homebrew
        "libusb-1.0.dylib",
        "libusb-1.0.so.0",
        "libusb-1.0.so",
    ]
    for cand in candidates:
        if not cand:
            continue
        try:
            return ctypes.CDLL(cand)
        except OSError:
            continue
    raise OSError("libusb-1.0 not found (macOS: brew install libusb)")

_libusb = _load_libusb()
_libusb.libusb_init.argtypes = [ctypes.c_void_p]
_libusb.libusb_init.restype = ctypes.c_int
_libusb.libusb_exit.argtypes = [ctypes.c_void_p]
_libusb.libusb_open_device_with_vid_pid.argtypes = [ctypes.c_void_p, ctypes.c_uint16, ctypes.c_uint16]
_libusb.libusb_open_device_with_vid_pid.restype = ctypes.c_void_p
_libusb.libusb_claim_interface.argtypes = [ctypes.c_void_p, ctypes.c_int]
_libusb.libusb_release_interface.argtypes = [ctypes.c_void_p, ctypes.c_int]
_libusb.libusb_close.argtypes = [ctypes.c_void_p]
_libusb.libusb_bulk_transfer.argtypes = [
    ctypes.c_void_p, ctypes.c_ubyte, ctypes.c_void_p,
    ctypes.c_int, ctypes.POINTER(ctypes.c_int), ctypes.c_uint,
]
_libusb.libusb_bulk_transfer.restype = ctypes.c_int
_libusb.libusb_set_auto_detach_kernel_driver.argtypes = [ctypes.c_void_p, ctypes.c_int]

_libusb.libusb_init(None)


def list_devices() -> list[dict]:
    """Return known MatrixPlanet-style devices (best effort, by VID/PID)."""
    found = []
    for pid in KNOWN_PIDS:
        h = _libusb.libusb_open_device_with_vid_pid(None, VID, pid)
        if h:
            _libusb.libusb_close(ctypes.c_void_p(h))
            found.append({"vid": VID, "pid": pid})
    return found


# --------------------------------------------------------------------------
# image helpers
# --------------------------------------------------------------------------
def to_rgb565_be(img: Image.Image) -> bytes:
    """Convert an RGB image to big-endian RGB565 bytes."""
    px = img.convert("RGB").tobytes()
    out = bytearray(len(px) // 3 * 2)
    j = 0
    for i in range(0, len(px), 3):
        r = px[i]
        g = px[i + 1]
        b = px[i + 2]
        v = ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)
        out[j] = v >> 8
        out[j + 1] = v & 0xFF
        j += 2
    return bytes(out)


def landscape_to_buffer(img: Image.Image) -> Image.Image:
    """480x320 landscape design -> 320x480 panel buffer."""
    if img.size != (LANDSCAPE_WIDTH, LANDSCAPE_HEIGHT):
        img = img.resize((LANDSCAPE_WIDTH, LANDSCAPE_HEIGHT))
    return img.convert("RGB").rotate(-90, expand=True)


def landscape_box_to_buffer(box: Tuple[int, int, int, int]) -> Tuple[int, int, int, int]:
    """Map a landscape rectangle to the panel buffer coordinate system."""
    x, y, w, h = box
    return (WIDTH - y - h, x, h, w)


# --------------------------------------------------------------------------
# device
# --------------------------------------------------------------------------
class LCD:
    def __init__(self, vid: int = VID, pid: Optional[int] = None,
                 serial: Optional[str] = None):
        self._lock = threading.RLock()
        self._alive = False
        self._hb_stop: Optional[threading.Event] = None
        self._hb_thread: Optional[threading.Thread] = None
        self.handle = None

        pid = self._discover(vid, pid, serial)
        h = _libusb.libusb_open_device_with_vid_pid(None, vid, pid)
        if not h:
            raise RuntimeError(f"device {vid:04x}:{pid:04x} not found or not openable")
        self.handle = h
        self.vid, self.pid = vid, pid
        try:
            _libusb.libusb_set_auto_detach_kernel_driver(ctypes.c_void_p(h), 1)
            rc = _libusb.libusb_claim_interface(ctypes.c_void_p(h), 0)
            if rc:
                raise RuntimeError(f"claim interface failed: {rc}")
            self.flush()  # drop stale status bytes from a previous session
        except Exception:
            self.close()
            raise

    @staticmethod
    def _discover(vid: int, pid: Optional[int], serial: Optional[str]) -> int:
        if pid is not None:
            return pid
        for candidate in KNOWN_PIDS:
            h = _libusb.libusb_open_device_with_vid_pid(None, vid, candidate)
            if h:
                _libusb.libusb_close(ctypes.c_void_p(h))
                return candidate
        raise RuntimeError(f"no device with vid {vid:04x} found")

    # -- context manager ---------------------------------------------------
    def __enter__(self) -> "LCD":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def close(self) -> None:
        self.stop_keepalive()
        if self.handle:
            _libusb.libusb_release_interface(ctypes.c_void_p(self.handle), 0)
            _libusb.libusb_close(ctypes.c_void_p(self.handle))
            self.handle = None

    # -- raw transfers -----------------------------------------------------
    def write(self, data: bytes) -> None:
        if not self.handle:
            raise RuntimeError("device is closed")
        buf = ctypes.create_string_buffer(bytes(data), len(data))
        off = 0
        with self._lock:
            while off < len(data):
                chunk = min(CHUNK, len(data) - off)
                sent = ctypes.c_int(0)
                rc = _libusb.libusb_bulk_transfer(
                    ctypes.c_void_p(self.handle), EP_OUT,
                    ctypes.byref(buf, off), chunk,
                    ctypes.byref(sent), 5000)
                if rc or sent.value <= 0:
                    raise OSError(f"bulk write failed (rc={rc}, sent={sent.value})")
                off += sent.value

    def read_status(self, timeout_ms: int = 2000) -> int:
        buf = ctypes.create_string_buffer(64)
        got = ctypes.c_int(0)
        with self._lock:
            rc = _libusb.libusb_bulk_transfer(
                ctypes.c_void_p(self.handle), EP_IN, buf, 64,
                ctypes.byref(got), timeout_ms)
        if rc:
            raise OSError(f"status read failed (rc={rc})")
        return buf.raw[0]

    def expect(self, want: int, timeout_ms: int = 2000) -> int:
        got = self.read_status(timeout_ms)
        if got != want:
            raise OSError(f"unexpected status 0x{got:02x} (want 0x{want:02x})")
        return got

    def flush(self) -> None:
        """Drop stale status bytes left over by a failed command."""
        while True:
            try:
                self.read_status(30)
            except OSError:
                return

    # -- commands ----------------------------------------------------------
    def heartbeat(self) -> int:
        with self._lock:
            self.write(b"HBT0")
            return self.expect(STATUS_HBT, 1000)

    def brightness(self, percent: int) -> None:
        """0-100 -> PWM duty (0-255)."""
        duty = max(0, min(255, round(percent * 255 / 100)))
        with self._lock:
            self.write(b"DIM0" + bytes([duty]))
            return self.expect(STATUS_DIM, 1000)

    def send_full(self, rgb565: bytes) -> None:
        if len(rgb565) != WIDTH * HEIGHT * 2:
            raise ValueError(f"expected {WIDTH * HEIGHT * 2} bytes, got {len(rgb565)}")
        with self._lock:
            self.write(b"IMF0")
            self.expect(STATUS_READY, 2000)
            self.write(rgb565)
            return self.expect(STATUS_DONE, 8000)

    def send_region(self, rgb565: bytes, x: int, y: int, w: int, h: int) -> None:
        if not (0 <= x and 0 <= y and x + w <= WIDTH and y + h <= HEIGHT and w > 0 and h > 0):
            raise ValueError(f"invalid region {x},{y} {w}x{h}")
        if len(rgb565) != w * h * 2:
            raise ValueError(f"expected {w * h * 2} bytes, got {len(rgb565)}")
        header = b"RCF0" + bytes([
            x & 0xFF, x >> 8, y & 0xFF, y >> 8,
            w & 0xFF, w >> 8, h & 0xFF, h >> 8,
        ])
        with self._lock:
            self.write(header)
            self.expect(STATUS_READY, 2000)
            self.write(rgb565)
            return self.expect(STATUS_DONE, 8000)

    # -- image convenience -------------------------------------------------
    def show(self, img: Image.Image) -> None:
        """Show a 320x480 image in panel-buffer orientation."""
        if img.size != (WIDTH, HEIGHT):
            img = img.resize((WIDTH, HEIGHT))
        self.send_full(to_rgb565_be(img))

    def show_landscape(self, img: Image.Image) -> None:
        """Show a 480x320 image the way it looks in landscape."""
        self.send_full(to_rgb565_be(landscape_to_buffer(img)))

    def update_landscape(self, img: Image.Image, box: Tuple[int, int, int, int]) -> None:
        """Redraw only ``box`` (landscape coordinates) of a 480x320 design."""
        x, y, w, h = box
        crop = img.convert("RGB").crop((x, y, x + w, y + h)).rotate(-90, expand=True)
        self.send_region(to_rgb565_be(crop), *landscape_box_to_buffer(box))

    # -- keepalive ---------------------------------------------------------
    def start_keepalive(self, period: float = 1.0) -> None:
        """Send HBT0 periodically; the panel blanks without traffic."""
        self.stop_keepalive()
        stop = threading.Event()
        self._hb_stop = stop

        def loop() -> None:
            while not stop.wait(period):
                try:
                    self.heartbeat()
                except OSError:
                    pass

        self._hb_thread = threading.Thread(target=loop, daemon=True)
        self._hb_thread.start()

    def stop_keepalive(self) -> None:
        if self._hb_stop:
            self._hb_stop.set()
            self._hb_stop = None
        self._hb_thread = None

    def keepalive(self, seconds: float = 60.0, period: float = 1.0) -> None:
        """Block, keeping the picture alive (handy for demos)."""
        self.start_keepalive(period)
        try:
            time.sleep(seconds)
        finally:
            self.stop_keepalive()


class Panel:
    """Tiny helper for drawing in landscape coordinates (480x320)."""

    size = (LANDSCAPE_WIDTH, LANDSCAPE_HEIGHT)

    @staticmethod
    def new(color=(0, 0, 0)) -> Image.Image:
        return Image.new("RGB", (LANDSCAPE_WIDTH, LANDSCAPE_HEIGHT), color)
