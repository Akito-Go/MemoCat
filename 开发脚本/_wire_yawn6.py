# -*- coding: utf-8 -*-
"""替换 _YAWN_FRAMES 为绿幕版 61 帧（绿判定透明 + 众数量化 + 白倾向）。"""
import ast
import re

SRC = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\widget.py"
GRIDS = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\_yawn_grids.json"

src = open(SRC, encoding="utf-8").read()
grids = ast.literal_eval(open(GRIDS, encoding="utf-8").read())
n = len(grids)
assert n == 61
cnt = src.count("_YAWN_FRAMES = [")
assert cnt == 1, "存在 %d 处 _YAWN_FRAMES 定义" % cnt

start = src.index("_YAWN_FRAMES = [")
end = src.index("\n]\n", start) + len("\n]\n")
block = ("# ---- 伸懒腰帧序列 v6 终版：绿幕 MP4（5.04s/24fps）12fps 全程采样 " + str(n) + " 帧\n"
         "#      绿判定（g>90 且 g>r+40 且 g>b+40）直接透明，无背景残留/白边/灰点；\n"
         "#      联合 bbox + 源比例映射 + 众数量化 + 白倾向（lum>=218&sat<=20 -> W）\n"
         "_YAWN_FRAMES = [\n")
for g in grids:
    block += "    [\n"
    for r in g:
        block += '        "%s",\n' % r
    block += "    ],\n"
block += "]\n"
src = src[:start] + block + src[end:]

ast.parse(src)
open(SRC, "w", encoding="utf-8", newline="\n").write(src)
print("绿幕版 _YAWN_FRAMES 接入完成（%d 帧），语法 OK" % n)
