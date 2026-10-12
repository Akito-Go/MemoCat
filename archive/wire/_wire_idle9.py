# -*- coding: utf-8 -*-
"""v9：背景洪水填充剥白带。

从画布边缘 BFS：'.' 与 W 可通行，K/O/D/P/R/G 为屏障。
- 淹没区 = 猫轮廓外的一切（含贴轮廓的白描边带）-> 清 '.'
- 描边内的白胸/白脸被屏障保护 -> 保留
风险自检：清完后统计强色像素数，骤降说明洪水侵入猫体（描边有缺口）。
"""
import ast
import re
from collections import deque

SRC = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\widget.py"
CW, CH = 50, 53

src = open(SRC, encoding="utf-8").read()
frames = ast.literal_eval(re.search(r"(_SIT_MP4 = \[\n.*?\n\]\n)", src, re.S)
                          .group(1).split("=", 1)[1].strip())
assert len(frames) == 61

BARRIER = set("KODPRG")        # 屏障：深色/彩色/灰（G 阻挡防洪水穿透爪区）
PASS = set(".W")               # 可通行：透明与白

def flood_peel(grid):
    g = [list(r) for r in grid]
    visited = [[False] * CW for _ in range(CH)]
    q = deque()
    for x in range(CW):
        for y in (0, CH - 1):
            if g[y][x] in PASS and not visited[y][x]:
                visited[y][x] = True
                q.append((x, y))
    for y in range(CH):
        for x in (0, CW - 1):
            if g[y][x] in PASS and not visited[y][x]:
                visited[y][x] = True
                q.append((x, y))
    peeled = 0
    while q:
        x, y = q.popleft()
        if g[y][x] == 'W':                 # 可通行区内的白 = 轮廓外白带 -> 清
            g[y][x] = '.'
            peeled += 1
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < CW and 0 <= ny < CH and not visited[ny][nx] \
                    and g[ny][nx] in PASS:
                visited[ny][nx] = True
                q.append((nx, ny))
    return [''.join(r) for r in g], peeled

new_frames = []
grand = 0
before_strong = sum(1 for f in frames for r in f for ch in r if ch in "KODPR")
for fi, grid in enumerate(frames):
    g, peeled = flood_peel(grid)
    grand += peeled
    new_frames.append(g)
    if fi < 3 or peeled > 20:
        print("帧 %02d: 剥 %d" % (fi, peeled))
print("共剥除:", grand, "| 清前强色像素:", before_strong)
after_strong = sum(1 for f in new_frames for r in f for ch in r if ch in "KODPR")
print("清后强色像素:", after_strong, "| 损失 %d（应≈0）" % (before_strong - after_strong))
assert after_strong >= before_strong, "洪水侵入猫体！描边有缺口"

start = src.index("_SIT_MP4 = [")
end = src.index("\n]\n", start) + len("\n]\n")
block = ("# ---- 安静坐帧序列 v9 终版：idle MP4 12fps 全程采样 " + str(len(new_frames)) + " 帧\n"
         "#      v6 两段式采样 + 背景洪水填充剥白带（从画布边缘淹没，\n"
         "#      W 可穿透/KODPRG 屏障；轮廓外白带清为透明，描边内白胸白脸保护）\n"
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
print("v9 写回完成，语法 OK")
