# -*- coding: utf-8 -*-
"""yawn 终版 v2：61 帧 12fps 全程采样（基于 fc437ce 恢复版安全接入）。

删除范围严格限定：
- _YAWN_FRAMES 列表块（start 到顶格 ']' 闭合）
- _YAWN_TIMES 行、_YAWN_DUR 行（整行精确匹配删除）
不碰其他任何内容。
"""
import ast

SRC = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\widget.py"
GRIDS = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\_yawn_grids.json"

src = open(SRC, encoding="utf-8").read()
grids = ast.literal_eval(open(GRIDS, encoding="utf-8").read())
n = len(grids)
assert n == 61
FPS = 12.0
DUR = round(n / FPS, 2)                        # 61/12 = 5.08s

# 1. 替换 _YAWN_FRAMES 列表块（只动列表本身）
start = src.index("_YAWN_FRAMES = [")
end = src.index("\n]\n", start) + len("\n]\n")
removed = src[start:end]
assert "_YAWN_TIMES" not in removed and "_YARN" not in removed
block = ("# ---- 伸懒腰帧序列：伸懒腰 MP4 12fps 全程采样 %d 帧（每帧 1/12s），\n"
         "#      均匀时间轴播放，总时长 %0.2fs，与原视频节奏一致；结尾摇头完整收录\n"
         "_YAWN_FRAMES = [\n" % (n, DUR))
for g in grids:
    block += "    [\n"
    for r in g:
        block += '        "%s",\n' % r
    block += "    ],\n"
block += "]\n"
src = src[:start] + block + src[end:]

# 2. 删 _YAWN_TIMES / _YAWN_DUR 两行（正则整行）
import re
src, n1 = re.subn(r"_YAWN_TIMES = \[.*\n", "", src, count=1)
src, n2 = re.subn(r"_YAWN_DUR = .*\n", "", src, count=1)
assert n1 == 1 and n2 == 1, (n1, n2)

# 3. _pick_frame yawn 分支：12fps 均匀循环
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
            # 伸懒腰：12fps 全程帧序列（''' + str(n) + ''' 帧），摇头段完整收录
            idx = int((time.time() - self._act_start) * 12.0) % len(_YAWN_FRAMES)
            return "yawn_%d" % idx, False'''
assert old in src
src = src.replace(old, new, 1)

ast.parse(src)
open(SRC, "w", encoding="utf-8", newline="\n").write(src)
print("yawn 终版 v2 接入：%d 帧 / 12fps / %0.2fs，语法 OK" % (n, DUR))
