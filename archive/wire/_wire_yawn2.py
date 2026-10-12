# -*- coding: utf-8 -*-
"""yawn 升级：29 帧非均匀时间轴（尾段摇头 0.1s 加密），按时刻查帧。"""
import ast

SRC = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\widget.py"
GRIDS = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\_yawn_grids.json"
TIMES = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\_yawn_times.json"

src = open(SRC, encoding="utf-8").read()
grids = ast.literal_eval(open(GRIDS, encoding="utf-8").read())
times = ast.literal_eval(open(TIMES, encoding="utf-8").read())
assert len(grids) == len(times) == 29
DUR = 5.04

# 1. 替换 _YAWN_FRAMES 块为 29 帧 + _YAWN_TIMES
start = src.index("_YAWN_FRAMES = [")
end = src.index("\n]\n", start) + len("\n]\n")
block = ("# ---- 伸懒腰帧序列：伸懒腰 MP4（%0.2fs）非均匀抽帧 %d 帧——\n"
         "#      主段 0.2s 间隔、结尾摇头段（4.4s 后）加密 0.1s，摇头完整还原\n"
         "_YAWN_FRAMES = [\n" % (DUR, len(grids)))
for g in grids:
    block += "    [\n"
    for r in g:
        block += '        "%s",\n' % r
    block += "    ],\n"
block += "]\n"
block += "_YAWN_TIMES = " + repr(times) + "   # 每帧的显示时刻（秒）\n"
src = src[:end] + block + src[end:]

# 2. _pick_frame yawn 分支：按时间轴查帧（摇头部加密节奏）
old = '''        if self.state == "yawn":
            # 伸懒腰：MP4 帧序列按原视频时长播放（25 帧 / 5.04s）
            idx = int((time.time() - self._act_start) * (len(_YAWN_FRAMES) / 5.04)) % len(_YAWN_FRAMES)
            return "yawn_%d" % idx, False'''
new = '''        if self.state == "yawn":
            # 伸懒腰：非均匀时间轴查帧（结尾摇头段 0.1s 加密，节奏与原视频一致）
            el = (time.time() - self._act_start) % _YAWN_DUR
            idx = 0
            for i, t in enumerate(_YAWN_TIMES):
                if el >= t:
                    idx = i
                else:
                    break
            return "yawn_%d" % idx, False'''
assert old in src
src = src.replace(old, new, 1)

# 3. 常量 _YAWN_DUR（挂在 _YAWN_TIMES 后）
old = "_YAWN_TIMES = " + repr(times) + "   # 每帧的显示时刻（秒）"
new = old + "\n_YAWN_DUR = 5.04                             # 动作总时长（秒）"
assert old in src
src = src.replace(old, new, 1)

ast.parse(src)
open(SRC, "w", encoding="utf-8", newline="\n").write(src)
print("yawn 29 帧非均匀时间轴接入完成，语法 OK")
