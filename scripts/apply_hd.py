# -*- coding: utf-8 -*-
"""高清帧接入：重写 7 个绿幕模块 + 装配层统一放大手工帧 + FOOD_PX 翻倍。"""
import ast
import json
import re

ART = r"D:\workbuddy产出成果\MemoCat-main\src\memocat\art"
DATA = json.load(open(r"D:\workbuddy产出成果\MemoCat-main\_resample_frames.json",
                      encoding="utf-8"))

# 模块文件 → (变量名, 数据键, 截断帧数)
MODS = [
    ("sit.py", "_SIT_MP4", "sit", 61),
    ("yawn.py", "_YAWN_FRAMES", "yawn", 61),
    ("lick.py", "_LICK_FRAMES", "lick", 61),
    ("nap.py", "_NAP_FRAMES", "nap", 61),
    ("struggle.py", "_STRUGGLE_FRAMES", "struggle", 49),
    ("hover.py", "_HOVER_MP4", "hover", 61),
]
# stroll.py 特殊（两个变量）
STROLL = ("stroll.py", "_STROLL_FRAMES_L", "_STROLL_FRAMES_R", "strollL", "strollR", 9)


def grid_block(var, comment, grids):
    block = "# ---- " + comment + "\n" + var + " = [\n"
    for g in grids:
        block += "    [\n"
        for r in g:
            block += '        "%s",\n' % r
        block += "    ],\n"
    block += "]\n"
    return block


def rewrite_module(path, var, key, want):
    src = open(path, encoding="utf-8").read()
    grids = DATA[key][:want]
    start = src.index(var + " = [")
    end = src.index("\n]\n", start) + len("\n]\n")
    old_n = src[start:end].count("    [")
    src = src[:start] + grid_block(var, "%s 高清重采样（100x106）" % key, grids) + src[end:]
    ast.parse(src)
    open(path, "w", encoding="utf-8", newline="\n").write(src)
    print("  %s: %d 帧 -> %d 帧" % (path.split("\\")[-1], old_n, len(grids)))


print("重写绿幕模块：")
for f, var, key, want in MODS:
    rewrite_module(ART + "\\" + f, var, key, want)

# stroll.py：两个变量
f, vl, vr, kl, kr, want = STROLL
path = ART + "\\" + f
src = open(path, encoding="utf-8").read()
for var, key in ((vl, kl), (vr, kr)):
    grids = DATA[key][:want]
    start = src.index(var + " = [")
    end = src.index("\n]\n", start) + len("\n]\n")
    src = src[:start] + grid_block(var, key + " 高清重采样（100x106）", grids) + src[end:]
ast.parse(src)
open(path, "w", encoding="utf-8", newline="\n").write(src)
print("  stroll.py: L/R 各 %d 帧" % want)

# __init__.py：装配尾部加统一 resize 层（手工帧 nearest 放大到 100x106）
init_p = ART + "\\__init__.py"
src = open(init_p, encoding="utf-8").read()
anchor = '''for _i, _f in enumerate(_SIT_MP4):
    FRAMES["idle_%d" % _i] = _f           # 安静坐 61 帧循环（5.04s）'''
assert anchor in src
resize = anchor + '''

# 【11-09 分辨率翻倍】统一分辨率层：所有帧 nearest 放大到 100x106。
# 绿幕重采样帧已是目标尺寸（等比映射原样返回）；手工帧自动放大补齐。
def _fit(g, cw=100, ch=106):
    rows, cols = len(g), len(g[0])
    out = []
    for gy in range(ch):
        sy = min(rows - 1, gy * rows // ch)
        line = g[sy]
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
FRAME_EAT_B = FRAMES["eat_b"]'''
src = src.replace(anchor, resize, 1)
ast.parse(src)
open(init_p, "w", encoding="utf-8", newline="\n").write(src)
print("  __init__.py: 统一分辨率层已加")

# draw.py：FOOD_PX 3 -> 6（食物随细节翻倍同比例）
dp = r"D:\workbuddy产出成果\MemoCat-main\src\memocat\draw.py"
src = open(dp, encoding="utf-8").read()
assert "FOOD_PX = 3" in src
src = src.replace("FOOD_PX = 3", "FOOD_PX = 6", 1)
ast.parse(src)
open(dp, "w", encoding="utf-8", newline="\n").write(src)
print("  draw.py: FOOD_PX 3 -> 6")
