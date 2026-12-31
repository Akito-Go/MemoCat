# -*- coding: utf-8 -*-
"""修复左耳：把完好的右耳水平镜像移植到左耳位置，橘色填充改绘黑色。
移植规则：只移植耳朵本体像素（描边+填充），保留当地的脸/色块背景。"""
from PIL import Image

SRC = 'src/memocat/assets/head_calico.png'
img = Image.open(SRC).convert('RGBA')
w, h = img.size
px = img.load()

# 右耳足迹（放大后）：x274-410, y0-75；左耳对称足迹：x39-175
RX0, RX1, RY1 = 274, 410, 75
LX0, LX1 = w - RX1, w - RX0          # 39, 175

def is_orange(r, g, b):
    return r > 140 and g > 80 and b < 135 and r > g > b

def is_dark(r, g, b):
    return r < 120 and g < 110 and b < 110

# 1) 擦除旧左耳区（保留奶油色脸：脸在耳朵下方内侧）
for y in range(0, RY1):
    for x in range(LX0, LX1 + 1):
        c = px[x, y]
        r, g, b, a = c
        if a == 0:
            continue
        cream = r > 200 and g > 195 and b > 170
        if not cream:
            px[x, y] = (0, 0, 0, 0)

# 2) 镜像右耳并改色移植
BLACK = (22, 25, 24)
for y in range(0, RY1):
    for x in range(LX0, LX1 + 1):
        src_x = w - 1 - x               # 右耳对应像素（水平镜像）
        c = px[src_x, y]
        r, g, b, a = c
        if a < 200:
            continue
        if is_orange(r, g, b):
            px[x, y] = BLACK + (a,)     # 橘填充 -> 黑填充
        elif is_dark(r, g, b):
            px[x, y] = (r, g, b, a)     # 描边原样移植
        # 奶油色/其他 -> 不动（保留当地背景）

img.save(SRC)
print('saved')

# 3) 预览
crop = img.crop((10, 0, 440, 110))
crop = crop.resize((crop.width * 2, crop.height * 3), Image.NEAREST)
bg = Image.new('RGB', crop.size, (200, 200, 205))
bg.paste(crop, (0, 0), crop)
bg.save('preview_ears_fixed.png')
print('saved preview_ears_fixed.png')
