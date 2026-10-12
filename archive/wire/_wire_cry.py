# -*- coding: utf-8 -*-
"""把哭泣帧序列(_cry_grids.json 12 帧)接入 widget.py + 权重重排。"""
import ast

SRC = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\widget.py"
GRIDS = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\_cry_grids.json"

src = open(SRC, encoding="utf-8").read()
grids = ast.literal_eval(open(GRIDS, encoding="utf-8").read())
assert len(grids) == 12

# 1. _CRY_FRAMES 块插在 _LAUGH_FRAMES 列表闭合后
start = src.index("_LAUGH_FRAMES = [")
end = src.index("\n]\n", start) + len("\n]\n")
block = "# ---- 哭泣帧序列：哭猫 MP4（5s/24fps）去重抽 12 帧，逐帧采样（统一 bbox）\n_CRY_FRAMES = [\n"
for g in grids:
    block += "    [\n"
    for r in g:
        block += '        "%s",\n' % r
    block += "    ],\n"
block += "]\n"
src = src[:end] + "\n" + block + src[end:]

# 2. FRAMES 循环注册 cry
old = '''for _i, _f in enumerate(_LAUGH_FRAMES):
    FRAMES["laugh_%d" % _i] = _f          # 大笑 12 帧循环'''
new = old + '''
for _i, _f in enumerate(_CRY_FRAMES):
    FRAMES["cry_%d" % _i] = _f            # 哭泣 12 帧循环'''
assert old in src
src = src.replace(old, new, 1)

# 3. ACTS
old = '''ACTS = {"lie", "lick", "yawn", "tilt", "yarn", "laugh",
        "shake", "hop", "eat"}'''
new = '''ACTS = {"lie", "lick", "yawn", "tilt", "yarn", "laugh", "cry",
        "shake", "hop", "eat"}'''
assert old in src
src = src.replace(old, new, 1)

# 4. _pick_frame cry 分支
old = '''        if self.state == "laugh":'''
new = '''        if self.state == "cry":
            # 哭泣：抽泣帧序列循环
            idx = int((time.time() - self._act_start) * 7.0) % len(_CRY_FRAMES)
            return "cry_%d" % idx, False
        if self.state == "laugh":'''
assert old in src
src = src.replace(old, new, 1)

# 5. 权重重排
old = '''            if r < 0.13:
                nxt = random.randint(4000, 9000)    # 安静地坐（13%）
            elif r < 0.28:
                self.state = "tilt"                 # 歪头好奇（15%）
                nxt = random.randint(3000, 5000)
            elif r < 0.38:
                self.state = "yawn"                 # 打哈欠（10%）
                nxt = random.randint(2800, 4000)
            elif r < 0.55:
                self.state = "lick"                 # 舔爪（17%）
                nxt = random.randint(2500, 3800)
            elif r < 0.65:
                nxt = self._start_yarn()            # 玩毛线球（10%）
            elif r < 0.75:
                nxt = self._start_eat()             # 吃饭（10%）
            elif r < 0.92:
                self.state = "lie"                  # 趴下休息（17%）
                nxt = random.randint(4000, 7000)
            else:
                self.state = "laugh"                # 开怀大笑（8%）
                self._act_start = time.time()
                nxt = random.randint(2500, 3800)'''
new = '''            if r < 0.05:
                nxt = random.randint(4000, 9000)    # 安静地坐（5%）
            elif r < 0.20:
                self.state = "tilt"                 # 歪头好奇（15%）
                nxt = random.randint(3000, 5000)
            elif r < 0.30:
                self.state = "yawn"                 # 打哈欠（10%）
                nxt = random.randint(2800, 4000)
            elif r < 0.38:
                self.state = "lick"                 # 舔爪（8%）
                nxt = random.randint(2500, 3800)
            elif r < 0.48:
                nxt = self._start_yarn()            # 玩毛线球（10%）
            elif r < 0.58:
                nxt = self._start_eat()             # 吃饭（10%）
            elif r < 0.75:
                self.state = "lie"                  # 趴下休息（17%）
                nxt = random.randint(4000, 7000)
            elif r < 0.90:
                self.state = "laugh"                # 开怀大笑（15%）
                self._act_start = time.time()
                nxt = random.randint(2500, 3800)
            else:
                self.state = "cry"                  # 委屈哭泣（10%）
                self._act_start = time.time()
                nxt = random.randint(2800, 4200)'''
assert old in src
src = src.replace(old, new, 1)

# 6. docstring
old = "歪头/哈欠/舔爪/玩毛线球/吃饭/趴下休息/开怀大笑（伸懒腰、洗脸已删）"
new = "歪头/哈欠/舔爪/玩毛线球/吃饭/趴下休息/开怀大笑/委屈哭泣（伸懒腰、洗脸已删）"
assert old in src
src = src.replace(old, new, 1)

ast.parse(src)
open(SRC, "w", encoding="utf-8", newline="\n").write(src)
print("cry 接入 + 权重重排完成，语法 OK")
