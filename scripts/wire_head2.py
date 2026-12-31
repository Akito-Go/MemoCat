# -*- coding: utf-8 -*-
"""大头模式接入（分步幂等版）：每步独立验证写盘。"""
import ast

P = r"D:\workbuddy产出成果\MemoCat-main\src\memocat\pet.py"
APP = r"C:\Users\admincvft\AppData\Local\MemoCat\猫咪备忘录.exe"

src = open(P, encoding="utf-8").read()
step = []

# ---- 步骤 1：__init__ 标志 + 头部帧注册 ----
if "_head_mode" not in src:
    old = '''        self._stroll_paused = False  # 闲逛暂停态（保留方向，回坐姿做随机动作）'''
    assert old in src, "S1 锚点"
    new = old + '''
        self._head_mode = True       # 【大头模式】动作封存，只显示猫头
        for _i, _f in enumerate(self._head_frames()):
            FRAMES["head_%d" % _i] = _f'''
    src = src.replace(old, new, 1)
    step.append("S1 标志+注册")
else:
    step.append("S1 已存在")

# ---- 步骤 2：_head_frames 方法（插在 _pick_frame 前）----
if "def _head_frames" not in src:
    anchor = "    def _pick_frame(self):"
    assert anchor in src, "S2 锚点"
    method = '''    def _head_frames(self):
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

'''
    src = src.replace(anchor, method + anchor, 1)
    step.append("S2 _head_frames")
else:
    step.append("S2 已存在")

# ---- 步骤 3：_pick_frame 开头 head_mode 优先 ----
old3 = '''        t = self._t
        if self.dragging:'''
if "head_%d" not in src.split("def mouseReleaseEvent")[0].split("_tick")[0] or "if self._head_mode:" not in src:
    assert old3 in src, "S3 锚点"
    new3 = '''        if self._head_mode:
            # 大头模式：呼吸头部帧循环（动作封存）
            idx = int(time.time() * 12.0) % len(self._head_frames())
            return "head_%d" % idx, False
        t = self._t
        if self.dragging:'''
    src = src.replace(old3, new3, 1)
    step.append("S3 pick_frame")
else:
    step.append("S3 已存在")

# ---- 步骤 4：_schedule_act 封存 ----
if "【大头模式】动作封存" not in src:
    old4 = '''        if time.time() - self._last_active > 75:'''
    assert old4 in src, "S4 锚点"
    new4 = '''        if self._head_mode:
            return                                 # 【大头模式】动作封存
        if time.time() - self._last_active > 75:'''
    src = src.replace(old4, new4, 1)
    step.append("S4 schedule 封存")
else:
    step.append("S4 已存在")

# ---- 步骤 5：单击气泡 ----
if "小猫陪你看备忘录" not in src:
    old5 = '''        if not was_drag and event.button() == Qt.LeftButton:
            # 单击三态：未闲逛 -> 开始；走动中 -> 暂停（回坐姿做随机动作）；'''
    assert old5 in src, "S5 锚点"
    new5 = '''        if not was_drag and event.button() == Qt.LeftButton and self._head_mode:
            self._msg = "小猫陪你看备忘录~"
            self._msg_until = time.time() + 2.0
            self.update()
            return
        if not was_drag and event.button() == Qt.LeftButton:
            # 单击三态：未闲逛 -> 开始；走动中 -> 暂停（回坐姿做随机动作）；'''
    src = src.replace(old5, new5, 1)
    step.append("S5 单击气泡")
else:
    step.append("S5 已存在")

ast.parse(src)
open(P, "w", encoding="utf-8", newline="\n").write(src)
print("步骤:", step)
print("全部完成，语法 OK")
