# -*- coding: utf-8 -*-
"""挣扎+悬停待机替换：绿幕 MP4 分段帧序列。

- _STRUGGLE_FRAMES：蹬腿段 49 帧（拖拽挣扎，12fps 循环）
- _HOVER_FRAMES：坐姿段 12 帧（悬停待机，12fps 循环）
安全写法：注册插入锚定 nap 注册行，reg 首尾带换行。
"""
import ast
import json
import re

SRC = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\widget.py"
DATA = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\_strug_grids.json"

src = open(SRC, encoding="utf-8").read()
data = json.load(open(DATA, encoding="utf-8"))
hover, struggle = data["hover"], data["struggle"]
assert len(hover) == 12 and len(struggle) == 49
assert src.count("_STRUGGLE_FRAMES = [") == 0 and src.count("_HOVER_MP4 = [") == 0

def grid_block(name, comment, grids):
    block = "# ---- " + comment + "\n" + name + " = [\n"
    for g in grids:
        block += "    [\n"
        for r in g:
            block += '        "%s",\n' % r
        block += "    ],\n"
    block += "]\n"
    return block

# 1. 两个帧块插在 _NAP_FRAMES 列表闭合后
start = src.index("_NAP_FRAMES = [")
end = src.index("\n]\n", start) + len("\n]\n")
block = grid_block("_STRUGGLE_FRAMES", "挣扎帧序列：蹬腿段（拖拽时四脚朝天蹬腿+炸尾）", struggle)
block += "\n" + grid_block("_HOVER_MP4", "悬停待机帧序列：坐姿段（鼠标悬停时的微动坐姿）", hover)
src = src[:end] + "\n" + block + src[end:]

# 2. FRAMES 注册：锚定 nap 注册行（reg 首尾带换行）
anchor = '''    FRAMES["nap_%d" % _i] = _f           # 打盹 61 帧循环（5.04s）
'''
assert anchor in src, "nap 注册锚点未找到"
reg = '''
for _i, _f in enumerate(_STRUGGLE_FRAMES):
    FRAMES["struggle_%d" % _i] = _f      # 挣扎 ''' + str(len(struggle)) + ''' 帧循环
for _i, _f in enumerate(_HOVER_MP4):
    FRAMES["hovermp4_%d" % _i] = _f      # 悬停待机 ''' + str(len(hover)) + ''' 帧循环
'''
src = src.replace(anchor, anchor + reg, 1)

# 3. _pick_frame dragging / hovered 分支
old = '''        if self.dragging:
            return "struggle", False
        if self.hovered:
            return "hover", False'''
new = '''        if self.dragging:
            # 挣扎：绿幕 MP4 蹬腿帧序列（12fps 循环）
            idx = int(time.time() * 12.0) % len(_STRUGGLE_FRAMES)
            return "struggle_%d" % idx, False
        if self.hovered:
            # 悬停待机：绿幕 MP4 坐姿帧序列
            idx = int(time.time() * 12.0) % len(_HOVER_MP4)
            return "hovermp4_%d" % idx, False'''
assert old in src
src = src.replace(old, new, 1)

# 4. paintEvent dragging 位移抖动停用（蹬腿帧自带抖动感；汗滴特效保留）
old = '''        if self.dragging:
            # 挣扎：随机抖动
            ox += random.choice((-1, 0, 1)) * 2
            oy += random.choice((-1, 0, 1)) * 2
            el = time.time() - self._act_start
            ox += 7.0 * math.sin(el * 3.5)
            oy -= 2.0 * abs(math.sin(el * 3.5))'''
new = '''        if False and self.dragging:
            # 挣扎位移已停用（MP4 帧序列自带蹬腿抖动）
            pass'''
assert old in src
src = src.replace(old, new, 1)

ast.parse(src)
open(SRC, "w", encoding="utf-8", newline="\n").write(src)
print("struggle/hovermp4 接入完成（%d + %d 帧），语法 OK" % (len(struggle), len(hover)))
