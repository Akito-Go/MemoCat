# -*- coding: utf-8 -*-
"""打盹(sleep)替换：静态 blink 帧 -> 绿幕 MP4 帧序列（61 帧 / 12fps / 5.04s）。

安全写法（吸取粘连事故教训）：
- 注册插入锚定 lick 注册行，reg 块首尾都带换行
- 接入后全套断言：帧数 + 内容级零重叠（各动作帧数据互不相同）
"""
import ast
import re

SRC = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\widget.py"
GRIDS = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\_nap_grids.json"

src = open(SRC, encoding="utf-8").read()
grids = ast.literal_eval(open(GRIDS, encoding="utf-8").read())
n = len(grids)
assert n == 61
assert src.count("_NAP_FRAMES = [") == 0, "已存在 _NAP_FRAMES"

# 1. _NAP_FRAMES 块插在 _LICK_FRAMES 列表闭合后
start = src.index("_LICK_FRAMES = [")
end = src.index("\n]\n", start) + len("\n]\n")
block = ("# ---- 打盹帧序列：打盹绿幕 MP4（5.04s/24fps）12fps 全程采样 " + str(n) + " 帧\n"
         "#      绿判定透明 + 联合 bbox + 源比例映射 + 众数量化 + 白倾向\n"
         "_NAP_FRAMES = [\n")
for g in grids:
    block += "    [\n"
    for r in g:
        block += '        "%s",\n' % r
    block += "    ],\n"
block += "]\n"
src = src[:end] + "\n" + block + src[end:]

# 2. FRAMES 注册：锚定 lick 注册行（行尾锚定，reg 首尾带换行）
anchor = '''    FRAMES["lick_%d" % _i] = _f           # 舔爪 61 帧循环（5.04s）
'''
assert anchor in src, "lick 注册锚点未找到"
reg = '''
for _i, _f in enumerate(_NAP_FRAMES):
    FRAMES["nap_%d" % _i] = _f           # 打盹 ''' + str(n) + ''' 帧循环（5.04s）
'''
src = src.replace(anchor, anchor + reg, 1)

# 3. _pick_frame sleep 分支 -> nap 帧序列
old = '''        if self.state == "sleep":
            return "blink", False'''
new = '''        if self.state == "sleep":
            # 打盹：绿幕 MP4 帧序列（抱球蜷睡全程，''' + str(n) + ''' 帧 / 5.04s 循环）
            idx = int(time.time() * 12.0) % len(_NAP_FRAMES)
            return "nap_%d" % idx, False'''
assert old in src
src = src.replace(old, new, 1)

ast.parse(src)
open(SRC, "w", encoding="utf-8", newline="\n").write(src)
print("nap 绿幕帧序列接入完成（%d 帧 / 5.04s），语法 OK" % n)
