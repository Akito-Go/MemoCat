# -*- coding: utf-8 -*-
"""调试：可视化眼白检测的亮色点分布"""
import os
import sys
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
sys.path.insert(0, 'src')
from PyQt5.QtWidgets import QApplication
app = QApplication([])
from PyQt5.QtGui import QPixmap
from PIL import Image
from collections import Counter

img = QPixmap('src/memocat/assets/head_calico.png').toImage()
w, h = img.width(), img.height()
pil = Image.new('RGB', (w, h), (0, 0, 0))
px = pil.load()
pts = []
for y in range(int(h * 0.25), int(h * 0.72), 2):
    for x in range(int(w * 0.15), int(w * 0.85), 2):
        c = img.pixelColor(x, y)
        r, g, b, a = c.red(), c.green(), c.blue(), c.alpha()
        if a > 200 and r > 228 and g > 215 and b > 175:
            pts.append((x, y))
            px[x, y] = (255, 0, 0)
print('total bright pts:', len(pts))
ys = Counter(y for x, y in pts)
items = sorted(ys.items())
print('rows:', items[:6], '...', items[-6:])
xs = Counter(x for x, y in pts)
items = sorted(xs.items())
print('cols:', items[:6], '...', items[-6:])
pil = pil.resize((w * 2, h * 2), Image.NEAREST)
pil.save('preview_detect_pts.png')
print('saved preview_detect_pts.png')
