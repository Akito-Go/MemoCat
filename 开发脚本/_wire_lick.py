# -*- coding: utf-8 -*-
"""舔爪(lick)替换：双帧旧动画 -> 绿幕 MP4 帧序列（61 帧 / 12fps / 5.04s）。"""
import ast
import re

SRC = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\widget.py"
GRIDS = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\_lick_grids.json"

src = open(SRC, encoding="utf-8").read()
grids = ast.literal_eval(open(GRIDS, encoding="utf-8").read())
n = len(grids)
assert n == 61
assert src.count("_LICK_FRAMES = [") == 0, "已存在 _LICK_FRAMES"

# 1. _LICK_FRAMES 块插在 _YAWN_FRAMES 列表闭合后
start = src.index("_YAWN_FRAMES = [")
end = src.index("\n]\n", start) + len("\n]\n")
block = ("# ---- 舔爪帧序列：舔脸绿幕 MP4（5.04s/24fps）12fps 全程采样 " + str(n) + " 帧\n"
         "#      绿判定透明 + 联合 bbox + 源比例映射 + 众数量化 + 白倾向\n"
         "_LICK_FRAMES = [\n")
for g in grids:
    block += "    [\n"
    for r in g:
        block += '        "%s",\n' % r
    block += "    ],\n"
block += "]\n"
src = src[:end] + "\n" + block + src[end:]

# 2. FRAMES 注册（yawn 注册后）
old = '''for _i, _f in enumerate(_YAWN_FRAMES):
    FRAMES["yawn_%d" % _i] = _f           # 伸懒腰 25 帧循环（5.04s）'''
idx = src.index(old)
line_end = src.index("\n", src.index('FRAMES["yawn_%d" % _i]', idx)) + 1
reg = '''
for _i, _f in enumerate(_LICK_FRAMES):
    FRAMES["lick_%d" % _i] = _f           # 舔爪 ''' + str(n) + ''' 帧循环（5.04s）'''
src = src[:line_end] + reg + src[line_end:]

# 3. _pick_frame lick 分支 -> 帧序列
old = '''        if self.state == "lick":
            return ("lick_a", False) if int(t * 2.5) % 2 == 0 else ("lick_b", False)'''
new = '''        if self.state == "lick":
            # 舔爪：绿幕 MP4 帧序列（舔脸+洗脸全程，''' + str(n) + ''' 帧 / 5.04s）
            idx = int((time.time() - self._act_start) * 12.0) % len(_LICK_FRAMES)
            return "lick_%d" % idx, False'''
assert old in src
src = src.replace(old, new, 1)

# 4. 调度时长固定 5040
old = '''                self.state = "lick"                 # 舔爪（8%）
                nxt = random.randint(2500, 3800)'''
new = '''                self.state = "lick"                 # 舔爪（8%）
                self._act_start = time.time()
                nxt = 5040                          # 与参考视频时长一致'''
assert old in src
src = src.replace(old, new, 1)

ast.parse(src)
open(SRC, "w", encoding="utf-8", newline="\n").write(src)
print("lick 绿幕帧序列接入完成（%d 帧 / 5.04s），语法 OK" % n)
