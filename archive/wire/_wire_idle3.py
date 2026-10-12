# -*- coding: utf-8 -*-
"""替换 _SIT_MP4 为 v3 版（联合 bbox + 比例修正 + 众数量化，无邻域清理）。"""
import ast
import re

SRC = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\widget.py"
GRIDS = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\_idle_grids.json"

src = open(SRC, encoding="utf-8").read()
grids = ast.literal_eval(open(GRIDS, encoding="utf-8").read())
n = len(grids)
assert n == 61
assert src.count("_SIT_MP4 = [") == 1

start = src.index("_SIT_MP4 = [")
end = src.index("\n]\n", start) + len("\n]\n")
old_n = src[start:end].count("    [")
block = ("# ---- 安静坐帧序列 v3：idle MP4 12fps 全程采样 %d 帧\n"
         "#      联合全帧 bbox（甩尾/伸展完整）+ 源比例映射（不拉宽）\n"
         "#      + 块内众数量化（无过渡灰点）+ 无邻域清理（五官尾巴零误伤）\n"
         "_SIT_MP4 = [\n" % n)
for g in grids:
    block += "    [\n"
    for r in g:
        block += '        "%s",\n' % r
    block += "    ],\n"
block += "]\n"
src = src[:start] + block + src[end:]
print("旧块 %d 帧 -> v3 新块 %d 帧" % (old_n, n))

ast.parse(src)
open(SRC, "w", encoding="utf-8", newline="\n").write(src)
print("替换完成，语法 OK")
