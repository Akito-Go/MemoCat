# -*- coding: utf-8 -*-
"""_HOVER_MP4 扩到全程 61 帧（悬停待机播完整动画，挣扎 49 帧不动）。"""
import ast
import json
import re

SRC = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\widget.py"
DATA = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\_hover_full.json"

src = open(SRC, encoding="utf-8").read()
grids = json.load(open(DATA, encoding="utf-8"))
n = len(grids)
assert n == 61
assert src.count("_HOVER_MP4 = [") == 1

start = src.index("_HOVER_MP4 = [")
end = src.index("\n]\n", start) + len("\n]\n")
old_n = src[start:end].count("    [")
block = ("# ---- 悬停待机帧序列 v2：完整动画全程 " + str(n) + " 帧（坐姿→翻倒蹬腿→回坐，12fps 循环）\n"
         "_HOVER_MP4 = [\n")
for g in grids:
    block += "    [\n"
    for r in g:
        block += '        "%s",\n' % r
    block += "    ],\n"
block += "]\n"
src = src[:start] + block + src[end:]
print("旧块 %d 帧 -> 新块 %d 帧" % (old_n, n))

ast.parse(src)
open(SRC, "w", encoding="utf-8", newline="\n").write(src)
print("替换完成，语法 OK")
