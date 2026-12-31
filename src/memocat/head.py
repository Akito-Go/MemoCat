"""三花猫共用的无眼底图与表情。坐标按设计稿的 360 × 343 猫头。"""
from functools import lru_cache

from PyQt5.QtCore import Qt, QPointF
from PyQt5.QtGui import (QColor, QImage, QPainter, QPainterPath, QPen,
                         QPixmap, QRadialGradient)
from PyQt5.QtSvg import QSvgRenderer


# 确认稿按单只猫的 360 × 343 画布描边。耳根、颊部最宽处和下巴是固定锚点。
_LEFT = """M31 114 C21 79 21 30 39 8 Q43 3 49 5
 C72 10 98 28 120 47 Q149 39 179.5 39"""
_RIGHT = """Q210 39 239 47 C261 28 287 10 310 5
 Q316 3 320 8 C338 30 338 79 328 114"""
_OUTLINE = _LEFT + _RIGHT + """
 C347 149 355 178 355 208 C355 290 303 338.5 179.5 338.5
 C56 338.5 4.5 290 4.5 208 C4.5 177 12 149 31 114Z"""
_FACE = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 360 343">
<defs>
 <radialGradient id="blush"><stop stop-color="#ffb5c4" stop-opacity=".72"/>
 <stop offset="1" stop-color="#ffb5c4" stop-opacity="0"/></radialGradient>
 <linearGradient id="ginger" x1="0" y1="0" x2="1" y2="1">
 <stop stop-color="#e78430"/><stop offset="1" stop-color="#fa9731"/></linearGradient>
</defs>
<path fill="#ffefe1" d="{_OUTLINE}"/>
<path fill="#1d1c1c" d="{_LEFT} C178 85 156 127 114 130
 C66 133 52 139 14 163 Q20 136 31 114"/>
<path fill="url(#ginger)" d="M179.5 39 {_RIGHT} Q341 137 345 161
 C309 141 289 132 245 130 C203 127 181 85 179 39"/>
<ellipse fill="url(#blush)" cx="60" cy="262" rx="46" ry="42"/>
<ellipse fill="url(#blush)" cx="299" cy="262" rx="46" ry="42"/>
<g stroke="#502c17" stroke-linejoin="round">
 <path fill="none" stroke-width="9" d="{_OUTLINE}"/>
 <path fill="#eaa9bf" stroke-width="6" d="M57 87 Q50 59 56 40 Q60 31 85 59
 Q90 65 83 68 Q71 76 62 89 Q59 93 57 87Z M302 87 Q309 59 303 40 Q299 31 274 59
 Q269 65 276 68 Q288 76 297 89 Q300 93 302 87Z"/>
</g></svg>"""


@lru_cache(maxsize=1)
def _face():
    image = QImage(1080, 1029, QImage.Format_ARGB32_Premultiplied)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    QSvgRenderer(_FACE.encode()).render(painter)
    painter.end()
    return image


def _eye(p, closed, happy):
    # 前半程由椭圆收成杏仁形，后半程两条眼睑汇合为同一条弧。
    half = min(1., closed * 2)
    shut = max(0., closed * 2 - 1)
    radius = 59.5 - (14 if happy else 12.5) * shut
    corner = 10 * half + (15 if happy else 7) * shut
    bend = (-36 if happy else 21) * shut
    top = corner + bend - (79 - 64 * half) * (1 - shut)
    bottom = corner + bend + (79 - 43 * half) * (1 - shut)
    # 四分之一椭圆的控制点逐渐收向眼角。
    dx = radius * (.552 - .03 * half + .06 * shut)
    side = 44 * (1 - half)
    path = QPainterPath(QPointF(-radius, corner))
    path.cubicTo(-radius, corner - side, -dx, top, 0, top)
    path.cubicTo(dx, top, radius, corner - side, radius, corner)
    ink = QColor("#4c2916")
    if closed == 1:
        p.setPen(QPen(ink, 11.5, Qt.SolidLine, Qt.RoundCap))
        p.drawPath(path)
        return
    path.cubicTo(radius, corner + side, dx, bottom, 0, bottom)
    path.cubicTo(-dx, bottom, -radius, corner + side, -radius, corner)
    path.closeSubpath()
    p.save()
    p.setClipPath(path)
    p.fillPath(path, QColor("#ffe7bc"))
    p.setPen(Qt.NoPen)
    pupil = QRadialGradient(0, 62 - 17 * half, 110)
    pupil.setColorAt(0, QColor("#97682e"))
    pupil.setColorAt(.27, QColor("#30271e"))
    pupil.setColorAt(.68, QColor("#181719"))
    pupil.setColorAt(1, QColor("#101013"))
    p.setBrush(pupil)
    p.drawEllipse(QPointF(0, 2), 40, 58)
    p.setBrush(Qt.white)
    y = top + (46 - 33 * half) * (1 - shut)
    for x, offset, size in ((-16, 0, 8.5), (2, 4, 3.4)):
        r = size * (1 - .2 * half) * (1 - shut)
        p.drawEllipse(QPointF(x, y + offset), r, r)
    p.restore()
    p.setPen(QPen(ink, 5.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.drawPath(path)


def head_image(closed=0., happy=False):
    image = QImage(_face())
    painter = QPainter(image)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.scale(3, 3)
    for x in (100, 257):
        painter.save()
        painter.translate(x, 189)
        _eye(painter, closed, happy)
        painter.restore()
    painter.end()
    return image


def expression(fraction, happy, width):
    # 33 ms 一帧，150 ms 合眼。峰值附近留出完整的闭眼帧。
    step = round(fraction * 10) if fraction < .88 else 10
    return _frame(step, happy and step > 5, width)


@lru_cache(maxsize=32)
def _frame(step, happy, width):
    image = head_image(step / 10, happy)
    return QPixmap.fromImage(image.scaledToWidth(width, Qt.SmoothTransformation))


def open_head(width=360):
    return _frame(0, False, width)
