# -*- coding: utf-8 -*-
"""桌面宠物小猫：动画调度、绘制、拖拽与右键菜单。"""
import math
import random
import time

from PyQt5.QtCore import Qt, pyqtSignal, QTimer, QPoint, QPointF, QRectF
from PyQt5.QtGui import QCursor, QColor, QPainter, QFont, QPen, QPixmap, QPainterPath
from PyQt5.QtWidgets import QApplication, QWidget

from .art import ACTS, CW, CH, _PX, _frames
from .art.cute_head import _CUTE_HEAD
from .config import CAT_W, CAT_H
from .draw import draw_pixels
from .editor import EditorWindow, completion, open_editor
from .reminders import HeadNote
from .head import expression, open_head
from .idle import HeadIdle, IdleFrame
from .interaction import DURATION, LINES, draw_prop, pose
from .style import action_menu, menu_icon
from .store import DataError, read_doc


class BallWidget(QWidget):
    """桌面宠物橘猫：眨眼/摆尾/踱步/打盹，悬停弹出备忘录面板"""

    dragFinished = pyqtSignal()

    def __init__(self, panel):
        super().__init__()
        self.panel = panel
        self.visibility_action = None
        self.settings_action = None
        self.quiet = False
        self._attention = False
        # 桌面宠物标准窗口组合：无边框 + 置顶 + 不进任务栏 + 真透明
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint |
                            Qt.Tool | Qt.CustomizeWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_NoSystemBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(CAT_W, CAT_H)
        self.hovered = False
        self.dragging = False
        self._drag_off = QPoint()
        self._press = QPoint()
        self.setCursor(Qt.PointingHandCursor)
        self._click_timer = QTimer(self)
        self._click_timer.setSingleShot(True)
        self._click_timer.setTimerType(Qt.PreciseTimer)
        self._click_timer.timeout.connect(lambda: self._interact("pet"))
        self._interaction = None
        self._interaction_start = 0.
        self._last_line = {}
        self._reminder = False
        self._double_click = False

        # ---- 宠物状态
        self.state = "sit"          # sit / sleep
        self._t = 0.0               # 动画相位（尾巴/呼吸/步伐）
        self._last_active = time.time()
        self._urgent = 0            # 未完成数（角标）
        self._msg = ""              # 头顶气泡文字
        self._msg_until = 0.0
        self._act_start = 0.0       # 当前小动作（转圈等）起始时刻
        self._stroll_dir = 0        # 闲逛方向：0=未闲逛 ±1=沿桌面左右走
        self._stroll_paused = False  # 闲逛暂停态（保留方向，回坐姿做随机动作）
        self._head_mode = True       # 猫头互动与历史全身动作独立
        for _i, _f in enumerate(self._head_frames()):
            _frames["head_%d" % _i] = _f
        self._head_pix = open_head()
        self._idle = HeadIdle(time.monotonic())
        self._idle_timer = QTimer(self)
        self._idle_timer.timeout.connect(self._sample_idle)
        self._completed = set()
        self._feedback_timer = QTimer(self)
        self._feedback_timer.setSingleShot(True)
        self._feedback_timer.timeout.connect(self._celebrate)
        completion().changed.connect(self._queue_completion)
        completion().added.connect(self._nod)
        self._blink_t0 = None
        self._blink_timer = QTimer(self)
        self._blink_timer.setSingleShot(True)
        self._blink_timer.timeout.connect(self._start_blink)
        self._message_timer = QTimer(self)
        self._message_timer.setSingleShot(True)
        self._message_timer.timeout.connect(self._clear_message)
        self.head_note = HeadNote(self, completion(), self._edit_note)
        self._badge_timer = QTimer(self)
        self._badge_timer.timeout.connect(self._refresh_badge)
        completion().refreshed.connect(self._refresh_badge)
        self._badge_timer.start(1000)
        self._refresh_badge()

        self._anim = QTimer(self)
        self._anim.timeout.connect(self._tick)
        if self._head_mode:
            self._blink_timer.start(random.randint(2000, 5000))
        else:
            self._anim.start(33)
        # 动作调度用同一个可重置的单次定时器（而不是 QTimer.singleShot），
        # 这样手动触发动作（如右键喂食）时能取消掉上一次待执行的调度，
        # 避免吃饭动画演到一半被旧的调度打断。
        self._act_timer = QTimer(self)
        self._act_timer.setSingleShot(True)
        self._act_timer.timeout.connect(self._schedule_act)
        self._schedule_act()

    def showEvent(self, event):
        super().showEvent(event)
        self._reset_idle()

    def hideEvent(self, event):
        self._idle_timer.stop()
        self._cancel_feedback()
        super().hideEvent(event)

    def _reset_idle(self):
        self._idle.reset(time.monotonic())
        if self._head_mode and self.isVisible() and not self.quiet:
            self._idle_timer.start(120)
        else:
            self._idle_timer.stop()
        self.update()

    def _sample_idle(self):
        if self.dragging or self._interaction or (self._msg and not self._reminder):
            return
        now = time.monotonic()
        old = self._idle.frame
        if self._reminder:
            # 短暂抬头，不移动窗口或抢占提醒气泡。
            t = min(1., (now - self._idle.active) / .55)
            frame = self._idle.frame = IdleFrame(drop=-2.5 * math.sin(math.pi * t) ** 2)
        else:
            delta = QCursor.pos() - self.frameGeometry().center()
            frame = self._idle.sample(now, (delta.x(), delta.y()), self.hovered or self.panel.isVisible())
        if frame != old:
            self.update()
        # 静止时仅采样，过渡期间才提速。熟睡时只需慢速呼吸。
        interval = 160 if frame.asleep else 40 if frame != old or frame.closed else 120
        if self._idle_timer.interval() != interval:
            self._idle_timer.setInterval(interval)

    def _can_respond(self):
        return (self._head_mode and self.isVisible() and not self.quiet and
                not self.dragging and not self._reminder and not self._click_timer.isActive())

    def _nod(self):
        if self._can_respond() and not self._interaction and not self._completed:
            self._interact("added")

    def _cancel_feedback(self):
        self._feedback_timer.stop()
        self._completed.clear()

    def _queue_completion(self, iid, done):
        if not done:
            self._completed.discard(iid)
            if not self._completed:
                self._feedback_timer.stop()
            if self._interaction in ("done", "urgent", "clear"):
                self._finish_interaction(interrupted=True)
            return
        if self._can_respond():
            self._completed.add(iid)
            self._feedback_timer.start(450)

    def _celebrate(self):
        ids = self._completed
        self._completed = set()
        if not self._can_respond() or self._interaction in ("pet", "eat", "yarn"):
            return
        try:
            items = read_doc()["items"]
        except DataError:
            return
        completed = [it for it in items if it.get("id") in ids and it.get("done")]
        if not completed:
            return
        if all(it.get("done") for it in items):
            self._interact("clear")
        elif any(it.get("urgency") == 0 for it in completed):
            self._interact("urgent")
        else:
            self._interact("done")

    # ---------------- 大头模式眨眼
    def _start_blink(self):
        if self._idle.frame.closed or self._reminder:
            self._blink_timer.start(random.randint(2000, 5500))
            return
        self._blink_t0 = time.monotonic()
        self._anim.start(33)

    def _blink_frac(self):
        if self._blink_t0 is None:
            return None
        # 300 ms 内先闭眼再睁开，绘制本身不负责调度。
        return max(0.0, 1.0 - abs((time.monotonic() - self._blink_t0) / 0.15 - 1.0))

    def _edit_note(self, iid):
        open_editor()
        window = EditorWindow._inst
        if window is not None:
            window._edit(iid)

    def _refresh_badge(self):
        try:
            items = read_doc()["items"]
        except DataError:
            return  # 读取失败时保留上一次的有效数量
        now = time.time() * 1000
        pending = [i for i in items if not i.get("done")]
        self.head_note.refresh(pending)
        attention = any(i.get("urgency") == 0 or
                        (i.get("remindAt") is not None and i["remindAt"] <= now)
                        for i in pending)
        if (len(pending), attention) != (self._urgent, self._attention):
            self._urgent, self._attention = len(pending), attention
            self.update()

    def _interact(self, kind):
        if self.dragging or self._reminder:
            return
        self._reset_idle()
        self._click_timer.stop()
        self._blink_timer.stop()
        self._blink_t0 = None
        choices = [line for line in LINES[kind] if line != self._last_line.get(kind)]
        self._last_line[kind] = random.choice(choices)
        self.show_message(self._last_line[kind])
        self._interaction = kind
        self.head_note.hide()
        self._interaction_start = time.monotonic()
        self._anim.start(33)

    def _finish_interaction(self, interrupted=False):
        if interrupted and self._head_mode and not self._reminder:
            self._message_timer.stop()
            self._clear_message()
        if not self._interaction:
            return
        self._interaction = None
        self.head_note.reposition()
        self._blink_timer.start(random.randint(2000, 5500))
        if not self.dragging:
            self._anim.stop()
        self.update()

    def set_quiet(self, quiet):
        self.quiet = quiet
        self._reset_idle()
        if quiet:
            self._cancel_feedback()
            if self._interaction in ("added", "done", "urgent", "clear"):
                self._finish_interaction(interrupted=True)
        if quiet and not self._reminder:
            self._message_timer.stop()
            self._clear_message()

    def set_size_percent(self, percent):
        self.panel.hide()
        self.setFixedSize(round(CAT_W * percent / 100), round(CAT_H * percent / 100))
        self.update()

    def show_message(self, text, *, reminder=False):
        if reminder:
            self._reset_idle()
            self._cancel_feedback()
            if self._blink_t0 is not None:
                self._blink_t0 = None
                self._blink_timer.start(random.randint(2000, 5500))
            self._click_timer.stop()
            self._finish_interaction(interrupted=True)
        elif self._reminder or self.quiet:
            return
        self._reminder = reminder
        self._msg = text
        self.head_note.hide()
        self._msg_until = time.time() + 2.0
        self._message_timer.start(2000)
        self.update()

    def _clear_message(self):
        self._reminder = False
        self._msg = ""
        self.head_note.reposition()
        self.update()

    def _start_eat(self):
        """进入吃饭状态：MP4 帧序列播放（抱鱼啃食全程），返回该动作应持续的时间"""
        self.state = "eat"
        self._act_start = time.time()
        self.show_message("开饭啦！")
        return 5040                              # 与参考视频时长一致

    def _start_yarn(self):
        """进入玩毛线球状态：球在猫面前来回滚、边滚边蹦，返回该动作应持续的时间"""
        self.state = "yarn"
        self._act_start = time.time()
        self.show_message("毛线球！")
        return 5040                              # 与参考视频时长一致

    def _play_yarn(self):
        """立刻玩毛线球（右键菜单触发）——重置调度定时器，保证这段演完整"""
        if self._head_mode:
            self._interact("yarn")
            return
        self._last_active = time.time()            # 顺手把它从打盹里叫醒
        nxt = self._start_yarn()
        self.update()
        self._act_timer.start(nxt)

    def _feed(self):
        """立刻喂它一顿（右键菜单触发）——重置调度定时器，保证这顿饭演完整"""
        if self._head_mode:
            self._interact("eat")
            return
        self._last_active = time.time()            # 顺手把它从打盹里叫醒
        nxt = self._start_eat()
        self.update()
        self._act_timer.start(nxt)

    def _schedule_act(self):
        """无人理睬 75 秒后趴下打盹；otherwise 大部分时间安静坐着，
        偶尔做点符合"桌面小猫"气质的动作：
        歪头/哈欠/舔爪/玩毛线球/吃饭/趴下休息/开怀大笑/委屈哭泣（伸懒腰、洗脸已删）"""
        if self._head_mode:
            # 猫头空闲表情独立调度，不启动历史全身动作。
            self._act_timer.stop()
            return
        if time.time() - self._last_active > 75:
            if self._stroll_dir and not self._stroll_paused:
                return                             # 走动中不打断（不限时长）
            if self.state != "sleep":
                if random.random() < 0.5:
                    self.state = "sleep"
                elif not self._stroll_dir:
                    self._start_stroll()           # 与打盹各 50%（暂停态不重开）
                self.update()
            return
        if self.state in ACTS:
            self.state = "sit"                      # 动作做完回坐姿
            nxt = random.randint(4000, 9000)
        else:
            # 坐好模式：大部分时间安静地坐着，偶尔做点小动作
            self._act_start = time.time()
            r = random.random()
            if r < 0.14:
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
                nxt = random.randint(2800, 4200)
        self.update()
        self._act_timer.start(nxt)

    def _start_stroll(self):
        """单击触发：沿桌面左右闲逛（不限时长，走到屏幕边缘掉头）"""
        if self._head_mode:
            return                             # 头像模式不闲逛
        if self._stroll_dir:
            return
        self._act_timer.stop()
        self._stroll_paused = False
        self._stroll_dir = random.choice((-1, 1))
        self.state = "stroll"
        self._msg = "出去溜达~"
        self._msg_until = time.time() + 2.0
        self.update()

    def _stop_stroll(self):
        """停止闲逛：原地坐好，恢复动作调度"""
        self._stroll_dir = 0
        self._stroll_paused = False
        if self.state == "stroll":
            self.state = "sit"
        self._last_active = time.time()
        self._act_timer.start(random.randint(4000, 9000))
        self.update()

    def _wake(self):
        self._last_active = time.time()
        if self._head_mode:
            if self._idle.frame.closed:
                self._idle.wake(time.monotonic())
                self._sample_idle()
            return
        if self.state == "sleep":
            self.state = "yawn"                    # 睡醒先打个哈欠再坐好
            self._act_start = time.time()
            self._act_timer.start(2200)
            self.update()

    def _tick(self):
        self._t += 0.30 if self.hovered else 0.14
        if self._head_mode and self._stroll_dir:
            # 头像模式：清掉残留闲逛状态
            self._stroll_dir = 0
            self._stroll_paused = False
            self.state = "sit"
        if self._stroll_dir and not self.dragging and not self._stroll_paused:
            # 沿桌面横移（约 60px/s），到屏幕边缘掉头反向
            scr = QApplication.primaryScreen().availableGeometry()
            nx = self.x() + self._stroll_dir * 2
            if nx <= scr.left() + 2 or nx + self.width() >= scr.right() - 2:
                self._stroll_dir *= -1            # 掉头：换向另一套帧集
                nx = self.x() + self._stroll_dir * 2
            self.move(nx, self.y())
        if self._head_mode:
            if self._interaction and time.monotonic() - self._interaction_start >= DURATION[self._interaction]:
                self._finish_interaction()
            if self._blink_t0 is not None and time.monotonic() - self._blink_t0 >= 0.30:
                self._blink_t0 = None
                self._blink_timer.start(random.randint(2000, 5500))
            if self._blink_t0 is None and not self.dragging and not self._interaction:
                self._anim.stop()
        self.update()

    # ---------------- 像素小猫渲染
    def _head_frames(self):
        """大头模式：Q版可爱猫头（cute_head，手工像素画，正面朝屏幕），
        等比缩到 62% 居中，静止单帧——没有任何动作"""
        seq = []
        for g in (_CUTE_HEAD,):
            # 只给备用像素猫头的副本加高光，保留原始帧。
            g = list(g)
            for x in (13, 27):
                g[17] = g[17][:x] + "WWKW" + g[17][x + 4:]
                g[18] = g[18][:x] + "WW" + g[18][x + 2:]
            rows, cols = len(g), max(len(r) for r in g)
            scale = min(CH / rows, CW / cols) * 0.62   # 缩小：约六成大小
            nr, nc = max(1, round(rows * scale)), max(1, round(cols * scale))
            out = []
            for gy in range(nr):
                sy = min(rows - 1, gy * rows // nr)
                line = g[sy].ljust(cols, ".")
                out.append("".join(line[min(cols - 1, gx * cols // nc)] for gx in range(nc)))
            pad_x = (CW - nc) // 2
            pad_y = (CH - nr) // 2               # 垂直居中
            canvas = [["."] * CW for _ in range(CH)]
            for y, r in enumerate(out):
                for x, c2 in enumerate(r):
                    canvas[y + pad_y][x + pad_x] = c2
            seq.append(["".join(r) for r in canvas])
        return seq

    def _pick_frame(self):
        """返回 (帧名, 是否水平镜像)"""
        if self._head_mode:
            # 大头模式：固定正面猫头单帧，完全静止
            return "head_0", False
        from .art.animations import SEQUENCES

        timed = ("lick", "cry", "laugh", "yawn", "yarn", "eat")
        if self.dragging:
            name = "struggle"
        elif self._stroll_dir and not self._stroll_paused:
            name = "strollL" if self._stroll_dir < 0 else "strollR"
        elif self.hovered:
            name = "hovermp4"
        elif self.state == "lie":
            return ("lie" if int(self._t * 1.1) % 2 == 0 else "lie_b"), False
        elif self.state in timed:
            name = self.state
        else:
            name = "nap" if self.state == "sleep" else "idle"

        count = len(SEQUENCES[name])
        elapsed = time.time()
        if name in timed:
            elapsed -= self._act_start
        fps = 7.0 if name in ("cry", "laugh") else 12.0
        if name in ("yarn", "eat"):
            fps = count / 5.04
        return f"{name}_{int(elapsed * fps) % count}", False

    def _draw_drag(self, p, x, y, width, height):
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        lift = 2.5 * math.sin(self._t)
        drop = QPainterPath()
        drop.moveTo(0, -5)
        drop.cubicTo(-1, -3, -3, -1, -3, 1)
        drop.cubicTo(-3, 5, 3, 5, 3, 1)
        drop.cubicTo(3, -1, 1, -3, 0, -5)
        for side, edge in ((-1, x), (1, x + width)):
            p.save()
            cx = max(4, min(CAT_W - 4, edge + side * 6))
            p.translate(cx, y + height * .46 - lift)
            p.rotate(side * 24)
            p.setPen(QPen(QColor("#388BAF"), .8))
            p.setBrush(QColor("#89DAF7"))
            p.drawPath(drop)
            p.setPen(Qt.NoPen)
            p.setBrush(Qt.white)
            p.drawEllipse(QPointF(-1, .5), .8, 1.2)
            p.restore()
        if not self._msg:
            p.setPen(QPen(QColor("#DC4840"), 2.3, Qt.SolidLine, Qt.RoundCap))
            top = max(2, y - 12 - lift * .5)
            for side in (-1, 1):
                cx = x + width / 2 + side * 2.5
                p.drawLine(QPointF(cx + side, top), QPointF(cx, top + 5))
                p.drawPoint(QPointF(cx, top + 8.5))
        p.restore()

    def paintEvent(self, event):
        p = QPainter(self)
        # 所有道具、角标和气泡共享原始坐标系，按实际显示分辨率渲染猫头。
        w, h = CAT_W, CAT_H
        zoom = min(self.width() / w, self.height() / h)
        p.translate((self.width() - w * zoom) / 2, (self.height() - h * zoom) / 2)
        p.scale(zoom, zoom)
        t = self._t

        if self._head_mode and not self._head_pix.isNull():
            # 只变换猫头和眼皮，气泡、角标和窗口位置固定。
            pm = self._head_pix
            fw = int(w * 0.50)
            fh = int(fw * pm.height() / pm.width())
            ox = (w - fw) // 2
            oy = (h - fh) // 2
            p.save()
            idle = self._idle.frame if not self.dragging else IdleFrame()
            center = QPointF(ox + fw / 2, oy + fh / 2)
            frac = max(self._blink_frac() or 0., idle.closed)
            dy, angle = idle.drop, idle.angle
            if self._interaction:
                progress = min(1., (time.monotonic() - self._interaction_start) / DURATION[self._interaction])
                dy, angle, frac = pose(self._interaction, progress)
            if dy or angle:
                p.translate(center.x(), center.y() + dy)
                p.rotate(angle)
                p.translate(-center)
            happy = self._interaction in ("pet", "eat", "done", "urgent", "clear")
            ears = idle.ear
            if self._interaction == "pet" and not self.quiet:
                spread = round(3 * frac)
                ears = (spread, spread)
            pm = expression(frac, happy, round(fw * zoom * self.devicePixelRatioF()),
                            idle.gaze, ears)
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            p.drawPixmap(QRectF(ox, oy, fw, fh), pm, QRectF(pm.rect()))
            p.restore()
            if self._interaction:
                draw_prop(p, self._interaction, progress, center)
            elif idle.asleep:
                p.save()
                p.setPen(QColor("#80708F"))
                font = QFont()
                font.setBold(True)
                for size, x, y, letter in ((9, 20, 31, "z"), (12, 11, 24, "Z")):
                    font.setPixelSize(size)
                    p.setFont(font)
                    p.drawText(QPointF(x, y + idle.drop), letter)
                p.restore()
        else:
            fname, flip = self._pick_frame()
            frame = _frames[fname]                # 帧名 -> 像素矩阵（切勿传名字本身）
            fw, fh = CW * _PX, CH * _PX

            # 呼吸/走路/挣扎/转圈 的整体位移
            oy = h - fh - 3
            ox = (w - fw) // 2
            if self.state == "chase":
                # 追尾巴：小圈转 + 蹦跳
                el = time.time() - self._act_start
                ox += 6.0 * math.sin(el * 7.0)
                oy -= 2.0 * abs(math.sin(el * 7.0))
            elif self.state != "sit":
                oy += 1.0 * math.sin(t * 1.6)

            draw_pixels(p, frame, int(ox), int(oy), flip)

        if self.dragging:
            # 像素回退帧自带透明边距，特效以可见猫头为准。
            if self._head_mode and self._head_pix.isNull():
                ox += fw * .19
                oy += fh * .19
                fw *= .62
                fh *= .62
            self._draw_drag(p, ox, oy, fw, fh)

        # ---- 闲逛特效：向左飘灰色音符 / 向右飘粉色小花（随行走闪动）
        if self._stroll_dir:
            import math as _m
            base = time.time() * 2.2
            side = 27 if self._stroll_dir < 0 else -27   # 特效从猫身侧冒出
            p.setRenderHint(QPainter.Antialiasing)
            for j in range(3):
                ph = base + j * 2.1
                fx = ox + fw * 0.5 + side + 6.0 * _m.sin(ph * 0.8)
                fy = oy + fh - 12 - 62 * ((ph * 0.45) % 1.0)   # 从猫脚边纵向飘到头顶上方
                if self._stroll_dir < 0:
                    # 音符：符杆 + 符头（蓝色）
                    p.setPen(QPen(QColor("#8fd0f0"), 2, Qt.SolidLine, Qt.RoundCap))
                    p.drawLine(int(fx), int(fy), int(fx + 4), int(fy - 6))
                    p.setBrush(QColor("#8fd0f0"))
                    p.setPen(Qt.NoPen)
                    p.drawEllipse(QPointF(fx, fy), 2.4, 1.8)
                else:
                    # 粉色小花：五瓣 + 花心
                    p.setBrush(QColor("#f7b8cd"))
                    p.setPen(Qt.NoPen)
                    for ang in range(5):
                        ax = fx + 3.2 * _m.cos(ang * 1.2566)
                        ay = fy + 3.2 * _m.sin(ang * 1.2566)
                        p.drawEllipse(QPointF(ax, ay), 2.0, 2.0)
                    p.setBrush(QColor("#f5d76e"))
                    p.drawEllipse(QPointF(fx, fy), 1.8, 1.8)

        # ---- 打盹冒 Zzz
        if self.state == "sleep":
            p.setPen(QPen(QColor("#8a94a6"), 2, Qt.SolidLine, Qt.RoundCap))
            f = QFont()
            f.setBold(True)
            f.setPixelSize(12)
            p.setFont(f)
            rise = (t * 8) % 14
            p.setOpacity(max(0.0, 1.0 - rise / 14.0))
            p.drawText(QPointF(w - 26, 18 - rise), "Z")
            p.drawText(QPointF(w - 14, 10 - rise), "z")
            p.setOpacity(1.0)

        # ---- 头顶气泡（喂食/玩毛线球等事件的短暂提示）
        if self._msg and time.time() < self._msg_until:
            p.setRenderHint(QPainter.Antialiasing)
            # 角标位于猫耳旁，正常猫头上方可用整行宽度。
            limit = w if self._head_mode and not self._head_pix.isNull() else w - 22
            f = QFont()
            f.setBold(True)
            f.setPixelSize(12)
            p.setFont(f)
            text_width = p.fontMetrics().horizontalAdvance(self._msg)
            scale = min(1.0, (limit - 10) / max(1, text_width))
            width = text_width * scale + 10
            height = p.fontMetrics().height() + 4
            p.save()
            p.translate(limit / 2, height / 2)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#FFFCF7"))
            p.drawRoundedRect(QRectF(-width / 2, -height / 2, width, height), 8, 8)
            p.setPen(QColor("#51463C"))
            p.scale(scale, scale)
            p.drawText(QRectF(-width / (2 * scale), -height / 2, width / scale, height), Qt.AlignCenter, self._msg)
            p.restore()
        elif self._msg:
            self._msg = ""

        # ---- 待办角标（大头模式时贴在猫头右上角）
        if self._urgent > 0:
            if self._head_mode and not self._head_pix.isNull():
                bx, by = ox + fw - 3, oy + 3
            else:
                bx, by = w - 12, 12
            p.setRenderHint(QPainter.Antialiasing)
            f = QFont()
            f.setBold(True)
            f.setPixelSize(11)
            p.setFont(f)
            text = str(self._urgent) if self._urgent < 100 else "99+"
            width = max(18, p.fontMetrics().horizontalAdvance(text) + 8)
            # 固定靠近猫耳的左边缘，多位数向外扩展。
            rect = QRectF(min(bx - 9, w - width - 2), by - 9, width, 18)
            p.setPen(QPen(QColor(255, 255, 255, 230), 1.6))
            p.setBrush(QColor("#DC2626" if self._attention else "#BC4A0D"))
            p.drawRoundedRect(rect, 9, 9)
            p.setPen(Qt.white)
            p.drawText(rect, Qt.AlignCenter, text)

    def hide_pet(self):
        self._finish_interaction(interrupted=True)
        self.panel.hide()
        self.hide()
        for timer in (self._click_timer, self._blink_timer, self._anim,
                      self._badge_timer, self._message_timer, self._act_timer):
            timer.stop()
        self._blink_t0 = None
        self._clear_message()

    def show_pet(self):
        self._refresh_badge()
        self._badge_timer.start(1000)
        self._blink_timer.start(random.randint(2000, 5000))
        self.show()

    # ---------------- 交互
    def enterEvent(self, event):
        self.hovered = True
        self._wake()
        self.update()
        self.panel.cancel_hide()
        QTimer.singleShot(120, self._popup)

    def _popup(self):
        if self.isVisible() and self.underMouse() and not self.dragging and not (self._stroll_dir and not self._stroll_paused):
            self.panel.popup_at(self)

    def leaveEvent(self, event):
        self.hovered = False
        self.update()
        self.panel.schedule_hide()

    def mousePressEvent(self, event):
        self._wake()
        if event.button() == Qt.LeftButton:
            self._double_click = False
            self.dragging = False
            self._drag_off = event.globalPos() - self.pos()
            self._press = event.globalPos()

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.LeftButton:
            if not self.dragging and (event.globalPos() - self._press).manhattanLength() > 6:
                self._click_timer.stop()
                self.dragging = True
                self._reset_idle()
                self._cancel_feedback()
                self._finish_interaction(interrupted=True)
                self._anim.start(33)
                self.panel.hide()
                if self._stroll_dir:           # 拖拽覆盖闲逛：先停下
                    self._stroll_dir = 0
                    if self.state == "stroll":
                        self.state = "sit"
            if self.dragging:
                self.move(event.globalPos() - self._drag_off)

    def mouseReleaseEvent(self, event):
        was_drag = self.dragging
        self.dragging = False
        if was_drag:
            self._reset_idle()
            self.dragFinished.emit()
            self.head_note.reposition()
            self.update()
        if event.button() == Qt.LeftButton and self._double_click:
            self._double_click = False
            return
        if not was_drag and event.button() == Qt.LeftButton and self._head_mode:
            self._click_timer.start(QApplication.doubleClickInterval())
            return
        if not was_drag and event.button() == Qt.LeftButton:
            # 单击三态：未闲逛 -> 开始；走动中 -> 暂停（回坐姿做随机动作）；
            # 暂停中 -> 恢复闲逛（记住方向继续走）
            if not self._stroll_dir:
                self._start_stroll()
            elif self._stroll_paused:
                self._stroll_paused = False
                self._act_timer.stop()
                self.state = "stroll"
                self._msg = "继续溜达~"
                self._msg_until = time.time() + 1.5
                self.update()
            else:
                self._stroll_paused = True
                self.state = "sit"
                self._last_active = time.time()
                self._act_timer.start(random.randint(2000, 5000))
                self._msg = "先歇会儿~"
                self._msg_until = time.time() + 1.5
                self.update()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._click_timer.stop()
            self._finish_interaction(interrupted=True)
            self._double_click = True
            self._press = event.globalPos()
            self._drag_off = event.globalPos() - self.pos()
            open_editor()

    def contextMenuEvent(self, event):
        self._click_timer.stop()
        menu = action_menu()
        menu.addAction(menu_icon("book"), "打开编辑器", open_editor)
        menu.addSeparator()
        menu.addAction(menu_icon("food"), "喂它吃饭", self._feed)
        menu.addAction(menu_icon("yarn"), "玩毛线球", self._play_yarn)
        menu.addSeparator()
        if self.settings_action is not None:
            menu.addAction(self.settings_action)
        if self.visibility_action is not None and self.visibility_action.isEnabled():
            menu.addAction(self.visibility_action)
        menu.addAction(menu_icon("exit"), "退出猫咪备忘录", QApplication.instance().quit)
        menu.exec_(event.globalPos())
