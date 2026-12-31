# -*- coding: utf-8 -*-
"""悬停弹出的备忘录浏览面板。"""
import time

from PyQt5.QtCore import Qt, QTimer, QRectF, QSettings
from PyQt5.QtGui import QColor, QPainter, QCursor
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QVBoxLayout, QHBoxLayout, QScrollArea,
    QFrame, QMenu, QPushButton, QSizePolicy,
)

from .config import PANEL_W, PANEL_H, NOTE_PAD, U_NAMES, U_COLORS
from .editor import guard_data, open_editor
from .store import DataError, find_item, pin_key, read_doc, toggle_pin


class PanelWidget(QWidget):
    def _init_window(self):
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        # 窗口比纸面大一圈，多出来的透明边距用来画投影（纸面尺寸仍是 PANEL_W x PANEL_H）
        self.setFixedSize(PANEL_W + NOTE_PAD * 2, PANEL_H + NOTE_PAD * 2)

    def paintEvent(self, event):
        """便利贴的柔和投影：由外到内叠若干层半透明圆角矩形。
        比 QGraphicsDropShadowEffect 稳——图形特效作用在含 QScrollArea 的窗口上
        偶发重绘残影，手绘投影没有这个副作用。"""
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        layers = 12
        for i in range(layers, 0, -1):
            a = int(48 * (1.0 - (i - 1) / float(layers)) ** 2.1)
            if a <= 0:
                continue
            dy = 1.5 + i * 0.42                      # 投影略微向下，像纸片离开桌面
            # 投影也用暖中性灰（先前 124,106,62 偏褐黄，会把纸面边缘染出一圈黄晕）
            p.setBrush(QColor(96, 74, 48, min(a, 56)))
            p.drawRoundedRect(
                QRectF(NOTE_PAD - i, NOTE_PAD - i + dy,
                       PANEL_W + 2 * i, PANEL_H + 2 * i),
                14 + i, 14 + i)

    def _init_ui(self):
        card = QFrame(self)
        card.setGeometry(NOTE_PAD, NOTE_PAD, PANEL_W, PANEL_H)
        card.setObjectName("card")
        # 米白便利贴纸面：不透明，用极轻的上下渐变模拟纸张受光。
        # 取色原则——色相都落在 45° 附近的暖中性，但饱和度压到 2~4%
        # （先前 stop:1 用的 #F7F2E1 饱和度 8.9%，大面积的黄味就是这么来的），
        # 大面积色块只用低饱和暖灰，鲜亮的暖橘留给主按钮做强调。
        card.setStyleSheet(
            "#card { background: qlineargradient(x1:0, y1:0, x2:0.18, y2:1,"
            " stop:0 #D9C49A, stop:1 #D2BC8E);"
            " border: 1px solid #C9A876; border-radius: 14px; }"
            "#cnt { background: #CDB488; color: #6B543C; font-size: 11px; border-radius: 9px; padding: 2px 9px; }"
            # 主按钮：原来的 #D97757 配白字只有 3.12:1，不达 AA；加深到 #AE5437 后 5.10:1
            "QPushButton#pri { background: #A0522D; color: #fff; border: none; border-radius: 8px; padding: 5px 12px; font-size: 12px; }"
            "QPushButton#pri:hover { background: #B05C32; }"
            "QPushButton#ghost { background: #F3E8D2; color: #6B543C; border: 1px solid #D6BE96; border-radius: 8px; padding: 5px 12px; font-size: 12px; }"
            "QPushButton#ghost:hover { border-color: #C9A876; background: #FBF3E3; }"
        )
        root = QVBoxLayout(card)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)

        head = QHBoxLayout()
        head.setSpacing(8)
        title = QLabel("猫咪备忘录")
        title.setStyleSheet("font-size:14px;font-weight:700;color:#5D4037;background:transparent;")
        self.count_lbl = QLabel("0 条待办")
        self.count_lbl.setObjectName("cnt")
        head.addWidget(title)
        head.addWidget(self.count_lbl)
        head.addStretch(1)
        b_open = QPushButton("打开编辑")
        b_open.setObjectName("pri")
        b_open.setCursor(Qt.PointingHandCursor)
        b_open.clicked.connect(self._open_editor)
        b_quit = QPushButton("退出")
        b_quit.setToolTip("退出 MemoCat")
        b_quit.setObjectName("ghost")
        b_quit.setCursor(Qt.PointingHandCursor)
        b_quit.clicked.connect(QApplication.instance().quit)
        head.addWidget(b_open)
        head.addWidget(b_quit)
        root.addLayout(head)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("QScrollArea{border:none;background:transparent;}")
        self.scroll.viewport().setStyleSheet("background:transparent;")
        inner = QWidget()
        inner.setStyleSheet("background:transparent;")
        self.list_lay = QVBoxLayout(inner)
        self.list_lay.setContentsMargins(0, 0, 4, 0)
        self.list_lay.setSpacing(5)
        self.list_lay.addStretch(1)
        self.scroll.setWidget(inner)
        root.addWidget(self.scroll)

        # 底部工具行：隐藏已完成事项的开关（标题栏放不下，放这里不挤）
        foot = QHBoxLayout()
        foot.setContentsMargins(2, 0, 2, 0)
        foot.setSpacing(8)
        self.b_hide = QPushButton("隐藏完成" if not self._hide_done else "显示完成")
        self.b_hide.setObjectName("ghost")
        self.b_hide.setFixedHeight(24)
        self.b_hide.setCursor(Qt.PointingHandCursor)
        self.b_hide.setToolTip("切换是否在面板中显示已完成的事项")
        self.b_hide.clicked.connect(self._toggle_hide_done)
        foot.addWidget(self.b_hide)
        foot.addStretch(1)
        root.addLayout(foot)

    def _open_editor(self):
        open_editor()

    def _toggle_hide_done(self, checked=None):
        # 注意：按钮非 checkable 时 clicked 信号恒传 False，不能依赖 checked 参数，
        # 必须内部翻转状态
        self._hide_done = not self._hide_done
        self.b_hide.setText("显示完成" if self._hide_done else "隐藏完成")
        QSettings("MemoCat", "widget").setValue("hideDone", self._hide_done)
        self.refresh()

    def __init__(self):
        super().__init__()
        # 隐藏已完成事项的偏好（重启保留）
        self._hide_done = QSettings("MemoCat", "widget").value("hideDone", False, type=bool)
        self._menu_open = False               # 右键菜单打开期间禁止自动隐藏
        self._init_window()
        self._init_ui()
        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self.hide)
        self._poll = QTimer(self)
        self._poll.timeout.connect(lambda: self.isVisible() and self.refresh())
        self._poll.start(2000)

    def popup_at(self, ball):
        screen = QApplication.primaryScreen().availableGeometry()
        # 窗口含 NOTE_PAD 的投影边距，定位时要减掉，纸面才和旧版对齐在同一位置
        x = ball.x() + ball.width() - PANEL_W - NOTE_PAD
        x = max(screen.left() + 8, min(x, screen.right() - PANEL_W - NOTE_PAD - 8))
        y = ball.y() - PANEL_H - 6 - NOTE_PAD
        if y < screen.top() + 8:
            y = ball.y() + ball.height() + 6 - NOTE_PAD
        self.move(x, y)
        self.refresh()
        self.show()
        self.raise_()

    def cancel_hide(self):
        self._hide_timer.stop()

    def schedule_hide(self):
        if getattr(self, "_menu_open", False):
            return                                # 右键菜单开着，不许藏
        self._hide_timer.start(320)

    def enterEvent(self, event):
        self.cancel_hide()

    def leaveEvent(self, event):
        self.schedule_hide()

    @guard_data
    def _row_menu(self, iid):
        """右键单条备忘录：置顶 / 取消置顶。
        菜单打开期间面板禁止自动隐藏（菜单弹出会触发 leaveEvent，
        若不拦住，320ms 后面板连菜单一起消失）；菜单关闭后按鼠标
        位置决定去留：还在面板上就保持显示，交回 leaveEvent 逻辑。"""
        self.cancel_hide()
        self._menu_open = True
        try:
            it = find_item(read_doc(), iid)
            if it is None:
                return
            menu = QMenu(self)
            act = menu.addAction("取消置顶" if it.get("pinned") else "📌 置顶")
            act.triggered.connect(lambda: self._toggle_pin(iid))
            menu.exec_(QCursor.pos())
        finally:
            self._menu_open = False
            if self.geometry().contains(QCursor.pos()):
                self.cancel_hide()
            else:
                self.schedule_hide()

    @guard_data
    def _toggle_pin(self, iid):
        if toggle_pin(iid):
            self.refresh()

    def refresh(self):
        try:
            items = read_doc()["items"]
        except DataError as exc:
            self.count_lbl.setText("读取失败")
            self.count_lbl.setToolTip(str(exc))
            return
        self.count_lbl.setToolTip("")
        undone = [i for i in items if not i.get("done")]
        self.count_lbl.setText("%d 条待办" % len(undone))
        # 置顶条目排最前（pinned 优先，其余按紧急度/提醒时间）
        undone.sort(key=pin_key)
        done = sorted([i for i in items if i.get("done")], key=pin_key)
        rows = undone + ([] if self._hide_done else done)

        while self.list_lay.count():
            it = self.list_lay.takeAt(0)
            w = it.widget()
            if w:
                w.deleteLater()
        if not rows:
            if self._hide_done and done:
                empty = QLabel("手头没有待办啦～\n\n已隐藏 %d 条已完成事项" % len(done))
            else:
                empty = QLabel("暂无备忘\n\n双击小猫打开编辑器添加")
            empty.setAlignment(Qt.AlignCenter)
            empty.setStyleSheet("color:#7A6A52;font-size:13px;background:transparent;padding:40px 0;")
            self.list_lay.addWidget(empty)
            self.list_lay.addStretch(1)
            return
        now = time.time() * 1000
        for it in rows[:30]:
            done_flag = bool(it.get("done"))
            pinned = bool(it.get("pinned"))
            u = min(max(int(it.get("urgency", 3)), 0), 3)
            row = QFrame()
            # 置顶行浅金底 + 金边，与普通行区分
            row.setStyleSheet("QFrame{background:%s;border:1px solid %s;border-radius:10px;}"
                              % ("#EFD9A8" if pinned else "#E8D5AC",
                                 "#D4AF5E" if pinned else "#C9A876"))
            # 右键单条：置顶 / 取消置顶
            iid = str(it.get("id") or "")
            if iid:
                row.setContextMenuPolicy(Qt.CustomContextMenu)
                row.customContextMenuRequested.connect(
                    lambda pos, iid=iid: self._row_menu(iid))
            h = QHBoxLayout(row)
            h.setContentsMargins(10, 8, 10, 8)
            h.setSpacing(9)
            bar = QFrame()
            bar.setFixedWidth(4)
            bar.setStyleSheet("background:%s;border:none;border-radius:2px;" % U_COLORS[u])
            h.addWidget(bar)
            v = QVBoxLayout()
            v.setSpacing(2)
            t_lbl = QLabel(str(it.get("title", "")))
            t_lbl.setWordWrap(True)
            t_lbl.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
            f = t_lbl.font()
            f.setBold(True)
            f.setStrikeOut(done_flag)
            t_lbl.setFont(f)
            t_lbl.setStyleSheet("color:%s;font-size:12.5px;background:transparent;border:none;"
                                % ("#A89880" if done_flag else "#4E342E"))
            v.addWidget(t_lbl)
            meta_bits = [str(it.get("cat", "")), U_NAMES[u]]
            if pinned:
                meta_bits.append("📌 置顶")
            ra = it.get("remindAt")
            if ra is not None:
                try:
                    d = time.localtime(ra / 1000.0)
                    ts = "%d/%d %02d:%02d" % (d[1], d[2], d[3], d[4])
                    meta_bits.append("已到期" if ra < now and not done_flag else ts)
                except Exception:
                    pass
            m_lbl = QLabel(" · ".join(b for b in meta_bits if b))
            m_lbl.setStyleSheet("color:#7A6A52;font-size:10.5px;background:transparent;border:none;")
            m_lbl.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
            v.addWidget(m_lbl)
            h.addLayout(v)
            self.list_lay.addWidget(row)
        if self._hide_done and done:
            tip = QLabel("… 已隐藏 %d 条已完成事项" % len(done))
            tip.setAlignment(Qt.AlignCenter)
            tip.setStyleSheet("color:#7A6A52;font-size:10.5px;background:transparent;padding:4px 0;")
            self.list_lay.addWidget(tip)
        self.list_lay.addStretch(1)
