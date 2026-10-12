# -*- coding: utf-8 -*-
"""替换 _SIT_MP4 为 v6（两段式：背景块整块丢弃 + 内容块白倾向投票）。"""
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
block = ("# ---- 安静坐帧序列 v6 终版：idle MP4 12fps 全程采样 " + str(n) + " 帧\n"
         "#      两段式判定：背景块（背景像素占 85%+，含渐变/光晕）整块丢弃；\n"
         "#      内容块跳过真背景像素后众数投票 + 白倾向（lum>=218&sat<=20 -> W）\n"
         "#      联合全帧 bbox + 源比例映射，无白边、白脸纯白、五官尾巴完整\n"
         "_SIT_MP4 = [\n")
for g in grids:
    block += "    [\n"
    for r in g:
        block += '        "%s",\n' % r
    block += "    ],\n"
block += "]\n"
src = src[:start] + block + src[end:]

ast.parse(src)
open(SRC, "w", encoding="utf-8", newline="\n").write(src)
print("v6 接入完成（%d 帧），语法 OK" % n)
