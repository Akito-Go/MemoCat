# -*- coding: utf-8 -*-
"""吃饭绿幕重采样：25 帧（12fps 对齐现有节奏），猫+鱼双主体保留，白边腐蚀。"""
import ast
import json
import os
from collections import Counter, deque

CW, CH = 100, 106
OUT_DIR = r"E:\workbuddy\2026-09-29-08-56-55\output"
MP4 = os.path.join(OUT_DIR, "px_fish_green.mp4")
EAT_PY = r"D:\workbuddy产出成果\MemoCat-main\src\memocat\art\eat.py"
PREVIEW = r"D:\workbuddy产出成果\MemoCat-main\_eat_hd_preview.png"

# 与 resample_hd 相同的管线函数（exec 复用头部）
exec(open(r"D:\workbuddy产出成果\MemoCat-main\scripts\resample_hd.py",
          encoding="utf-8").read().split('print("加载绿幕 MP4')[0])


def clean_grid_keep_big(grid, min_size=40):
    """连通域：保留主体 + 面积>=min_size 的域（鱼），小杂点删；贴边白腐蚀"""
    comps = components(grid)
    comps.sort(key=lambda c: -c[0])
    keep = set()
    for size, cells in comps:
        if size == comps[0][0] or size >= min_size:
            keep.update(cells)
    new = [list(r) for r in grid]
    for size, cells in comps:
        if comps[0][1][0] in cells and size == comps[0][0]:
            continue
        for (x, y) in cells:
            if (x, y) not in keep:
                new[y][x] = "."
    # 边界白腐蚀（保留域的贴边 W 清掉）
    border = set()
    for (x, y) in keep:
        if new[y][x] != "W":
            continue
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                nx, ny = x + dx, y + dy
                if not (0 <= nx < CW and 0 <= ny < CH) or (nx, ny) not in keep:
                    border.add((x, y))
    for (x, y) in border:
        new[y][x] = "."
    return ["".join(r) for r in new]


# 1. 加载 + 25 帧抽样（12fps 对齐）
frames = load_frames(MP4, step=1)
seg = frames[0:121:5]
print("抽样帧数:", len(seg))

# 2. bbox + 背景判定
bbs, bgs = bboxes_and_bg(seg)
max_w = max(b[2] - b[0] for b in bbs)
max_h = max(b[3] - b[1] for b in bbs)
win_w, win_h = max_w + 40, max_h + 40
print("窗口: %dx%d" % (win_w, win_h))

# 3. 采样 + 清理（猫+鱼双主体）
grids = []
for f, bb, is_bg in zip(seg, bbs, bgs):
    g = sample_fixed_window(f, is_bg, bb, win_w, win_h)
    grids.append(clean_grid_keep_big(g))

# 4. 写 eat.py（保留原头部，替换帧数组）
src = open(EAT_PY, encoding="utf-8").read()
start = src.index("_EAT_FRAMES = [")
end = src.index("\n]\n", start) + len("\n]\n")
block = "# ---- 吃饭帧序列：px_fish_green.mp4 高清重采样（100x106，猫+鱼双主体，12fps 25 帧）\n_EAT_FRAMES = [\n"
for g in grids:
    block += "    [\n"
    for r in g:
        block += '        "%s",\n' % r
    block += "    ],\n"
block += "]\n"
src = src[:start] + block + src[end:]
ast.parse(src)
open(EAT_PY, "w", encoding="utf-8", newline="\n").write(src)
print("eat.py 已重写: %d 帧" % len(grids))

# 5. 渲染预览（4 帧样张 1:1 + 局部 3 倍）
import sys
sys.path.insert(0, r"D:\workbuddy产出成果\MemoCat-main\src")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PIL import Image
import importlib
import memocat.store  # noqa
import memocat.art as art
importlib.reload(art)
PAL = {k: (v.red(), v.green(), v.blue()) for k, v in art.PALETTE.items()}
S3 = 3
pick = [0, 8, 16, 24]
W = 100 * 2 + 100 * S3 * 2 + 60
H = 106 * 3 + 30
im = Image.new("RGB", (W, H), (247, 246, 242))
p2 = im.load()
xoff = 10
for fi in pick:
    g = grids[fi]
    # 1:1
    for y, line in enumerate(g):
        for x, ch in enumerate(line):
            if ch in PAL:
                p2[xoff + x, 10 + y] = PAL[ch]
    # 3 倍
    for y, line in enumerate(g):
        for x, ch in enumerate(line):
            if ch in PAL:
                c = PAL[ch]
                for dy in range(S3):
                    for dx in range(S3):
                        p2[xoff + 110 + x * S3 + dx, 10 + y * S3 + dy] = c
    xoff += 240
im.save(PREVIEW)
print("预览 ->", PREVIEW)
