# -*- coding: utf-8 -*-
"""离线渲染桌面猫全部动作的 GIF 预览。

原理：
- import widget 只加载帧数据和 BallWidget，不会启动 HTTP 服务器；
- 用可控时钟 Clock 替换 memocat.pet.time，逐帧推进模拟时间；
- BallWidget 不 show()，定时器无事件循环不会触发，read_doc/调度全静止；
- 每帧 w.grab() 同步触发 paintEvent 渲染到 QPixmap，转 PIL 合成米白底后存 GIF。

输出：assets/preview/<动作>.gif
"""
import sys, os, time, random

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "src"))
OUT = os.path.join(ROOT, "assets", "preview")
os.makedirs(OUT, exist_ok=True)

from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QImage
from PIL import Image

import memocat.pet as pet  # noqa: E402
import widget  # noqa: E402


# ---------------- 可控时钟 ----------------
class Clock(object):
    """替换 widget 模块里的 time：time() 返回可控 now，其余属性转发真 time。"""

    def __init__(self):
        self.now = time.time()

    def time(self):
        return self.now

    def strftime(self, *a):
        return time.strftime(*a)

    def sleep(self, *a):
        pass

    def __getattr__(self, name):
        return getattr(time, name)


clock = Clock()
# BallWidget 里的 time.time() 解析的是 pet 模块的 time，不是 widget.time
pet.time = clock
widget.time = clock

app = QApplication([])
w = widget.BallWidget(None)
w._urgent = 0            # 渲染时不画紧急角标

FPS = 12
DT = 1.0 / FPS
BG = (247, 246, 242)     # 与预览页一致的米白底


def _msg_until(sec):
    clock.now  # noqa —— 保持可读性
    return widget_time_now() + sec


def widget_time_now():
    return clock.now


def grab_pil():
    img = w.grab().toImage().convertToFormat(QImage.Format_ARGB32)
    ptr = img.constBits()
    data = ptr.asstring(img.sizeInBytes())
    pil = Image.frombytes("RGBA", (img.width(), img.height()), data,
                          "raw", "BGRA", img.bytesPerLine())
    bg = Image.new("RGB", pil.size, BG)
    bg.paste(pil, (0, 0), pil)
    return bg


def render(name, setup, dur):
    frames = []
    n = int(round(dur / DT))
    random.seed(name)                      # 抖动/漂移可复现
    base = clock.now
    for i in range(n):
        t = i * DT
        clock.now = base + t
        setup(t)
        w._t += 0.14                       # 等效 _tick 的相位推进
        frames.append(grab_pil())
    path = os.path.join(OUT, name + ".gif")
    frames[0].save(path, save_all=True, append_images=frames[1:],
                   duration=int(DT * 1000), loop=0, optimize=True)
    print("OK %-10s %2d 帧  %.1f MB" % (name, len(frames),
          os.path.getsize(path) / 1048576.0))


def reset():
    w.dragging = False
    w.hovered = False
    w._blink = 0
    w._msg = ""
    w._msg_until = 0.0


# ---------------- 动作清单 ----------------
def s_sit(t):
    reset()
    w.state = "sit"
    w._blink = 1 if 2.4 <= t < 2.55 else 0     # 中途眨一次眼


def s_tilt(t):
    reset(); w.state = "tilt"


def s_yawn(t):
    reset(); w.state = "yawn"
    w._act_start = clock.now - t               # el == t：张大3拍收1拍


def s_lick(t):
    reset(); w.state = "lick"


def s_yarn(t):
    reset(); w.state = "yarn"
    w._act_start = clock.now - t
    w._msg = "毛线球！"; w._msg_until = clock.now + 2.0


def s_eat(t):
    reset(); w.state = "eat"
    w._food = "fish"
    w._act_start = clock.now - t
    w._msg = "开饭啦！"; w._msg_until = clock.now + 2.0


def s_laugh(t):
    reset(); w.state = "laugh"
    w._act_start = clock.now - t


def s_cry(t):
    reset(); w.state = "cry"
    w._act_start = clock.now - t


def s_lie(t):
    reset(); w.state = "lie"


def s_stroll(t):
    reset(); w.state = "stroll"
    w._stroll_dir = 1
    w._stroll_flip = False


def s_sleep(t):
    reset(); w.state = "sleep"                 # 打盹：blink 帧 + Zzz


def s_drag(t):
    reset(); w.dragging = True                 # 挣扎：抖动 + 汗滴 + "!!"
    w._act_start = clock.now - t


def s_shake(t):
    reset(); w.state = "shake"                 # 吓一跳：高频哆嗦
    w._act_start = clock.now - t
    w._msg = "有急事！！"; w._msg_until = clock.now + 1.8


def s_hop(t):
    reset(); w.state = "hop"                   # 开心跳：蹦跳 + 眯眯眼
    w._act_start = clock.now - t
    w._msg = "完成啦！"; w._msg_until = clock.now + 1.8


def s_hover(t):
    reset(); w.hovered = True                  # 鼠标悬停：眯眯眼等待面板


ACTIONS = [
    ("sit",      s_sit,     5.2),
    ("yawn",     s_yawn,    5.3),
    ("lick",     s_lick,    3.2),
    ("yarn",     s_yarn,    6.0),
    ("eat",      s_eat,     5.4),
    ("lie",      s_lie,     5.0),
    ("laugh",    s_laugh,   3.0),
    ("cry",      s_cry,     3.4),
    ("sleep",    s_sleep,   4.0),    ("stroll",   s_stroll,  5.3),
    ("dragging", s_drag,    2.5),
    ("hover",    s_hover,   2.5),
]

if __name__ == "__main__":
    for name, setup, dur in ACTIONS:
        render(name, setup, dur)
    print("DONE ->", OUT)
