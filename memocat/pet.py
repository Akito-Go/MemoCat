# -*- coding: utf-8 -*-
"""桌面宠物小猫：动画调度、绘制、拖拽与右键菜单。"""
import math
import random
import time

from PyQt5.QtCore import Qt, QTimer, QPoint, QPointF, QRectF
from PyQt5.QtGui import QColor, QPainter, QFont, QPen, QPainterPath
from PyQt5.QtWidgets import QApplication, QWidget, QMenu

from .art import (
    ACTS, FRAMES, CW, CH, _PX, PALETTE,
    _STRUGGLE_FRAMES, _STROLL_FRAMES_L, _STROLL_FRAMES_R,
    _HOVER_MP4, _LICK_FRAMES, _CRY_FRAMES, _LAUGH_FRAMES,
    _YAWN_FRAMES, _YARN_FRAMES, _EAT_FRAMES, _NAP_FRAMES, _SIT_MP4,
)
from .config import CAT_W, CAT_H
from .draw import (
    draw_pixels, draw_sprite, FOOD_SPRITES, FOOD_PX, _SP_HEART, PAL_HEART,
)
from .editor import open_editor
from .store import read_doc


class BallWidget(QWidget):
    """桌面宠物橘猫：眨眼/摆尾/踱步/打盹，悬停弹出备忘录面板"""

    def __init__(self, panel):
        super().__init__()
        self.panel = panel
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
        self.setToolTip("喵～ 悬停浏览备忘录 · 双击打开编辑器 · "
                        "右键喂食/玩毛线球 · 可拖拽")

        # ---- 宠物状态
        self.state = "sit"          # sit / sleep
        self._t = 0.0               # 动画相位（尾巴/呼吸/步伐）
        self._blink = 0             # 1 = 眨眼帧
        self._last_active = time.time()
        self._urgent = 0            # 待办紧急数（角标）
        self._done_prev = None      # 已完成待办数（None=尚未校准基线）
        self._msg = ""              # 头顶气泡文字
        self._food = ""             # 当前正在吃的食物（fish/bowl/chicken）
        self._msg_until = 0.0
        self._act_start = 0.0       # 当前小动作（转圈等）起始时刻
        self._stroll_dir = 0        # 闲逛方向：0=未闲逛 ±1=沿桌面左右走

        self._anim = QTimer(self)
        self._anim.timeout.connect(self._tick)
        self._anim.start(33)
        # 动作调度用同一个可重置的单次定时器（而不是 QTimer.singleShot），
        # 这样手动触发动作（如右键喂食）时能取消掉上一次待执行的调度，
        # 避免吃饭动画演到一半被旧的调度打断。
        self._act_timer = QTimer(self)
        self._act_timer.setSingleShot(True)
        self._act_timer.timeout.connect(self._schedule_act)
        self._schedule_blink()
        self._schedule_act()

    # ---------------- 行为调度
    def _schedule_blink(self):
        QTimer.singleShot(random.randint(2200, 6000), self._do_blink)

    def _do_blink(self):
        self._blink = 1
        self.update()
        QTimer.singleShot(140, self._end_blink)

    def _end_blink(self):
        self._blink = 0
        self.update()
        self._schedule_blink()

    def _start_eat(self):
        """进入吃饭状态：MP4 帧序列播放（抱鱼啃食全程），返回该动作应持续的时间"""
        self.state = "eat"
        self._act_start = time.time()
        self._msg = "开饭啦！"
        self._msg_until = time.time() + 2.0
        return 5040                              # 与参考视频时长一致

    def _start_yarn(self):
        """进入玩毛线球状态：球在猫面前来回滚、边滚边蹦，返回该动作应持续的时间"""
        self.state = "yarn"
        self._act_start = time.time()
        self._msg = "毛线球！"
        self._msg_until = time.time() + 2.0
        return 5040                              # 与参考视频时长一致

    def _play_yarn(self):
        """立刻玩毛线球（右键菜单触发）——重置调度定时器，保证这段演完整"""
        self._last_active = time.time()            # 顺手把它从打盹里叫醒
        nxt = self._start_yarn()
        self.update()
        self._act_timer.start(nxt)

    def _feed(self):
        """立刻喂它一顿（右键菜单触发）——重置调度定时器，保证这顿饭演完整"""
        self._last_active = time.time()            # 顺手把它从打盹里叫醒
        nxt = self._start_eat()
        self.update()
        self._act_timer.start(nxt)

    def _schedule_act(self):
        """无人理睬 75 秒后趴下打盹；otherwise 大部分时间安静坐着，
        偶尔做点符合"桌面小猫"气质的动作：
        歪头/哈欠/舔爪/玩毛线球/吃饭/趴下休息/开怀大笑/委屈哭泣（伸懒腰、洗脸已删）"""
        if time.time() - self._last_active > 75:
            if self._stroll_dir:
                return                             # 闲逛中不打断（不限时长）
            if self.state != "sleep":
                if random.random() < 0.5:
                    self.state = "sleep"
                else:
                    self._start_stroll()           # 与打盹各 50%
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
        if self._stroll_dir:
            return
        self._act_timer.stop()
        self._stroll_dir = random.choice((-1, 1))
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

    def _wake(self):
        self._last_active = time.time()
        if self.state == "sleep":
            self.state = "yawn"                    # 睡醒先打个哈欠再坐好
            self._act_start = time.time()
            self._act_timer.start(2200)
            self.update()

    def _tick(self):
        self._t += 0.30 if self.hovered else 0.14
        if self._stroll_dir and not self.dragging:
            # 沿桌面横移（约 60px/s），到屏幕边缘掉头反向
            scr = QApplication.primaryScreen().availableGeometry()
            nx = self.x() + self._stroll_dir * 2
            if nx <= scr.left() + 2 or nx + self.width() >= scr.right() - 2:
                self._stroll_dir *= -1            # 掉头：换向另一套帧集
                nx = self.x() + self._stroll_dir * 2
            self.move(nx, self.y())
        # 每秒刷新一次待办统计（角标）；新增紧急待办吓一跳，完成待办开心跳
        if int(self._t * 30) % 30 == 0:
            try:
                _items = read_doc()["items"]
                new_u = sum(1 for i in _items if not i.get("done"))
                new_done = sum(1 for i in _items if i.get("done"))
            except Exception:
                new_u, new_done = 0, self._done_prev
            if self._done_prev is None:            # 首次统计：只校准基线，不触发事件
                self._done_prev = new_done
                new_done = None
            idle = (self.state not in ACTS and not self.dragging and not self.hovered)
            self._urgent = new_u
            self._done_prev = new_done
        self.update()

    # ---------------- 像素小猫渲染
    def _pick_frame(self):
        """返回 (帧名, 是否水平镜像)"""
        t = self._t
        if self.dragging:
            # 挣扎：绿幕 MP4 蹬腿帧序列（12fps 循环）
            idx = int(time.time() * 12.0) % len(_STRUGGLE_FRAMES)
            return "struggle_%d" % idx, False
        if self._stroll_dir:
            # 闲逛：按方向选帧集（向左/向右分开取样，零运行时翻转）
            seq = _STROLL_FRAMES_L if self._stroll_dir < 0 else _STROLL_FRAMES_R
            idx = int(time.time() * 12.0) % len(seq)
            return ("strollL_%d" if self._stroll_dir < 0 else "strollR_%d") % idx, False
        if self.hovered:
            # 悬停待机：绿幕 MP4 坐姿帧序列
            idx = int(time.time() * 12.0) % len(_HOVER_MP4)
            return "hovermp4_%d" % idx, False
        if self.state == "lie":
            # 睡觉：蜷睡 A / B 两帧交替，身体与头顶的 Z 各错 1 格 = 缓慢呼吸
            return ("lie", False) if int(t * 1.1) % 2 == 0 else ("lie_b", False)
        if self.state == "lick":
            # 舔爪：绿幕 MP4 帧序列（舔脸+洗脸全程，61 帧 / 5.04s）
            idx = int((time.time() - self._act_start) * 12.0) % len(_LICK_FRAMES)
            return "lick_%d" % idx, False
        if self.state == "cry":
            # 哭泣：抽泣帧序列循环
            idx = int((time.time() - self._act_start) * 7.0) % len(_CRY_FRAMES)
            return "cry_%d" % idx, False
        if self.state == "laugh":
            # 大笑：MP4 抽帧序列循环（张嘴/挥爪/头动全程）
            idx = int((time.time() - self._act_start) * 7.0) % len(_LAUGH_FRAMES)
            return "laugh_%d" % idx, False
        if self.state == "yawn":
            # 伸懒腰：12fps 全程帧序列（61 帧），摇头段完整收录
            idx = int((time.time() - self._act_start) * 12.0) % len(_YAWN_FRAMES)
            return "yawn_%d" % idx, False
        if self.state == "yarn":
            # 玩毛线球：MP4 帧序列按原视频时长循环（21 帧 / 5.04s）
            idx = int((time.time() - self._act_start) * (len(_YARN_FRAMES) / 5.04)) % len(_YARN_FRAMES)
            return "yarn_%d" % idx, False
        if self.state == "eat":
            # 吃饭：MP4 帧序列按原视频时长播放（25 帧 / 5.04s）
            idx = int((time.time() - self._act_start) * (len(_EAT_FRAMES) / 5.04)) % len(_EAT_FRAMES)
            return "eat_%d" % idx, False
        if self.state == "sleep":
            # 打盹：绿幕 MP4 帧序列（抱球蜷睡全程，61 帧 / 5.04s 循环）
            idx = int(time.time() * 12.0) % len(_NAP_FRAMES)
            return "nap_%d" % idx, False
        # 安静坐：MP4 帧序列循环（自带眨眼与呼吸，不再插入 blink 帧）
        idx = int(time.time() * 12.0) % len(_SIT_MP4)
        return "idle_%d" % idx, False

    def paintEvent(self, event):
        p = QPainter(self)
        w, h = self.width(), self.height()
        fname, flip = self._pick_frame()
        frame = FRAMES[fname]                # 帧名 -> 像素矩阵（切勿传名字本身）
        fw, fh = CW * _PX, CH * _PX          # 100 x 92
        t = self._t

        # 呼吸/走路/挣扎/转圈 的整体位移
        oy = h - fh - 3
        ox = (w - fw) // 2
        if False and self.dragging:
            # 挣扎位移已停用（MP4 帧序列自带蹬腿抖动）
            pass
        elif False and self.state == "yawn":
            # 仰头位移已停用（MP4 帧序列自带动作）
            pass
        elif self.state == "chase":
            # 追尾巴：小圈转 + 蹦跳
            el = time.time() - self._act_start
            ox += 6.0 * math.sin(el * 7.0)
            oy -= 2.0 * abs(math.sin(el * 7.0))
        elif False and self.state == "eat":
            # 吃东西低头位移已停用（MP4 帧序列自带动作）
            pass
        elif self.state == "sit":
            # 安静坐位移已停用（MP4 帧序列自带呼吸摆尾）
            pass
        else:
            oy += 1.0 * math.sin(t * 1.6)

        draw_pixels(p, frame, int(ox), int(oy), flip)

        # ---- 挣扎特效：汗滴 + 头顶感叹号
        if self.dragging:
            rise = (t * 14) % 10
            p.setPen(Qt.NoPen)
            # 两滴汗从头两侧飞出
            for sx, base in ((6, 30), (fw + 12, 24)):
                yy = int(oy + base - rise)
                p.setBrush(PALETTE["S"])
                p.drawRect(int(sx), yy, 4, 6)
                p.drawRect(int(sx) + 1, yy - 3, 2, 3)
            p.setPen(QColor("#e05252"))
            f = QFont()
            f.setBold(True)
            f.setPixelSize(15)
            p.setFont(f)
            p.drawText(QRectF(0, 0, w, 14), Qt.AlignCenter, "!!")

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

        # ---- 玩毛线球：已改为 MP4 帧序列模式（_YARN_FRAMES 自带毛线球），
        #      程序化绘制停用，避免球被画两次
        if False and self.state == "yarn":
            el = time.time() - self._act_start
            bw = 11                                   # 球半径（猫 100px 宽，球 22px 才显眼）
            bx = ox + fw * 0.60 + 14.0 * math.sin(el * 1.8)
            hop = abs(math.sin(el * 3.2))              # 0=落地 1=蹦到最高
            by = oy + fh - bw - 1.0 - 7.0 * hop
            p.setRenderHint(QPainter.Antialiasing)

            ball = QPainterPath()
            ball.addEllipse(QPointF(bx, by), bw, bw * (1.0 - 0.10 * hop))

            # 落地投影：把球和猫腿在视觉上分开，不然会糊成一坨
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(90, 40, 60, 55))
            p.drawEllipse(QPointF(bx, oy + fh - 3.0),
                          max(1.5, bw * (0.95 - 0.30 * hop)),
                          max(0.8, 2.2 - 0.9 * hop))

            # 身后拖着的毛线（随球摆动）
            tx = bx - 20 - 3 * math.sin(el * 2.3)
            thread = QPainterPath(QPointF(bx, by))
            thread.cubicTo(QPointF(bx - 7, by + 5 + 2 * math.sin(el * 3.1)),
                           QPointF(tx + 7, by - 4 + 3 * math.cos(el * 2.7)),
                           QPointF(tx, oy + fh - 4))
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor("#e0679a"), 1.6, Qt.SolidLine, Qt.RoundCap))
            p.drawPath(thread)

            # 球体：偏洋红的粉 + 深色描边，跟橘猫拉开对比
            p.setBrush(QColor("#f2789f"))
            p.setPen(QPen(QColor("#a83a63"), 1.5))
            p.drawPath(ball)

            # 缠绕的毛线纹（裁在球内，缓慢转动 = 球在滚）
            p.save()
            p.setClipPath(ball)
            p.setPen(QPen(QColor("#ffaecb"), 1.3, Qt.SolidLine, Qt.RoundCap))
            for k in range(4):
                ang = el * 1.1 + k * math.pi / 4.0
                dx, dy = math.cos(ang) * (bw + 2), math.sin(ang) * (bw + 2)
                p.drawLine(QPointF(bx - dx, by - dy), QPointF(bx + dx, by + dy))
            p.restore()

            # 高光
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, 215))
            p.drawEllipse(QPointF(bx - 3.4, by - 4.0), 2.6, 2.2)

            # 蹦到最高点时撒两点小亮片
            if hop > 0.78:
                p.setBrush(QColor("#ffd0e2"))
                p.drawRect(int(bx + bw - 1), int(by - bw - 3), 3, 3)
                p.drawRect(int(bx - bw - 3), int(by - bw + 2), 2, 2)

        # ---- 吃东西：已改为 MP4 帧序列模式（_EAT_FRAMES 自带食物/爱心），
        #      程序化食物绘制停用，避免画两次
        if False and self.state == "eat" and self._food in FOOD_SPRITES:
            el = time.time() - self._act_start
            mat, pal = FOOD_SPRITES[self._food]
            ph = len(mat)
            fh2 = ph * FOOD_PX
            fx = ox + fw - 38                    # 摆在猫面前（右下）
            fy = oy + fh - 5 - fh2               # 贴地
            if el < 0.9:
                # 落下：快速坠落 + 一次小弹跳
                k = min(1.0, el / 0.6)
                drop = (1.0 - k) * 40 - 6.0 * abs(math.sin(k * 7.0)) * (1.0 - k)
                draw_sprite(p, mat, pal, fx, fy - drop)
            elif el < 3.9:
                # 咀嚼：食物自上而下逐行消失（底部始终贴地）
                prog = (el - 0.9) / 3.0
                rows = int(round(ph * (1.0 - prog)))
                if rows > 0:
                    draw_sprite(p, mat, pal, fx, fy + (ph - rows) * FOOD_PX, max_rows=rows)
                    # 碎屑飞溅
                    for i in range(3):
                        cs = int((el - 0.9) * 7 + i * 3) % 10
                        p.fillRect(int(fx + 12 + i * 6), int(fy + fh2 - 3 - cs), 3, 3,
                                   QColor("#d9a05c") if i % 2 == 0 else QColor("#b5763c"))
            else:
                # 吃完：飘起 3 颗爱心
                el2 = el - 3.9
                for i in range(3):
                    t0 = el2 - i * 0.22
                    if t0 > 0:
                        hy = fy + 6 - t0 * 26
                        draw_sprite(p, _SP_HEART, PAL_HEART, fx + 2 + i * 11, hy, px=2)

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
            # 猫的耳朵现在顶到画布第 0 行，文字直接压上去会糊在耳尖上 —— 加个气泡底
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 253, 246, 232))
            p.drawRoundedRect(QRectF(0, 0, w - 21, 15), 7, 7)
            p.setPen(QColor("#6b5d4a"))
            f = QFont()
            f.setBold(True)
            f.setPixelSize(12)
            p.setFont(f)
            p.drawText(QRectF(0, 0, w - 22, 15), Qt.AlignCenter, self._msg)
        elif self._msg:
            self._msg = ""

        # ---- 紧急待办角标
        if self._urgent > 0:
            p.setRenderHint(QPainter.Antialiasing)
            p.setPen(QPen(QColor(255, 255, 255, 230), 1.6))
            p.setBrush(QColor("#dc2626"))
            p.drawEllipse(QPointF(w - 12, 12), 9, 9)
            p.setPen(QColor(255, 255, 255))
            f = QFont()
            f.setBold(True)
            f.setPixelSize(11)
            p.setFont(f)
            p.drawText(QRectF(w - 23, 1, 22, 22), Qt.AlignCenter, str(self._urgent))

    # ---------------- 交互
    def enterEvent(self, event):
        self.hovered = True
        self._wake()
        self.update()
        self.panel.cancel_hide()
        QTimer.singleShot(120, self._popup)

    def _popup(self):
        if self.underMouse() and not self.dragging and not self._stroll_dir:
            self.panel.popup_at(self)

    def leaveEvent(self, event):
        self.hovered = False
        self.update()
        self.panel.schedule_hide()

    def mousePressEvent(self, event):
        self._wake()
        if event.button() == Qt.LeftButton:
            self.dragging = False
            self._drag_off = event.globalPos() - self.pos()
            self._press = event.globalPos()

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.LeftButton:
            if not self.dragging and (event.globalPos() - self._press).manhattanLength() > 6:
                self.dragging = True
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
        if not was_drag and event.button() == Qt.LeftButton:
            # 单击：未闲逛 -> 开始闲逛；闲逛中 -> 停止
            if self._stroll_dir:
                self._stop_stroll()
            else:
                self._start_stroll()
    def mouseDoubleClickEvent(self, event):
        open_editor()

    def contextMenuEvent(self, event):
        m = QMenu()
        act_open = m.addAction("打开编辑器")
        act_open.triggered.connect(open_editor)
        m.addSeparator()
        act_feed = m.addAction("喂它吃饭")
        act_feed.triggered.connect(self._feed)
        act_yarn = m.addAction("玩毛线球")
        act_yarn.triggered.connect(self._play_yarn)
        m.addSeparator()
        act_quit = m.addAction("退出小猫")
        act_quit.triggered.connect(QApplication.instance().quit)
        m.exec_(event.globalPos())

