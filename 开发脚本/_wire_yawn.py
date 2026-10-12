# -*- coding: utf-8 -*-
"""yawn 动作替换：双帧哈欠 -> MP4 伸懒腰帧序列（25 帧 / 5.04s / 4.96fps）。"""
import ast

SRC = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\widget.py"
GRIDS = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\_yawn_grids.json"

src = open(SRC, encoding="utf-8").read()
grids = ast.literal_eval(open(GRIDS, encoding="utf-8").read())
n = len(grids)
DUR = 5.04

# 1. _YAWN_FRAMES 块插在 _EAT_FRAMES 列表闭合后
start = src.index("_EAT_FRAMES = [")
end = src.index("\n]\n", start) + len("\n]\n")
block = ("# ---- 伸懒腰帧序列：用户提供的伸懒腰 MP4（%0.2fs/24fps）0.2s 间隔抽 %d 帧，\n"
         "#      逐帧采样（统一 bbox），替换原双帧哈欠（起身/伏地伸展/大哈欠/回坐 全程）\n"
         "_YAWN_FRAMES = [\n" % (DUR, n))
for g in grids:
    block += "    [\n"
    for r in g:
        block += '        "%s",\n' % r
    block += "    ],\n"
block += "]\n"
src = src[:end] + "\n" + block + src[end:]

# 2. FRAMES 循环注册
old = '''for _i, _f in enumerate(_EAT_FRAMES):
    FRAMES["eat_%d" % _i] = _f            # 吃饭 ''' + str(n) + ''' 帧循环（5.04s）'''
# 注意：eat 注册的注释是 25 帧循环（5.04s），用宽松匹配
idx_eat_reg = src.index('for _i, _f in enumerate(_EAT_FRAMES):')
end_reg = src.index('\n', src.index('FRAMES["eat_%d" % _i] = _f', idx_eat_reg)) + 1
line_end = end_reg
reg_block = '''
for _i, _f in enumerate(_YAWN_FRAMES):
    FRAMES["yawn_%d" % _i] = _f           # 伸懒腰 ''' + str(n) + ''' 帧循环（5.04s）'''
src = src[:line_end] + reg_block + src[line_end:]

# 3. _pick_frame yawn 分支 -> 帧序列
old = '''        if self.state == "yawn":
            # 张大 3 拍、收拢 1 拍
            return ("yawn_a", False) if int((time.time() - self._act_start) * 1.5) % 4 < 3 \\
                else ("yawn_b", False)'''
new = '''        if self.state == "yawn":
            # 伸懒腰：MP4 帧序列按原视频时长播放（''' + str(n) + ''' 帧 / ''' + str(DUR) + '''s）
            idx = int((time.time() - self._act_start) * (len(_YAWN_FRAMES) / ''' + str(DUR) + ''')) % len(_YAWN_FRAMES)
            return "yawn_%d" % idx, False'''
assert old in src
src = src.replace(old, new, 1)

# 4. paintEvent 仰头位移停用（MP4 自带动作）
old = '''        elif self.state == "yawn":
            oy -= 1.5                             # 哈欠时微微仰头'''
new = '''        elif False and self.state == "yawn":
            # 仰头位移已停用（MP4 帧序列自带动作）
            pass'''
assert old in src
src = src.replace(old, new, 1)

# 5. 调度时长固定为视频时长
old = '''            elif r < 0.30:
                self.state = "yawn"                 # 打哈欠（10%）
                nxt = random.randint(2800, 4000)'''
new = '''            elif r < 0.30:
                self.state = "yawn"                 # 伸懒腰（10%）
                self._act_start = time.time()
                nxt = 5040                          # 与参考视频时长一致'''
assert old in src
src = src.replace(old, new, 1)

ast.parse(src)
open(SRC, "w", encoding="utf-8", newline="\n").write(src)
print("yawn 帧序列替换完成（%d 帧 / %0.2fs），语法 OK" % (n, DUR))
