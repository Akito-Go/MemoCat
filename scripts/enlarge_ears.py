# -*- coding: utf-8 -*-
"""耳朵放大 v2：重建底图 -> 擦除旧耳 -> 局部1.3x放大+左右羽化 -> 更新眼区"""
from PIL import Image, ImageDraw

SRC = 'src/memocat/assets/head_calico.png'
REF = 'E:/workbuddy/2026-09-08-09-46-43/generated-images/猫头-三花_成品v4.png'

# 1) 从成品v4重建干净的 449x400 底图（无内耳、有腮红）
ref = Image.open(REF).convert('RGBA')
bbox = ref.getbbox()
crop = ref.crop(bbox)
ratio = 400 / crop.height
base = crop.resize((round(crop.width * ratio), 400), Image.LANCZOS)
w, h = base.size  # 449 x 400

# 2) 画布上扩 15px
SHIFT = 15
canvas = Image.new('RGBA', (w, h + SHIFT), (0, 0, 0, 0))
canvas.paste(base, (0, SHIFT))

# 3) 先裁下两耳区域（擦除前！），再擦旧耳，再贴放大版
CROPS = [(55, 0, 160, 58, 105), (290, 0, 395, 58, 343)]  # (x0,y0,x1,y1,anchor_x)
ear_regions = [canvas.crop(c[:4]) for c in CROPS]

d = ImageDraw.Draw(canvas)
d.rectangle([50, 0, 148, 52], fill=(0, 0, 0, 0))     # 左耳区
d.rectangle([301, 0, 399, 52], fill=(0, 0, 0, 0))    # 右耳区

# 4) 局部放大 1.3x，锚点=耳根中心，左右羽化
S = 1.3

def enlarge_ear(canvas, region, crop, ax):
    x0, y0, x1, y1 = crop
    ay = 40 + SHIFT
    nw, nh = round(region.width * S), round(region.height * S)
    scaled = region.resize((nw, nh), Image.LANCZOS)
    m = Image.new('L', (nw, nh), 255)
    md = ImageDraw.Draw(m)
    F = 10
    for i in range(F):
        a = int(255 * i / F)
        md.line([(i, 0), (i, nh)], fill=a)
        md.line([(nw - 1 - i, 0), (nw - 1 - i, nh)], fill=a)
    scaled.putalpha(Image.composite(scaled.getchannel('A'),
                                    Image.new('L', (nw, nh), 0), m))
    paste_x = round(ax - (ax - x0) * S)
    paste_y = round(ay - (ay - y0) * S)
    canvas.alpha_composite(scaled, (paste_x, paste_y))

for region, crop in zip(ear_regions, CROPS):
    enlarge_ear(canvas, region, crop[:4], crop[4])

# 5) 裁透明边 + 保存
bbox2 = canvas.getbbox()
final = canvas.crop(bbox2)
final.save(SRC)
print('final size:', final.size, 'bbox:', bbox2)

# 6) 重算眨眼眼区
OLD_W, OLD_H = w, h
eyes_old = [(0.11, 0.28, 0.45, 0.79), (0.55, 0.29, 0.89, 0.80)]
fw_n, fh_n = final.size
eyes_new = []
for (x0, y0, x1, y1) in eyes_old:
    ax0, ay0 = x0 * OLD_W, y0 * OLD_H + SHIFT
    ax1, ay1 = x1 * OLD_W, y1 * OLD_H + SHIFT
    eyes_new.append((round((ax0 - bbox2[0]) / fw_n, 3),
                     round((ay0 - bbox2[1]) / fh_n, 3),
                     round((ax1 - bbox2[0]) / fw_n, 3),
                     round((ay1 - bbox2[1]) / fh_n, 3)))
print('new eye rects:', eyes_new)

# 7) 前后对比预览
after = final.resize((300, round(300 * final.height / final.width)), Image.LANCZOS)
before = base.resize((300, round(300 * h / w)), Image.LANCZOS)
H = max(before.height, after.height) + 10
cmp = Image.new('RGB', (620, H), (200, 200, 205))
cmp.paste(before, (5, 5), before)
cmp.paste(after, (315, 5), after)
cmp = cmp.resize((1240, H * 2), Image.LANCZOS)
cmp.save('preview_ears_compare.png')
print('saved preview_ears_compare.png')
