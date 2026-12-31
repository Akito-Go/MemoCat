# -*- coding: utf-8 -*-
"""应用入口：单实例守卫、本地 HTTP、小猫、托盘。"""
import sys
import threading
import time
import traceback

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from .config import HOST, PORT_CANDS, CAT_W, CAT_H
from .editor import EditorWindow, open_editor, make_icon
from .panel import PanelWidget
from .pet import BallWidget
from .server import Handler, _Server
from .store import DataError, due_reminders, log


class ReminderService:
    """随桌面应用启动。保留原有 30 秒周期，启动时补查错过的提醒。"""

    def __init__(self, tray, cat):
        self.tray = tray
        self.cat = cat
        self.error = None
        self.timer = QTimer(tray)
        self.timer.timeout.connect(self.check)
        self.timer.start(30000)
        tray.messageClicked.connect(self.show_pending)

    def show_pending(self):
        open_editor()
        window = EditorWindow._inst
        if window is not None:
            window.f_cat.setCurrentIndex(0)
            window.f_state.setCurrentIndex(0)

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
        self.cat.show_message(summary)
        self.tray.showMessage(summary, details, QSystemTrayIcon.Information)
        EditorWindow.show_reminders(summary, details)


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


def main():
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    app = QApplication(sys.argv)
    app.setApplicationName("猫咪备忘录")
    app.setQuitOnLastWindowClosed(False)
    f = QFont("Microsoft YaHei UI", 10)
    app.setFont(f)

    srv = start_server()
    panel = PanelWidget()
    cat = BallWidget(panel)
    screen = app.primaryScreen().availableGeometry()
    cat.move(screen.right() - CAT_W - 10, screen.bottom() - CAT_H + 2)
    cat.show()
    log("cat shown at %d,%d (screen avail %dx%d)"
        % (cat.x(), cat.y(), screen.width(), screen.height()))

    icon = make_icon()
    tray = QSystemTrayIcon(icon)
    tm = QMenu()
    a_open = tm.addAction("打开编辑器")
    a_open.triggered.connect(open_editor)
    tm.addSeparator()
    a_quit = tm.addAction("退出 MemoCat")
    a_quit.triggered.connect(app.quit)
    tray.setContextMenu(tm)
    tray.setToolTip("猫咪备忘录 · 悬停小猫浏览")
    tray.show()
    tray.showMessage("小猫已就位喵～", "悬停小猫浏览备忘录 · 双击打开编辑器 · 摸摸它试试",
                     QSystemTrayIcon.Information, 3000)

    reminders = ReminderService(tray, cat)
    QTimer.singleShot(0, reminders.check)
    log("started via PyQt5")
    try:
        sys.exit(app.exec_())
    finally:
        if srv is not None:
            srv.shutdown()
            srv.server_close()


def run():
    """单实例守卫后启动。已有小猫在跑时直接退出。"""
    global _guard
    from PyQt5.QtNetwork import QLocalSocket, QLocalServer
    _sock = QLocalSocket()
    _sock.connectToServer("MemoCatWidget")
    if _sock.waitForConnected(300):
        _sock.abort()
        sys.exit(0)
    _sock.abort()
    QLocalServer.removeServer("MemoCatWidget")
    _guard = QLocalServer()
    _guard.listen("MemoCatWidget")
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
