# -*- coding: utf-8 -*-
"""原生备忘录编辑器（新建 / 编辑对话框 + 主窗口）。"""
import time
import traceback
from datetime import datetime
from functools import lru_cache, wraps

from PyQt5.QtCore import Qt, QSize, QObject, pyqtSignal, QDateTime, QDate, QTime, QTimer, QSignalBlocker
from PyQt5.QtGui import QPainter, QIcon, QPixmap, QKeySequence
from PyQt5.QtWidgets import (
    QWidget, QLabel, QVBoxLayout, QHBoxLayout, QScrollArea, QFrame,
    QPushButton, QDialog, QLineEdit, QShortcut,
    QMessageBox, QInputDialog, QGridLayout,
)

from .art import FRAME_SIT
from .config import U_NAMES, U_COLORS
from .head import open_head
from .draw import draw_pixels
from .style import EDITOR_STYLE, DELETE_STYLE, ChoiceBox, ReminderEdit, Segments, ReminderSwitch, NotePaper
from .stationery import icon, sticker, peeking_cat, empty_state
from .reminders import item_menu
from .timing import Reading, matches_time, read_time
from .store import Conflict, DataError, lock, find_item, log, pin_key, read_doc, set_done, toggle_pin, write_doc


def guard_data(action):
    """仅在用户操作失败时弹窗，后台轮询错误由各视图就地提示。"""
    @wraps(action)
    def guarded(self, *args, **kwargs):
        try:
            return action(self, *args, **kwargs)
        except DataError as exc:
            QMessageBox.warning(self, "猫咪备忘录", str(exc))
    return guarded


class Completion(QObject):
    refreshed = pyqtSignal()
    added = pyqtSignal()
    changed = pyqtSignal(object, bool)

    def apply(self, iid, done, expected=None):
        if set_done(iid, done, expected):
            self.changed.emit(iid, done)
        # 即使条目已被其他入口处理或删除，也要让旧视图回读当前状态。
        self.refreshed.emit()


@lru_cache(maxsize=1)
def completion():
    """桌面各窗口共享，首次创建窗口时再初始化 Qt 对象。"""
    return Completion()


def open_editor():
    """打开原生 Qt 编辑器窗口（单例）。

    早期用系统默认浏览器开 http://127.0.0.1:18765，后被 Edge 直开
    接管过一版；现在改为进程内 QFileDialog 同栈的原生窗口，不再
    依赖任何浏览器，也不会有地址栏。
    """
    try:
        w = EditorWindow.instance()
        w.show()
        w.raise_()
        w.activateWindow()
        w.refresh()
        log("editor opened via native window")
    except Exception:
        log("editor open failed: " + traceback.format_exc())

def _uid():
    """与网页版 uid() 同风格：m + base36(毫秒时间戳)截 11 位。"""
    AL = "0123456789abcdefghijklmnopqrstuvwxyz"
    n = int(time.time() * 1000)
    s = ""
    while n:
        s = AL[n % 36] + s
        n //= 36
    return ("m" + s)[-12:]


def append_memo(doc, title, category, urgency, reminder):
    item = {"id": _uid(), "created": int(time.time() * 1000), "done": False, "note": "",
            "title": title or "（无标题）", "cat": category, "urgency": urgency,
            "remindAt": reminder, "notified": reminder is None}
    doc["items"].append(item)
    return item


class TimeHint(QPushButton):
    """快速记录和新建弹窗共用的可取消提醒预览。"""

    changed = pyqtSignal(object)

    def __init__(self, field):
        super().__init__()
        self.field = field
        self.reading = Reading("")
        self.ignored = ""
        self.setAutoDefault(False)
        self.setCursor(Qt.PointingHandCursor)
        self.setStyleSheet("""
            QPushButton {background:#FFF0D9;color:#8B410E;border:1px solid #E4B787;
                         border-radius:9px;font-size:12px;padding:4px 7px;}
            QPushButton:hover {background:#FFE0B7;border-color:#BD6B33;}
            QPushButton:pressed {background:#F6C799;}
        """)
        self.hide()
        self.clicked.connect(self.dismiss)
        field.textChanged.connect(self.parse)

    def parse(self, text):
        if self.ignored and text.strip().startswith(self.ignored):
            return
        self.ignored = ""
        value = read_time(text)
        if value.when and value.prefix == self.reading.prefix:
            # 修改事项内容时，保持已经预览的绝对时间不变。
            value = value._replace(when=self.reading.when)
        self.reading = value
        if value.when:
            self.setText(value.when.strftime("提醒  %Y/%m/%d %H:%M  ×"))
            self.setToolTip("取消识别并保留原文")
        elif value.warning:
            self.setText(value.warning + "  ×")
            self.setToolTip("关闭提示")
        self.setVisible(bool(value.when or value.warning))
        self.changed.emit(value.when)

    def dismiss(self):
        self.ignored = self.reading.prefix or self.field.text().strip()
        self.reading = Reading("")
        self.hide()
        self.changed.emit(None)
        self.field.setFocus()

    def title(self):
        return self.reading.title if self.reading.when else self.field.text().strip()

    def current(self):
        if self.reading.when and self.reading.when <= datetime.now():
            self.setText("提醒已过期，请重设或取消  ×")
            return False
        return True


def window_shortcut(window, key, callback):
    # Qt 在 macOS 上将 Ctrl 映射到 Command。仅当前窗口响应，长按不连续触发。
    shortcut = QShortcut(QKeySequence(key), window)
    shortcut.setAutoRepeat(False)
    shortcut.activated.connect(callback)
    return shortcut.key().toString(QKeySequence.NativeText)


def confirm_discard(parent, title, message, action, cancel):
    box = QMessageBox(parent)
    box.setWindowTitle(title)
    box.setText(message)
    destructive = box.addButton(action, QMessageBox.DestructiveRole)
    b_cancel = box.addButton(cancel, QMessageBox.RejectRole)
    destructive.setStyleSheet(DELETE_STYLE)
    destructive.setIcon(icon("paw", "#FFFFFF"))
    b_cancel.setIcon(icon("paw", "#936549"))
    for button in (destructive, b_cancel):
        button.setCursor(Qt.PointingHandCursor)
        button.setMinimumWidth(94)
    box.setDefaultButton(b_cancel)
    box.setEscapeButton(b_cancel)
    window_shortcut(box, "Ctrl+W", b_cancel.click)
    box.exec_()
    return box.clickedButton() is destructive


class ItemDialog(QDialog):
    """新建 / 编辑一条备忘录。edit_item=None 为新建。"""

    def __init__(self, cats, edit_item=None):
        super().__init__()
        self.edit_item = edit_item
        it = edit_item or {}
        self.setWindowTitle("编辑备忘" if edit_item else "新建备忘")
        self.setFixedWidth(492)
        self.setObjectName("item")
        self.setStyleSheet(EDITOR_STYLE)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(22, 9, 22, 16)
        header = QHBoxLayout()
        header.addWidget(sticker("edit", 25, "#AF470E"))
        title = QLabel(self.windowTitle())
        title.setStyleSheet("font-size:21px;font-weight:bold;color:#452311;")
        header.addWidget(title)
        header.addStretch()
        header.addWidget(peeking_cat())
        outer.addLayout(header)
        g = QGridLayout()
        outer.addLayout(g)
        g.setContentsMargins(0, 0, 0, 0)
        g.setHorizontalSpacing(18)
        g.setVerticalSpacing(10)
        g.setColumnStretch(1, 1)

        g.addWidget(QLabel("标题"), 0, 0)
        self.e_title = QLineEdit(str(it.get("title", "")))
        self.e_title.setPlaceholderText("要记什么事？")
        g.addWidget(self.e_title, 0, 1)

        g.addWidget(QLabel("分类"), 1, 0)
        hcat = QHBoxLayout()
        hcat.setSpacing(6)
        self.e_cat = ChoiceBox()
        self.e_cat.addItems(cats)
        if it.get("cat"):
            self.e_cat.setCurrentText(str(it.get("cat")))
        hcat.addWidget(self.e_cat, 1)
        b_newcat = QPushButton("新建分类")
        b_newcat.setObjectName("ghost")
        b_newcat.setIcon(icon("folder", "#627039"))
        b_newcat.setAutoDefault(False)
        b_newcat.setCursor(Qt.PointingHandCursor)
        b_newcat.clicked.connect(self._new_cat)
        hcat.addWidget(b_newcat)
        g.addLayout(hcat, 1, 1)

        g.addWidget(QLabel("重要度"), 2, 0)
        self.e_u = Segments(U_NAMES, urgency=True)
        self.e_u.setCurrentIndex(min(max(int(it.get("urgency", 3)), 0), 3))
        g.addWidget(self.e_u, 2, 1)

        self.e_rm_on = ReminderSwitch()
        ra = it.get("remindAt")
        self.e_rm_on.setChecked(ra is not None)
        g.addWidget(QLabel("提醒"), 3, 0)
        reminder = QHBoxLayout()
        reminder.setSpacing(10)
        reminder.addWidget(self.e_rm_on)
        reminder.addWidget(sticker("calendar", 18))
        self.e_rm = ReminderEdit()
        self.e_rm.setCalendarPopup(True)
        self.e_rm.setDisplayFormat("yyyy/MM/dd HH:mm")
        if ra is not None:
            self.e_rm.setDateTime(QDateTime.fromMSecsSinceEpoch(int(ra)))
        else:
            self.e_rm.setDateTime(QDateTime(QDate.currentDate().addDays(1), QTime(9, 0)))
        self.e_rm.setEnabled(ra is not None)
        self.e_rm_on.toggled.connect(self.e_rm.setEnabled)
        reminder.addWidget(self.e_rm, 1)
        g.addLayout(reminder, 3, 1)

        g.addWidget(QLabel("备注"), 4, 0, Qt.AlignTop)
        self.e_note = NotePaper(str(it.get("note", "")))
        self.e_note.setFixedHeight(84)
        g.addWidget(self.e_note, 4, 1)

        hbtn = QHBoxLayout()
        hbtn.setSpacing(10)
        self.hint = None
        if edit_item is None:
            self.hint = TimeHint(self.e_title)
            self.hint.changed.connect(self._suggest)
            self.e_rm_on.toggled.connect(self._manual_time)
            self.e_rm.dateTimeChanged.connect(self._manual_time)
            self.e_title.setPlaceholderText("例如：明天下午3点开会")
            hbtn.addWidget(self.hint)
        hbtn.addStretch(1)
        b_cancel = QPushButton("取消")
        b_cancel.setAutoDefault(False)
        b_cancel.setMinimumWidth(72)
        b_cancel.setCursor(Qt.PointingHandCursor)
        b_cancel.clicked.connect(self.reject)
        b_ok = QPushButton("保存")
        b_ok.setObjectName("primary")
        b_ok.setIcon(icon("paw", "#FFFFFF"))
        b_ok.setDefault(True)
        b_ok.setMinimumWidth(72)
        b_ok.setCursor(Qt.PointingHandCursor)
        b_ok.clicked.connect(self.accept)
        hbtn.addWidget(b_cancel)
        hbtn.addWidget(b_ok)
        g.addLayout(hbtn, 5, 0, 1, 2)
        self.e_title.setFocus()
        self._initial = self._form_state()
        window_shortcut(self, "Ctrl+W", self.reject)
        b_ok.setToolTip("保存 " + window_shortcut(self, "Ctrl+S", b_ok.click))

    def _suggest(self, when):
        with QSignalBlocker(self.e_rm_on), QSignalBlocker(self.e_rm):
            self.e_rm_on.setChecked(when is not None)
            self.e_rm.setEnabled(when is not None)
            if when:
                self.e_rm.setDateTime(QDateTime.fromMSecsSinceEpoch(round(when.timestamp() * 1000)))

    def _manual_time(self):
        # 用户接管时间后，本次新建不再根据标题覆盖手动设置。
        if self.hint is not None:
            self.e_title.textChanged.disconnect(self.hint.parse)
            self.hint.hide()
            self.hint = None

    def accept(self):
        if self.hint is None or self.hint.current():
            super().accept()

    def _form_state(self):
        return (self.e_title.text(), self.e_note.toPlainText(), self.e_cat.currentText(),
                self.e_u.currentIndex(), self.e_rm.dateTime() if self.e_rm_on.isChecked() else None,
                tuple(getattr(self, "_new_cats", ())))

    def reject(self):
        # Esc、取消、窗口关闭按钮及关闭快捷键统一走这里。
        if self._form_state() != self._initial and not confirm_discard(
                self, "未保存的更改", "备忘还没有保存，要放弃更改吗？", "放弃更改", "继续编辑"):
            return
        super().reject()

    def _new_cat(self):
        txt, ok = QInputDialog.getText(self, "新建分类", "分类名：")
        txt = (txt or "").strip()
        if ok and txt:
            if self.e_cat.findText(txt) < 0:
                self.e_cat.addItem(txt)
                self._new_cats = getattr(self, "_new_cats", [])
                self._new_cats.append(txt)
            self.e_cat.setCurrentText(txt)

    def apply(self, doc):
        """把表单写回 doc：新建则 append，编辑则原地更新。返回该 item。"""
        title = self.hint.title() if self.hint else self.e_title.text().strip()
        it = self.edit_item
        category = self.e_cat.currentText()
        urgency = self.e_u.currentIndex()
        reminder = self.e_rm.dateTime().toMSecsSinceEpoch() if self.e_rm_on.isChecked() else None
        if it is None:
            it = append_memo(doc, title, category, urgency, reminder)
        else:
            if it.get("remindAt") != reminder:
                it["notified"] = reminder is None or bool(it.get("done"))
            it.update(title=title or "（无标题）", cat=category, urgency=urgency, remindAt=reminder)
        it["note"] = self.e_note.toPlainText().strip()
        # 新建分类落盘
        for c in getattr(self, "_new_cats", []):
            if c not in doc["cats"]:
                doc["cats"].append(c)
        return it


class EditorWindow(QWidget):
    """原生 Qt 备忘录编辑器（替代网页版）：增删改查/置顶/提醒。"""
    _inst = None

    @classmethod
    def instance(cls):
        if cls._inst is None or not cls._inst.isVisible():
            if cls._inst is None:
                cls._inst = cls()
        return cls._inst

    def __init__(self):
        super().__init__()
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setObjectName("editor")
        self.setWindowTitle("猫咪备忘录")
        self.setWindowIcon(make_icon())
        self.resize(740, 462)
        self.setMinimumSize(580, 380)
        self.setStyleSheet(EDITOR_STYLE)
        root = QVBoxLayout(self)
        root.setContentsMargins(22, 16, 22, 0)
        root.setSpacing(10)

        head = QHBoxLayout()
        head.setSpacing(12)
        logo = QLabel()
        head_image = open_head(98)
        if not head_image.isNull():
            scaled = QPixmap(head_image)
            scaled.setDevicePixelRatio(2)
            logo.setPixmap(scaled)
        else:
            logo.setPixmap(make_icon().pixmap(36, 34))
        head.addWidget(logo)
        t = QLabel("猫咪备忘录")
        t.setStyleSheet("font-size:25px;font-weight:bold;color:#442312;")
        head.addWidget(t)
        head.addWidget(sticker("paw", 20, "#F67D5D"))
        self.stat_lbl = QLabel("")
        self.stat_lbl.setStyleSheet("font-size:13px;color:#67442F;border-left:1px solid #DFCAB7;padding-left:14px;;")
        head.addWidget(self.stat_lbl)
        head.addStretch(1)
        b_add = QPushButton(icon("edit", "#FFFFFF"), " 新建")
        b_add.setObjectName("primary")
        b_add.setCursor(Qt.PointingHandCursor)
        b_add.clicked.connect(lambda: self._add())
        b_add.setToolTip("新建 " + window_shortcut(self, "Ctrl+N", b_add.click))
        window_shortcut(self, "Ctrl+W", self.close)
        window_shortcut(self, "Esc", self.close)
        head.addWidget(b_add)
        root.addLayout(head)

        search = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("搜索标题或备注")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.refresh)
        search.addWidget(self.search, 1)
        window_shortcut(self, "Ctrl+F", self.search.setFocus)
        self.f_time = ChoiceBox()
        self.f_time.addItems(["全部时间", "今天提醒", "已逾期", "未来七天"])
        self.f_time.setFixedWidth(132)
        self.f_time.currentIndexChanged.connect(self.refresh)
        search.addWidget(self.f_time)
        clear = QPushButton("清除筛选")
        clear.setObjectName("ghost")
        clear.setCursor(Qt.PointingHandCursor)
        clear.clicked.connect(self.clear_filters)
        search.addWidget(clear)
        root.addLayout(search)
        self._time_refresh = QTimer(self)
        self._time_refresh.timeout.connect(self._refresh_if_visible)

        fil = QHBoxLayout()
        fil.setSpacing(8)
        self.f_cat = ChoiceBox()
        self.f_cat.setFixedWidth(204)
        self.f_cat.currentIndexChanged.connect(self.refresh)
        fil.addWidget(self.f_cat)
        fil.addStretch(1)
        self.f_state = Segments(["未完成", "已完成", "全部"])
        self.f_state.currentIndexChanged.connect(self.refresh)
        fil.addWidget(self.f_state)
        root.addLayout(fil)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.viewport().setStyleSheet("background:transparent;")
        inner = QWidget()
        inner.setStyleSheet("background:transparent;")
        self.list_lay = QVBoxLayout(inner)
        self.list_lay.setContentsMargins(0, 0, 6, 0)
        self.list_lay.setSpacing(6)
        self.list_lay.addStretch(1)
        self.scroll.setWidget(inner)
        root.addWidget(self.scroll, 1)

        self.tip_lbl = QLabel("双击小猫随时打开 · 数据实时同步到桌面面板")
        self.tip_lbl.setStyleSheet("font-size:12px;color:#776A5F;")
        foot = QHBoxLayout()
        foot.addWidget(self.tip_lbl, 1)
        foot.addWidget(sticker("tail", 86), 0, Qt.AlignBottom)
        root.addLayout(foot)

        self.tip_lbl.setTextFormat(Qt.PlainText)
        self._read_failed = False
        completion().refreshed.connect(self._refresh_if_visible)
        self.refresh()

    def clear_filters(self):
        with QSignalBlocker(self.search), QSignalBlocker(self.f_time), \
                QSignalBlocker(self.f_cat), QSignalBlocker(self.f_state):
            self.search.clear()
            self.f_time.setCurrentIndex(0)
            self.f_cat.setCurrentIndex(0)
            self.f_state.setCurrentIndex(0)
        self.refresh()

    # ---- 数据操作
    @guard_data
    def _add(self):
        dlg = ItemDialog(read_doc()["cats"], None)
        if self._save_dialog(dlg):
            completion().added.emit()
            self.refresh()

    @guard_data
    def _edit(self, iid):
        doc = read_doc()
        item = find_item(doc, iid)
        if item is None:
            return
        dlg = ItemDialog(doc["cats"], item)
        if self._save_dialog(dlg, item):
            completion().refreshed.emit()

    def _save_dialog(self, dlg, original=None):
        while dlg.exec_() == QDialog.Accepted:
            try:
                with lock:
                    doc = read_doc()
                    if original is not None:
                        # 提醒状态和置顶可独立变化，只核对表单编辑的内容。
                        latest = find_item(doc, original["id"])
                        if latest is None or any(original.get(k) != latest.get(k) for k in
                                                 ("created", "title", "note", "cat", "urgency", "remindAt")):
                            raise Conflict("这条备忘已改变或删除，请复制草稿后重新打开。")
                        dlg.edit_item = latest
                    dlg.apply(doc)
                    write_doc(doc)
                return True
            except Conflict as exc:
                QMessageBox.warning(self, "未保存，草稿已保留", str(exc))
        return False

    def _refresh_if_visible(self):
        if self.isVisible():
            self.refresh()

    @guard_data
    def _set_done(self, iid, done):
        completion().apply(iid, done)

    @guard_data
    def _row_menu(self, iid):
        item_menu(self, iid, completion())

    @guard_data
    def _toggle_pin(self, iid):
        if toggle_pin(iid):
            self.refresh()

    @guard_data
    def _del(self, iid, title, shown=None):
        """删除前确认，默认取消。"""
        original = shown if shown is not None else find_item(read_doc(), iid)
        if original is None:
            return
        if confirm_discard(self, "删除备忘", "确定删除「%s」？" % title[:30], "删除", "取消"):
            with lock:
                doc = read_doc()
                if find_item(doc, iid) != original:
                    self.refresh()
                    raise Conflict("这条备忘已更新，未删除。请核对后重试。")
                doc["items"] = [x for x in doc["items"] if x.get("id") != iid]
                write_doc(doc)
            completion().refreshed.emit()

    @classmethod
    def show_reminders(cls, summary, details):
        window = cls._inst
        if window is not None and window.isVisible():
            text = f"⏰ {summary} · {details}"
            window.tip_lbl.setText(window.tip_lbl.fontMetrics().elidedText(
                text, Qt.ElideRight, window.tip_lbl.width()))
            window.tip_lbl.setToolTip(details)
            window.tip_lbl.setStyleSheet("color:#DC2626;font-weight:bold;")
            window.refresh()

    def refresh(self):
        try:
            doc = read_doc()
        except DataError as exc:
            self._read_failed = True
            self.stat_lbl.setText("读取失败")
            self.tip_lbl.setText(str(exc))
            return
        if self._read_failed:
            self._read_failed = False
            self.tip_lbl.setText("已恢复读取")
        items = doc["items"]
        # 分类下拉（保留选中项）
        cur = self.f_cat.currentText()
        self.f_cat.blockSignals(True)
        self.f_cat.clear()
        self.f_cat.addItem(icon("folder", "#B95309"), "全部分类")
        self.f_cat.addItems([str(c) for c in doc.get("cats", [])])
        if cur:
            pos = self.f_cat.findText(cur)
            self.f_cat.setCurrentIndex(pos if pos >= 0 else 0)
        self.f_cat.blockSignals(False)

        cat = self.f_cat.currentText()
        state = self.f_state.currentIndex()      # 0 未完成 1 已完成 2 全部
        query = self.search.text().strip().casefold()
        period = self.f_time.currentIndex()
        moment = datetime.now()
        if period and not self._time_refresh.isActive():
            self._time_refresh.start(30000)
        elif not period:
            self._time_refresh.stop()
        rows = [i for i in items
                if (state == 2 or bool(i.get("done")) == (state == 1))
                and matches_time(i, period, moment)
                and (not query or any(query in str(i.get(k, "")).casefold() for k in ("title", "note")))
                and (cat == "全部分类" or str(i.get("cat", "")) == cat)]
        rows.sort(key=pin_key)

        undone = sum(1 for i in items if not i.get("done"))
        done_n = len(items) - undone
        self.stat_lbl.setText("%d 条待办 · %d 条完成" % (undone, done_n))

        while self.list_lay.count():
            it = self.list_lay.takeAt(0)
            w = it.widget()
            if w:
                w.hide()
                w.deleteLater()
        if not rows:
            e = empty_state("暂无符合条件的备忘" if items else "今天没有待办啦～",
                            "试试清除筛选或更换关键词" if items else "点击右上角「新建」记一条")
            self.list_lay.addStretch(1)
            self.list_lay.addWidget(e)
            self.list_lay.addStretch(1)
            return
        now = time.time() * 1000
        for it in rows:
            iid = str(it.get("id") or "")
            done_flag = bool(it.get("done"))
            pinned = bool(it.get("pinned"))
            u = min(max(int(it.get("urgency", 3)), 0), 3)
            row = QFrame()
            row.setObjectName("memo")
            if iid:
                row.setContextMenuPolicy(Qt.CustomContextMenu)
                row.customContextMenuRequested.connect(lambda pos, i=iid: self._row_menu(i))
            row.setStyleSheet("#memo{background:%s;border:1px solid %s;border-radius:10px;}"
                              % ("#FFE7C8" if pinned else "#FFFFFF",
                                 "#E9AF72" if pinned else "#E5D5C5"))
            h = QHBoxLayout(row)
            h.setContentsMargins(15, 12, 10, 12)
            h.setSpacing(5)
            dot = QFrame()
            dot.setFixedSize(8, 8)
            dot.setStyleSheet("background:%s;border-radius:4px;" % U_COLORS[u])
            h.addWidget(dot)
            h.addSpacing(6)
            v = QVBoxLayout()
            v.setSpacing(2)
            t_lbl = QLabel(str(it.get("title", "")))
            t_lbl.setTextFormat(Qt.PlainText)
            t_lbl.setWordWrap(True)
            f = t_lbl.font()
            f.setBold(True)
            f.setStrikeOut(done_flag)
            t_lbl.setFont(f)
            t_lbl.setStyleSheet("color:%s;font-size:16px;background:transparent;border:none;"
                                % ("#796F66" if done_flag else "#482616"))
            v.addWidget(t_lbl)
            meta_bits = [str(it.get("cat", "")) or "未分类", U_NAMES[u]]
            if it.get("onHead"):
                meta_bits.insert(0, "猫头展示中")
            if pinned:
                meta_bits.insert(0, "置顶")
            ra = it.get("remindAt")
            if ra is not None:
                try:
                    d = time.localtime(ra / 1000.0)
                    meta_bits.append("提醒 %d/%d %02d:%02d%s"
                                     % (d[1], d[2], d[3], d[4],
                                        " 已到期" if ra < now and not done_flag else ""))
                except Exception:
                    pass
            m_lbl = QLabel(" · ".join(b for b in meta_bits if b))
            m_lbl.setTextFormat(Qt.PlainText)
            m_lbl.setWordWrap(True)
            m_lbl.setStyleSheet("color:#68442F;font-size:13px;")
            v.addWidget(m_lbl)
            h.addLayout(v, 1)

            def btn(txt, tip, slot, name):
                kind = "undo" if name == "done" and done_flag else name
                color = "#ba6200" if name == "pin" and pinned else "#553420"
                b = QPushButton(icon(kind, color), "")
                b.setFixedSize(36, 34)
                b.setIconSize(QSize(21, 21))
                b.setAccessibleName(txt)
                b.setObjectName(name)
                b.setProperty("rowAction", True)
                b.setToolTip(tip)
                b.setCursor(Qt.PointingHandCursor)
                b.clicked.connect(slot)
                h.addWidget(b)

            btn("编辑", "编辑这条备忘", lambda _, i=iid: self._edit(i), "edit")
            btn("完成" if not done_flag else "撤销", "撤销完成" if done_flag else "标记完成",
                lambda _, i=iid, target=not done_flag: self._set_done(i, target), "done")
            btn("取消置顶" if pinned else "置顶", "取消置顶" if pinned else "置顶",
                lambda _, i=iid: self._toggle_pin(i), "pin")
            btn("删除", "删除这条备忘",
                lambda _, i=iid, row=it: self._del(i, str(row.get("title", "")), row), "delete")
            self.list_lay.addWidget(row)
        self.list_lay.addStretch(1)


def make_icon():
    head = open_head()
    if not head.isNull():
        return QIcon(head)
    pm = QPixmap(75, 51)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    draw_pixels(p, FRAME_SIT, 0, 0)
    p.end()
    return QIcon(pm)
