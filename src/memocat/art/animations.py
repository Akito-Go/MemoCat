"""全身动画注册与帧校验，供动作渲染和兼容入口使用。"""
from . import CW, CH, PALETTE, _fit, _frames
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
SEQUENCES = {
    "laugh": _LAUGH_FRAMES, "cry": _CRY_FRAMES, "eat": _EAT_FRAMES,
    "yawn": _YAWN_FRAMES, "lick": _LICK_FRAMES, "nap": _NAP_FRAMES,
    "strollL": _STROLL_FRAMES_L, "strollR": _STROLL_FRAMES_R,
    "struggle": _STRUGGLE_FRAMES, "hovermp4": _HOVER_MP4,
    "idle": _SIT_MP4, "yarn": _YARN_FRAMES,
}
for _name, _seq in SEQUENCES.items():
    for _i, _frame in enumerate(_seq):
        FRAMES[f"{_name}_{_i}"] = _frame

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

_frames.update(FRAMES)
FRAMES = _frames
