# -*- coding: utf-8 -*-
"""权重调整：安静坐 14% / 舔爪 14%，其余六个动作各 12%（合计 100）。"""
import ast

SRC = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\widget.py"

src = open(SRC, encoding="utf-8").read()
old = '''            if r < 0.06:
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
new = '''            if r < 0.14:
                nxt = random.randint(4000, 9000)    # 安静地坐（14%）
            elif r < 0.26:
                self.state = "yawn"                 # 伸懒腰（12%）
                self._act_start = time.time()
                nxt = 5040                          # 与参考视频时长一致
            elif r < 0.40:
                self.state = "lick"                 # 舔爪（14%）
                self._act_start = time.time()
                nxt = 5040                          # 与参考视频时长一致
            elif r < 0.52:
                nxt = self._start_yarn()            # 玩毛线球（12%）
            elif r < 0.64:
                nxt = self._start_eat()             # 吃饭（12%）
            elif r < 0.76:
                self.state = "lie"                  # 趴下休息（12%）
                nxt = random.randint(4000, 7000)
            elif r < 0.88:
                self.state = "laugh"                # 开怀大笑（12%）
                self._act_start = time.time()
                nxt = random.randint(2500, 3800)
            else:
                self.state = "cry"                  # 委屈哭泣（12%）
                self._act_start = time.time()
                nxt = random.randint(2800, 4200)'''
assert old in src
src = src.replace(old, new, 1)

ast.parse(src)
open(SRC, "w", encoding="utf-8", newline="\n").write(src)
print("权重调整完成，语法 OK")
