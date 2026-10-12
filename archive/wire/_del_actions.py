# -*- coding: utf-8 -*-
"""删除三个动作：歪头好奇(tilt) / 吓一跳(shake) / 开心跳(hop)。

- _pick_frame 三分支删除
- _schedule_act：tilt 分支删除，剩余权重等比重排至 100
- _tick：待办完成开心跳 / 紧急吓一跳 触发段删除
- paintEvent：shake/hop 位移分支删除
- ACTS 移除 tilt/shake/hop；旧帧数据保留（不再被引用）
"""
import ast

SRC = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\widget.py"

src = open(SRC, encoding="utf-8").read()

# 1. _pick_frame：tilt / shake / hop 分支删除
old = '''        if self.state == "tilt":
            # 歪头左 <-> 右
            return "tilt", int(t * 1.3) % 2 == 1
        if self.state == "shake":
            return "sit", False    # 抖动感由 paintEvent 的位移抖动实现
'''
assert old in src
src = src.replace(old, "", 1)
old = '''        if self.state == "hop":
            return "hover", False  # 开心跳时眯眯眼 ^^
'''
assert old in src
src = src.replace(old, "", 1)

# 2. paintEvent：shake / hop 位移分支删除
old = '''        elif self.state == "shake":
            # 抖毛：高频哆嗦
            ox += random.choice((-2, -1, 1, 2))
            oy += random.choice((-1, 0, 1))
'''
assert old in src
src = src.replace(old, "", 1)
old = '''        elif self.state == "hop":
            # 开心跳：连续小跳
            el = time.time() - self._act_start
            oy -= 6.0 * abs(math.sin(el * 5.5))
'''
assert old in src
src = src.replace(old, "", 1)

# 3. _schedule_act：tilt 分支删除 + 权重重排（删 tilt 15% 等比放大凑整）
old = '''            if r < 0.05:
                nxt = random.randint(4000, 9000)    # 安静地坐（5%）
            elif r < 0.20:
                self.state = "tilt"                 # 歪头好奇（15%）
                nxt = random.randint(3000, 5000)
            elif r < 0.30:
                self.state = "yawn"                 # 伸懒腰（10%）
                self._act_start = time.time()
                nxt = 5040                          # 与参考视频时长一致
            elif r < 0.38:
                self.state = "lick"                 # 舔爪（8%）
                self._act_start = time.time()
                nxt = 5040                          # 与参考视频时长一致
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
new = '''            if r < 0.06:
                nxt = random.randint(4000, 9000)    # 安静地坐（6%）
            elif r < 0.18:
                self.state = "yawn"                 # 伸懒腰（12%）
                self._act_start = time.time()
                nxt = 5040                          # 与参考视频时长一致
            elif r < 0.27:
                self.state = "lick"                 # 舔爪（9%）
                self._act_start = time.time()
                nxt = 5040                          # 与参考视频时长一致
            elif r < 0.39:
                nxt = self._start_yarn()            # 玩毛线球（12%）
            elif r < 0.51:
                nxt = self._start_eat()             # 吃饭（12%）
            elif r < 0.70:
                self.state = "lie"                  # 趴下休息（19%）
                nxt = random.randint(4000, 7000)
            elif r < 0.88:
                self.state = "laugh"                # 开怀大笑（18%）
                self._act_start = time.time()
                nxt = random.randint(2500, 3800)
            else:
                self.state = "cry"                  # 委屈哭泣（12%）
                self._act_start = time.time()
                nxt = random.randint(2800, 4200)'''
assert old in src
src = src.replace(old, new, 1)

# 4. _tick：待办完成开心跳 / 紧急吓一跳 触发段删除
old = '''            if new_done is not None and new_done > self._done_prev and idle:
                self._wake()                       # 完成啦：开心跳
                if self.state not in ACTS:
                    self.state = "hop"
                    self._act_start = time.time()
                    self._msg = "完成啦！"
                    self._msg_until = time.time() + 1.8
                    self._act_timer.start(1600)
            elif new_u > self._urgent and idle:
                self._wake()                       # 有急事：吓一跳
                if self.state not in ACTS:
                    self.state = "shake"
                    self._act_start = time.time()
                    self._msg = "有急事！！"
                    self._msg_until = time.time() + 1.8
                    self._act_timer.start(1600)
            self._urgent = new_u'''
new = '''            self._urgent = new_u'''
assert old in src
src = src.replace(old, new, 1)

# 5. ACTS 移除 tilt/shake/hop
old = '''ACTS = {"lie", "lick", "yawn", "tilt", "yarn", "laugh", "cry",
        "shake", "hop", "eat"}'''
new = '''ACTS = {"lie", "lick", "yawn", "yarn", "laugh", "cry", "eat"}'''
assert old in src
src = src.replace(old, new, 1)

ast.parse(src)
open(SRC, "w", encoding="utf-8", newline="\n").write(src)
print("tilt/shake/hop 三动作删除完成，语法 OK")
