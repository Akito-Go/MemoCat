# -*- coding: utf-8 -*-
"""替换 _SIT_MP4 为比例修正+去噪版 61 帧（v2）。"""
import ast
import re

SRC = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\widget.py"
GRIDS = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\_idle_grids.json"

src = open(SRC, encoding="utf-8").read()
grids = ast.literal_eval(open(GRIDS, encoding="utf-8").read())
n = len(grids)
assert n == 61

# 重复定义检查（铁律）
assert src.count("_SIT_MP4 = [") == 1, "存在 %d 处 _SIT_MP4 定义" % src.count("_SIT_MP4 = [")

# 替换 _SIT_MP4 列表块
start = src.index("_SIT_MP4 = [")
end = src.index("\n]\n", start) + len("\n]\n")
old_n = src[start:end].count("    [")
block = ("# ---- 安静坐帧序列 v2：idle MP4 12fps 全程采样 %d 帧，\n"
         "#      比例修正（源 0.867 映射 42x49 居中，不再拉宽）+ 孤立杂点清理\n"
         "_SIT_MP4 = [\n" % n)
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
