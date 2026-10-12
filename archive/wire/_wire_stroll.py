# -*- coding: utf-8 -*-
"""新增闲逛(stroll)动作：绿幕走路帧 + 窗口沿桌面横移，边缘掉头不限时长。

触发：无人理 75 秒 50% 概率（另一半打盹）/ 单击小猫；闲逛中单击停止。
安全写法：注册锚定 nap 行，reg 首尾带换行；逐锚点 assert。
"""
import ast
import json
import re

SRC = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\widget.py"
DATA = r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\_stroll_grids.json"

src = open(SRC, encoding="utf-8").read()
all_grids = json.load(open(DATA, encoding="utf-8"))
assert len(all_grids) == 61
# 闲逛循环只取行走段（帧 12-47，36 帧，侧身朝右）——移动中不播坐姿防滑行感
grids = all_grids[12:48]
n = len(grids)
assert n == 36
assert src.count("_STROLL_FRAMES = [") == 0

# 1. _STROLL_FRAMES 块插在 _NAP_FRAMES 列表闭合后
start = src.index("_NAP_FRAMES = [")
end = src.index("\n]\n", start) + len("\n]\n")
block = ("# ---- 闲逛帧序列：闲逛绿幕 MP4 行走段（" + str(n) + " 帧 / 12fps，侧身朝右）\n"
         "#      窗口沿桌面横移时循环播放；向左走时整帧镜像\n"
         "_STROLL_FRAMES = [\n")
for g in grids:
    block += "    [\n"
    for r in g:
        block += '        "%s",\n' % r
    block += "    ],\n"
block += "]\n"
src = src[:end] + "\n" + block + src[end:]

# 2. FRAMES 注册（锚定 nap 注册行）
anchor = '''    FRAMES["nap_%d" % _i] = _f           # 打盹 61 帧循环（5.04s）
'''
assert anchor in src
reg = '''
for _i, _f in enumerate(_STROLL_FRAMES):
    FRAMES["stroll_%d" % _i] = _f        # 闲逛 ''' + str(n) + ''' 帧循环（行走段）
'''
src = src.replace(anchor, anchor + reg, 1)

# 3. __init__ 标志
old = '''        self._act_start = 0.0       # 当前小动作（转圈等）起始时刻'''
new = '''        self._act_start = 0.0       # 当前小动作（转圈等）起始时刻
        self._stroll_dir = 0        # 闲逛方向：0=未闲逛 ±1=沿桌面左右走
        self._stroll_flip = False   # 闲逛朝向（向左走时镜像）'''
assert old in src
src = src.replace(old, new, 1)

# 4. _start_stroll / _stop_stroll（放在 _wake 前）
old = '''    def _wake(self):'''
new = '''    def _start_stroll(self):
        """单击触发：沿桌面左右闲逛（不限时长，走到屏幕边缘掉头）"""
        if self._stroll_dir:
            return
        self._act_timer.stop()
        self._stroll_dir = random.choice((-1, 1))
        self._stroll_flip = self._stroll_dir < 0
        self.state = "stroll"
        self._msg = "出去溜达~"
        self._msg_until = time.time() + 2.0
        self.update()

    def _stop_stroll(self):
        """停止闲逛：原地坐好，恢复动作调度"""
        self._stroll_dir = 0
        if self.state == "stroll":
            self.state = "sit"
        self._last_active = time.time()
        self._act_timer.start(random.randint(4000, 9000))
        self.update()

    def _wake(self):'''
assert old in src
src = src.replace(old, new, 1)

# 5. _schedule_act：75 秒 50/50 分流 + 闲逛中不打断
old = '''        if time.time() - self._last_active > 75:
            if self.state != "sleep":
                self.state = "sleep"
                self.update()
            return'''
new = '''        if time.time() - self._last_active > 75:
            if self._stroll_dir:
                return                             # 闲逛中不打断（不限时长）
            if self.state != "sleep":
                if random.random() < 0.5:
                    self.state = "sleep"
                else:
                    self._start_stroll()           # 与打盹各 50%
                self.update()
            return'''
assert old in src
src = src.replace(old, new, 1)

# 6. _pick_frame stroll 分支（dragging 之后、hovered 之前）
old = '''        if self.hovered:
            # 悬停待机：绿幕 MP4 坐姿帧序列'''
new = '''        if self._stroll_dir:
            # 闲逛：行走帧循环 + 沿桌面移动（朝向随方向镜像）
            idx = int(time.time() * 12.0) % len(_STROLL_FRAMES)
            return "stroll_%d" % idx, self._stroll_flip
        if self.hovered:
            # 悬停待机：绿幕 MP4 坐姿帧序列'''
assert old in src
src = src.replace(old, new, 1)

# 7. _tick：闲逛窗口移动 + 边界掉头
old = '''    def _tick(self):
        self._t += 0.30 if self.hovered else 0.14'''
new = '''    def _tick(self):
        self._t += 0.30 if self.hovered else 0.14
        if self._stroll_dir and not self.dragging:
            # 沿桌面横移（约 60px/s），到屏幕边缘掉头反向
            scr = QApplication.primaryScreen().availableGeometry()
            nx = self.x() + self._stroll_dir * 2
            if nx <= scr.left() + 2 or nx + self.width() >= scr.right() - 2:
                self._stroll_dir *= -1
                self._stroll_flip = not self._stroll_flip
                nx = self.x() + self._stroll_dir * 2
            self.move(nx, self.y())'''
assert old in src
src = src.replace(old, new, 1)

# 8. mouseReleaseEvent：单击切换闲逛
old = '''    def mouseReleaseEvent(self, event):
        was_drag = self.dragging
        self.dragging = False'''
new = '''    def mouseReleaseEvent(self, event):
        was_drag = self.dragging
        self.dragging = False
        if not was_drag and event.button() == Qt.LeftButton:
            # 单击：未闲逛 -> 开始闲逛；闲逛中 -> 停止
            if self._stroll_dir:
                self._stop_stroll()
            else:
                self._start_stroll()'''
assert old in src
src = src.replace(old, new, 1)

# 9. mouseMoveEvent：拖拽开始时停闲逛（拖拽优先）
old = '''            if not self.dragging and (event.globalPos() - self._press).manhattanLength() > 6:
                self.dragging = True
                self.panel.hide()'''
new = '''            if not self.dragging and (event.globalPos() - self._press).manhattanLength() > 6:
                self.dragging = True
                self.panel.hide()
                if self._stroll_dir:           # 拖拽覆盖闲逛：先停下
                    self._stroll_dir = 0
                    if self.state == "stroll":
                        self.state = "sit"'''
assert old in src
src = src.replace(old, new, 1)

# 10. _popup：闲逛中不弹面板（猫在走，面板会脱节）
old = '''        if self.underMouse() and not self.dragging:'''
new = '''        if self.underMouse() and not self.dragging and not self._stroll_dir:'''
assert old in src
src = src.replace(old, new, 1)

ast.parse(src)
open(SRC, "w", encoding="utf-8", newline="\n").write(src)
print("闲逛动作接入完成（%d 帧行走循环 + 窗口横移），语法 OK" % n)
