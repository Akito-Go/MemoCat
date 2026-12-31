"""绘制像素帧。"""
from .art.palette import PALETTE, CW, _PX

def draw_pixels(p, frame, ox, oy, flip=False):
    if flip:  # 水平镜像：以帧右缘为轴翻转
        p.save()
        p.translate(int(ox) + CW * _PX, int(oy))
        p.scale(-1.0, 1.0)
        ox = oy = 0
    for y, row in enumerate(frame):
        for x, ch in enumerate(row):
            c = PALETTE.get(ch)
            if c:
                p.fillRect(ox + x * _PX, oy + y * _PX, _PX, _PX, c)
    if flip:
        p.restore()
