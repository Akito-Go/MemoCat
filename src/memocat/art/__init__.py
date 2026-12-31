"""启动时只装配图标。全身动画在第一次访问 FRAMES 或动作序列时加载。"""
from .palette import PALETTE, CW, CH, _PX
from .front import FRAME_SIT as _SIT

ACTS = {"lie", "lick", "yawn", "yarn", "laugh", "cry", "eat"}


def _fit(g, cw=CW, ch=CH):
    rows, cols = len(g), max(len(r) for r in g)
    if rows == ch and all(len(r) == cw for r in g):
        return g
    out = []
    for gy in range(ch):
        sy = min(rows - 1, gy * rows // ch)
        line = g[sy].ljust(cols, ".")   # 行宽不齐的旧帧补齐
        out.append("".join(line[min(cols - 1, gx * cols // cw)] for gx in range(cw)))
    return out


FRAME_SIT = _fit(_SIT)
# 先注册猫头备用帧，按需装配全身帧时复用同一个字典。
_frames = {}


def __getattr__(name):
    if (name in ("FRAMES", "FRONT") or name.startswith("FRAME_")
            or name.endswith(("_FRAMES", "_FRAMES_L", "_FRAMES_R", "_MP4"))):
        from . import animations
        return getattr(animations, name)
    raise AttributeError(name)
