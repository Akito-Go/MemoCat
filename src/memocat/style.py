"""桌面菜单和原生编辑器共用的暖色样式。"""
from PyQt5.QtCore import Qt, QRectF
from PyQt5.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PyQt5.QtWidgets import QMenu, QComboBox, QDateTimeEdit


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


EDITOR_STYLE = """
    QWidget#editor, QDialog {background:#FBF8F3;}
    QLabel, QCheckBox {color:#51463C; background:transparent; font-size:13px;}
    QLineEdit, QTextEdit, QComboBox, QDateTimeEdit {
        background:white; color:#332B26; border:1px solid #D9CFC4;
        selection-background-color:#F6D6B8; selection-color:#452916;
        font-size:14px; border-radius:7px; padding:6px 10px; min-height:20px;
    }
    QComboBox::drop-down, QDateTimeEdit::drop-down {border:none; width:25px;}
    QComboBox QAbstractItemView {background:white; color:#332B26;
        selection-background-color:#FAE6D3; selection-color:#783618;}
    QLineEdit:focus, QTextEdit:focus, QComboBox:focus, QDateTimeEdit:focus {
        border-color:#B85A26;}
    QDateTimeEdit:disabled {color:#847B72; background:#F2EFEA;}
    QPushButton {background:white; border:1px solid #D9CFC4; color:#59483B;
        border-radius:7px; padding:7px 15px; font-size:13px;}
    QPushButton:hover, QPushButton:focus {background:#F9E8D9; border-color:#C98459;}
    QPushButton:pressed {background:#F3D5B9;}
    QPushButton#primary {background:#AE4818; color:white; font-weight:bold;
        border:1px solid #AE4818; padding:8px 19px; font-size:14px;}
    QPushButton#primary:hover, QPushButton#primary:focus {background:#8E3612;}
    QPushButton#primary:pressed {background:#732D11;}
    QPushButton[rowAction="true"] {background:transparent; border:none;
        padding:5px 8px; border-radius:5px;}
    QPushButton[rowAction="true"]:hover, QPushButton[rowAction="true"]:focus {
        background:#F2EAE0;}
    QPushButton#done[rowAction="true"] {color:#226249; background:#E6F3EB;}
    QPushButton#done:hover, QPushButton#done:focus {background:#CFE9DB;}
    QPushButton#delete {color:#A63B32;}
    QPushButton#delete:hover, QPushButton#delete:focus {background:#FBE7E2;}
    QScrollArea {border:none; background:transparent;}
"""
