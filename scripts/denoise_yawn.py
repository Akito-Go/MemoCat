# -*- coding: utf-8 -*-
"""伸懒腰白噪点清除：陷在非白邻域里的孤立 W 像素改为主色（2 轮迭代）。"""
import ast
import re
from collections import Counter

CW, CH = 100, 106
YAWN_PY = r"D:\workbuddy产出成果\MemoCat-main\src\memocat\art\yawn.py"


def denoise(grid, rounds=2):
    for _ in range(rounds):
        g = [list(r) for r in grid]
        changed = 0
        for y in range(1, CH - 1):
            for x in range(1, CW - 1):
                c = g[y][x]
                if c != "W":
                    continue
                nb = [g[y + dy][x + dx]
                      for dy in (-1, 0, 1) for dx in (-1, 0, 1)
                      if (dy, dx) != (0, 0) and g[y + dy][x + dx] != "."]
                if nb and c not in nb:
                    main = Counter(nb).most_common(1)[0][0]
                    if main != "W":          # 只清陷在非白区域里的白点
                        g[y][x] = main
                        changed += 1
        grid = ["".join(r) for r in g]
        print("  轮 %d: 清除 %d 个白噪点" % (_ + 1, changed))
        if changed == 0:
            break
    return grid


src = open(YAWN_PY, encoding="utf-8").read()
m = re.search(r"_YAWN_FRAMES = \[([\s\S]*?)\n\]", src)
grids = eval("[" + m.group(1) + "]")
print("帧数:", len(grids))
grids = [denoise(g) for g in grids]

start = src.index("_YAWN_FRAMES = [")
end = src.index("\n]\n", start) + len("\n]\n")
block = ("# ---- 伸懒腰帧序列：绿幕重采样 + 白噪点清除（2 轮）\n_YAWN_FRAMES = [\n")
for g in grids:
    block += "    [\n"
    for r in g:
        block += '        "%s",\n' % r
    block += "    ],\n"
block += "]\n"
src = src[:start] + block + src[end:]
ast.parse(src)
open(YAWN_PY, "w", encoding="utf-8", newline="\n").write(src)
print("yawn.py 已更新")

# 渲染对比
import sys
sys.path.insert(0, r"D:\workbuddy产出成果\MemoCat-main\src")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PIL import Image
ns = {}
exec(open(r"D:\workbuddy产出成果\MemoCat-main\src\memocat\art\palette.py",
          encoding="utf-8").read(), ns)
PAL = {k: (v.red(), v.green(), v.blue()) for k, v in ns["PALETTE"].items()}
S = 3
im = Image.new("RGB", ((100 * S + 10) * 4 + 10, CH * S + 20), (110, 110, 120))
p2 = im.load()
for gi, fi in enumerate([0, 20, 40, 60]):
    g = grids[fi]
    xoff = 10 + gi * (100 * S + 10)
    for y, line in enumerate(g):
        for x, ch in enumerate(line):
            if ch in PAL:
                c = PAL[ch]
                for dy in range(S):
                    for dx in range(S):
                        p2[xoff + x * S + dx, 10 + y * S + dy] = c
im.save(r"D:\workbuddy产出成果\MemoCat-main\_yawn_denoised.png")
print("去噪后预览 -> _yawn_denoised.png")
