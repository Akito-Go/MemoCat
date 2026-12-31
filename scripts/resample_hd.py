# -*- coding: utf-8 -*-
"""分辨率翻倍：6 部绿幕 MP4 重采样到 100x106 网格。

采样管线（继承全部教训）：
- 自适应背景：每帧四角中值 + 距离<130 或绿判定
- 全像素 bbox（尾尖不漏）→ 固定窗口跟随猫中心（大小一致+位置对齐）
- 众数量化到调色板 + 白倾向
- 连通域只留猫主体（白边/杂点剔除）
- 主体边界白边腐蚀一轮（贴边白毛残留清除）

输出：8 组帧集 JSON（sit61/yawn61/lick61/nap61/struggle49/hover61/strollL9/strollR9）
"""
import json
import os
from collections import Counter, deque

import imageio_ffmpeg
from PIL import Image

OUT_DIR = r"E:\workbuddy\2026-09-29-08-56-55\output"
OUT_JSON = r"D:\workbuddy产出成果\MemoCat-main\_resample_frames.json"

CW, CH = 100, 106
_ns = {}
exec(open(r"D:\workbuddy产出成果\MemoCat-main\src\memocat\art\palette.py",
          encoding="utf-8").read(), _ns)
_PAL = _ns["PALETTE"]
PALETTE = {k: (v.red(), v.green(), v.blue()) for k, v in _PAL.items()}


def nearest(c):
    r, g, b = c
    lum = (r + g + b) / 3
    sat = max(r, g, b) - min(r, g, b)
    if lum >= 218 and sat <= 20:
        return "W"
    best, bd = None, 1e9
    for k2, pc in PALETTE.items():
        d2 = sum((a - b) ** 2 for a, b in zip(c, pc))
        if d2 < bd:
            bd, best = d2, k2
    return best


def load_frames(path, step=2):
    gen = imageio_ffmpeg.read_frames(path)
    next(gen)
    frames, k = [], 0
    for data in gen:
        if k % step == 0:
            frames.append(Image.frombytes("RGB", (1440, 1440), data))
        k += 1
    gen.close()
    return frames


def bboxes_and_bg(frames):
    bbs, bgs = [], []
    for f in frames:
        px = f.load()
        corners = [px[8, 8], px[f.size[0] - 8, 8],
                   px[8, f.size[1] - 8], px[f.size[0] - 8, f.size[1] - 8]]
        bg = tuple(sorted(c[i] for c in corners)[1] for i in range(3))

        def is_bg(c, bg=bg):
            return (sum((a - b) ** 2 for a, b in zip(c, bg)) < 130 * 130
                    or (c[1] > 90 and c[1] > c[0] + 40 and c[1] > c[2] + 40))
        xs, ys = [], []
        for yy in range(0, f.size[1], 2):
            for xx in range(0, f.size[0], 2):
                if not is_bg(px[xx, yy]):
                    xs.append(xx)
                    ys.append(yy)
        bbs.append((min(xs), min(ys), max(xs), max(ys)))
        bgs.append(is_bg)
    return bbs, bgs


def sample_fixed_window(f, is_bg, bb, win_w, win_h):
    """固定窗口跟随猫中心 → CW x CH 网格"""
    bx0, by0, bx1, by1 = bb
    cx, cy = (bx0 + bx1) // 2, (by0 + by1) // 2
    x0 = cx - win_w // 2
    y0 = cy - win_h // 2
    px = f.load()
    grid = []
    for gy in range(CH):
        row = []
        for gx in range(CW):
            xx = x0 + int((gx + 0.5) * win_w / CW)
            yy = y0 + int((gy + 0.5) * win_h / CH)
            if 0 <= xx < f.size[0] and 0 <= yy < f.size[1]:
                c = px[xx, yy]
                row.append(nearest(c) if not is_bg(c) else ".")
            else:
                row.append(".")
        grid.append("".join(row))
    return grid


def components(grid):
    lab = [[-1] * CW for _ in range(CH)]
    comps = []
    for sy in range(CH):
        for sx in range(CW):
            if grid[sy][sx] == "." or lab[sy][sx] >= 0:
                continue
            cid = len(comps)
            q = deque([(sx, sy)])
            lab[sy][sx] = cid
            cells = []
            while q:
                x, y = q.popleft()
                cells.append((x, y))
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        nx, ny = x + dx, y + dy
                        if (0 <= nx < CW and 0 <= ny < CH
                                and lab[ny][nx] < 0 and grid[ny][nx] != "."):
                            lab[ny][nx] = cid
                            q.append((nx, ny))
            comps.append((len(cells), cells))
    return comps


def clean_grid(grid):
    """连通域只留猫主体 + 主体贴边白边腐蚀一轮"""
    comps = components(grid)
    comps.sort(key=lambda c: -c[0])
    keep = set(comps[0][1])
    new = [list(r) for r in grid]
    for size, cells in comps[1:]:
        for (x, y) in cells:
            new[y][x] = "."
    # 白边腐蚀：主体边界上与背景相邻的 W 像素清掉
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


def resample(path, frames_spec):
    """frames_spec: [(起始源帧, 结束源帧, 抽样步长), ...] → 各组网格列表"""
    frames = load_frames(path, step=1)
    result = []
    for (a, b, st) in frames_spec:
        seg = frames[a:b:st]
        bbs, bgs = bboxes_and_bg(seg)
        max_w = max(bb[2] - bb[0] for bb in bbs)
        max_h = max(bb[3] - bb[1] for bb in bbs)
        win_w, win_h = max_w + 50, max_h + 50
        grids = []
        for f, bb, is_bg in zip(seg, bbs, bgs):
            g = sample_fixed_window(f, is_bg, bb, win_w, win_h)
            grids.append(clean_grid(g))
        result.append(grids)
        print("  %s: %d 帧 (窗口 %dx%d)" % (os.path.basename(path), len(grids), win_w, win_h))
    return result


print("加载绿幕 MP4 并重采样到 %dx%d..." % (CW, CH))
OUT = {}

# 1. 安静坐 61 帧（全程）
g = resample(os.path.join(OUT_DIR, "px_idle_green.mp4"), [(0, 121, 2)])
OUT["sit"] = g[0]

# 2. 伸懒腰 61 帧（全程）
g = resample(os.path.join(OUT_DIR, "px_stretchyawn_green.mp4"), [(0, 121, 2)])
OUT["yawn"] = g[0]

# 3. 舔爪 61 帧（全程）
g = resample(os.path.join(OUT_DIR, "px_lickface_green.mp4"), [(0, 121, 2)])
OUT["lick"] = g[0]

# 4. 打盹 61 帧（全程）
g = resample(os.path.join(OUT_DIR, "px_nap_green.mp4"), [(0, 121, 2)])
OUT["nap"] = g[0]

# 5. 挣扎 49 帧（蹬腿段 源48-97）+ 悬停 61 帧（全程）
g = resample(os.path.join(OUT_DIR, "px_struggle_green.mp4"),
             [(48, 97, 1), (0, 121, 2)])
OUT["struggle"] = g[0]
OUT["hover"] = g[1]

# 6. 闲逛 9+9（行走段 源24-42 抽 9 帧；向右=镜像）
g = resample(os.path.join(OUT_DIR, "px_stroll_green.mp4"), [(24, 43, 2)])
left = g[0][:9]
right = [[row[::-1] for row in gr] for gr in left]
OUT["strollL"] = left
OUT["strollR"] = right

json.dump(OUT, open(OUT_JSON, "w"))
print("\n全部重采样完成 ->", OUT_JSON)
for k, v in OUT.items():
    print("  %s: %d 帧" % (k, len(v)))
