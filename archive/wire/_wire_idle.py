# -*- coding: utf-8 -*-
"""动作1安静坐替换：静帧+程序化呼吸 -> MP4 帧序列（61 帧 / 12fps / 5.04s 循环）。"""
import ast

SRC = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\widget.py"
GRIDS = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\_idle_grids.json"

# 0. 重复定义检查（铁律）
raw = open(SRC, encoding="utf-8").read()
assert raw.count("_SIT_MP4 = [") == 0, "已存在 _SIT_MP4 定义，拒绝重复接入"

src = raw
grids = ast.literal_eval(open(GRIDS, encoding="utf-8").read())
n = len(grids)
assert n == 61

# 1. _SIT_MP4 块插在 _YAWN_FRAMES 列表闭合后
start = src.index("_YAWN_FRAMES = [")
end = src.index("\n]\n", start) + len("\n]\n")
block = ("# ---- 安静坐帧序列：idle MP4（5.04s/24fps）12fps 全程采样 %d 帧，\n"
         "#      呼吸/耳动/转头/摆尾/眨眼全在帧里，12fps 均匀循环播放\n"
         "_SIT_MP4 = [\n" % n)
for g in grids:
    block += "    [\n"
    for r in g:
        block += '        "%s",\n' % r
    block += "    ],\n"
block += "]\n"
src = src[:end] + "\n" + block + src[end:]

# 2. FRAMES 循环注册（yawn 注册之后）
old = '''for _i, _f in enumerate(_YAWN_FRAMES):
    FRAMES["yawn_%d" % _i] = _f           # 伸懒腰 25 帧循环（5.04s）'''
new = old + '''
for _i, _f in enumerate(_SIT_MP4):
    FRAMES["idle_%d" % _i] = _f           # 安静坐 ''' + str(n) + ''' 帧循环（5.04s）'''
assert old in src
src = src.replace(old, new, 1)

# 3. _pick_frame 默认分支：idle 帧序列循环（全局时间驱动，循环动画无需起点）
old = '''        if self.state == "sleep" or (self._blink and self.state not in ACTS):
            return "blink", False
        return "sit", False'''
new = '''        if self.state == "sleep":
            return "blink", False
        # 安静坐：MP4 帧序列循环（自带眨眼与呼吸，不再插入 blink 帧）
        idx = int(time.time() * 12.0) % len(_SIT_MP4)
        return "idle_%d" % idx, False'''
assert old in src
src = src.replace(old, new, 1)

# 4. paintEvent 默认呼吸停用（idle 帧自带呼吸；sit 前置 pass 分支）
old = '''        else:
            oy += 1.0 * math.sin(t * 1.6)'''
new = '''        elif self.state == "sit":
            # 安静坐位移已停用（MP4 帧序列自带呼吸摆尾）
            pass
        else:
            oy += 1.0 * math.sin(t * 1.6)'''
assert old in src
src = src.replace(old, new, 1)

ast.parse(src)
open(SRC, "w", encoding="utf-8", newline="\n").write(src)
print("idle 帧序列接入完成（%d 帧 / 12fps），语法 OK" % n)
