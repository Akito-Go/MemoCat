# -*- coding: utf-8 -*-
"""悬停弹出的备忘录浏览面板。"""
import time

from PyQt5.QtCore import Qt, QEvent, QTimer, QRectF, QSettings, QSize
from PyQt5.QtGui import QColor, QPainter, QCursor, QTransform
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QVBoxLayout, QHBoxLayout, QScrollArea,
    QFrame, QPushButton, QSizePolicy, QLineEdit,
)

from .config import PANEL_W, PANEL_H, NOTE_PAD, U_NAMES, U_COLORS
from .style import EDITOR_STYLE, action_menu, menu_icon
from .stationery import artwork, sticker, empty_state, icon
from .editor import TimeHint, append_memo, completion, guard_data, open_editor
from .store import DataError, find_item, pin_key, read_doc, toggle_pin, write_doc, lock


EAR_SPACE = 16


class QuickDoneButton(QPushButton):
    def mouseDoubleClickEvent(self, event):
        # 首次点击后列表会重新排序，避免双击的第二下误改移到此处的另一条备忘。
        if event.button() == Qt.LeftButton:
            event.accept()
        else:
            super().mouseDoubleClickEvent(event)


class PanelWidget(QWidget):
    def _init_window(self):
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self._anchor = None
        self._needs_fit = False
        self.setFixedWidth(PANEL_W + NOTE_PAD * 2)

    def paintEvent(self, event):
        """便利贴的柔和投影：由外到内叠若干层半透明圆角矩形。
        比 QGraphicsDropShadowEffect 稳——图形特效作用在含 QScrollArea 的窗口上
        偶发重绘残影，手绘投影没有这个副作用。"""
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.drawPixmap(34, 1, 53, 35, artwork("ear", "#282322"))
        p.drawPixmap(self.width() - 87, 1, 53, 35, artwork("ear", "#ED9234").transformed(
            QTransform().scale(-1, 1)))
        p.translate(0, EAR_SPACE)
        p.setPen(Qt.NoPen)
        layers = 12
        for i in range(layers, 0, -1):
            a = int(25 * (1.0 - (i - 1) / float(layers)) ** 2.1)
            if a <= 0:
                continue
            dy = 1.5 + i * 0.42                      # 投影略微向下，像纸片离开桌面
            # 投影也用暖中性灰（先前 124,106,62 偏褐黄，会把纸面边缘染出一圈黄晕）
            p.setBrush(QColor(96, 74, 48, min(a, 56)))
            p.drawRoundedRect(
                QRectF(NOTE_PAD - i, NOTE_PAD - i + dy,
                       PANEL_W + 2 * i, self.card.height() + 2 * i),
                14 + i, 14 + i)

    def _init_ui(self):
        self.card = card = QFrame(self)
        card.move(NOTE_PAD, NOTE_PAD + EAR_SPACE)
        card.setObjectName("card")
        card.setStyleSheet(EDITOR_STYLE + """
            #card {background:#FFF8EE; border:2px solid #996D50; border-radius:16px;}
            #cnt {background:#FFDABF; color:#623417; font-size:12px; padding:3px 9px; border-radius:10px;}
            QPushButton#primary {padding:6px 12px; font-size:13px;}
            QPushButton#ghost {padding:4px 10px; font-size:12px;}
            QPushButton#quickDone {padding:0; background:#FFFCF6; border:2px solid #AC9175;
                border-radius:12px;}
            QPushButton#quickDone[completed="true"] {background:#749153; border-color:#749153;}
            QPushButton#quickDone[completed="true"]:hover,
            QPushButton#quickDone[completed="true"]:focus {background:#607D41; border-color:#47612C;}
            QPushButton#quickDone[completed="true"]:pressed {background:#415D28;}
            QPushButton#quickDone:hover, QPushButton#quickDone:focus {
                background:#E2F1D6; border-color:#548343;}
            QPushButton#quickDone:pressed {background:#B3D198; border-color:#365F2B;}
        """)
        root = QVBoxLayout(card)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)

        head = QHBoxLayout()
        head.setSpacing(8)
        title = QLabel("猫咪备忘录")
        title.setStyleSheet("font-size:16px;font-weight:bold;color:#36271E;background:transparent;")
        self.count_lbl = QLabel("0 条待办")
        self.count_lbl.setObjectName("cnt")
        head.addWidget(sticker("paw", 20, "#F67652"))
        head.addWidget(title)
        head.addWidget(self.count_lbl)
        head.addStretch(1)
        b_open = QPushButton("打开编辑")
        b_open.setObjectName("primary")
        b_open.setCursor(Qt.PointingHandCursor)
        b_open.clicked.connect(self._open_editor)
        head.addWidget(b_open)
        root.addLayout(head)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setMinimumHeight(0)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setStyleSheet("QScrollArea,#memoViewport,#memoList {border:none;background:transparent;}")
        self.scroll.viewport().setObjectName("memoViewport")
        inner = QWidget()
        inner.setObjectName("memoList")
        self.list_lay = QVBoxLayout(inner)
        self.list_lay.setContentsMargins(0, 0, 0, 0)
        self.list_lay.setSpacing(5)
        self.list_lay.addStretch(1)
        self.scroll.setWidget(inner)
        root.addWidget(self.scroll)

        quick_row = QHBoxLayout()
        self.quick = QLineEdit()
        self.quick.setPlaceholderText("随手记一条，回车保存")
        self.quick.setAccessibleName("快速记录")
        self.quick.setToolTip("例如：10分钟后喝水")
        self.quick.setFocusPolicy(Qt.ClickFocus)
        self.quick.installEventFilter(self)
        self.quick.returnPressed.connect(self._save_quick)
        quick_row.addWidget(self.quick, 1)
        save = QPushButton("记下")
        save.setObjectName("primary")
        save.setCursor(Qt.PointingHandCursor)
        save.clicked.connect(self._save_quick)
        quick_row.addWidget(save)
        root.addLayout(quick_row)

        # 底部工具行：隐藏已完成事项的开关（标题栏放不下，放这里不挤）
        foot = QHBoxLayout()
        foot.setContentsMargins(2, 0, 2, 0)
        foot.setSpacing(8)
        self.b_hide = QPushButton("隐藏完成" if not self._hide_done else "显示完成")
        self.b_hide.setObjectName("ghost")
        self.b_hide.setFixedHeight(28)
        self.b_hide.setCursor(Qt.PointingHandCursor)
        self.b_hide.setToolTip("切换是否在面板中显示已完成的事项")
        self.b_hide.clicked.connect(self._toggle_hide_done)
        foot.addWidget(self.b_hide)
        foot.addStretch(1)
        self.hint = TimeHint(self.quick)
        foot.addWidget(self.hint)
        paw = sticker("paw", 16, "#F8A274")
        foot.addWidget(paw)
        self.hint.changed.connect(lambda _: paw.setVisible(self.hint.isHidden()))
        root.addLayout(foot)

    def eventFilter(self, obj, event):
        if obj is self.quick:
            if event.type() == QEvent.FocusIn:
                self.cancel_hide()
            elif event.type() == QEvent.FocusOut and not self.underMouse():
                self.schedule_hide()
            elif event.type() == QEvent.KeyPress and event.key() == Qt.Key_Escape:
                self.quick.clearFocus()
                self.hide()
                return True
        return super().eventFilter(obj, event)

    @guard_data
    def _save_quick(self):
        title = self.hint.title()
        if not title or not self.hint.current():
            return
        when = self.hint.reading.when
        reminder = round(when.timestamp() * 1000) if when else None
        with lock:
            doc = read_doc()
            append_memo(doc, title, doc["cats"][0], 2, reminder)
            write_doc(doc)
        self.quick.clear()
        self.quick.clearFocus()
        completion().added.emit()
        completion().refreshed.emit()
        if not self.underMouse():
            self.schedule_hide()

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
        self._snapshot = None
        self._hold_size = False
        completion().refreshed.connect(self._completion_changed)
        self._init_window()
        self._init_ui()
        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self._hide_if_idle)
        self._poll = QTimer(self)
        self._poll.timeout.connect(lambda: self.isVisible() and self.refresh())
        self._poll.start(2000)

    def popup_at(self, ball):
        self._anchor = ball.frameGeometry()
        self.refresh()
        if self._needs_fit:
            self._fit_panel()
        self.show()
        self.raise_()

    def _completion_changed(self):
        if self.isVisible():
            self.refresh()

    @guard_data
    def _set_done(self, iid, done):
        # 在当前悬停期间固定窗口，避免列表缩短时下一次点击落到面板外。
        self._hold_size = True
        try:
            completion().apply(iid, done)
        finally:
            self._hold_size = False

    def _fit_panel(self):
        self._needs_fit = False
        # 先按可用宽度计算换行高度，再决定是否需要滚动。
        self.card.setFixedWidth(PANEL_W)
        self.card.ensurePolished()
        layout = self.card.layout()
        margins = layout.contentsMargins()
        width = self.card.contentsRect().width() - margins.left() - margins.right()
        fixed = (2 * self.card.frameWidth() + margins.top() + margins.bottom()
                 + (layout.count() - 1) * layout.spacing()
                 + sum(layout.itemAt(i).sizeHint().height() for i in range(layout.count())
                       if layout.itemAt(i).widget() is not self.scroll))
        content = max(self.list_lay.heightForWidth(width), self.list_lay.minimumSize().height())
        height = min(PANEL_H - EAR_SPACE, fixed + max(44, content))
        ball = self._anchor
        if ball is not None:
            screen = (QApplication.screenAt(ball.center()) or QApplication.primaryScreen()).availableGeometry()
            above = ball.top() - screen.top() - NOTE_PAD - 14 - EAR_SPACE
            below = screen.bottom() - ball.bottom() - NOTE_PAD - 14 - EAR_SPACE
            height = min(height, max(above, below, fixed + 44))
            x = ball.right() + 1 - PANEL_W - NOTE_PAD
            x = max(screen.left() + 8, min(x, screen.right() + 1 - self.width() - 8))
            y = (ball.top() - height - 6 - NOTE_PAD - EAR_SPACE if height <= above or above >= below
                 else ball.bottom() + 7 - NOTE_PAD)
            self.move(x, y)
        self.card.setFixedSize(PANEL_W, height)
        self.setFixedHeight(height + 2 * NOTE_PAD + EAR_SPACE)

    def cancel_hide(self):
        self._hide_timer.stop()

    def _hide_if_idle(self):
        if not self._menu_open and not self.quick.hasFocus():
            self.hide()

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
            menu = action_menu()
            act = menu.addAction(menu_icon("pin"), "取消置顶" if it.get("pinned") else "置顶")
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
            self._snapshot = None
            self.count_lbl.setText("读取失败")
            self.count_lbl.setToolTip(str(exc))
            self._fit_panel()
            return
        now = time.time() * 1000
        # 文件不变时，跨过提醒时间仍需刷新“已到期”。
        expired = tuple(i["remindAt"] < now for i in items
                        if not i.get("done") and i.get("remindAt") is not None)
        snapshot = (items, self._hide_done, expired, self._anchor)
        if snapshot == self._snapshot:
            return
        self._snapshot = snapshot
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
                w.hide()
                w.deleteLater()
        if not rows:
            hint = ("已隐藏 %d 条已完成事项" % len(done) if done
                    else "在下方记一条，或双击小猫打开编辑器")
            empty = empty_state("今天没有待办啦～", hint)
            self.list_lay.addWidget(empty)
            empty.show()
            self.list_lay.addStretch(1)
            self._fit_panel()
            return
        for it in rows[:30]:
            done_flag = bool(it.get("done"))
            pinned = bool(it.get("pinned"))
            u = min(max(int(it.get("urgency", 3)), 0), 3)
            row = QFrame()
            row.setObjectName("memo")
            row.setStyleSheet("#memo{background:%s;border:1px solid %s;border-radius:10px;}"
                              % ("#FFE7C8" if pinned else "#FFFFFF",
                                 "#E9AF72" if pinned else "#E5D5C5"))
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
            bar.setFixedSize(8, 8)
            bar.setStyleSheet("background:%s;border:none;border-radius:4px;" % U_COLORS[u])
            h.addWidget(bar)
            v = QVBoxLayout()
            v.setSpacing(2)
            t_lbl = QLabel(str(it.get("title", "")))
            t_lbl.setTextFormat(Qt.PlainText)
            t_lbl.setWordWrap(True)
            t_lbl.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
            f = t_lbl.font()
            f.setBold(True)
            f.setStrikeOut(done_flag)
            t_lbl.setFont(f)
            t_lbl.setStyleSheet("color:%s;font-size:14px;background:transparent;border:none;"
                                % ("#796F66" if done_flag else "#482616"))
            v.addWidget(t_lbl)
            meta_bits = [str(it.get("cat", "")), U_NAMES[u]]
            if pinned:
                meta_bits.insert(0, "置顶")
            ra = it.get("remindAt")
            if ra is not None:
                try:
                    d = time.localtime(ra / 1000.0)
                    ts = "%d/%d %02d:%02d" % (d[1], d[2], d[3], d[4])
                    meta_bits.append("已到期" if ra < now and not done_flag else ts)
                except Exception:
                    pass
            m_lbl = QLabel(" · ".join(b for b in meta_bits if b))
            m_lbl.setTextFormat(Qt.PlainText)
            m_lbl.setWordWrap(True)
            m_lbl.setStyleSheet("color:#68442F;font-size:12px;background:transparent;border:none;")
            m_lbl.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
            v.addWidget(m_lbl)
            h.addLayout(v, 1)
            if iid:
                button = QuickDoneButton()
                button.setObjectName("quickDone")
                button.setProperty("completed", done_flag)
                button.setFixedSize(24, 24)
                button.setCursor(Qt.PointingHandCursor)
                action = "撤销完成" if done_flag else "标记完成"
                button.setToolTip(action)
                button.setAccessibleName(f"{action}：{t_lbl.text()}")
                if done_flag:
                    button.setIcon(icon("check", "#FFFFFF"))
                    button.setIconSize(QSize(20, 20))
                button.clicked.connect(
                    lambda _, i=iid, target=not done_flag: self._set_done(i, target))
                h.addWidget(button)
            self.list_lay.addWidget(row)
            row.show()
        if self._hide_done and done:
            tip = QLabel("… 已隐藏 %d 条已完成事项" % len(done))
            tip.setAlignment(Qt.AlignCenter)
            tip.setStyleSheet("color:#68442F;font-size:12px;background:transparent;padding:4px 0;")
            self.list_lay.addWidget(tip)
            tip.show()
        self.list_lay.addStretch(1)
        if self._hold_size:
            # 仍有行可操作时暂缓收缩，空列表则立即为睡猫插画留出空间。
            self._needs_fit = True
        else:
            self._fit_panel()
