"""桌面小猫偏好。与位置共用 QSettings，不写入备忘存档。"""
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QCursor, QPixmap
from PyQt5.QtWidgets import (QApplication, QDialog, QFrame, QHBoxLayout, QLabel,
                             QPushButton, QVBoxLayout)

from .editor import make_icon, window_shortcut
from .head import open_head
from .stationery import sticker
from .style import EDITOR_STYLE, ReminderSwitch, Segments, menu_icon


SIZES = (75, 100, 125, 150)


class PetSettings(QDialog):
    def __init__(self, placement, reveal):
        super().__init__()
        self.placement = placement
        self.reveal = reveal
        prefs = placement.settings
        try:
            percent = int(prefs.value("catSize", 100))
        except (TypeError, ValueError, OverflowError):
            percent = 100
        if percent not in SIZES:
            percent = 100
        quiet = str(prefs.value("quietMode", False)).lower() in ("true", "1")
        placement.cat.set_size_percent(percent)
        placement.cat.set_quiet(quiet)
        placement.restore()

        self.setWindowTitle("小猫设置")
        self.setWindowIcon(make_icon())
        self.setStyleSheet(EDITOR_STYLE + """
            QFrame#card {background:#FFFDFA;border:1px solid #ECD9C6;border-radius:13px;}
            QLabel#title {font-size:23px;font-weight:bold;color:#442312;}
            QLabel#section {font-size:15px;font-weight:bold;}
            QLabel#hint {color:#80634E;font-size:12px;}
        """)
        root = QVBoxLayout(self)
        root.setContentsMargins(22, 16, 22, 18)
        root.setSpacing(12)
        head = QHBoxLayout()
        head.setSpacing(10)
        logo = QLabel()
        image = QPixmap(open_head(94))
        image.setDevicePixelRatio(2)
        logo.setPixmap(image)
        head.addWidget(logo)
        head.addWidget(QLabel("小猫设置", objectName="title"))
        head.addWidget(sticker("paw", 20, "#F67D5D"))
        head.addStretch()
        root.addLayout(head)

        def card(title, hint):
            frame = QFrame(objectName="card")
            row = QHBoxLayout(frame)
            row.setContentsMargins(16, 14, 16, 14)
            row.setSpacing(16)
            labels = QVBoxLayout()
            labels.setSpacing(5)
            labels.addWidget(QLabel(title, objectName="section"))
            labels.addWidget(QLabel(hint, objectName="hint"))
            row.addLayout(labels, 1)
            root.addWidget(frame)
            return row

        size = card("猫头大小", "仅调整桌面小猫")
        self.sizes = Segments(["迷你", "标准", "较大", "大号"])
        for index, value in enumerate(SIZES):
            self.sizes.group.button(index).setToolTip(f"{value}%")
        self.sizes.setCurrentIndex(SIZES.index(percent))
        self.sizes.currentIndexChanged.connect(self.resize_cat)
        size.addWidget(self.sizes)

        mode = card("安静模式", "收起互动气泡，保留眨眼、互动和到期提醒")
        self.quiet = ReminderSwitch()
        self.quiet.setAccessibleName("安静模式")
        self.quiet.setToolTip("安静模式")
        self.quiet.setChecked(quiet)
        self.quiet.toggled.connect(self.set_quiet)
        mode.addWidget(self.quiet)

        position = card("小猫位置", "将小猫移到鼠标所在屏幕的中央")
        locate = QPushButton(menu_icon("locate"), " 找回小猫")
        locate.clicked.connect(self.locate)
        position.addWidget(locate)

        footer = QHBoxLayout()
        reset = QPushButton("恢复默认")
        reset.setToolTip("恢复标准大小并关闭安静模式，保留小猫位置")
        reset.clicked.connect(self.reset)
        footer.addWidget(reset)
        footer.addStretch()
        footer.addWidget(QLabel("更改自动保存", objectName="hint"))
        done = QPushButton("完成", objectName="primary")
        done.clicked.connect(self.close)
        window_shortcut(self, "Ctrl+W", self.close)
        footer.addWidget(done)
        root.addLayout(footer)
        for button in self.findChildren(QPushButton):
            button.setCursor(Qt.PointingHandCursor)
            button.setAutoDefault(False)
        self.setFixedSize(self.sizeHint())

    def open_settings(self):
        self.placement.cat.panel.hide()
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def resize_cat(self, index):
        percent = SIZES[index]
        self.placement.cat.set_size_percent(percent)
        self.placement.settings.setValue("catSize", percent)
        self.placement.restore()

    def set_quiet(self, quiet):
        self.placement.cat.set_quiet(quiet)
        self.placement.settings.setValue("quietMode", quiet)

    def reset(self):
        self.sizes.setCurrentIndex(SIZES.index(100))
        self.quiet.setChecked(False)

    def locate(self):
        screen = QApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
        if screen:
            cat = self.placement.cat
            cat.panel.hide()
            cat.move(screen.availableGeometry().center() - cat.rect().center())
            self.placement.remember()
            self.reveal()
