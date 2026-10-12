# -*- coding: utf-8 -*-
"""yawn 终版：61 帧 12fps 全程均匀采样，均匀时间轴播放（替换非均匀 29 帧方案）。"""
import ast

SRC = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\widget.py"
GRIDS = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\_yawn_grids.json"

src = open(SRC, encoding="utf-8").read()
grids = ast.literal_eval(open(GRIDS, encoding="utf-8").read())
n = len(grids)
FPS = 12.0
DUR = n / FPS                                  # 61/12 = 5.083s（与视频 5.04s 基本一致）

# 1. 替换 _YAWN_FRAMES 块（含删除 _YAWN_TIMES/_YAWN_DUR）
start = src.index("_YAWN_FRAMES = [")
times_pos = src.index("_YAWN_TIMES = ")
end = src.index("\n]\n", src.index("_YAWN_TIMES = ")) + len("\n]\n")
block = ("# ---- 伸懒腰帧序列：伸懒腰 MP4 12fps 全程采样 %d 帧（每帧 1/12s），\n"
         "#      均匀时间轴播放，总时长 %0.2fs，与原视频节奏一致\n"
         "_YAWN_FRAMES = [\n" % (n, DUR))
for g in grids:
    block += "    [\n"
    for r in g:
        block += '        "%s",\n' % r
    block += "    ],\n"
block += "]\n"
src = src[:start] + block + src[end:]

# 2. _pick_frame yawn 分支：均匀 12fps
old = '''        if self.state == "yawn":
            # 伸懒腰：非均匀时间轴查帧（结尾摇头段 0.1s 加密，节奏与原视频一致）
            el = (time.time() - self._act_start) % _YAWN_DUR
            idx = 0
            for i, t in enumerate(_YAWN_TIMES):
                if el >= t:
                    idx = i
                else:
                    break
            return "yawn_%d" % idx, False'''
new = '''        if self.state == "yawn":
            # 伸懒腰：12fps 全程帧序列（61 帧），摇头段完整收录
            idx = int((time.time() - self._act_start) * 12.0) % len(_YAWN_FRAMES)
            return "yawn_%d" % idx, False'''
assert old in src
src = src.replace(old, new, 1)

ast.parse(src)
open(SRC, "w", encoding="utf-8", newline="\n").write(src)
print("yawn 终版接入：%d 帧 / 12fps / %0.2fs" % (n, DUR))
