# -*- coding: utf-8 -*-
"""原生备忘录编辑器（新建 / 编辑对话框 + 主窗口）。"""
import time
import traceback

from PyQt5.QtCore import Qt, QTimer, QRectF
from PyQt5.QtGui import QColor, QPainter, QIcon, QPixmap
from PyQt5.QtWidgets import (
    QWidget, QLabel, QVBoxLayout, QHBoxLayout, QScrollArea, QFrame,
    QPushButton, QDialog, QComboBox, QLineEdit, QTextEdit,
    QDateTimeEdit, QCheckBox, QMessageBox, QInputDialog, QGridLayout,
    QApplication,
)

from .art import FRAME_SIT
from .config import U_NAMES, U_COLORS
from .draw import draw_pixels
from .store import log, read_doc, write_doc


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


class ItemDialog(QDialog):
    """新建 / 编辑一条备忘录。edit_item=None 为新建。"""

    def __init__(self, cats, edit_item=None):
        super().__init__()
        self.edit_item = edit_item
        it = edit_item or {}
        self.setWindowTitle("编辑备忘" if edit_item else "新建备忘")
        self.setFixedWidth(420)
        self.setStyleSheet(
            "QDialog{background:#FCFBF7;}"
            "QLabel{color:#5C5344;font-size:12.5px;background:transparent;}"
            "QLineEdit,QTextEdit,QComboBox,QDateTimeEdit{background:#FFF;"
            "border:1px solid #E5E4DC;border-radius:8px;padding:5px 8px;"
            "color:#2D2C28;font-size:13px;}"
            "QPushButton{background:#E8853A;color:#fff;border:none;"
            "border-radius:8px;padding:7px 18px;font-size:13px;font-weight:bold;}"
            "QPushButton:hover{background:#D6742C;}"
            "QCheckBox{color:#5C5344;font-size:12.5px;}")
        g = QGridLayout(self)
        g.setVerticalSpacing(9)

        g.addWidget(QLabel("标题"), 0, 0)
        self.e_title = QLineEdit(str(it.get("title", "")))
        self.e_title.setPlaceholderText("要记什么事？")
        g.addWidget(self.e_title, 0, 1)

        g.addWidget(QLabel("分类"), 1, 0)
        hcat = QHBoxLayout()
        hcat.setSpacing(6)
        self.e_cat = QComboBox()
        self.e_cat.addItems(cats)
        if it.get("cat"):
            self.e_cat.setCurrentText(str(it.get("cat")))
        hcat.addWidget(self.e_cat, 1)
        b_newcat = QPushButton("新建分类")
        b_newcat.setFixedHeight(30)
        b_newcat.setStyleSheet("background:#7A96B8;padding:0 10px;font-size:12px;")
        b_newcat.clicked.connect(self._new_cat)
        hcat.addWidget(b_newcat)
        g.addLayout(hcat, 1, 1)

        g.addWidget(QLabel("重要度"), 2, 0)
        self.e_u = QComboBox()
        for i, nm in enumerate(U_NAMES):
            self.e_u.addItem(nm, i)
        self.e_u.setCurrentIndex(min(max(int(it.get("urgency", 3)), 0), 3))
        g.addWidget(self.e_u, 2, 1)

        g.addWidget(QLabel("提醒"), 3, 0)
        hrm = QHBoxLayout()
        hrm.setSpacing(6)
        self.e_rm_on = QCheckBox("提醒我")
        ra = it.get("remindAt")
        self.e_rm_on.setChecked(bool(ra))
        hrm.addWidget(self.e_rm_on)
        self.e_rm = QDateTimeEdit()
        self.e_rm.setCalendarPopup(True)
        self.e_rm.setDisplayFormat("yyyy/MM/dd HH:mm")
        if ra:
            from PyQt5.QtCore import QDateTime
            self.e_rm.setDateTime(QDateTime.fromMSecsSinceEpoch(int(ra)))
        else:
            from PyQt5.QtCore import QDateTime, QDate, QTime
            self.e_rm.setDateTime(QDateTime(QDate.currentDate().addDays(1), QTime(9, 0)))
        self.e_rm.setEnabled(bool(ra))
        self.e_rm_on.toggled.connect(self.e_rm.setEnabled)
        hrm.addWidget(self.e_rm, 1)
        g.addLayout(hrm, 3, 1)

        g.addWidget(QLabel("备注"), 4, 0)
        self.e_note = QTextEdit(str(it.get("note", "")))
        self.e_note.setFixedHeight(72)
        g.addWidget(self.e_note, 4, 1)

        hbtn = QHBoxLayout()
        hbtn.addStretch(1)
        b_cancel = QPushButton("取消")
        b_cancel.setStyleSheet("background:#B9B4A8;")
        b_cancel.clicked.connect(self.reject)
        b_ok = QPushButton("保存")
        b_ok.clicked.connect(self.accept)
        hbtn.addWidget(b_cancel)
        hbtn.addWidget(b_ok)
        g.addLayout(hbtn, 5, 0, 1, 2)
        self.e_title.setFocus()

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
        title = self.e_title.text().strip()
        it = self.edit_item
        if it is None:
            it = {"id": _uid(), "created": int(time.time() * 1000),
                  "done": False, "notified": True, "note": ""}
            doc["items"].append(it)
        it["title"] = title or "（无标题）"
        it["cat"] = self.e_cat.currentText()
        it["urgency"] = int(self.e_u.currentData())
        it["remindAt"] = (int(self.e_rm.dateTime().toMSecsSinceEpoch())
                          if self.e_rm_on.isChecked() else None)
        it["note"] = self.e_note.toPlainText().strip()
        it["notified"] = False if (it["remindAt"] and not it.get("done")) else it.get("notified", True)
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
        self.setWindowTitle("突发备忘录")
        self.setWindowIcon(make_icon())
        self.resize(760, 620)
        self.setStyleSheet(
            "QWidget{background:#F5F4EE;font-family:'Microsoft YaHei';}"
            "QLabel{color:#5C5344;background:transparent;}"
            "QPushButton{border:none;border-radius:7px;padding:4px 10px;"
            "color:#fff;font-size:11.5px;}"
            "QComboBox{background:#FFF;border:1px solid #E5E4DC;border-radius:7px;"
            "padding:3px 8px;color:#2D2C28;font-size:12px;}"
            "QScrollArea{border:none;background:transparent;}"
            "QScrollArea>QWidget>QWidget{background:transparent;}")

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 14, 18, 12)
        root.setSpacing(9)

        head = QHBoxLayout()
        t = QLabel("📝 突发备忘录")
        t.setStyleSheet("font-size:17px;font-weight:bold;color:#2D2C28;")
        head.addWidget(t)
        head.addStretch(1)
        self.stat_lbl = QLabel("")
        self.stat_lbl.setStyleSheet("font-size:12px;color:#8B8271;")
        head.addWidget(self.stat_lbl)
        b_add = QPushButton("＋ 新建")
        b_add.setStyleSheet("background:#E8853A;font-size:13px;font-weight:bold;padding:6px 16px;")
        b_add.setCursor(Qt.PointingHandCursor)
        b_add.clicked.connect(self._add)
        head.addWidget(b_add)
        root.addLayout(head)

        fil = QHBoxLayout()
        fil.setSpacing(8)
        fil.addWidget(QLabel("分类"))
        self.f_cat = QComboBox()
        self.f_cat.setMinimumWidth(110)
        self.f_cat.currentIndexChanged.connect(self.refresh)
        fil.addWidget(self.f_cat)
        fil.addWidget(QLabel("状态"))
        self.f_state = QComboBox()
        self.f_state.addItems(["未完成", "已完成", "全部"])
        self.f_state.currentIndexChanged.connect(self.refresh)
        fil.addWidget(self.f_state)
        fil.addStretch(1)
        root.addLayout(fil)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        inner = QWidget()
        inner.setStyleSheet("background:transparent;")
        self.list_lay = QVBoxLayout(inner)
        self.list_lay.setContentsMargins(0, 0, 6, 0)
        self.list_lay.setSpacing(6)
        self.list_lay.addStretch(1)
        self.scroll.setWidget(inner)
        root.addWidget(self.scroll, 1)

        self.tip_lbl = QLabel("双击小猫随时打开 · 数据实时同步到桌面面板")
        self.tip_lbl.setStyleSheet("font-size:11px;color:#A6A59E;")
        root.addWidget(self.tip_lbl)

        self._rm_timer = QTimer(self)
        self._rm_timer.timeout.connect(self._check_reminders)
        self._rm_timer.start(30000)
        self.refresh()

    # ---- 数据操作
    def _items(self):
        return read_doc()["items"]

    def _save(self, doc):
        write_doc(doc)

    def _find(self, doc, iid):
        return next((x for x in doc["items"] if x.get("id") == iid), None)

    def _add(self):
        doc = read_doc()
        dlg = ItemDialog(doc["cats"], None)
        if dlg.exec_() == QDialog.Accepted:
            dlg.apply(doc)
            self._save(doc)
            self.refresh()

    def _edit(self, iid):
        doc = read_doc()
        it = self._find(doc, iid)
        if it is None:
            return
        dlg = ItemDialog(doc["cats"], it)
        if dlg.exec_() == QDialog.Accepted:
            dlg.apply(doc)
            self._save(doc)
            self.refresh()

    def _toggle_done(self, iid):
        doc = read_doc()
        it = self._find(doc, iid)
        if it:
            it["done"] = not it.get("done")
            if it["done"]:
                it["notified"] = True
            self._save(doc)
            self.refresh()

    def _toggle_pin(self, iid):
        doc = read_doc()
        it = self._find(doc, iid)
        if it:
            it["pinned"] = not it.get("pinned")
            self._save(doc)
            self.refresh()

    @staticmethod
    def _paw_icon(color):
        """自绘小猫爪图标：三趾 + 主垫（QPainter 椭圆拼成）"""
        pm = QPixmap(32, 32)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(QColor(color))
        p.setPen(Qt.NoPen)
        # 三趾（上排三个小椭圆，中间趾略高）
        p.drawEllipse(5, 5, 8, 10)
        p.drawEllipse(13, 3, 8, 10)
        p.drawEllipse(21, 5, 8, 10)
        # 主垫（下方大扁椭圆）
        p.drawEllipse(7, 16, 20, 13)
        p.end()
        return QIcon(pm)

    def _del(self, iid, title):
        """删除确认弹框：粉爪=删除、灰爪=取消（自绘小猫爪图标）"""
        box = QMessageBox(self)
        box.setWindowTitle("删除备忘")
        box.setText("确定删除「%s」？" % title[:30])
        b_del = box.addButton("删除", QMessageBox.DestructiveRole)
        b_cancel = box.addButton("取消", QMessageBox.RejectRole)
        b_del.setIcon(self._paw_icon("#F48FB1"))       # 粉色小猫爪
        b_cancel.setIcon(self._paw_icon("#B9B4A8"))    # 灰色小猫爪
        b_font = "color:#8B5E3C;font-weight:bold;background:transparent;border:none;"
        b_del.setStyleSheet(b_font)
        b_cancel.setStyleSheet(b_font)
        box.setDefaultButton(b_cancel)
        box.exec_()
        if box.clickedButton() is b_del:
            doc = read_doc()
            doc["items"] = [x for x in doc["items"] if x.get("id") != iid]
            self._save(doc)
            self.refresh()

    def _check_reminders(self):
        """到期未完成的备忘：响铃 + 状态提示，notified 置位防重复。"""
        now = time.time() * 1000
        doc = read_doc()
        hit = None
        dirty = False
        for it in doc["items"]:
            ra = it.get("remindAt")
            if (ra and not it.get("done") and not it.get("notified")
                    and ra <= now):
                hit = it
                it["notified"] = True
                dirty = True
        if dirty:
            self._save(doc)
        if hit:
            QApplication.beep()
            self.tip_lbl.setText("⏰ 提醒：%s（%s）"
                                 % (str(hit.get("title", ""))[:40],
                                    str(hit.get("cat", ""))))
            self.tip_lbl.setStyleSheet("font-size:11.5px;color:#DC2626;font-weight:bold;")
            self.refresh()

    # ---- 渲染
    def refresh(self):
        doc = read_doc()
        items = doc["items"]
        # 分类下拉（保留选中项）
        cur = self.f_cat.currentText()
        self.f_cat.blockSignals(True)
        self.f_cat.clear()
        self.f_cat.addItem("全部分类")
        self.f_cat.addItems([str(c) for c in doc.get("cats", [])])
        if cur:
            pos = self.f_cat.findText(cur)
            self.f_cat.setCurrentIndex(pos if pos >= 0 else 0)
        self.f_cat.blockSignals(False)

        cat = self.f_cat.currentText()
        state = self.f_state.currentIndex()      # 0 未完成 1 已完成 2 全部
        pin_key = lambda i: (not i.get("pinned"), i.get("urgency", 3),
                             str(i.get("remindAt") or "9"))
        rows = [i for i in items
                if (state == 2 or bool(i.get("done")) == (state == 1))
                and (cat == "全部分类" or str(i.get("cat", "")) == cat)]
        rows.sort(key=pin_key)

        undone = sum(1 for i in items if not i.get("done"))
        done_n = len(items) - undone
        self.stat_lbl.setText("%d 条待办 · %d 条完成" % (undone, done_n))

        while self.list_lay.count():
            it = self.list_lay.takeAt(0)
            w = it.widget()
            if w:
                w.deleteLater()
        if not rows:
            e = QLabel("这里空空的～ 点右上角「＋ 新建」记一条")
            e.setAlignment(Qt.AlignCenter)
            e.setStyleSheet("color:#A6A59E;font-size:13px;padding:50px 0;")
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
            row.setStyleSheet("QFrame{background:%s;border:1px solid %s;border-radius:10px;}"
                              % ("#FFF7E0" if pinned else "#FDFDFB",
                                 "#EBCF8E" if pinned else "#EAE9E2"))
            h = QHBoxLayout(row)
            h.setContentsMargins(10, 8, 8, 8)
            h.setSpacing(9)
            bar = QFrame()
            bar.setFixedWidth(4)
            bar.setStyleSheet("background:%s;border:none;border-radius:2px;" % U_COLORS[u])
            h.addWidget(bar)
            v = QVBoxLayout()
            v.setSpacing(2)
            t_lbl = QLabel(str(it.get("title", "")))
            t_lbl.setWordWrap(True)
            f = t_lbl.font()
            f.setBold(True)
            f.setStrikeOut(done_flag)
            t_lbl.setFont(f)
            t_lbl.setStyleSheet("color:%s;font-size:13px;background:transparent;border:none;"
                                % ("#A6A59E" if done_flag else "#2D2C28"))
            v.addWidget(t_lbl)
            meta_bits = [str(it.get("cat", "")) or "未分类", U_NAMES[u]]
            if pinned:
                meta_bits.append("📌 置顶")
            ra = it.get("remindAt")
            if ra:
                try:
                    d = time.localtime(ra / 1000.0)
                    meta_bits.append("⏰ %d/%d %02d:%02d%s"
                                     % (d[1], d[2], d[3], d[4],
                                        " 已到期" if ra < now and not done_flag else ""))
                except Exception:
                    pass
            m_lbl = QLabel(" · ".join(b for b in meta_bits if b))
            m_lbl.setStyleSheet("color:#74726A;font-size:10.5px;background:transparent;border:none;")
            v.addWidget(m_lbl)
            h.addLayout(v)

            def btn(txt, tip, slot, color):
                b = QPushButton(txt)
                b.setFixedHeight(24)
                b.setFixedWidth(44 if len(txt) <= 2 else 52)
                b.setToolTip(tip)
                b.setCursor(Qt.PointingHandCursor)
                b.setStyleSheet("background:%s;" % color)
                b.clicked.connect(slot)
                return b
            h.addWidget(btn("编辑", "编辑这条备忘", lambda _, i=iid: self._edit(i), "#7A96B8"))
            h.addWidget(btn("完成" if not done_flag else "撤销", "切换完成状态",
                            lambda _, i=iid: self._toggle_done(i), "#4C9A6A"))
            h.addWidget(btn("置顶" if not pinned else "取消", "置顶 / 取消置顶",
                            lambda _, i=iid: self._toggle_pin(i), "#C9A227"))
            h.addWidget(btn("删除", "删除这条备忘",
                            lambda _, i=iid, t=str(it.get("title", "")): self._del(i, t),
                            "#C05B4D"))
            self.list_lay.addWidget(row)
        self.list_lay.addStretch(1)

    def paintEvent(self, event):
        """手绘纸片投影，与桌面面板同款。"""
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.Antialiasing)
            p.setPen(Qt.NoPen)
            for i in range(12, 0, -1):
                a = int(48 * (1.0 - (i - 1) / 12.0) ** 2.1)
                if a <= 0:
                    continue
                p.setBrush(QColor(112, 108, 96, min(a, 48)))
                p.drawRoundedRect(QRectF(8 - i, 8 - i + 1.5 + i * 0.42,
                                         self.width() - 16 + 2 * i,
                                         self.height() - 24 + 2 * i), 14 + i, 14 + i)
        finally:
            p.end()


def make_icon():
    pm = QPixmap(75, 51)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    draw_pixels(p, FRAME_SIT, 0, 0)
    p.end()
    return QIcon(pm)
