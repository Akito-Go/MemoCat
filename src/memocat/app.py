# -*- coding: utf-8 -*-
"""应用入口：单实例守卫、本地 HTTP、小猫、托盘。"""
import sys
import threading
import time
import traceback

from PyQt5.QtCore import Qt, QTimer, QObject
from PyQt5.QtNetwork import QLocalSocket, QLocalServer
from PyQt5.QtWidgets import QApplication, QSystemTrayIcon, QAction

from .config import HOST, PORT_CANDS
from .editor import EditorWindow, completion, open_editor, make_icon
from .reminders import ReminderCard
from .panel import PanelWidget
from .pet import BallWidget
from .placement import Placement
from .settings import PetSettings
from . import backup, location
from .style import action_menu, menu_icon
from .server import Handler, _Server
from .store import DataError, due_reminders, log


class ReminderService:
    """随桌面应用启动。保留原有 30 秒周期，启动时补查错过的提醒。"""

    def __init__(self, tray, cat):
        self.tray = tray
        self.cat = cat
        self.error = None
        self.card = ReminderCard(cat, completion())
        self.timer = QTimer(tray)
        self.timer.timeout.connect(self.check)
        self.timer.start(30000)
        tray.messageClicked.connect(self.show_pending)

    def show_pending(self):
        open_editor()
        window = EditorWindow._inst
        if window is not None:
            window.clear_filters()

    def check(self):
        try:
            items = due_reminders(int(time.time() * 1000))
        except DataError as exc:
            if str(exc) != self.error:
                self.error = str(exc)
                log(self.error)
                self.tray.showMessage("猫咪备忘录", self.error, QSystemTrayIcon.Warning)
            return
        self.error = None
        if not items:
            return
        names = [str(i.get("title") or "（无标题）") for i in items]
        summary = f"{len(names)} 条备忘到期"
        details = "、".join(names)
        QApplication.beep()
        self.cat.show_message(summary, reminder=True)
        self.tray.showMessage(summary, details, QSystemTrayIcon.Information)
        EditorWindow.show_reminders(summary, details)
        self.card.present(items)


def start_server():
    srv = None
    for p in PORT_CANDS:
        try:
            srv = _Server((HOST, p), Handler)
            url = "http://127.0.0.1:%d" % p
            break
        except OSError:
            log("port %d occupied, trying next" % p)
            continue
    if srv is None:
        log("all candidate ports occupied -> desktop only")
        return None
    log("http server listening on " + url)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def instance_guard(web, enable_web, reveal, name="MemoCatWidget"):
    """普通重复启动唤出已隐藏的小猫，--web 仍只打开网页服务。"""
    client = QLocalSocket()
    client.connectToServer(name)
    if client.waitForConnected(300):
        client.write(b"web\n" if web else b"pet\n")
        client.flush()
        if client.bytesToWrite():
            client.waitForBytesWritten(500)
        client.disconnectFromServer()
        return None

    guard = QLocalServer()
    guard.setSocketOptions(QLocalServer.UserAccessOption)
    if client.error() == QLocalSocket.ConnectionRefusedError:
        QLocalServer.removeServer(name)
    if not guard.listen(name):
        log("single instance: " + guard.errorString())
        return None

    def accept():
        peer = guard.nextPendingConnection()
        peer.setReadBufferSize(4)

        def receive():
            if peer.bytesAvailable() >= 4:
                command = peer.read(4)
                peer.abort()
                if command == b"web\n":
                    enable_web()
                elif command == b"pet\n":
                    reveal()

        peer.disconnected.connect(peer.deleteLater)
        peer.readyRead.connect(receive)
        timeout = QTimer(peer)
        timeout.setSingleShot(True)
        timeout.timeout.connect(peer.abort)
        timeout.start(1000)
        receive()

    guard.newConnection.connect(accept)
    return guard


class PetVisibility(QObject):
    """托盘与右键菜单共享开关。隐藏状态仅在当前进程内有效。"""

    def __init__(self, cat, tray, menu):
        super().__init__(tray)
        self.cat = cat
        self.tray = tray
        self.action = QAction(menu_icon("eye"), "隐藏小猫", self)
        cat.visibility_action = self.action
        menu.addAction(self.action)
        menu.aboutToShow.connect(self.check_tray)
        self.action.triggered.connect(self.toggle)
        self.check = QTimer(self)
        self.check.timeout.connect(self.check_tray)
        self.check_tray()

    def available(self):
        return self.tray.isVisible() and self.tray.isSystemTrayAvailable()

    def check_tray(self):
        available = self.available()
        if not available and self.check.isActive():
            self.toggle()
        self.action.setEnabled(available)

    def reveal(self):
        if self.check.isActive():
            self.toggle()
        self.cat.raise_()

    def toggle(self):
        if self.check.isActive():
            self.check.stop()
            self.cat.show_pet()
            self.action.setText("隐藏小猫")
        elif self.available():
            self.cat.hide_pet()
            self.action.setText("显示小猫")
            self.check.start(2000)


def main():
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    app = QApplication(sys.argv)
    app.setApplicationName("猫咪备忘录")
    app.setQuitOnLastWindowClosed(False)
    srv = None

    def enable_web():
        nonlocal srv
        if srv is None:
            srv = start_server()

    web = "--web" in sys.argv[1:]
    guard = instance_guard(web, enable_web, lambda: visibility.reveal())
    if guard is None:
        return
    location.load()
    backup.load()
    if web:
        enable_web()
    panel = PanelWidget()
    cat = BallWidget(panel)
    screen = app.primaryScreen().availableGeometry()
    placement = Placement(cat)
    icon = make_icon()
    tray = QSystemTrayIcon(icon)
    tm = action_menu()
    a_open = tm.addAction(menu_icon("book"), "打开编辑器")
    a_open.triggered.connect(open_editor)
    cat.settings_action = tm.addAction(menu_icon("settings"), "小猫设置")
    visibility = PetVisibility(cat, tray, tm)
    settings = PetSettings(placement, visibility.reveal)
    cat.settings_action.triggered.connect(settings.open_settings)
    tm.addAction(menu_icon("locate"), "找回小猫", settings.locate)
    cat.show()
    log("cat shown at %d,%d (screen avail %dx%d)"
        % (cat.x(), cat.y(), screen.width(), screen.height()))
    tm.addSeparator()
    a_quit = tm.addAction(menu_icon("exit"), "退出猫咪备忘录")
    a_quit.triggered.connect(app.quit)
    tray.setContextMenu(tm)
    tray.setToolTip("猫咪备忘录 · 悬停小猫浏览")
    tray.show()
    visibility.check_tray()
    reminders = ReminderService(tray, cat)
    QTimer.singleShot(0, reminders.check)
    log("started via PyQt5")
    try:
        sys.exit(app.exec_())
    finally:
        guard.close()
        if srv is not None:
            srv.shutdown()
            srv.server_close()


def run():
    # PyQt5 对事件处理函数中的未捕获异常默认执行 qFatal（进程直接中止）。
    # 覆盖 excepthook：只记日志，不让整个小猫崩掉。
    def _excepthook(tp, val, tb):
        log("EXCEPT: " + "".join(traceback.format_exception(tp, val, tb)))
    sys.excepthook = _excepthook
    try:
        main()
    except Exception:
        log("FATAL: " + traceback.format_exc())
        raise


if __name__ == "__main__":
    run()
