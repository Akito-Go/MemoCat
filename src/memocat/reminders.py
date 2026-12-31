"""桌面常驻备忘、到期卡片与条目菜单。延后只改动原提醒。"""
from html import escape
import time

from PyQt5 import sip
from PyQt5.QtCore import QDate, QDateTime, QEvent, Qt, QTime, QTimer
from PyQt5.QtGui import QCursor, QKeySequence, QPixmap
from PyQt5.QtWidgets import (QApplication, QDialog, QFrame, QHBoxLayout, QLabel,
                             QMessageBox, QPushButton, QShortcut, QVBoxLayout, QWidget)

from .head import open_head
from .stationery import icon
from .store import DataError, find_item, read_doc, same_reminder, set_on_head, snooze
from .style import EDITOR_STYLE, ReminderEdit, action_menu, menu_icon


def button(text, slot, name=""):
    b = QPushButton(text)
    b.setObjectName(name)
    b.setCursor(Qt.PointingHandCursor)
    b.setAutoDefault(False)
    b.clicked.connect(slot)
    return b


def choose_time(owner):
    dialog = QDialog(owner)
    dialog.setWindowTitle("稍后提醒")
    dialog.setStyleSheet(EDITOR_STYLE)
    layout = QVBoxLayout(dialog)
    layout.setContentsMargins(20, 18, 20, 18)
    layout.setSpacing(12)
    layout.addWidget(QLabel("选择下次提醒时间"))
    field = ReminderEdit()
    field.setCalendarPopup(True)
    field.setDisplayFormat("yyyy/MM/dd HH:mm")
    start = QDateTime.currentDateTime().addSecs(3600)
    start.setTime(QTime(start.time().hour(), start.time().minute()))
    field.setDateTime(start)
    layout.addWidget(field)
    actions = QHBoxLayout()
    actions.addWidget(button("取消", dialog.reject))
    confirm = button("确定", dialog.accept, "primary")
    actions.addWidget(confirm)
    field.dateTimeChanged.connect(lambda dt: confirm.setEnabled(dt > QDateTime.currentDateTime()))
    QShortcut(QKeySequence("Ctrl+W"), dialog, dialog.reject)
    layout.addLayout(actions)
    if dialog.exec_() == QDialog.Accepted:
        return field.dateTime().toMSecsSinceEpoch()


def postpone(owner, item, events):
    menu = action_menu()
    minutes = {menu.addAction(label): n for label, n in (
        ("5 分钟后", 5), ("10 分钟后", 10), ("30 分钟后", 30), ("1 小时后", 60))}
    tomorrow = menu.addAction("明早 9:00")
    menu.addSeparator()
    custom = menu.addAction("自定义时间…")
    choice = menu.exec_(QCursor.pos())
    if choice is None:
        return
    if choice is custom:
        when = choose_time(owner)
        if when is None:
            return
    elif choice is tomorrow:
        when = QDateTime(QDate.currentDate().addDays(1), QTime(9, 0)).toMSecsSinceEpoch()
    else:
        when = int(time.time() * 1000) + minutes[choice] * 60000
    snooze(item, when)
    events.refreshed.emit()


def item_menu(owner, iid, events):
    item = find_item(read_doc(), iid)
    if not item:
        return
    menu = action_menu()
    pin = menu.addAction(menu_icon("pin"), "取消置顶" if item.get("pinned") else "置顶")
    display = later = None
    if not item.get("done"):
        display = menu.addAction(menu_icon("eye"), "从猫头取下" if item.get("onHead") else "挂在猫头上")
        if item.get("remindAt") is not None and item["remindAt"] <= time.time() * 1000:
            later = menu.addAction(icon("calendar"), "稍后提醒…")
    choice = menu.exec_(QCursor.pos())
    if choice is None:
        return
    if choice is later:
        postpone(owner, item, events)
        return
    if choice is pin:
        owner._toggle_pin(iid)
        return
    if choice is display:
        set_on_head(iid, not item.get("onHead"))
    events.refreshed.emit()


class ReminderCard(QWidget):
    """同一张非模态卡片按条处理提醒，关闭不修改备忘。"""

    def __init__(self, cat, events):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.cat = cat
        self.events = events
        self.items = []
        self.setWindowTitle("猫咪备忘录 · 到期提醒")
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_MacAlwaysShowToolWindow)
        self.setFixedWidth(338)
        for key in ("Ctrl+W", "Esc"):
            QShortcut(QKeySequence(key), self, self.close)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        frame = QFrame(objectName="due")
        outer.addWidget(frame)
        frame.setStyleSheet(EDITOR_STYLE + """
            QFrame#due {background:#FFF8EE;border:1px solid #C48E65;border-radius:16px;}
            QLabel#heading {color:#492816;font-size:17px;font-weight:bold;}
            QLabel#title {font-weight:bold;font-size:16px;}
            QLabel#time {font-size:13px;color:#AD430E;}
            QPushButton#close {padding:2px 7px;border-radius:10px;font-size:16px;}
            QPushButton#next {padding:4px 9px;font-size:12px;}
        """)
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(16, 13, 16, 16)
        layout.setSpacing(9)
        header = QHBoxLayout()
        logo = QLabel()
        image = QPixmap(open_head(72))
        image.setDevicePixelRatio(2)
        logo.setPixmap(image)
        header.addWidget(logo)
        header.addWidget(QLabel("到时间啦", objectName="heading"))
        header.addStretch()
        self.next = button("", self.advance, "next")
        header.addWidget(self.next)
        close = button("×", self.close, "close")
        close.setToolTip("收起提醒，保留待办")
        header.addWidget(close)
        layout.addLayout(header)
        self.title = QLabel(objectName="title")
        self.title.setTextFormat(Qt.PlainText)
        layout.addWidget(self.title)
        self.when = QLabel(objectName="time")
        layout.addWidget(self.when)
        actions = QHBoxLayout()
        self.later = button("稍后提醒 ▾", self.delay)
        self.later.setIcon(icon("calendar"))
        self.done = button(" 完成", self.finish, "primary")
        self.done.setIcon(icon("check", "#FFFFFF"))
        actions.addWidget(self.later, 1)
        actions.addWidget(self.done, 1)
        layout.addLayout(actions)
        # 处理一条后原位切换到下一条，避免连点误完成下一条。
        self.cooldown = QTimer(self)
        self.cooldown.setSingleShot(True)
        self.cooldown.timeout.connect(lambda: self.done.setEnabled(True))
        self.poll = QTimer(self)
        self.poll.timeout.connect(self.sync)
        events.refreshed.connect(self.sync)

    def present(self, items):
        queue = {it["id"]: it for it in self.items}
        queue.update((it["id"], it) for it in items if it.get("id"))
        self.items = list(queue.values())
        if not self.items:
            return
        self.render_item()
        if not self.isVisible():
            anchor = self.cat.frameGeometry()
            screen = QApplication.screenAt(anchor.center()) or QApplication.primaryScreen()
            area = screen.availableGeometry().adjusted(14, 14, -14, -14)
            x = area.right() - self.width() + 1
            y = area.top()
            if anchor.adjusted(-100, -40, 100, 40).intersects(self.rect().translated(x, y)):
                y = area.bottom() - self.height() + 1
            self.move(x, y)
            self.show()
            self.poll.start(2000)

    def render_item(self):
        item = self.items[0]
        title = str(item.get("title") or "（无标题）")
        self.ensurePolished()
        self.title.setText(self.title.fontMetrics().elidedText(" ".join(title.splitlines()), Qt.ElideRight, 298))
        self.title.setToolTip("<span>" + escape(title) + "</span>")
        self.when.setText(QDateTime.fromMSecsSinceEpoch(item["remindAt"]).toString("M月d日  HH:mm"))
        self.next.setVisible(len(self.items) > 1)
        self.next.setText(f"共 {len(self.items)} 条  ›")
        self.next.setToolTip("切换到下一条提醒")
        self.adjustSize()

    def advance(self):
        self.items.append(self.items.pop(0))
        self.render_item()

    def sync(self):
        if not self.items or QApplication.activePopupWidget() or QApplication.activeModalWidget():
            return
        try:
            rows = {item.get("id"): item for item in read_doc()["items"]}
        except DataError:
            return
        remaining = [item for item in self.items if same_reminder(rows.get(item["id"]), item)]
        if len(remaining) == len(self.items):
            return
        self.items = remaining
        if self.items:
            self.render_item()
        else:
            self.close()

    def finish(self):
        if not self.items:
            return
        item = self.items[0]
        try:
            self.events.apply(item["id"], True, expected=item)
            if self.items:
                self.done.setEnabled(False)
                self.cooldown.start(QApplication.doubleClickInterval())
        except DataError as exc:
            QMessageBox.warning(self, "猫咪备忘录", str(exc))
            self.sync()

    def delay(self):
        try:
            postpone(self, self.items[0], self.events)
        except DataError as exc:
            QMessageBox.warning(self, "猫咪备忘录", str(exc))
        self.sync()

    def closeEvent(self, event):
        self.poll.stop()
        self.cooldown.stop()
        self.done.setEnabled(True)
        self.items.clear()
        super().closeEvent(event)


class HeadNote(QWidget):
    """附着在猫头附近，独立于列表置顶和临时互动气泡。"""

    def __init__(self, cat, events, edit):
        super().__init__(cat, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.cat = cat
        self.events = events
        self.edit = edit
        self.iid = None
        self.text = ""
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_MacAlwaysShowToolWindow)
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        card = QFrame(objectName="headNote")
        outer.addWidget(card)
        card.setStyleSheet("""
            QFrame#headNote {background:#FFF8EA;border:1px solid #B78356;border-radius:15px;}
            QPushButton {font-size:13px;font-weight:bold;color:#56301B;background:transparent;
                         border:none;border-radius:10px;padding:3px;}
            QPushButton:hover {background:#FFE2BF;}
            QPushButton:pressed {background:#FAC594;}
            QPushButton#remove {font-size:15px;color:#88583A;}
        """)
        layout = QHBoxLayout(card)
        layout.setContentsMargins(6, 4, 5, 4)
        layout.setSpacing(2)
        self.label = button("", self.open_item)
        self.label.setIcon(icon("paw", "#BE5016"))
        layout.addWidget(self.label)
        remove = button("×", self.remove, "remove")
        remove.setToolTip("从猫头取下，保留备忘")
        remove.setFixedSize(23, 23)
        layout.addWidget(remove)
        cat.installEventFilter(self)
        if cat.panel is not None:
            cat.panel.installEventFilter(self)

    def eventFilter(self, obj, event):
        if event.type() in (QEvent.Move, QEvent.Resize, QEvent.Show, QEvent.Hide) and not sip.isdeleted(self.cat):
            self.reposition()
        return super().eventFilter(obj, event)

    def refresh(self, pending):
        item = next((i for i in pending if i.get("onHead")), None)
        self.iid = item["id"] if item else None
        text = ""
        if item:
            if item.get("remindAt") is not None:
                text = QDateTime.fromMSecsSinceEpoch(item["remindAt"]).toString("M/d HH:mm  ")
            text += str(item.get("title") or "（无标题）")
        if text != self.text:
            self.text = text
            self.ensurePolished()
            short = self.label.fontMetrics().elidedText(" ".join(text.splitlines()), Qt.ElideRight, 192)
            self.label.setText(short.replace("&", "&&"))
            self.label.setToolTip("<span>" + escape(text) + "</span>")
            self.label.setAccessibleName(text)
            self.adjustSize()
        self.reposition()

    def reposition(self):
        cat = self.cat
        if (not self.iid or not cat.isVisible() or cat.dragging or cat._msg or
                cat._interaction or (cat.panel is not None and not sip.isdeleted(cat.panel) and cat.panel.isVisible())):
            self.hide()
            return
        anchor = cat.frameGeometry()
        screen = QApplication.screenAt(anchor.center()) or QApplication.primaryScreen()
        area = screen.availableGeometry().adjusted(5, 5, -5, -5)
        x = anchor.center().x() - self.width() // 2
        y = anchor.top() + anchor.height() // 5 - self.height() - 6
        if y < area.top():
            y = anchor.bottom() - anchor.height() // 5 + 6
        self.move(max(area.left(), min(x, area.right() - self.width() + 1)),
                  max(area.top(), min(y, area.bottom() - self.height() + 1)))
        if not self.isVisible():
            self.show()

    def open_item(self):
        if self.iid:
            self.edit(self.iid)

    def remove(self):
        try:
            set_on_head(self.iid, False)
        except DataError as exc:
            QMessageBox.warning(self, "猫咪备忘录", str(exc))
        self.events.refreshed.emit()
