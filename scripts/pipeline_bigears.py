# -*- coding: utf-8 -*-
"""大耳版三花贴图流水线：泛洪抠图 -> 裁剪缩放 -> 检测眼区 -> 预览"""
from PIL import Image, ImageDraw
from collections import deque
import statistics

REF = 'E:/workbuddy/2026-09-08-09-46-43/generated-images/猫头-大耳v2.png'
SRC = 'src/memocat/assets/head_calico.png'

img = Image.open(REF).convert('RGBA')
w, h = img.size
px = img.load()
corners = [px[0, 0], px[w - 1, 0], px[0, h - 1], px[w - 1, h - 1]]
bg = tuple(int(statistics.median([c[i] for c in corners])) for i in range(3))
print('bg color:', bg)

def close(c, tol=28):
    return abs(c[0] - bg[0]) <= tol and abs(c[1] - bg[1]) <= tol and abs(c[2] - bg[2]) <= tol

seen = [[False] * w for _ in range(h)]
q = deque()
for x in range(w):
    q.append((0, x)); q.append((h - 1, x))
for y in range(h):
    q.append((y, 0)); q.append((y, w - 1))
removed = 0
while q:
    y, x = q.popleft()
    if y < 0 or y >= h or x < 0 or x >= w or seen[y][x]:
        continue
    seen[y][x] = True
    c = px[x, y]
    if close(c):
        px[x, y] = (c[0], c[1], c[2], 0)
        removed += 1
        q.extend([(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)])
print('removed %.1f%%' % (100 * removed / (w * h)))

bbox = img.getbbox()
crop = img.crop(bbox)
ratio = 400 / crop.height
asset = crop.resize((round(crop.width * ratio), 400), Image.LANCZOS)
asset.save(SRC)
print('asset:', asset.size)

# 眼区检测：奶油眼环内的深色瞳孔（两个大黑块），眼环=瞳孔bbox外扩22%
aw, ah = asset.size
apx = asset.load()
dark = set()
for y in range(int(ah * 0.25), int(ah * 0.75)):
    for x in range(int(aw * 0.12), int(aw * 0.88)):
        r, g, b, a = apx[x, y]
        if a > 200 and r < 70 and g < 70 and b < 70:
            dark.add((x, y))
comps = []
seen2 = set()
for p0 in dark:
    if p0 in seen2:
        continue
    comp = []
    stack = [p0]
    seen2.add(p0)
    while stack:
        cx, cy = stack.pop()
        comp.append((cx, cy))
        for nb in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
            if nb in dark and nb not in seen2:
                seen2.add(nb)
                stack.append(nb)
    comps.append(comp)
comps.sort(key=len, reverse=True)
eyes = []
for comp in comps[:2]:
    if len(comp) < 500:
        continue
    xs = [p[0] for p in comp]
    ys = [p[1] for p in comp]
    x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
    pw, ph = x1 - x0, y1 - y0
    mx, my = pw * 0.35, ph * 0.30   # 外扩：盖住奶油眼环
    eyes.append((max(0, (x0 - mx)) / aw, max(0, (y0 - my)) / ah,
                 min(aw, (x1 + mx)) / aw, min(ah, (y1 + my)) / ah))
eyes.sort(key=lambda e: e[0])
print('eye rects:', [(round(a, 3), round(b, 3), round(c, 3), round(d, 3)) for a, b, c, d in eyes])

# 预览：贴图 + 眼区框
vis = asset.copy()
d = ImageDraw.Draw(vis)
for (x0, y0, x1, y1) in eyes:
    d.rectangle([x0 * aw, y0 * ah, x1 * aw, y1 * ah], outline=(0, 255, 0), width=3)
bgp = Image.new('RGB', vis.size, (200, 200, 205))
bgp.paste(vis, (0, 0), vis)
bgp = bgp.resize((vis.width * 2, vis.height * 2), Image.LANCZOS)
bgp.save('preview_大耳流水线.png')
print('saved preview_大耳流水线.png')
