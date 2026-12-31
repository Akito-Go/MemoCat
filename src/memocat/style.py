"""桌面菜单和原生编辑器共用的暖色样式。"""
from PyQt5.QtCore import Qt, QRectF, pyqtSignal
from PyQt5.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PyQt5.QtWidgets import (QMenu, QComboBox, QDateTimeEdit, QButtonGroup,
                             QWidget, QHBoxLayout, QPushButton, QCheckBox, QTextEdit)


def menu_icon(kind):
    pm = QPixmap(40, 40)
    pm.fill(Qt.transparent)
    pm.setDevicePixelRatio(2)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(QColor("#99502C" if kind != "exit" else "#796D64"),
                  1.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    if kind == "book":
        p.drawRoundedRect(QRectF(4, 2.5, 13, 15), 2, 2)
        p.drawLine(7, 3, 7, 17)
        p.drawLine(10, 7, 14, 7)
    elif kind == "food":
        p.drawArc(QRectF(2, 3, 16, 12), 180 * 16, 180 * 16)
        p.drawLine(2, 9, 18, 9)
        p.drawLine(6, 16, 14, 16)
        for x, y in ((6, 6), (10, 4), (14, 6)):
            p.drawPoint(x, y)
    elif kind == "yarn":
        p.drawEllipse(QRectF(2, 3, 13, 13))
        p.drawLine(3, 11, 10, 4)
        p.drawLine(5, 14, 13, 6)
        p.drawLine(8, 11, 12, 15)
        p.drawLine(11, 9, 14, 12)
        p.drawLine(9, 16, 18, 16)
    elif kind == "settings":
        for y, x in ((5, 7), (10, 13), (15, 8)):
            p.drawLine(2, y, x - 2, y)
            p.drawLine(x + 2, y, 18, y)
            p.drawEllipse(QRectF(x - 2, y - 2, 4, 4))
    elif kind == "locate":
        p.drawEllipse(QRectF(4, 4, 12, 12))
        p.drawEllipse(QRectF(9, 9, 2, 2))
        for a, b in ((2, 5), (15, 18)):
            p.drawLine(a, 10, b, 10)
            p.drawLine(10, a, 10, b)
    elif kind == "eye":
        p.drawArc(QRectF(1, 5, 18, 17), 20 * 16, 140 * 16)
        p.drawArc(QRectF(1, -2, 18, 17), 200 * 16, 140 * 16)
        p.drawEllipse(QRectF(7, 7, 6, 6))
    elif kind == "exit":
        p.drawArc(QRectF(3, 3.5, 14, 14), 128 * 16, 284 * 16)
        p.drawLine(10, 2, 10, 9)
    elif kind == "pin":
        p.drawLine(6, 3, 14, 3)
        for x, end in ((7, 4), (13, 16)):
            p.drawLine(x, 3, x, 9)
            p.drawLine(x, 9, end, 12)
        p.drawLine(4, 12, 16, 12)
        p.drawLine(10, 12, 10, 18)
    p.end()
    return QIcon(pm)


def action_menu():
    menu = QMenu()
    menu.setStyleSheet("""
        QMenu {background:#FFFCF7; color:#392E27; border:1px solid #DED4C7;
               padding:5px; font-size:14px;}
        QMenu::item {padding:8px 18px 8px 12px; border-radius:5px;}
        QMenu::icon {padding-left:6px;}
        QMenu::item:selected {background:#F9E5D3; color:#783618;}
        QMenu::separator {height:1px; margin:4px 7px; background:#E9E0D6;}
    """)
    return menu


class _Dropdown:
    """自定义边框后 Qt 不再绘制系统下拉箭头。"""
    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor("#756456" if self.isEnabled() else "#A69B91"),
                      1.6, Qt.SolidLine, Qt.RoundCap))
        p.translate(self.width() - 15, self.height() / 2)
        p.drawLine(-4, -2, 0, 2)
        p.drawLine(0, 2, 4, -2)
        p.end()


class ChoiceBox(_Dropdown, QComboBox):
    pass


class ReminderEdit(_Dropdown, QDateTimeEdit):
    pass


class Segments(QWidget):
    currentIndexChanged = pyqtSignal(int)

    def __init__(self, names, urgency=False):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8 if urgency else 0)
        self.group = QButtonGroup(self)
        for i, name in enumerate(names):
            b = QPushButton(name)
            b.setAutoDefault(False)
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setMinimumWidth(68)
            self.group.addButton(b, i)
            layout.addWidget(b, 1)
            if urgency:
                bg = ["#FFE2DB", "#FFEAD4", "#F3EED9", "#F5EFDF"][i]
                selected = "background:#BD4C11;color:white;border-color:#A93E08;"
                corners = "border-radius:10px;"
            else:
                bg = "#FFFAF2"
                selected = "background:#FFD8B6;border-color:#C69065;"
                side = "left" if i == 0 else "right" if i == len(names) - 1 else ""
                corners = "border-radius:0;"
                if side:
                    corners += f"border-top-{side}-radius:9px;border-bottom-{side}-radius:9px;"
            b.setStyleSheet(
                "QPushButton{background:%s;padding:6px 9px;color:#492915;%s}"
                "QPushButton:checked{%s font-weight:bold;}"
                "QPushButton:hover,QPushButton:focus{border-color:#AE521C;}"
                "QPushButton:pressed{background:#EFB182;color:#492915;border-color:#934313;}"
                "QPushButton:checked:pressed{background:#91360E;color:white;}"
                % (bg, corners, selected))
        self.group.buttonToggled[int, bool].connect(self._changed)
        self.setCurrentIndex(0)

    def _changed(self, index, checked):
        if checked:
            self.currentIndexChanged.emit(index)

    def setCurrentIndex(self, index):
        self.group.button(index).setChecked(True)

    def currentIndex(self):
        return self.group.checkedId()


class ReminderSwitch(QCheckBox):
    def __init__(self):
        super().__init__()
        self.setFixedSize(46, 28)
        self.setAccessibleName("提醒我")
        self.setToolTip("提醒我")
        self.setCursor(Qt.PointingHandCursor)

    def hitButton(self, point):
        return self.rect().contains(point)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor("#673719"), 1.5) if self.hasFocus() else Qt.NoPen)
        track = "#C95212" if self.isChecked() else "#AA9A8B"
        if self.isDown():
            track = "#8E3612" if self.isChecked() else "#6F5847"
        p.setBrush(QColor(track))
        p.drawRoundedRect(QRectF(1, 2, 44, 24), 12, 12)
        p.setPen(Qt.NoPen)
        p.setBrush(Qt.white)
        p.drawEllipse(23 if self.isChecked() else 3, 4, 20, 20)
        p.end()


class NotePaper(QTextEdit):
    def paintEvent(self, event):
        p = QPainter(self.viewport())
        p.setPen(QColor("#F1E5D8"))
        step = self.fontMetrics().lineSpacing()
        start = int(self.document().documentMargin()) - self.verticalScrollBar().value() % step
        for y in range(start + step, self.viewport().height(), step):
            p.drawLine(3, y, self.viewport().width() - 3, y)
        p.end()
        super().paintEvent(event)


EDITOR_STYLE = """
    QWidget#editor, QDialog {background:#FFF8EE;}
    QLabel, QCheckBox {color:#50301F; background:transparent; font-size:13px;}
    QDialog#item > QLabel {font-weight:bold;font-size:14px;}
    QLineEdit, QTextEdit, QComboBox, QDateTimeEdit {
        background:white; color:#332B26; border:1px solid #D5BCA5;
        selection-background-color:#F6D6B8; selection-color:#452916;
        font-size:14px; border-radius:7px; padding:6px 10px; min-height:20px;
    }
    QComboBox::drop-down, QDateTimeEdit::drop-down {border:none; width:25px;}
    QComboBox QAbstractItemView {background:white; color:#332B26;
        selection-background-color:#FAE6D3; selection-color:#783618;}
    QLineEdit:focus, QTextEdit:focus, QComboBox:focus, QDateTimeEdit:focus {
        border-color:#B85A26;}
    QDateTimeEdit:disabled {color:#847B72; background:#F2EFEA;}
    QPushButton {background:white; border:1px solid #D5BCA5; color:#59483B;
        border-radius:7px; padding:7px 15px; font-size:13px;}
    QPushButton:hover, QPushButton:focus {background:#F9E8D9; border-color:#C98459;}
    QPushButton:pressed {background:#EEC3A0; border-color:#A35F32;}
    QPushButton#primary {background:#BC4A0D; color:white; font-weight:bold;
        border:1px solid #BC4A0D; padding:8px 19px; font-size:14px;}
    QPushButton#primary:hover, QPushButton#primary:focus {background:#8E3612;}
    QPushButton#primary:pressed {background:#732D11;}
    QPushButton[rowAction="true"] {background:#FFFAF3; border:1px solid #E8D5C1;
        padding:4px; border-radius:8px;}
    QPushButton[rowAction="true"]:hover, QPushButton[rowAction="true"]:focus {
        background:#FCE6CF; border-color:#CB9160;}
    QPushButton[rowAction="true"]:pressed {background:#EDBC8F; border-color:#AD6231;}
    QPushButton#delete:hover, QPushButton#delete:focus {background:#FBE7E2; border-color:#CD7666;}
    QPushButton#delete:pressed {background:#F2ABA1; border-color:#B63D2D;}
    QPushButton#ghost {color:#4D5E2C; border-color:#929960; background:#FFF9EC;}
    QPushButton#ghost:hover, QPushButton#ghost:focus {background:#F1ECCD;}
    QPushButton#ghost:pressed {background:#D7DCB1; border-color:#62703D;}
    QScrollArea {border:none; background:transparent;}
"""

DELETE_STYLE = """
    QPushButton {background:#B63D2D; color:white; border:1px solid #A63022;
        border-radius:8px; font-weight:bold; padding:8px 15px;}
    QPushButton:hover, QPushButton:focus {background:#992E22;}
    QPushButton:pressed {background:#732116; border-color:#601A11;}
"""
