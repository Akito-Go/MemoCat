# -*- coding: utf-8 -*-
"""yarn 动作替换：程序化毛线球 -> MP4 帧序列（21 帧 / 5.04s / 4.17fps）。"""
import ast

SRC = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\widget.py"
GRIDS = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\_yarn_grids.json"

src = open(SRC, encoding="utf-8").read()
grids = ast.literal_eval(open(GRIDS, encoding="utf-8").read())
n = len(grids)
DUR = 5.04

# 1. _YARN_FRAMES 块插在 _CRY_FRAMES 列表闭合后
start = src.index("_CRY_FRAMES = [")
end = src.index("\n]\n", start) + len("\n]\n")
block = ("# ---- 玩毛线球帧序列：用户提供的玩球 MP4（%0.2fs/24fps）0.2s 间隔抽 %d 帧，\n"
         "#      逐帧采样（统一 bbox），替换原程序化毛线球，时长与视频完全一致\n"
         "_YARN_FRAMES = [\n" % (DUR, n))
for g in grids:
    block += "    [\n"
    for r in g:
        block += '        "%s",\n' % r
    block += "    ],\n"
block += "]\n"
src = src[:end] + "\n" + block + src[end:]

# 2. FRAMES 循环注册
old = '''for _i, _f in enumerate(_CRY_FRAMES):
    FRAMES["cry_%d" % _i] = _f            # 哭泣 12 帧循环'''
new = old + '''
for _i, _f in enumerate(_YARN_FRAMES):
    FRAMES["yarn_%d" % _i] = _f           # 玩毛线球 ''' + str(n) + ''' 帧循环（5.04s）'''
assert old in src
src = src.replace(old, new, 1)

# 3. _pick_frame yarn 分支：帧序列按原时长播放
old = '''        if self.state == "yarn":
            return "sit", False    # 毛线球由 paintEvent 程序化绘制'''
new = ('''        if self.state == "yarn":
            # 玩毛线球：MP4 帧序列按原视频时长循环（''' + str(n) + ''' 帧 / ''' + str(DUR) + '''s）
            idx = int((time.time() - self._act_start) * (len(_YARN_FRAMES) / ''' + str(DUR) + ''')) % len(_YARN_FRAMES)
            return "yarn_%d" % idx, False''')
assert old in src
src = src.replace(old, new, 1)

# 4. _start_yarn 时长固定为视频时长
old = '''        self._msg = "毛线球！"
        self._msg_until = time.time() + 2.0
        return random.randint(4200, 6200)'''
new = '''        self._msg = "毛线球！"
        self._msg_until = time.time() + 2.0
        return 5040                              # 与参考视频时长一致'''
assert old in src
src = src.replace(old, new, 1)

# 5. paintEvent 程序化毛线球停用（帧模式自带球）
old = '''        # ---- 玩毛线球：粉色毛线团在猫面前来回滚、边滚边蹦，身后拖一根毛线
        if self.state == "yarn":'''
new = '''        # ---- 玩毛线球：已改为 MP4 帧序列模式（_YARN_FRAMES 自带毛线球），
        #      程序化绘制停用，避免球被画两次
        if False and self.state == "yarn":'''
assert old in src
src = src.replace(old, new, 1)

ast.parse(src)
open(SRC, "w", encoding="utf-8", newline="\n").write(src)
print("yarn 帧序列替换完成（%d 帧 / 5.04s），语法 OK" % n)
