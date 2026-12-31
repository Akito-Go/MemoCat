"""桌面小猫偏好。与位置共用 QSettings，不写入备忘存档。"""
from datetime import datetime
from pathlib import Path

from PyQt5.QtCore import QDir, Qt, QUrl
from PyQt5.QtGui import QCursor, QDesktopServices, QPixmap
from PyQt5.QtWidgets import (QApplication, QDialog, QFileDialog, QMessageBox, QFrame, QHBoxLayout, QLabel,
                             QListWidget, QListWidgetItem, QPushButton, QVBoxLayout)

from . import backup, conflicts, location, store
from .editor import completion, make_icon, window_shortcut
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
        title.insertWidget(1, self.storage_state)
        self.backups = QPushButton("备份与恢复")
        self.backups.clicked.connect(self.open_backups)
        title.addWidget(self.backups)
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
        self.restore_folder.clicked.connect(self.restore_or_resolve)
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
        try:
            self.pending = conflicts.copies(directory)
        except store.DataError:
            self.pending = []
        if self.pending:
            self.storage_state.setText(f"{len(self.pending)} 份冲突 · 只读")
        self.restore_folder.setText("处理冲突" if self.pending else "恢复默认路径")
        self.restore_folder.setEnabled(bool(self.pending or store.custom_directory) and not store.location_error)
        self.change_folder.setEnabled(not store.location_error and not self.pending)

    def restore_or_resolve(self):
        if not self.pending:
            self.switch_directory(location.DEFAULT)
            return
        path = self.pending[0]
        try:
            doc, selected, original = backup.preview(path)
            current = store.read_doc()
            if current.source != original:
                raise store.Conflict("主存档已变化，请重新核对。")
            box = QMessageBox(self)
            box.setWindowTitle("处理同步冲突")
            box.setTextFormat(Qt.PlainText)
            box.setText(f"当前 {len(current['items'])} 条 · 副本 {len(doc['items'])} 条")
            box.setInformativeText(f"{path.name}\n\n请先暂停其他设备编辑。两份文件都会保留，"
                                   "选中的版本将作为主存档，不自动合并。"
                                   + ("多份冲突请逐一归档，再从备份恢复。" if len(self.pending) > 1 else ""))
            def summary(rows):
                return "\n".join(("✓ " if row.get("done") else "· ") + str(row.get("title", ""))
                                 + "  " + str(row.get("note", "")) for row in rows)
            box.setDetailedText("当前备忘\n" + summary(current["items"]) +
                                "\n\n冲突副本\n" + summary(doc["items"]))
            keep = box.addButton("保留当前并归档副本", QMessageBox.AcceptRole)
            keep.setEnabled(original is not None)
            use = box.addButton("采用副本", QMessageBox.DestructiveRole)
            use.setEnabled(len(self.pending) == 1)
            cancel = box.addButton("取消", QMessageBox.RejectRole)
            box.setDefaultButton(cancel)
            box.setEscapeButton(cancel)
            box.exec_()
            if box.clickedButton() not in (keep, use):
                return
            backup.resolve(path, selected, original, box.clickedButton() is use)
            completion().refreshed.emit()
            self.placement.cat._refresh_badge()
            QMessageBox.information(self, "已处理冲突", "副本已归档，可在「备份与恢复」中查看。")
        except OSError as exc:
            QMessageBox.warning(self, "请核对同步文件", str(exc))
        finally:
            self.refresh_directory()

    def open_backups(self):
        dialog = BackupDialog(self)
        dialog.exec_()
        dialog.deleteLater()
        self.refresh_directory()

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
        try:
            existing = location.existing(folder)
        except (OSError, ValueError, RuntimeError) as exc:
            QMessageBox.warning(self, "未切换存储位置", str(exc))
            return
        box = QMessageBox(self)
        box.setWindowTitle("更改备忘存储位置")
        box.setTextFormat(Qt.PlainText)
        if existing:
            box.setText(f"接入此目录已有的 {existing[1]} 条备忘？")
            note = "接入时不会覆盖现有文件。请等云盘同步完成后再编辑，避免多台设备同时修改。"
        else:
            box.setText("将备忘和备份复制到以下目录？")
            note = "原目录的文件会保留。恢复默认路径时，未变动的旧文件会单独归档。"
        box.setInformativeText(QDir.toNativeSeparators(str(folder)) + "\n\n" + note)
        confirm = box.addButton("接入已有备忘" if existing else "复制并切换", QMessageBox.AcceptRole)
        cancel = box.addButton("取消", QMessageBox.RejectRole)
        box.setDefaultButton(cancel)
        box.setEscapeButton(cancel)
        box.exec_()
        if box.clickedButton() is not confirm:
            return
        try:
            if existing:
                location.connect(folder, existing[0])
                completion().refreshed.emit()
                self.placement.cat._refresh_badge()
                archive = None
            else:
                archive = location.move_to(folder)
        except (OSError, ValueError, RuntimeError) as exc:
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


class BackupDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("备份与恢复")
        self.setStyleSheet(EDITOR_STYLE + """
            QListWidget {background:#FFFDFA; border:1px solid #E6CFB9; border-radius:10px;
                         padding:4px; outline:none; color:#50301F;}
            QListWidget::item {padding:9px; border-radius:6px;}
            QListWidget::item:selected {background:#FBE3CB; color:#722F10;}
            QLabel#hint {font-size:12px; color:#80634E;}
        """)
        self.setMinimumWidth(452)
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 18)
        root.setSpacing(10)
        heading = QHBoxLayout()
        heading.addWidget(sticker("paw", 22, "#F67D5D"))
        label = QLabel("备份与恢复")
        label.setStyleSheet("font-size:20px; font-weight:bold; color:#442312;")
        heading.addWidget(label)
        heading.addStretch()
        self.save = QPushButton("立即备份", objectName="primary")
        self.save.clicked.connect(self.create_backup)
        heading.addWidget(self.save)
        root.addLayout(heading)
        self.path = QLabel(objectName="hint")
        self.path.setTextFormat(Qt.PlainText)
        root.addWidget(self.path)
        controls = QHBoxLayout()
        self.open = QPushButton("打开目录")
        self.open.clicked.connect(self.open_folder)
        change = QPushButton("选择独立目录")
        change.clicked.connect(self.select_folder)
        self.reset = QPushButton("恢复默认")
        self.reset.setToolTip("停止独立备份，旧文件保留在原处")
        self.reset.clicked.connect(lambda: self.configure(None))
        for button in (self.open, change, self.reset):
            controls.addWidget(button)
        root.addLayout(controls)
        self.info = QLabel(objectName="hint")
        self.info.setWordWrap(True)
        self.info.setTextFormat(Qt.PlainText)
        root.addWidget(self.info)
        root.addWidget(QLabel("历史版本", objectName="section"))
        self.versions = QListWidget()
        self.versions.setMinimumHeight(150)
        self.versions.setAccessibleName("备份历史版本")
        root.addWidget(self.versions)
        row = QHBoxLayout()
        browse = QPushButton("选择文件…")
        browse.clicked.connect(self.browse)
        row.addWidget(browse)
        row.addStretch()
        close = QPushButton("关闭")
        close.clicked.connect(self.reject)
        row.addWidget(close)
        self.restore = QPushButton("恢复所选版本", objectName="primary")
        self.restore.clicked.connect(self.restore_selected)
        self.versions.currentRowChanged.connect(lambda row: self.restore.setEnabled(row >= 0))
        row.addWidget(self.restore)
        root.addLayout(row)
        window_shortcut(self, "Ctrl+W", self.reject)
        for button in self.findChildren(QPushButton):
            button.setCursor(Qt.PointingHandCursor)
            button.setAutoDefault(False)
        self.refresh()

    def refresh(self):
        folder = backup.directory()
        path = QDir.toNativeSeparators(str(folder))
        self.path.setToolTip(path)
        self.path.setText(self.path.fontMetrics().elidedText(path, Qt.ElideMiddle, 406))
        self.reset.setEnabled(bool(backup.custom or backup.warning))
        try:
            offline = backup.custom and not backup.custom.is_dir()
        except OSError:
            offline = True
        self.info.setText("独立备份目录不可用，请重新连接设备或选择其他位置。" if offline else backup.warning or backup.device_warning or (
            "本地与独立目录各保留 5 个自动版本，手动和恢复前备份长期保留。"
            if backup.custom else "本地保留最近 5 次保存前的版本。可另选目录，多存一份自动备份。"))
        self.versions.clear()
        self.restore.setEnabled(False)
        for stamp, path in backup.history():
            name = path.name
            if name.startswith("conflict-"):
                kind = "冲突归档"
            elif name.startswith("device-"):
                kind = "设备版本 · " + name[7:13]
            elif name.startswith("manual-"):
                kind = "手动备份"
            elif name.startswith("before-"):
                kind = "恢复前镜像" if name.startswith("before-mirror-") else "恢复前备份"
            elif name.startswith("auto-"):
                kind = "独立备份"
            elif name == location.MIRROR:
                kind = "同步镜像"
            else:
                kind = "本地备份 " + name[-1]
            try:
                date = datetime.fromtimestamp(stamp).strftime("%Y-%m-%d   %H:%M:%S")
            except (OSError, OverflowError, ValueError):
                date = "时间未知"
            item = QListWidgetItem(f"{date}      {kind}")
            item.setData(Qt.UserRole, str(path))
            item.setData(Qt.UserRole + 1, stamp)
            item.setToolTip(str(path))
            self.versions.addItem(item)
        if not self.versions.count():
            empty = QListWidgetItem("暂无历史版本，点击「立即备份」保存当前备忘。")
            empty.setFlags(Qt.NoItemFlags)
            self.versions.addItem(empty)

    def open_folder(self):
        folder = backup.directory()
        try:
            if backup.custom is None:
                folder.mkdir(exist_ok=True)
            if folder.is_dir() and QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder))):
                return
        except OSError:
            pass
        QMessageBox.warning(self, "打开目录", "无法打开备份目录，请检查连接和权限。")

    def select_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "选择独立备份位置（自动新建专用子目录）")
        if folder:
            self.configure(folder)

    def configure(self, folder):
        try:
            backup.configure(folder)
        except (OSError, ValueError, RuntimeError):
            QMessageBox.warning(self, "未更改备份目录", "请检查所选位置和默认目录的写入权限。")
        self.refresh()

    def create_backup(self):
        try:
            path = backup.manual()
        except OSError as exc:
            QMessageBox.warning(self, "备份未完成", str(exc))
            return
        self.refresh()
        self.info.setText("已备份：" + path.name)

    def browse(self):
        path, _ = QFileDialog.getOpenFileName(self, "选择备忘备份", str(backup.directory()),
                                             "备忘备份 (*.json *.bak1 *.bak2 *.bak3 *.bak4 *.bak5)")
        if path:
            self.recover(Path(path))

    def restore_selected(self):
        item = self.versions.currentItem()
        if item and item.data(Qt.UserRole):
            self.recover(Path(item.data(Qt.UserRole)), item.data(Qt.UserRole + 1))

    def recover(self, path, stamp=None):
        try:
            doc, selected, original = backup.preview(path)
            if stamp is not None and path.stat().st_mtime != stamp:
                self.refresh()
                raise store.DataError("此版本已轮换，请从刷新后的列表重新选择。")
            box = QMessageBox(self)
            box.setWindowTitle("恢复备忘")
            box.setTextFormat(Qt.PlainText)
            box.setText(f"用所选版本的 {len(doc['items'])} 条备忘替换当前列表？")
            box.setInformativeText(f"{path.name}\n\n将先备份现有主文件。恢复会替换全部备忘、分类和提醒，不会合并。")
            confirm = box.addButton("确认恢复", QMessageBox.DestructiveRole)
            cancel = box.addButton("取消", QMessageBox.RejectRole)
            box.setDefaultButton(cancel)
            box.setEscapeButton(cancel)
            box.exec_()
            if box.clickedButton() is not confirm:
                return
            saved = backup.restore(path, selected, original)
        except OSError as exc:
            QMessageBox.warning(self, "未恢复备忘", str(exc))
            return
        completion().refreshed.emit()
        self.parent().placement.cat._refresh_badge()
        self.refresh()
        self.info.setText("已恢复。原文件已存为 " + saved.name if saved else "已恢复备忘。")
