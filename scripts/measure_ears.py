# -*- coding: utf-8 -*-
"""测绘猫头贴图的耳朵位置：逐行输出顶部区域的不透明区段"""
import sys
sys.path.insert(0, 'src')
from PyQt5.QtWidgets import QApplication
app = QApplication([])
from PyQt5.QtGui import QPixmap
from PIL import Image

img = QPixmap('src/memocat/assets/head_calico.png').toImage()
w, h = img.width(), img.height()
pil = Image.new('RGB', (w, h), (255, 0, 255))
px = pil.load()
for y in range(h):
    for x in range(w):
        c = img.pixelColor(x, y)
        if c.alpha() > 60:
            px[x, y] = (c.red(), c.green(), c.blue())
pil.save('_asset_dump.png')
print('dumped', w, 'x', h)

# 顶部区域逐行不透明区段
def runs(y):
    out = []
    inrun = False
    for x in range(w):
        op = px[x, y] != (255, 0, 255)
        if op and not inrun:
            start = x; inrun = True
        elif not op and inrun:
            out.append((start, x - 1)); inrun = False
    if inrun:
        out.append((start, w - 1))
    return out

for y in range(0, int(h * 0.30), 10):
    print(y, runs(y))
