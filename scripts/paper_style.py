# -*- coding: utf-8 -*-
"""备忘录面板 + 编辑器换牛皮纸风格（暖棕黄纸色系，替代原灰白）。

牛皮纸色板：
- 纸面主色 #EBDCC0 / #E3D2B1（渐变）
- 纸边 #C9A876；深棕文字 #5D4037 / #4E342E
- 行底 #F1E5C9；置顶行 #F7EBCE + 金边 #D9B96E
- 主按钮赭石棕 #A0522D；ghost #F3E8D2
"""
import ast

PANEL = r"D:\workbuddy产出成果\MemoCat-main\src\memocat\panel.py"
EDITOR = r"D:\workbuddy产出成果\MemoCat-main\src\memocat\editor.py"

# ---------- panel.py ----------
src = open(PANEL, encoding="utf-8").read()

pairs = [
    # 阴影色：灰 -> 棕
    ("p.setBrush(QColor(112, 108, 96, min(a, 48)))",
     "p.setBrush(QColor(96, 74, 48, min(a, 56)))"),
    # 卡片：灰白渐变 -> 牛皮纸渐变
    ('"#card { background: qlineargradient(x1:0, y1:0, x2:0.18, y2:1,"\n'
     '            " stop:0 #FCFBF7, stop:1 #F5F4EE);"\n'
     '            " border: 1px solid #E5E4DC; border-radius: 14px; }"',
     '"#card { background: qlineargradient(x1:0, y1:0, x2:0.18, y2:1,"\n'
     '            " stop:0 #EBDCC0, stop:1 #E0CDA8);"\n'
     '            " border: 1px solid #C9A876; border-radius: 14px; }"'),
    ('"#cnt { background: #EFEEE7; color: #6A6759;',
     '"#cnt { background: #DCC9A4; color: #7A6248;'),
    ('"QPushButton#pri { background: #AE5437;',
     '"QPushButton#pri { background: #A0522D;'),
    ('"QPushButton#pri:hover { background: #B85A3C; }"',
     '"QPushButton#pri:hover { background: #B05C32; }"'),
    ('"QPushButton#ghost { background: #FDFDFB; color: #58564F; border: 1px solid #E3E2DA;',
     '"QPushButton#ghost { background: #F3E8D2; color: #6B543C; border: 1px solid #D6BE96;'),
    ('"QPushButton#ghost:hover { border-color: #B8B6AC; background: #FFFFFF; }"',
     '"QPushButton#ghost:hover { border-color: #C9A876; background: #FBF3E3; }"'),
    ('title.setStyleSheet("font-size:14px;font-weight:700;color:#32312C;',
     'title.setStyleSheet("font-size:14px;font-weight:700;color:#5D4037;'),
    # 行背景：普通行牛皮纸浅底、置顶行浅金
    ('% ("#FFF7E0" if pinned else "#FDFDFB",\n'
     '                                 "#EBCF8E" if pinned else "#EAE9E2"))',
     '% ("#F7EBCE" if pinned else "#F1E5C9",\n'
     '                                 "#D9B96E" if pinned else "#D8C49A"))'),
    ('% ("#A6A59E" if done_flag else "#2D2C28"))',
     '% ("#A89880" if done_flag else "#4E342E"))'),
    ('m_lbl.setStyleSheet("color:#74726A;', 'm_lbl.setStyleSheet("color:#7A6A52;'),
    ('empty.setStyleSheet("color:#6B695F;', 'empty.setStyleSheet("color:#7A6A52;'),
    ('tip.setStyleSheet("color:#6B695F;', 'tip.setStyleSheet("color:#7A6A52;'),
]
for old, new in pairs:
    assert old in src, "panel 未匹配: " + old[:50]
    src = src.replace(old, new, 1)
ast.parse(src)
open(PANEL, "w", encoding="utf-8", newline="\n").write(src)
print("panel.py 牛皮纸化完成")

# ---------- editor.py ----------
src = open(EDITOR, encoding="utf-8").read()
pairs = [
    ('"QDialog{background:#FCFBF7;}"', '"QDialog{background:#F0E4C8;}"'),
    ('"QLabel{color:#5C5344;', '"QLabel{color:#5D4037;'),
    ('"QLineEdit,QTextEdit,QComboBox,QDateTimeEdit{background:#FFF;',
     '"QLineEdit,QTextEdit,QComboBox,QDateTimeEdit{background:#FDF8EC;'),
    ('"QWidget{background:#F5F4EE;', '"QWidget{background:#EBDDBE;'),
    ('"QComboBox{background:#FFF;border:1px solid #E5E4DC;border-radius:7px;"\n'
     '            "padding:3px 8px;color:#2D2C28;font-size:12px;}"',
     '"QComboBox{background:#FDF8EC;border:1px solid #D6BE96;border-radius:7px;"\n'
     '            "padding:3px 8px;color:#4E342E;font-size:12px;}"'),
]
for old, new in pairs:
    assert old in src, "editor 未匹配: " + old[:50]
    src = src.replace(old, new, 1)
ast.parse(src)
open(EDITOR, "w", encoding="utf-8", newline="\n").write(src)
print("editor.py 牛皮纸化完成")
