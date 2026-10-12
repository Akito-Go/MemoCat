# -*- coding: utf-8 -*-
"""闲逛 v3 终版：
- 帧集：清音符后的最优步态循环段（向左 = 源帧朝左；向右 = 镜像采样朝右）
- paintEvent 动态特效：向左飘灰色音符 / 向右飘粉色小花（随行走闪动）
"""
import ast
import json
import re
from collections import deque

SRC = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\widget.py"
DATA = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\_stroll3_clean.json"

data = json.load(open(DATA, encoding="utf-8"))
clean = data["clean"]
d0, s0, n0 = data["best"]
loop = clean[s0:s0+n0]                     # 最优步态循环段（朝左）
n = len(loop)
print("循环段 %d 帧（差异 %.3f）" % (n, d0))

# 向右 = 每帧水平镜像（字符串行反转）
right = [[row[::-1] for row in g] for g in loop]

SRC = SRC
src = open(SRC, encoding="utf-8").read()
assert src.count("_STROLL_FRAMES_L = [") == 1

# 1. 替换 _STROLL_FRAMES_L/_R 块
def grid_block(name, comment, grids):
    block = "# ---- " + comment + "\n" + name + " = [\n"
    for g in grids:
        block += "    [\n"
        for r in g:
            block += '        "%s",\n' % r
        block += "    ],\n"
    block += "]\n"
    return block

start = src.index("_STROLL_FRAMES_L = [")
end = src.index("\n]\n", src.index("_STROLL_FRAMES_R = [")) + len("\n]\n")
block = grid_block("_STROLL_FRAMES_L", "闲逛向左帧集：最优步态循环 %d 帧（猫脸朝左，已清音符）" % n, loop)
block += "\n" + grid_block("_STROLL_FRAMES_R", "闲逛向右帧集：同段镜像（猫脸朝右）%d 帧" % n, right)
src = src[:start] + block + src[end:]

# 2. 注册键沿用 strollL_/strollR_（数量 10 -> n，循环注释更新）
src = src.replace('''    FRAMES["strollL_%d" % _i] = _f       # 闲逛向左 10 帧循环''',
                  '''    FRAMES["strollL_%d" % _i] = _f       # 闲逛向左 ''' + str(n) + ''' 帧循环''', 1)
src = src.replace('''    FRAMES["strollR_%d" % _i] = _f       # 闲逛向右 10 帧循环''',
                  '''    FRAMES["strollR_%d" % _i] = _f       # 闲逛向右 ''' + str(n) + ''' 帧循环''', 1)

# 3. paintEvent 闲逛特效：向左飘音符 / 向右飘粉花
anchor = '''        # ---- 玩毛线球：已改为 MP4 帧序列模式'''
assert anchor in src
effect = '''        # ---- 闲逛特效：向左飘灰色音符 / 向右飘粉色小花（随行走闪动）
        if self._stroll_dir:
            import math as _m
            base = time.time() * 2.2
            side = 26 if self._stroll_dir < 0 else -26   # 特效在猫身后一侧
            p.setRenderHint(QPainter.Antialiasing)
            for j in range(3):
                ph = base + j * 2.1
                fx = ox + fw * 0.5 + side + 7.0 * _m.sin(ph * 0.8)
                fy = oy - 6 - 26 * ((ph * 0.45) % 1.0)
                if self._stroll_dir < 0:
                    # 音符：符杆 + 符头
                    p.setPen(QPen(QColor("#a09a90"), 2, Qt.SolidLine, Qt.RoundCap))
                    p.drawLine(int(fx), int(fy), int(fx + 4), int(fy - 6))
                    p.setBrush(QColor("#a09a90"))
                    p.setPen(Qt.NoPen)
                    p.drawEllipse(QPointF(fx, fy), 2.4, 1.8)
                else:
                    # 粉色小花：五瓣 + 花心
                    p.setBrush(QColor("#f7b8cd"))
                    p.setPen(Qt.NoPen)
                    for ang in range(5):
                        ax = fx + 3.2 * _m.cos(ang * 1.2566)
                        ay = fy + 3.2 * _m.sin(ang * 1.2566)
                        p.drawEllipse(QPointF(ax, ay), 2.0, 2.0)
                    p.setBrush(QColor("#f5d76e"))
                    p.drawEllipse(QPointF(fx, fy), 1.8, 1.8)

'''
src = src.replace(anchor, effect + anchor, 1)

ast.parse(src)
open(SRC, "w", encoding="utf-8", newline="\n").write(src)
print("闲逛 v3 终版接入完成（L/R 各 %d 帧步态循环 + 动态音符/粉花特效），语法 OK" % n)
