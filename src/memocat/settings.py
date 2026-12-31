"""桌面小猫偏好。与位置共用 QSettings，不写入备忘存档。"""
from PyQt5.QtCore import QDir, Qt, QUrl
from PyQt5.QtGui import QCursor, QDesktopServices, QPixmap
from PyQt5.QtWidgets import (QApplication, QDialog, QFileDialog, QMessageBox, QFrame, QHBoxLayout, QLabel,
                             QPushButton, QVBoxLayout)

from . import location, store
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

        storage = QFrame(objectName="card")
        layout = QVBoxLayout(storage)
        layout.setContentsMargins(16, 12, 16, 14)
        layout.setSpacing(8)
        title = QHBoxLayout()
        title.addWidget(QLabel("备忘存储位置", objectName="section"))
        title.addStretch()
        self.storage_state = QLabel(objectName="hint")
        title.addWidget(self.storage_state)
        layout.addLayout(title)
        self.path_label = QLabel(objectName="hint")
        self.path_label.setTextFormat(Qt.PlainText)
        self.path_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        layout.addWidget(self.path_label)
        actions = QHBoxLayout()
        self.open_folder = QPushButton("打开文件夹")
        self.open_folder.clicked.connect(self.open_directory)
        self.change_folder = QPushButton("更改位置", objectName="primary")
        self.change_folder.clicked.connect(self.choose_directory)
        self.restore_folder = QPushButton("恢复默认路径")
        self.restore_folder.clicked.connect(lambda: self.switch_directory(location.DEFAULT))
        actions.addWidget(self.open_folder)
        actions.addWidget(self.restore_folder)
        actions.addStretch()
        actions.addWidget(self.change_folder)
        layout.addLayout(actions)
        root.addWidget(storage)

        footer = QHBoxLayout()
        reset = QPushButton("恢复默认")
        reset.setToolTip("恢复标准大小并关闭安静模式，保留小猫位置和存储路径")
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
        self.refresh_directory()

    def refresh_directory(self):
        directory = location.current()
        path = QDir.toNativeSeparators(str(directory))
        try:
            available = directory.is_dir() and (not store.custom_directory or (directory / location.MAIN).is_file())
        except OSError:
            available = False
        self.storage_state.setText("自定义" if store.custom_directory else "默认")
        if store.location_error or not available:
            self.storage_state.setText("不可用 · 已暂停写入")
        text = store.location_error or path
        self.path_label.setToolTip(text)
        self.path_label.setText(self.path_label.fontMetrics().elidedText(
            text, Qt.ElideMiddle, self.width() - 86))
        self.restore_folder.setEnabled(store.custom_directory and not store.location_error)
        self.change_folder.setEnabled(not store.location_error)

    def open_directory(self):
        directory = location.current()
        try:
            opened = directory.is_dir() and QDesktopServices.openUrl(QUrl.fromLocalFile(str(directory)))
        except OSError:
            opened = False
        if not opened:
            QMessageBox.warning(self, "打开文件夹", "无法打开目录，请检查设备连接和访问权限。")

    def choose_directory(self):
        folder = QFileDialog.getExistingDirectory(self, "选择备忘存储位置", str(location.current()))
        if folder:
            self.switch_directory(folder)

    def switch_directory(self, folder):
        box = QMessageBox(self)
        box.setWindowTitle("更改备忘存储位置")
        box.setTextFormat(Qt.PlainText)
        box.setText("将备忘和备份复制到以下目录？")
        box.setInformativeText(QDir.toNativeSeparators(str(folder)) +
                               "\n\n原目录的文件会保留。恢复默认路径时，未变动的旧文件会单独归档。")
        confirm = box.addButton("复制并切换", QMessageBox.AcceptRole)
        cancel = box.addButton("取消", QMessageBox.RejectRole)
        box.setDefaultButton(cancel)
        box.setEscapeButton(cancel)
        box.exec_()
        if box.clickedButton() is not confirm:
            return
        try:
            archive = location.move_to(folder)
        except store.DataError as exc:
            QMessageBox.warning(self, "未切换存储位置", str(exc))
        else:
            if archive:
                QMessageBox.information(self, "已恢复默认路径", f"默认目录的旧文件已保存在 {archive.name}")
        self.refresh_directory()

    def open_settings(self):
        self.refresh_directory()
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
