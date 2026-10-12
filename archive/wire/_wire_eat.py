# -*- coding: utf-8 -*-
"""eat 动作替换：程序化食物 -> MP4 帧序列（25 帧 / 5.04s / 4.96fps）。"""
import ast

SRC = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\widget.py"
GRIDS = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\_eat_grids.json"

src = open(SRC, encoding="utf-8").read()
grids = ast.literal_eval(open(GRIDS, encoding="utf-8").read())
n = len(grids)
DUR = 5.04

# 1. _EAT_FRAMES 块插在 _CRY_FRAMES 列表闭合后
start = src.index("_CRY_FRAMES = [")
end = src.index("\n]\n", start) + len("\n]\n")
block = ("# ---- 吃饭帧序列：用户提供的吃鱼 MP4（%0.2fs/24fps）0.2s 间隔抽 %d 帧，\n"
         "#      逐帧采样（统一 bbox），替换原程序化食物（掉落/碎屑/飘心全在帧里）\n"
         "_EAT_FRAMES = [\n" % (DUR, n))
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
for _i, _f in enumerate(_EAT_FRAMES):
    FRAMES["eat_%d" % _i] = _f            # 吃饭 ''' + str(n) + ''' 帧循环（5.04s）'''
assert old in src
src = src.replace(old, new, 1)

# 3. _pick_frame eat 分支 -> 帧序列
old = '''        if self.state == "eat":
            el = time.time() - self._act_start
            if el < 0.9:
                return "sit", False                    # 看着食物落下来
            if el > 3.9:
                return "hover", False                  # 吃完满足地眯眼 ^^
            return ("eat_a" if int(el * 7) % 2 == 0 else "eat_b"), False   # 一口口咀嚼'''
new = '''        if self.state == "eat":
            # 吃饭：MP4 帧序列按原视频时长播放（''' + str(n) + ''' 帧 / ''' + str(DUR) + '''s）
            idx = int((time.time() - self._act_start) * (len(_EAT_FRAMES) / ''' + str(DUR) + ''')) % len(_EAT_FRAMES)
            return "eat_%d" % idx, False'''
assert old in src
src = src.replace(old, new, 1)

# 4. _start_eat：时长固定、去随机食物（帧自带）
old = '''    def _start_eat(self):
        """进入吃饭状态：随机一种食物从天上掉下来，返回该动作应持续的时间"""
        self.state = "eat"
        self._food = random.choice(list(FOOD_SPRITES.keys()))
        self._act_start = time.time()
        self._msg = "开饭啦！"
        self._msg_until = time.time() + 2.0
        return random.randint(4600, 5400)'''
new = '''    def _start_eat(self):
        """进入吃饭状态：MP4 帧序列播放（抱鱼啃食全程），返回该动作应持续的时间"""
        self.state = "eat"
        self._act_start = time.time()
        self._msg = "开饭啦！"
        self._msg_until = time.time() + 2.0
        return 5040                              # 与参考视频时长一致'''
assert old in src
src = src.replace(old, new, 1)

# 5. paintEvent 低头位移停用（MP4 自带动作）
old = '''        elif self.state == "eat":
            # 吃东西：一口一口低头
            el = time.time() - self._act_start
            if el >= 0.9:
                oy += 2.0 * abs(math.sin(el * 5.5))'''
new = '''        elif False and self.state == "eat":
            # 吃东西低头位移已停用（MP4 帧序列自带动作）
            pass'''
assert old in src
src = src.replace(old, new, 1)

# 6. paintEvent 程序化食物绘制停用
old = '''        # ---- 吃东西：食物从上方落下 → 低头一口口吃掉（自上而下变少）→ 碎屑 → 飘心
        if self.state == "eat" and self._food in FOOD_SPRITES:'''
new = '''        # ---- 吃东西：已改为 MP4 帧序列模式（_EAT_FRAMES 自带食物/爱心），
        #      程序化食物绘制停用，避免画两次
        if False and self.state == "eat" and self._food in FOOD_SPRITES:'''
assert old in src
src = src.replace(old, new, 1)

ast.parse(src)
open(SRC, "w", encoding="utf-8", newline="\n").write(src)
print("eat 帧序列替换完成（%d 帧 / %0.2fs），语法 OK" % (n, DUR))
