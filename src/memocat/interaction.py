"""猫头互动。进度为 0～1，绘制坐标以猫头中心为原点。"""
from math import cos, sin, pi

from PyQt5.QtCore import Qt, QPointF, QRectF
from PyQt5.QtGui import QColor, QPainter, QPainterPath, QPen


DURATION = {"pet": 0.84, "eat": 1.85, "yarn": 2.35,
            "added": .62, "done": 1.1, "urgent": 1.2, "clear": 1.45}
LINES = {
    "added": ("记好啦～", "交给我吧！"),
    "done": ("又搞定一件啦！", "干得漂亮～", "辛苦啦！"),
    "urgent": ("要紧的事搞定啦！", "这下安心啦～"),
    "clear": ("全部完成啦！", "待办清空啦～"),
    "pet": ("喵～", "摸摸我～", "好舒服呀", "今天也辛苦啦", "陪你工作喵",
            "我在这里呀", "再摸一下嘛", "小猫陪你看备忘录~"),
    "eat": ("开饭啦！", "好香呀～", "啊呜～", "谢谢投喂！"),
    "yarn": ("陪我玩呀～", "毛线球！", "抓到啦！", "再来一次！", "喵呜～"),
}


def ease(t, start, end):
    u = min(1., max(0., (t - start) / (end - start)))
    return u * u * (3 - 2 * u)


def roll(t):
    # 球从左向右滚，再沿原路回来。
    return -32 * cos(2 * pi * ease(t, .04, .78))


def pose(kind, t):
    """返回下沉距离、侧倾角度和闭眼程度。"""
    if kind == "added":
        return 2.6 * (ease(t, 0, .35) - ease(t, .35, 1)), 0, 0
    if kind in ("done", "urgent", "clear"):
        lift = {"done": 2, "urgent": 4, "clear": 5}[kind]
        return (-lift * sin(pi * ease(t, .1, .75)) + 1.5 * sin(pi * ease(t, .75, 1)),
                0, ease(t, .04, .24) - ease(t, .62, .94))
    if kind == "pet":
        press = ease(t, 0, .23) - ease(t, .4, .72)
        rebound = ease(t, .46, .72) - ease(t, .72, 1)
        return 3 * press - rebound, 0, ease(t, .08, .26) - ease(t, .57, .85)
    if kind == "eat":
        bite = sin(2 * pi * min(1., max(0., (t - .25) / .5))) ** 2
        return 3 * bite, 0, ease(t, .28, .38) - ease(t, .76, .9)
    follow = ease(t, 0, .16) - ease(t, .78, 1)
    return 0, roll(t) * .20 * follow, 0


def heart(p, t):
    p.translate(-35 + 2 * sin(t * pi), -3 - 25 * t)
    size = ease(t, .12, .42) * (1 - ease(t, .78, 1))
    if not size:
        return
    p.scale(size, size)
    p.rotate(-14)
    path = QPainterPath(QPointF(0, 7))
    path.cubicTo(-16, -3, -5, -11, 0, -5)
    path.cubicTo(5, -11, 16, -3, 0, 7)
    p.setPen(QPen(QColor("#B83F5D"), 1.2))
    p.setBrush(QColor("#FF8EAA"))
    p.drawPath(path)
    p.setPen(Qt.NoPen)
    p.setBrush(Qt.white)
    p.drawEllipse(QPointF(-4, -3.7), 1.4, 1)


def fish(p, t):
    # 两次点头分两口吃完，最后留下几粒向外散落的碎屑。
    for start in (.38, .63):
        u = (t - start) / .2
        if 0 < u < 1:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#E58428"))
            for side in (-1, 1):
                p.drawEllipse(QPointF(side * (6 + 10 * u), 23 - 6 * u + 17 * u * u),
                              1.7 * (1 - u), 1.7 * (1 - u))
    size = ease(t, 0, .12) - .38 * ease(t, .36, .46) - .62 * ease(t, .6, .72)
    if size <= 0:
        if t > .7:
            heart(p, (t - .7) / .3)
        return
    approach = ease(t, .02, .34)
    p.translate(10 * (1 - approach), 44 - 17 * approach)
    p.rotate(8 + 14 * sin(4 * pi * t) * (1 - approach))
    p.scale(size, size)
    p.setPen(QPen(QColor("#713421"), 1.25, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(QColor("#FF9346"))
    tail = QPainterPath(QPointF(6, 0))
    tail.lineTo(14, -6)
    tail.quadTo(12, 0, 14, 6)
    tail.closeSubpath()
    p.drawPath(tail)
    p.setBrush(QColor("#FFB454"))
    p.drawEllipse(QRectF(-11, -6, 20, 12))
    p.setPen(QPen(QColor("#FFF3C7"), 2))
    for x in (-2, 3):
        p.drawArc(QRectF(x - 3, -5, 5, 10), -65 * 16, 130 * 16)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#482318"))
    p.drawEllipse(QPointF(-6.5, -1), 1.4, 1.4)


def yarn(p, t):
    radius = 10
    x = roll(t)
    u = min(1., max(0., (t - .78) / .18))
    jump = 4 * u * (1 - u)
    p.setOpacity(ease(t, 0, .09) - ease(t, .91, 1))
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(104, 54, 24, 55))
    p.drawEllipse(QPointF(x, 49), 11 - 4 * jump, 2)
    p.setPen(QPen(QColor("#B43F61"), 1.6, Qt.SolidLine, Qt.RoundCap))
    thread = QPainterPath(QPointF(x, 47 - 9 * jump))
    thread.cubicTo(x + 6, 53, x + 14, 42, x + 21, 48)
    p.drawPath(thread)
    p.translate(x, 39 - 10 * jump)
    p.rotate((x + 32) / radius * 180 / pi)
    p.setBrush(QColor("#FF97AE"))
    p.drawEllipse(QPointF(), radius, radius)
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor("#BD4165"), 1.2))
    for offset in (-5, 0, 5):
        strand = QPainterPath(QPointF(-8, offset))
        strand.quadTo(0, offset - 6, 8, offset)
        p.drawPath(strand)
    p.drawLine(-4, 4, 1, 9)
    p.drawLine(1, 3, 6, 7)


def stars(p, t, count):
    p.setPen(QPen(QColor("#B4681E"), .9, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(QColor("#FFDA60"))
    for i in range(count):
        u = (t - .055 * i) / .72
        if not 0 < u < 1:
            continue
        p.save()
        p.translate((-1 if i % 2 == 0 else 1) * (30 + 14 * u - i), 6 * i - 24 * u)
        scale = sin(pi * u) * (1 if i < 2 else .72)
        p.scale(scale, scale)
        p.rotate(35 * u)
        star = QPainterPath(QPointF(0, -7))
        for x, y in ((6, 0), (0, 7), (-6, 0), (0, -7)):
            star.quadTo(0, 0, x, y)
        p.drawPath(star)
        p.restore()


def draw_prop(p, kind, t, center):
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    p.translate(center)
    if kind in ("done", "urgent", "clear"):
        stars(p, t, {"done": 2, "urgent": 3, "clear": 5}[kind])
    elif kind != "added":
        {"pet": heart, "eat": fish, "yarn": yarn}[kind](p, t)
    p.restore()
