# -*- coding: utf-8 -*-
"""闲逛 v2：向左/向右分开取样两套帧数据，运行时零镜像翻转。

- _STROLL_FRAMES_L：源帧采样（猫脸朝左）——向左走用
- _STROLL_FRAMES_R：源帧镜像后采样（猫脸朝右）——向右走用
- _pick_frame 按方向选帧集，flip 恒 False
- 替换旧 _STROLL_FRAMES（移除）与 _stroll_flip 逻辑
"""
import ast
import json
import re

SRC = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\widget.py"
DATA = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\_stroll2_grids.json"

src = open(SRC, encoding="utf-8").read()
data = json.load(open(DATA, encoding="utf-8"))
left, right = data["left"], data["right"]
n = len(left)
assert n == 10 and len(right) == 10
assert src.count("_STROLL_FRAMES = [") == 1

# 1. 替换 _STROLL_FRAMES 为 _STROLL_FRAMES_L/_R 两块
start = src.index("_STROLL_FRAMES = [")
end = src.index("\n]\n", start) + len("\n]\n")

def grid_block(name, comment, grids):
    block = "# ---- " + comment + "\n" + name + " = [\n"
    for g in grids:
        block += "    [\n"
        for r in g:
            block += '        "%s",\n' % r
        block += "    ],\n"
    block += "]\n"
    return block

block = grid_block("_STROLL_FRAMES_L", "闲逛向左帧集：源帧采样（猫脸朝左）10 帧", left)
block += "\n" + grid_block("_STROLL_FRAMES_R", "闲逛向右帧集：源帧镜像采样（猫脸朝右）10 帧", right)
src = src[:start] + block + src[end:]

# 2. 注册：锚定 stroll 注册循环，改为两套
old = '''for _i, _f in enumerate(_STROLL_FRAMES):
    FRAMES["stroll_%d" % _i] = _f        # 闲逛 36 帧循环（行走段）
'''
new = '''for _i, _f in enumerate(_STROLL_FRAMES_L):
    FRAMES["strollL_%d" % _i] = _f       # 闲逛向左 10 帧循环
for _i, _f in enumerate(_STROLL_FRAMES_R):
    FRAMES["strollR_%d" % _i] = _f       # 闲逛向右 10 帧循环
'''
assert old in src
src = src.replace(old, new, 1)

# 3. _pick_frame：按方向选帧集，flip 恒 False
old = '''        if self._stroll_dir:
            # 闲逛：行走帧循环 + 沿桌面移动（朝向随方向镜像）
            idx = int(time.time() * 12.0) % len(_STROLL_FRAMES)
            return "stroll_%d" % idx, self._stroll_flip'''
new = '''        if self._stroll_dir:
            # 闲逛：按方向选帧集（向左/向右分开取样，零运行时翻转）
            seq = _STROLL_FRAMES_L if self._stroll_dir < 0 else _STROLL_FRAMES_R
            idx = int(time.time() * 12.0) % len(seq)
            return ("strollL_%d" if self._stroll_dir < 0 else "strollR_%d") % idx, False'''
assert old in src
src = src.replace(old, new, 1)

# 4. _start_stroll：去掉 _stroll_flip
old = '''        self._stroll_dir = random.choice((-1, 1))
        self._stroll_flip = self._stroll_dir < 0'''
new = '''        self._stroll_dir = random.choice((-1, 1))'''
assert old in src
src = src.replace(old, new, 1)

# 5. 边界掉头：去掉 _stroll_flip 翻转
old = '''            if nx <= scr.left() + 2 or nx + self.width() >= scr.right() - 2:
                self._stroll_dir *= -1
                self._stroll_flip = not self._stroll_flip
                nx = self.x() + self._stroll_dir * 2'''
new = '''            if nx <= scr.left() + 2 or nx + self.width() >= scr.right() - 2:
                self._stroll_dir *= -1            # 掉头：换向另一套帧集
                nx = self.x() + self._stroll_dir * 2'''
assert old in src
src = src.replace(old, new, 1)

# 6. __init__ 去掉 _stroll_flip
old = '''        self._stroll_dir = 0        # 闲逛方向：0=未闲逛 ±1=沿桌面左右走
        self._stroll_flip = False   # 闲逛朝向（向左走时镜像）'''
new = '''        self._stroll_dir = 0        # 闲逛方向：0=未闲逛 ±1=沿桌面左右走'''
assert old in src
src = src.replace(old, new, 1)

ast.parse(src)
open(SRC, "w", encoding="utf-8", newline="\n").write(src)
print("闲逛 v2 完成：向左/向右分开取样各 10 帧，零运行时翻转，语法 OK")
