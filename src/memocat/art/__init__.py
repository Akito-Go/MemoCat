# -*- coding: utf-8 -*-
"""装配全部像素帧。统一到当前画布尺寸。"""
from .palette import PALETTE, CW, CH, _PX
from .front import (
    FRONT,
    FRAME_SIT, FRAME_BLINK, FRAME_HOVER,
    FRAME_EAT_A, FRAME_EAT_B,
    FRAME_LICK_A, FRAME_LICK_B, FRAME_WASH,
    FRAME_YAWN_A, FRAME_YAWN_B,
    FRAME_STRUGGLE, FRAME_BACK, FRAME_TILT,
)
from .laugh import _LAUGH_FRAMES
from .cry import _CRY_FRAMES
from .eat import _EAT_FRAMES
from .yawn import _YAWN_FRAMES
from .lick import _LICK_FRAMES
from .nap import _NAP_FRAMES
from .stroll import _STROLL_FRAMES_L, _STROLL_FRAMES_R
from .struggle import _STRUGGLE_FRAMES
from .hover import _HOVER_MP4
from .sit import _SIT_MP4
from .yarn import _YARN_FRAMES
from .lie import FRAME_LIE, FRAME_LIE_B

FRAMES = {"sit": FRAME_SIT, "blink": FRAME_BLINK, "hover": FRAME_HOVER,
          "struggle": FRAME_STRUGGLE,
          "lie": FRAME_LIE, "lie_b": FRAME_LIE_B,
          "lick_a": FRAME_LICK_A, "lick_b": FRAME_LICK_B,
          "back": FRAME_BACK,
          "yawn_a": FRAME_YAWN_A, "yawn_b": FRAME_YAWN_B,
          "tilt": FRAME_TILT,
          "eat_a": FRAME_EAT_A, "eat_b": FRAME_EAT_B
}
for _i, _f in enumerate(_LAUGH_FRAMES):
    FRAMES["laugh_%d" % _i] = _f          # 大笑 12 帧循环
for _i, _f in enumerate(_CRY_FRAMES):
    FRAMES["cry_%d" % _i] = _f            # 哭泣 12 帧循环
for _i, _f in enumerate(_EAT_FRAMES):
    FRAMES["eat_%d" % _i] = _f            # 吃饭 25 帧循环（5.04s）

for _i, _f in enumerate(_YAWN_FRAMES):
    FRAMES["yawn_%d" % _i] = _f           # 伸懒腰 25 帧循环（5.04s）

for _i, _f in enumerate(_LICK_FRAMES):
    FRAMES["lick_%d" % _i] = _f           # 舔爪 61 帧循环（5.04s）

for _i, _f in enumerate(_NAP_FRAMES):
    FRAMES["nap_%d" % _i] = _f           # 打盹 61 帧循环（5.04s）

for _i, _f in enumerate(_STROLL_FRAMES_L):
    FRAMES["strollL_%d" % _i] = _f       # 闲逛向左 9 帧循环
for _i, _f in enumerate(_STROLL_FRAMES_R):
    FRAMES["strollR_%d" % _i] = _f       # 闲逛向右 9 帧循环

for _i, _f in enumerate(_STRUGGLE_FRAMES):
    FRAMES["struggle_%d" % _i] = _f      # 挣扎 49 帧循环
for _i, _f in enumerate(_HOVER_MP4):
    FRAMES["hovermp4_%d" % _i] = _f      # 悬停待机 12 帧循环
for _i, _f in enumerate(_SIT_MP4):
    FRAMES["idle_%d" % _i] = _f           # 安静坐 61 帧循环（5.04s）
for _i, _f in enumerate(_YARN_FRAMES):
    FRAMES["yarn_%d" % _i] = _f           # 玩毛线球 21 帧循环（5.04s）

# 【11-09 分辨率翻倍】统一分辨率层：所有帧 nearest 放大到 100x106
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

FRAMES = {k: _fit(v) for k, v in FRAMES.items()}
FRAME_SIT = FRAMES["sit"]
FRAME_BLINK = FRAMES["blink"]
FRAME_HOVER = FRAMES["hover"]
FRAME_STRUGGLE = FRAMES["struggle"]
FRAME_LIE = FRAMES["lie"]
FRAME_LIE_B = FRAMES["lie_b"]
FRAME_LICK_A = FRAMES["lick_a"]
FRAME_LICK_B = FRAMES["lick_b"]
FRAME_BACK = FRAMES["back"]
FRAME_YAWN_A = FRAMES["yawn_a"]
FRAME_YAWN_B = FRAMES["yawn_b"]
FRAME_TILT = FRAMES["tilt"]
FRAME_EAT_A = FRAMES["eat_a"]
FRAME_EAT_B = FRAMES["eat_b"]

for _n, _f in FRAMES.items():
    assert len(_f) == CH and all(len(r) == CW for r in _f), "bad pixel frame: " + _n
    # 调色板外的字符会被 draw_pixels 里的 PALETTE.get() 静默跳过 →
    # 帧上留下"没填充"的空洞（侧面帧曾因参考图腹部的 "G" 色栽过这个坑）。
    _bad = set(ch for _r in _f for ch in _r) - set(PALETTE) - {"."}
    assert not _bad, "帧 %s 含调色板外的字符 %s" % (_n, sorted(_bad))

# 小动作状态集合（做完回坐姿；这些状态下不插入眨眼帧）
ACTS = {"lie", "lick", "yawn", "yarn", "laugh", "cry", "eat"}
