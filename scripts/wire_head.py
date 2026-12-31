# -*- coding: utf-8 -*-
"""大头模式：只显示猫头（呼吸动画），动作全部封存，其他功能不变。

- _HEAD_FRAMES：idle 61 帧裁剪头部（x24-92, y0-54）等比放大到画布
- _pick_frame：head_mode 时返回头部帧（呼吸循环）
- _schedule_act：直接 return（动作封存，打盹/闲逛/随机动作全停）
- 单击：气泡"小猫陪你看备忘录~"（不触发动作）
- 拖拽：显示头部帧（挣扎动作封存）
"""
import ast
import re

P = r"D:\workbuddy产出成果\MemoCat-main\src\memocat\pet.py"
src = open(P, encoding="utf-8").read()

# 1. __init__ 加封装标志
old = '''        self._stroll_paused = False  # 闲逛暂停态（保留方向，回坐姿做随机动作）'''
new = '''        self._stroll_paused = False  # 闲逛暂停态（保留方向，回坐姿做随机动作）
        self._head_mode = True       # 【大头模式】动作封存，只显示猫头'''
assert old in src
src = src.replace(old, new, 1)

# 2. 头部帧生成 + _pick_frame 改造（挂在 _pick_frame 前）
old = '''    def _pick_frame(self):
        """返回 (帧名, 是否水平镜像)"""'''
new = '''    def _head_frames(self):
        """大头模式：idle 61 帧裁剪头部区域（x24-92, y0-54），等比放大+底部对齐"""
        seq = []
        for g in _SIT_MP4:
            sub = [r[24:92] for r in g[:54]]
            rows, cols = len(sub), max(len(r) for r in sub)
            scale = min(CH / rows, CW / cols)
            nr, nc = max(1, round(rows * scale)), max(1, round(cols * scale))
            out = []
            for gy in range(nr):
                sy = min(rows - 1, gy * rows // nr)
                line = sub[sy].ljust(cols, ".")
                out.append("".join(line[min(cols - 1, gx * cols // nc)] for gx in range(nc)))
            pad_x = (CW - nc) // 2
            pad_y = CH - nr                      # 下巴贴底
            canvas = [["."] * CW for _ in range(CH)]
            for y, r in enumerate(out):
                for x, c2 in enumerate(r):
                    canvas[y + pad_y][x + pad_x] = c2
            seq.append(["".join(r) for r in canvas])
        return seq

    def _pick_frame(self):
        """返回 (帧名, 是否水平镜像)"""'''
assert old in src
src = src.replace(old, new, 1)

# 3. _pick_frame 开头：head_mode 优先返回头部帧
old = '''        t = self._t
        if self.dragging:'''
new = '''        t = self._t
        if self._head_mode:
            # 大头模式：呼吸头部帧循环（动作封存）
            idx = int(time.time() * 12.0) % len(self._head_frames())
            return "head_%d" % idx, False
        if self.dragging:'''
assert old in src
src = src.replace(old, new, 1)

# 4. FRAMES 注册头部帧（构造后注册一次）
old = '''        self._stroll_phase = 0      # 闲逛帧相位（每 tick +1，均匀推进）'''
new = '''        self._stroll_phase = 0      # 闲逛帧相位（每 tick +1，均匀推进）
        for _i, _f in enumerate(self._head_frames()):
            FRAMES["head_%d" % _i] = _f'''
assert old in src
src = src.replace(old, new, 1)

# 5. _schedule_act：head_mode 封存（打盹/闲逛/随机动作全停）
old = '''        if time.time() - self._last_active > 75:
            if self._stroll_dir and not self._stroll_paused:
                return                             # 走动中不打断（不限时长）'''
new = '''        if self._head_mode:
            return                                 # 【大头模式】动作封存
        if time.time() - self._last_active > 75:
            if self._stroll_dir and not self._stroll_paused:
                return                             # 走动中不打断（不限时长）'''
assert old in src
src = src.replace(old, new, 1)

# 6. mouseReleaseEvent 单击：head_mode 只冒气泡
old = '''        if not was_drag and event.button() == Qt.LeftButton:
            # 单击三态：未闲逛 -> 开始；走动中 -> 暂停（回坐姿做随机动作）；
            # 暂停中 -> 恢复闲逛（记住方向继续走）
            if not self._stroll_dir:'''
new = '''        if not was_drag and event.button() == Qt.LeftButton and self._head_mode:
            self._msg = "小猫陪你看备忘录~"
            self._msg_until = time.time() + 2.0
            self.update()
            return
        if not was_drag and event.button() == Qt.LeftButton:
            # 单击三态：未闲逛 -> 开始；走动中 -> 暂停（回坐姿做随机动作）；
            # 暂停中 -> 恢复闲逛（记住方向继续走）
            if not self._stroll_dir:'''
assert old in src
src = src.replace(old, new, 1)

ast.parse(src)
open(P, "w", encoding="utf-8", newline="\n").write(src)
print("大头模式接入完成，语法 OK")
