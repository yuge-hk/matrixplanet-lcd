# mplcd

**矩阵星球 3.5 寸 USB 副屏（CH552 方案）的用户态驱动**，USB 协议逆向自官方 Windows 客户端。

不用装厂商软件、不用 AIDA64、不用内核驱动：macOS / Linux / Windows 上用
Python + libusb 几行代码就能往屏幕上推画面。

> 如果你手上是 **MatrixPlanet / 矩阵星球 3.5 寸副屏**（官方安装包叫
> `MatrixPlanet-3.5.x-Setup.exe`，淘宝上几十块的那款“免装 AIDA64 机箱副屏”），
> 这个项目就是给它的。

![mplcd 在矩阵星球 3.5 寸副屏上运行的时钟界面](docs/images/clock.jpg)

*实拍：时钟界面，每秒只刷新时钟区域。*

## 项目定位

这个仓库是 **协议与驱动库**，不是最终产品：

* 提供 USB 协议实现（`mplcd.py`）、协议文档（`docs/protocol.md`）、校色/校方向工具
* 正式软件（托盘、设置界面、widget、安装包）会放在独立仓库 `matrixplanet-app`
* 其他项目可以按版本依赖本仓库：`pip install git+https://github.com/yuge-hk/matrixplanet-lcd`
* 协议若有变化会发新版本，当前为 `v0.1.0`（已在真机验证）

## 能干什么

* 时钟、日期
* CPU / 内存 / 网速 实时监控
* Todoist 待办列表
* 股票行情（模拟数据演示）
* 任意 480×320 的图：自己用 Pillow 画什么就显示什么

整帧约 0.5–0.9 秒；之后用局部刷新（`RCF0`）只发变化的区域，时钟、监控这类
界面很流畅，不会整屏闪。

## 支持设备

已实测：

* 矩阵星球 3.5 寸副屏，USB ID `1209:0001`，固件 1.36，主控 CH552
* 官方软件日志里还出现过 `1209:0002`，协议应该一致

判断方法：跑一下 `tools/probe.py`，能收到 `0xB1` 就说明是同一套协议。

> `0x1209` 是 [pid.codes](https://pid.codes) 的共用 VID，`0x0001` 是它的
> “测试 PID”，所以光看 ID 不能确定型号，最好再对一下产品名和端点。

## 安装

macOS：

```bash
brew install libusb
python3 -m pip install pillow
```

Debian / Ubuntu：

```bash
sudo apt install libusb-1.0-0
python3 -m pip install pillow
```

Linux 下普通用户需要 udev 规则：

```bash
sudo cp udev/99-matrixplanet.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules && sudo udevadm trigger
```

Windows：需要先给设备装 WinUSB 驱动（例如用 [Zadig](https://zadig.akeo.ie/)
选 `1209:0001` → WinUSB），然后 `pip install pillow libusb`。Windows 上更推荐
直接用官方软件，本项目主要面向 macOS / Linux。

## 快速开始

```bash
git clone https://github.com/yuge-hk/matrixplanet-lcd
cd matrixplanet-lcd

python3 tools/probe.py            # 探测设备并握手，HBT0 -> 0xb1
python3 examples/test_pattern.py  # 校色 + 校方向
python3 examples/clock.py         # 时钟（演示局部刷新）
python3 examples/hello.py         # 渐变 + 文字
```

## 自己画界面

设计稿按 **480×320 横屏**来画，驱动会自动处理屏幕的 90° 旋转：

```python
from PIL import Image, ImageDraw
from mplcd import LCD

img = Image.new("RGB", (480, 320), (10, 10, 14))
d = ImageDraw.Draw(img)
d.text((20, 20), "Hello", fill=(255, 255, 255))

with LCD() as lcd:
    lcd.brightness(80)          # 0-100
    lcd.show_landscape(img)     # 整帧
    lcd.keepalive(seconds=60)   # 定时发心跳，防止息屏
```

只刷新变化的区域（坐标是横屏坐标）：

```python
lcd.update_landscape(img, (120, 90, 240, 120))   # x, y, w, h
```

## 示例

| 文件 | 内容 |
|---|---|
| `examples/hello.py` | 渐变 + 文字 |
| `examples/clock.py` | 时钟，每秒只刷时钟区域 |
| `examples/stats.py` | CPU / 内存 / 网速（读 macOS 原生命令，无额外依赖） |
| `examples/todo_demo.py` | Todoist 风格待办列表（示例数据） |
| `examples/stock.py` | 虚拟股票行情（随机游走模拟） |
| `examples/test_pattern.py` | 四角色块 + 色条，用来校验颜色和方向 |
| `examples/repo_card.py` | 二维码 + 仓库地址卡片 |
| `examples/review_card.py` | 只显示仓库名的卡片（发评价用，不含二维码/网址） |
| `examples/review_show.py` | 上面几个画面自动轮播，方便拍照 |
| `examples/wallpaper.py` | 显示任意图片（自动 3:2 裁切，支持 contain） |

## 原理

屏幕是一颗 CH552（WCH 8051 内核）USB 单片机，带 320×480 的 RGB565 显存。
设备只有两个 bulk 端点，靠四条 4 字节 ASCII 命令通信：

| 命令 | 发送内容 | 设备应答 | 说明 |
|---|---|---|---|
| 整帧 | `IMF0` | `0xA0` | 回 `0xA0` 后发 320·480·2 字节，再回 `0xAF` |
| 局部 | `RCF0` + x/y/w/h（各 u16 小端） | `0xA0` | 发 w·h·2 字节，再回 `0xAF` |
| 亮度 | `DIM0` + duty（0-255） | `0xB0` | duty = 百分比 × 255 / 100 |
| 心跳 | `HBT0` | `0xB1` | 不推流时定时发，否则屏幕会熄 |

像素是**大端 RGB565**（纯红是 `F8 00`）。设备会把缓冲区**逆时针旋转 90°** 显示，
所以外壳横屏使用时，设计稿转 90° 再发即可（`show_landscape()` 已经封装）。

完整协议、逆向过程和复现方法见 [`docs/protocol.md`](docs/protocol.md)。

## 常见问题

**找不到设备？**
换一根支持数据的线/换一个 USB 口，先跑 `tools/probe.py`；Windows 需要 WinUSB 驱动。

**屏幕黑屏？**
先发 `HBT0` 试试，设备闲下来会自动熄屏；`keepalive()` 会定时发。

**颜色不对（红蓝反了）？**
说明字节序用错了，本项目固定大端：先发高字节。

**画面错位 / 只显示一块？**
检查坐标是不是 `x+w<=320`、`y+h<=480`，以及传的是缓冲区坐标还是横屏坐标。

**Linux 报权限错误？**
装 `udev/99-matrixplanet.rules`，重新插拔。

**会和官方软件冲突吗？**
同一个设备同时只能被一个进程占用；先退出官方软件（或本项目的进程）再切换。

## 注意事项

* 本项目为个人逆向，**与厂商无关**，也不提供任何官方支持。
* 只做显存和背光控制，未发现刷固件/擦除类命令；但仍请自行评估风险。
* 设备使用的是 pid.codes 的“测试 PID”，不同批次固件可能改状态码或分辨率，
  升级固件后请先跑 `probe.py` 验证。
* 仅供学习交流，请勿用于商业侵权用途。

## 目录结构

```
matrix-lcd/
├── mplcd.py                 # 驱动
├── docs/protocol.md         # 协议与逆向记录
├── examples/                # 各种界面示例
├── tools/probe.py           # 设备探测
├── udev/                    # Linux udev 规则
├── requirements.txt
└── LICENSE
```

## 协议是怎么逆出来的

官方 Windows 程序（`矩阵星球扩展屏.exe`）里有 `UsbClient.cpp` 的日志字符串，
用 `strings` 找出 `IMF0/RCF0/DIM0/HBT0`，再用 `objdump` 定位引用它们的代码，
就能还原出上面这张命令表。具体步骤写在 [`docs/protocol.md`](docs/protocol.md)
的“逆向记录”一节，换别的固件也能照着验证。

## 许可证

MIT，见 [LICENSE](LICENSE)。
