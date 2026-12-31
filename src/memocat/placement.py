"""桌面猫的位置由用户拖拽决定，屏幕临时变化不覆盖原偏好。"""
import math

from PyQt5.QtCore import QObject, QPoint, QSettings, QTimer
from PyQt5.QtWidgets import QApplication


def screen_key(screen):
    return screen.serialNumber() or screen.name() or screen.model()


def travel(area, size):
    return max(0, area.width() - size.width()), max(0, area.height() - size.height())


def saved_position(screen, point, size):
    # Dock 显隐会改变可用区域。用整个屏幕作坐标基准，仅在恢复时避开系统栏。
    area = screen.geometry()
    dx, dy = travel(area, size)
    x = min(dx, max(0, point.x() - area.x()))
    y = min(dy, max(0, point.y() - area.y()))
    return [screen_key(screen), area.x(), area.y(), x / max(1, dx), y / max(1, dy)]


def restore_point(value, screens, primary, size):
    try:
        key, left, top, x, y = value
        x, y = float(x), float(y)
        if not (0 <= x <= 1 and 0 <= y <= 1):
            raise ValueError
        matches = [s for s in screens if screen_key(s) == key]
        # 同型号显示器可能没有序列号，优先选取原来的屏幕位置。
        origin = QPoint(int(left), int(top))
        screen = min(matches, default=primary, key=lambda s:
                     (s.geometry().topLeft() - origin).manhattanLength())
        area = screen.geometry()
        dx, dy = travel(area, size)
        point = area.topLeft() + QPoint(round(dx * x), round(dy * y))
        usable = screen.availableGeometry()
        mx, my = travel(usable, size)
        return QPoint(max(usable.x(), min(point.x(), usable.x() + mx)),
                      max(usable.y(), min(point.y(), usable.y() + my)))
    except (TypeError, ValueError, OverflowError):
        area = primary.availableGeometry()
        dx, dy = travel(area, size)
        return area.topLeft() + QPoint(max(0, dx - 11), dy)


class Placement(QObject):
    def __init__(self, cat, settings=None):
        super().__init__(cat)
        self.cat = cat
        self.settings = settings or QSettings("MemoCat", "widget")
        self.pending = QTimer(self)
        self.pending.setSingleShot(True)
        self.pending.timeout.connect(self.restore)
        cat.dragFinished.connect(self.remember)
        app = QApplication.instance()
        for screen in app.screens():
            self.watch(screen)
        app.screenAdded.connect(self.watch)
        app.screenRemoved.connect(self.schedule)
        app.primaryScreenChanged.connect(self.schedule)
        self.restore()
        self.schedule()  # 首次显示时系统可能自行调整窗口坐标。

    def watch(self, screen):
        screen.availableGeometryChanged.connect(self.schedule)
        screen.geometryChanged.connect(self.schedule)
        self.schedule()

    def schedule(self):
        # 等 Qt 完成屏幕迁移后再定位，合并同一次插拔产生的多个信号。
        self.pending.start(100)

    def restore(self):
        self.pending.stop()
        if self.cat.dragging or not QApplication.primaryScreen():
            return
        point = restore_point(self.settings.value("catPosition"), QApplication.screens(),
                              QApplication.primaryScreen(), self.cat.size())
        if self.cat.pos() != point:
            self.cat.panel.hide()
            self.cat.move(point)

    def remember(self):
        center = self.cat.frameGeometry().center()
        screen = QApplication.screenAt(center)
        if screen is None:
            # 鼠标在屏幕边缘或两块屏幕间的空隙时，取最近的可用区域。
            def distance(s):
                r = s.availableGeometry()
                x = max(r.left() - center.x(), 0, center.x() - r.right())
                y = max(r.top() - center.y(), 0, center.y() - r.bottom())
                return math.hypot(x, y)
            screen = min(QApplication.screens(), key=distance, default=None)
        if screen:
            value = saved_position(screen, self.cat.pos(), self.cat.size())
            self.settings.setValue("catPosition", value)
            self.restore()
