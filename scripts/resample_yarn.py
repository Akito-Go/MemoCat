# -*- coding: utf-8 -*-
"""毛线球绿幕重采样：全程 62 帧（12fps），猫+毛线球双主体保留，白边腐蚀。"""
import ast
import os

CW, CH = 100, 106
OUT_DIR = r"E:\workbuddy\2026-09-29-08-56-55\output"
MP4 = os.path.join(OUT_DIR, "px_yarnplay_green.mp4")
YARN_PY = r"D:\workbuddy产出成果\MemoCat-main\src\memocat\art\yarn.py"
PREVIEW = r"D:\workbuddy产出成果\MemoCat-main\_yarn_hd_preview.png"

# 复用 resample_hd 管线函数
exec(open(r"D:\workbuddy产出成果\MemoCat-main\scripts\resample_hd.py",
          encoding="utf-8").read().split('print("加载绿幕 MP4')[0])


def clean_grid_keep_big(grid, min_size=40):
    comps = components(grid)
    comps.sort(key=lambda c: -c[0])
    keep = set()
    for size, cells in comps:
        if size == comps[0][0] or size >= min_size:
            keep.update(cells)
    new = [list(r) for r in grid]
    for size, cells in comps:
        for (x, y) in cells:
            if (x, y) not in keep:
                new[y][x] = "."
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


# 1. 全帧 62 帧（12fps）
frames = load_frames(MP4, step=2)
print("抽样帧数:", len(frames))

# 2. bbox + 背景判定
bbs, bgs = bboxes_and_bg(frames)
max_w = max(b[2] - b[0] for b in bbs)
max_h = max(b[3] - b[1] for b in bbs)
win_w, win_h = max_w + 40, max_h + 40
print("窗口: %dx%d" % (win_w, win_h))

# 3. 采样 + 清理（猫+毛线球双主体）
grids = []
for f, bb, is_bg in zip(frames, bbs, bgs):
    g = sample_fixed_window(f, is_bg, bb, win_w, win_h)
    grids.append(clean_grid_keep_big(g))

# 4. 写 yarn.py（保留原头部，替换帧数组）
src = open(YARN_PY, encoding="utf-8").read()
start = src.index("_YARN_FRAMES = [")
end = src.index("\n]\n", start) + len("\n]\n")
block = ("# ---- 毛线球帧序列：px_yarnplay_green.mp4 高清重采样"
         "（100x106，猫+毛线球双主体，12fps 全程 62 帧）\n_YARN_FRAMES = [\n")
for g in grids:
    block += "    [\n"
    for r in g:
        block += '        "%s",\n' % r
    block += "    ],\n"
block += "]\n"
src = src[:start] + block + src[end:]
ast.parse(src)
open(YARN_PY, "w", encoding="utf-8", newline="\n").write(src)
print("yarn.py 已重写: %d 帧" % len(grids))

# 5. 预览（4 帧样张：1:1 + 3x）
import sys
sys.path.insert(0, r"D:\workbuddy产出成果\MemoCat-main\src")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PIL import Image
import re
src2 = open(YARN_PY, encoding="utf-8").read()
m = re.search(r"_YARN_FRAMES = \[([\s\S]*?)\n\]", src2)
grids_r = eval("[" + m.group(1) + "]")
ns = {}
exec(open(r"D:\workbuddy产出成果\MemoCat-main\src\memocat\art\palette.py",
          encoding="utf-8").read(), ns)
PAL = {k: (v.red(), v.green(), v.blue()) for k, v in ns["PALETTE"].items()}
S3 = 3
grp_w = 100 + 100 * S3 + 20
W = grp_w * 4 + 50
H = CH * S3 + 30
im = Image.new("RGB", (W, H), (247, 246, 242))
p2 = im.load()
for gi, fi in enumerate([0, 20, 40, 61]):
    g = grids_r[fi]
    xoff = 10 + gi * (grp_w + 10)
    for y, line in enumerate(g):
        for x, ch in enumerate(line):
            if ch in PAL:
                c = PAL[ch]
                p2[xoff + x, 10 + y] = c
                for dy in range(S3):
                    for dx in range(S3):
                        p2[xoff + 110 + x * S3 + dx, 10 + y * S3 + dy] = c
im.save(PREVIEW)
print("预览 ->", PREVIEW)
