# -*- coding: utf-8 -*-
"""重构 __init__.py：删重复 _fit/resize，统一到 yarn/lie 注册之后、校验之前。"""
import ast
import re

P = r"D:\workbuddy产出成果\MemoCat-main\src\memocat\art\__init__.py"
src = open(P, encoding="utf-8").read()

# 1. 删除两个重复的 _fit + resize 块（L64-74 与 L92-102 区域）
pat_fit = (r"\n\ndef _fit\(g, cw=100, ch=106\):\n"
           r"(?:.*\n)*?"
           r"FRAMES = \{k: _fit\(v\) for k, v in FRAMES\.items\(\)\}\n")
src, n1 = re.subn(pat_fit, "\n", src)
print("删除重复 _fit/resize 块:", n1)

# 2. yarn/lie 注册移到文件中.FRAME 装配区之后（保证在 resize 前注册）
ym = re.search(r"for _i, _f in enumerate\(_YARN_FRAMES\):\n"
               r'    FRAMES\["yarn_%d" % _i\] = _f[^\n]*\n', src)
assert ym, "yarn 注册未找到"
yarn_block = ym.group(0)
src = src.replace(yarn_block, "", 1)

lm = re.search(r"for _n, _f in list\(FRAMES\.items\(\)\):\n"
               r"    if len\(_f\[0\]\) == 25:\n"
               r"        _f = _up2\(_f\)", src)
assert lm, "尾部补齐块未找到"
tail_anchor = ("for _n, _f in list(FRAMES.items()):\n"
               "    if len(_f[0]) == 25:\n"
               "        _f = _up2(_f)")
src = src.replace(tail_anchor,
                  yarn_block + "\n" + tail_anchor, 1)
print("yarn 注册已移至补齐块之前")

# 3. 校验之前插入唯一 resize（带 ljust）
val_m = re.search(r"for _n, _f in FRAMES\.items\(\):\n"
                  r"    assert len\(_f\) == CH", src)
assert val_m, "校验块未找到"
resize_block = (
    "\n# 【11-09 分辨率翻倍】统一分辨率层：所有帧 nearest 放大到 100x106\n"
    "def _fit(g, cw=100, ch=106):\n"
    "    rows, cols = len(g), max(len(r) for r in g)\n"
    "    out = []\n"
    "    for gy in range(ch):\n"
    "        sy = min(rows - 1, gy * rows // ch)\n"
    '        line = g[sy].ljust(cols, ".")   # 行宽不齐的旧帧补齐\n'
    '        out.append("".join(line[min(cols - 1, gx * cols // cw)] for gx in range(cw)))\n'
    "    return out\n"
    "\n"
    "FRAMES = {k: _fit(v) for k, v in FRAMES.items()}\n"
    "FRAME_SIT = FRAMES[\"sit\"]\n"
    "FRAME_BLINK = FRAMES[\"blink\"]\n"
    "FRAME_HOVER = FRAMES[\"hover\"]\n"
    "FRAME_STRUGGLE = FRAMES[\"struggle\"]\n"
    "FRAME_LIE = FRAMES[\"lie\"]\n"
    "FRAME_LIE_B = FRAMES[\"lie_b\"]\n"
    "FRAME_LICK_A = FRAMES[\"lick_a\"]\n"
    "FRAME_LICK_B = FRAMES[\"lick_b\"]\n"
    "FRAME_BACK = FRAMES[\"back\"]\n"
    "FRAME_YAWN_A = FRAMES[\"yawn_a\"]\n"
    "FRAME_YAWN_B = FRAMES[\"yawn_b\"]\n"
    "FRAME_TILT = FRAMES[\"tilt\"]\n"
    "FRAME_EAT_A = FRAMES[\"eat_a\"]\n"
    "FRAME_EAT_B = FRAMES[\"eat_b\"]\n"
    "\n"
)
src = src[:val_m.start()] + resize_block + src[val_m.start():]

# 4. 清理多余空行（3 连以上压成 2）
src = re.sub(r"\n{4,}", "\n\n\n", src)
ast.parse(src)
open(P, "w", encoding="utf-8", newline="\n").write(src)
print("重构完成，语法 OK")
