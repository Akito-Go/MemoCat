# -*- coding: utf-8 -*-
"""idle 帧连通域清理：只保留与猫主体连通的像素，猫周围的散白块清成背景。

从 widget.py 读当前 _SIT_MP4（v6），逐帧 8 连通标记：
- 保留最大连通域（猫主体，白胸经描边与主体相连）
- 保留与主体距离 <=1 格的小域（防尾巴尖断裂误删）
- 其余（猫周围散白块）清 '.'
结果写回 widget.py 的 _SIT_MP4。
"""
import ast
import re
from collections import deque

SRC = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\widget.py"
CW, CH = 50, 53

src = open(SRC, encoding="utf-8").read()
m = re.search(r"(_SIT_MP4 = \[\n.*?\n\]\n)", src, re.S)
assert m
frames = ast.literal_eval(m.group(1).split("=", 1)[1].strip())
assert len(frames) == 61, len(frames)
assert src.count("_SIT_MP4 = [") == 1

def components(grid):
    """8 连通域标记，返回 [(size, set_of_cells, char_dominant), ...] 与域 id 矩阵"""
    lab = [[-1] * CW for _ in range(CH)]
    comps = []
    for sy in range(CH):
        for sx in range(CW):
            if grid[sy][sx] == '.' or lab[sy][sx] >= 0:
                continue
            cid = len(comps)
            q = deque([(sx, sy)])
            lab[sy][sx] = cid
            cells = []
            chars = {}
            while q:
                x, y = q.popleft()
                cells.append((x, y))
                ch = grid[y][x]
                chars[ch] = chars.get(ch, 0) + 1
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < CW and 0 <= ny < CH and lab[ny][nx] < 0 \
                                and grid[ny][nx] != '.':
                            lab[ny][nx] = cid
                            q.append((nx, ny))
            comps.append((len(cells), cells, chars))
    return comps, lab

def near_main(cells, main_cells_set):
    """域内任一格子与主体域距离 <=1（膨胀邻接）"""
    for (x, y) in cells:
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if (x + dx, y + dy) in main_cells_set:
                    return True
    return False

new_frames = []
total_removed = 0
for fi, grid in enumerate(frames):
    comps, lab = components(grid)
    if not comps:
        new_frames.append(grid)
        continue
    comps.sort(key=lambda c: -c[0])
    main_size, main_cells, main_chars = comps[0]
    main_set = set(main_cells)
    keep = {0}
    for ci, (size, cells, chars) in enumerate(comps[1:], start=1):
        if near_main(cells, main_set):
            keep.add(ci)                    # 距离<=1 的小域保留（防尾尖断裂）
    removed = 0
    new = [list(r) for r in grid]
    for ci, (size, cells, chars) in enumerate(comps):
        if ci not in keep:
            for (x, y) in cells:
                new[y][x] = '.'
                removed += 1
    total_removed += removed
    new_frames.append([''.join(r) for r in new])
    if removed:
        print("帧 %02d: 清除 %d 格（%d 个域，主体 %d 格）" % (fi, removed, len(comps), main_size))

print("共清除孤立白边像素:", total_removed)

# 写回
start = src.index("_SIT_MP4 = [")
end = src.index("\n]\n", start) + len("\n]\n")
block = "# ---- 安静坐帧序列 v7 终版：idle MP4 12fps 全程采样 " + str(len(new_frames)) + " 帧\n"
block += "#      v6 两段式采样 + 连通域清理（只保留与猫主体连通的像素，\n"
block += "#      猫周围散白块/背景残留全部清为透明）\n"
block += "_SIT_MP4 = [\n"
for g in new_frames:
    block += "    [\n"
    for r in g:
        block += '        "%s",\n' % r
    block += "    ],\n"
block += "]\n"
src = src[:start] + block + src[end:]

ast.parse(src)
open(SRC, "w", encoding="utf-8", newline="\n").write(src)
print("v7 写回完成，语法 OK")
