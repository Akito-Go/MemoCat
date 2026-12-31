# -*- coding: utf-8 -*-
"""黑团子猫头生成器 v5：按用户参考图绘制——
深色圆团子脑袋 + 两个奶油色大椭圆眼 + 大黑瞳，无嘴无鼻，静止单帧。
输出: src/memocat/art/cute_head.py + 预览PNG
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src'))

WW, HH = 44, 36
CX = 21.5          # 水平对称轴

grid = [['.'] * WW for _ in range(HH)]

# ---------- 几何区域 ----------
def in_head(x, y):
    """圆团子脑袋：胖椭圆（像素中心判断）"""
    px, py = x + 0.5, y + 0.5
    return ((px - CX) / 20.0) ** 2 + ((py - 19.0) / 13.0) ** 2 <= 1.0

def _trap(x, y, tip_x, tip_y0, base_y, hw0, hw1):
    """等腰三角形（耳朵）"""
    py = y + 0.5
    if py < tip_y0 or py > base_y:
        return False
    t = (py - tip_y0) / (base_y - tip_y0)
    hw = hw0 + t * (hw1 - hw0)
    return abs((x + 0.5) - tip_x) <= hw

def in_earL(x, y):
    return _trap(x, y, 10.5, 1.5, 8.5, 1.5, 3.5)

def in_earR(x, y):
    return _trap(x, y, 32.5, 1.5, 8.5, 1.5, 3.5)   # 43-10.5=32.5 严格镜像

def region(x, y):
    return in_head(x, y) or in_earL(x, y) or in_earR(x, y)

# ---------- 填色：整体深色团子 ----------
for y in range(HH):
    for x in range(WW):
        if region(x, y):
            grid[y][x] = 'K'

# ---------- 大眼睛（显式逐行形状） ----------
def draw_eye(x0, mirror=False):
    """10 宽 x 13 高的大椭圆眼，cols x0..x0+9，rows 13..25
    奶油底 + 大黑瞳（上环 2px / 下环 1px / 左右环 2px）+ 高光
    mirror=False: 左眼; True: 右眼（列取镜像 43-x）"""
    def put(rr, ccs, ch):
        for cc in ccs:
            grid[rr][cc if not mirror else 43 - cc] = ch
    # 眼白（奶油）
    put(13, range(x0 + 2, x0 + 8), 'W')                    # 顶行
    put(14, range(x0 + 1, x0 + 9), 'W')
    for rr in range(15, 24):
        put(rr, range(x0, x0 + 10), 'W')
    put(24, range(x0 + 1, x0 + 9), 'W')
    put(25, range(x0 + 2, x0 + 8), 'W')                    # 底行
    # 瞳孔（黑）：四周留 2px 奶油环（上 2 / 侧 2 / 下 1）
    put(15, range(x0 + 3, x0 + 7), 'K')                    # 瞳顶
    for rr in range(16, 24):
        put(rr, range(x0 + 2, x0 + 8), 'K')
    put(24, range(x0 + 3, x0 + 7), 'K')                    # 瞳底

draw_eye(10)              # 左眼 cols 10-19
draw_eye(10, mirror=True) # 右眼 cols 24-33（镜像）

# ---------- 输出 ----------
rows = [''.join(r) for r in grid]
out = ['# -*- coding: utf-8 -*-',
       '"""黑团子猫头（大头模式专用）：按用户参考图绘制——深色圆团子 +',
       '奶油色大椭圆眼 + 大黑瞳，镜像对称，正面朝屏幕，静止单帧。"""',
       '',
       '# 44 x 36 字符网格，palette 字符',
       '_CUTE_HEAD = [']
for r in rows:
    out.append('    "%s",' % r)
out.append(']')
mod = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   'src', 'memocat', 'art', 'cute_head.py')
open(mod, 'w', encoding='utf-8').write('\n'.join(out) + '\n')
print('module written:', mod)

from memocat.art.palette import PALETTE
from PIL import Image
PX = 10
img = Image.new('RGB', (WW * PX, HH * PX), (245, 235, 215))
px = img.load()
for y in range(HH):
    for x in range(WW):
        c = rows[y][x]
        if c == '.':
            continue
        v = PALETTE[c]
        col = (v.red(), v.green(), v.blue()) if hasattr(v, 'red') else tuple(v)
        for dy in range(PX):
            for dx in range(PX):
                px[x * PX + dx, y * PX + dy] = col
pv = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'preview_cute_head.png')
img.save(pv)
print('preview:', pv)
