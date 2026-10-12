# -*- coding: utf-8 -*-
"""v8：剥除轮廓外白带。

规则（迭代直到稳定，最多 10 轮）：
- W/G 像素，若八邻中存在 '.'（贴背景）且不存在 K/O/D 深色邻居（无描边保护）
  -> 清为 '.'
- 白胸/白脸：被 K 描边包围（有深色邻居）-> 保留
- 胡须：贴背景无深邻 -> 一并清除（当前帧里的"胡须"实为白带伪影）
从 widget.py 读当前 _SIT_MP4，剥除后写回。
"""
import ast
import re

SRC = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\widget.py"
CW, CH = 50, 53

src = open(SRC, encoding="utf-8").read()
frames = ast.literal_eval(re.search(r"(_SIT_MP4 = \[\n.*?\n\]\n)", src, re.S)
                          .group(1).split("=", 1)[1].strip())
assert len(frames) == 61

DEEP = set("KOD")          # 深色描边（提供"保护"）
TARGET = set("WG")         # 待剥除的浅色

def peel(grid):
    g = [list(r) for r in grid]
    total = 0
    for _round in range(10):
        removed = 0
        marks = []
        for y in range(CH):
            for x in range(CW):
                if g[y][x] not in TARGET:
                    continue
                nb = []
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        if dx == 0 and dy == 0:
                            continue
                        nx, ny = x + dx, y + dy
                        nb.append(g[ny][nx] if 0 <= nx < CW and 0 <= ny < CH else '.')
                if '.' in nb and not any(c in DEEP for c in nb):
                    marks.append((x, y))
        for (x, y) in marks:
            g[y][x] = '.'
            removed += 1
        total += removed
        if removed == 0:
            break
    return [''.join(r) for r in g], total

new_frames = []
grand = 0
for fi, grid in enumerate(frames):
    g, removed = peel(grid)
    grand += removed
    new_frames.append(g)
    if fi < 5 or removed > 30:
        print("帧 %02d: 剥除 %d 格" % (fi, removed))
print("共剥除轮廓外白带:", grand, "格")

start = src.index("_SIT_MP4 = [")
end = src.index("\n]\n", start) + len("\n]\n")
block = ("# ---- 安静坐帧序列 v8 终版：idle MP4 12fps 全程采样 " + str(len(new_frames)) + " 帧\n"
         "#      v6 两段式采样 + 剥除轮廓外白带（贴背景且无深色描边邻居的 W/G\n"
         "#      迭代清为透明；白胸/白脸有描边保护不受影响）\n"
         "_SIT_MP4 = [\n")
for g in new_frames:
    block += "    [\n"
    for r in g:
        block += '        "%s",\n' % r
    block += "    ],\n"
block += "]\n"
src = src[:start] + block + src[end:]

ast.parse(src)
open(SRC, "w", encoding="utf-8", newline="\n").write(src)
print("v8 写回完成，语法 OK")
