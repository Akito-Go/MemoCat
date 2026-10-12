# -*- coding: utf-8 -*-
"""替换 _SIT_MP4 为 v5（背景判定收紧 + 白倾向阈值放宽，白脸纯白）。"""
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
block = ("# ---- 安静坐帧序列 v5 终版：idle MP4 12fps 全程采样 %d 帧\n"
         "#      联合全帧 bbox + 源比例映射 + 众数量化 + 白倾向（lum>=218&sat<=20 -> W）\n"
         "#      + 背景判定收紧（与背景色距离<15 才算背景，白脸像素不再被当背景丢弃）\n"
         "_SIT_MP4 = [\n" % n)
for g in grids:
    block += "    [\n"
    for r in g:
        block += '        "%s",\n' % r
    block += "    ],\n"
block += "]\n"
src = src[:start] + block + src[end:]

ast.parse(src)
open(SRC, "w", encoding="utf-8", newline="\n").write(src)
print("v5 接入完成（%d 帧），语法 OK" % n)
