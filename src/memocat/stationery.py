"""三花猫手账的静态插画和图标。坐标以各自的 SVG viewBox 为准。"""
from functools import lru_cache

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QIcon, QPainter, QPixmap
from PyQt5.QtSvg import QSvgRenderer
from PyQt5.QtWidgets import QLabel, QVBoxLayout, QWidget

from .config import asset_path


PAW = """
<g stroke="none" fill="{color}">
<ellipse cx="4" cy="10" rx="2.4" ry="3.1" transform="rotate(-25 4 10)"/>
<ellipse cx="9" cy="5.6" rx="2.4" ry="3.2"/>
<ellipse cx="15.5" cy="5.6" rx="2.4" ry="3.2"/>
<ellipse cx="20.4" cy="10" rx="2.4" ry="3.1" transform="rotate(25 20 10)"/>
<path d="M5 18 C5 15 9 10 12 10 S20 15 19 19 Q18 22 12 21 Q5 23 5 18"/>
</g>"""

ICONS = {
    "paw": PAW,
    "folder": '<path d="M2 19V5Q2 3 4 3H9L12 6H20Q22 6 22 8V19Q22 21 20 21H4Q2 21 2 19M2 10H22"/>',
    "edit": '<path d="M3 21L4 16L17 3Q19 1 21 3T21 7L8 20Z M14 6L18 10"/>',
    "delete": '<path d="M2 6H22M9 6V3H15V6M5 6L6 21H18L19 6M10 10V17M14 10V17"/>',
    "check": '<path stroke-width="2.6" d="M5 12L10 17L19 7"/>',
    "done": '<circle cx="12" cy="12" r="10"/><path d="M7 12L11 16L17 9"/>',
    "undo": '<circle fill="#749153" stroke="none" cx="12" cy="12" r="11"/><path stroke="white" d="M7 12L11 16L17 9"/>',
    "pin": '<path transform="rotate(15 12 12)" d="M12 15V22M6 5Q3 2 7 2H17Q21 2 18 5L16 6V11Q22 15 18 15H6Q2 15 8 11V6Z"/>',
    "calendar": '<rect x="3" y="5" width="18" height="16" rx="3"/><path d="M3 10H21M8 3V7M16 3V7"/>',
}

EAR = """
<path fill="{color}" d="M3 34 Q6 -2 15 2 Q31 8 49 34Z"/>
<path fill="#ffbdb9" d="M13 31 Q14 10 18 13 Q29 20 35 31Z"/>"""

FOOT = """
<path fill="#fff0db" d="M1 12C1 -2 28 -4 29 12Q29 21 15 20Q0 21 1 12Z"/>
<path d="M9 15L10 19M18 15L18 19"/>"""

SLEEP = """
<ellipse fill="#ffe4c6" stroke="none" cx="99" cy="99" rx="86" ry="9"/>
<path fill="#fff0db" d="M88 95V41Q145 32 167 74Q181 101 139 99Z"/>
<path stroke="none" fill="#e68932" d="M106 41Q129 39 146 53Q136 71 120 55Z"/>
<g transform="translate(30 8) scale(.85 1)">%s</g>
<g transform="translate(119 8) scale(-.85 1)">%s</g>
<path fill="#fff0db" d="M29 67Q31 21 78 22Q126 23 128 67Q130 98 79 98Q28 98 29 67Z"/>
<path fill="#292522" stroke="none" d="M32 57Q38 26 79 23Q74 42 52 45Q40 47 32 57"/>
<path fill="#ec9034" stroke="none" d="M81 23Q119 26 125 57Q119 47 101 44Q84 41 81 23"/>
<g fill="#ffb7a7" stroke="none" opacity=".6">
<ellipse cx="45" cy="75" rx="9" ry="4"/><ellipse cx="111" cy="75" rx="9" ry="4"/></g>
<path stroke-width="4" d="M44 62Q56 74 69 62M87 62Q100 74 113 62"/>
<g transform="translate(39 84)">%s</g><g transform="translate(87 84)">%s</g>
<path fill="#fff0db" d="M159 63Q178 71 164 94Q151 111 117 104C105 101 106 81 121 82Q150 88 149 71Z"/>
<path fill="#292522" stroke="none" d="M121 83Q126 93 119 103C105 102 108 81 121 83M147 78Q155 76 166 88Q173 68 159 63Q149 62 147 78"/>
<path fill="#eb8c33" stroke="none" d="M131 85Q138 96 133 104L148 102Q152 89 143 82Z"/>
<path stroke="#bf5819" stroke-width="3" d="M9 56L15 59M18 46L21 51M6 68H12"/>
<path stroke-width="2.5" d="M140 31l7 -2 -5 8 8 -2M153 19l10 -3 -7 11 10 -3M170 7l13 -4 -9 15 12 -4"/>
""" % (EAR.format(color="#292522"), EAR.format(color="#ec9034"), FOOT, FOOT)

TAIL = """
<path fill="#fff0db" d="M3 46C19 9 61 47 69 15C75 -3 96 12 85 29Q76 44 58 46Z"/>
<path stroke="none" fill="#282422" d="M13 35Q20 31 36 31L39 46H24Z"/>
<path stroke="none" fill="#ec9034" d="M49 31Q56 36 56 46L71 41Q69 33 60 28ZM68 20Q79 19 86 29C96 10 75 0 70 15Z"/>
<path stroke="#dc7832" stroke-width="3" d="M91 9L96 3M96 16L102 14"/>
"""


@lru_cache(maxsize=48)
def artwork(name, color="#553420"):
    width, height, body = {
        "sleep": (198, 110, SLEEP),
        "tail": (105, 46, TAIL),
        "ear": (52, 34, EAR.format(color=color)),
        "foot": (31, 22, FOOT),
    }.get(name, (24, 24, ICONS.get(name, "").format(color=color)))
    stroke = "#492919" if name in ("sleep", "foot", "tail", "ear") else color
    fill = "#ffbd46" if name == "pin" and color == "#ba6200" else "none"
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}">'
           f'<g fill="{fill}" stroke="{stroke}" stroke-width="1.8" stroke-linejoin="round" '
           f'stroke-linecap="round">{body}</g></svg>')
    pix = QPixmap(width * 2, height * 2)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    QSvgRenderer(svg.encode()).render(p)
    p.end()
    pix.setDevicePixelRatio(2)
    return pix


def icon(name, color="#553420"):
    return QIcon(artwork(name, color))


def sticker(name, width, color="#553420"):
    label = QLabel()
    pm = artwork(name, color).scaledToWidth(2 * width, Qt.SmoothTransformation)
    label.setPixmap(pm)
    label.setAttribute(Qt.WA_TransparentForMouseEvents)
    return label


def peeking_cat():
    pm = QPixmap(176, 142)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    p.drawPixmap(20, 0, 136, 128, QPixmap(asset_path("head_calico.png")))
    for x in (4, 111):
        p.drawPixmap(x, 96, 61, 44, artwork("foot"))
    p.end()
    pm.setDevicePixelRatio(2)
    label = QLabel()
    label.setPixmap(pm)
    return label


def empty_state(title, hint):
    box = QWidget()
    layout = QVBoxLayout(box)
    layout.setContentsMargins(0, 2, 0, 2)
    layout.setSpacing(4)
    layout.addWidget(sticker("sleep", 144), 0, Qt.AlignCenter)
    for text, style in ((title, "font-size:16px;font-weight:bold;color:#472512;"),
                        (hint, "font-size:13px;color:#70513b;")):
        label = QLabel(text)
        label.setStyleSheet(style)
        layout.addWidget(label, 0, Qt.AlignCenter)
    return box
