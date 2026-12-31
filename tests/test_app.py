"""在 Qt 测试窗口中验证桌面操作，所有写入使用临时目录。"""
import os
import subprocess
import sys
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

# Windows Qt 的 QMessageBox 会访问原生窗口接口，不能使用 offscreen。
if sys.platform == "win32":
    os.environ["QT_QPA_PLATFORM"] = "windows"
else:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt5.QtCore import Qt, QTimer, QPoint, QEvent
from PyQt5.QtGui import QMouseEvent
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication, QPushButton

import widget
from memocat import editor, panel, store


class DesktopTests(unittest.TestCase):
    wine = False

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        if sys.platform == "win32" and cls.app.platformName() != "windows":
            raise RuntimeError("Windows 弹窗测试需要 Qt windows 插件")

    def activate(self, window, field=None):
        # 无桌面的测试没有系统窗口管理器，原生桌面则必须等待真实的激活事件。
        window.activateWindow()
        if self.wine or self.app.platformName() == "offscreen":
            self.app.setActiveWindow(window)
        if field is not None:
            field.setFocus()
        # 等待焦点事件送达，避免只凭固定延迟发送快捷键。
        for _ in range(100):
            QTest.qWait(10)
            if window.isActiveWindow() and (field is None or field.hasFocus()):
                return
        self.fail(f"窗口或输入框未获得焦点：{window.windowTitle()}")

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        paths = patch.multiple(store, DATA=str(self.root / "memos.json"),
                               MIRROR_PATH=str(self.root / "memos_mirror.json"),
                               LOG=str(self.root / "widget.log"))
        paths.start()
        self.addCleanup(paths.stop)
        self.panel = panel.PanelWidget()
        self.addCleanup(self.panel.close)
        self.addCleanup(self.panel.quick.removeEventFilter, self.panel)
        self.cat = self.create_cat()

    def create_cat(self):
        cat = widget.BallWidget(self.panel)
        # 回收 Qt 对象前先解除跨窗口过滤器，避免销毁事件回调已释放的 Python 对象。
        self.addCleanup(cat.close)
        self.addCleanup(self.panel.removeEventFilter, cat.head_note)
        self.addCleanup(cat.removeEventFilter, cat.head_note)
        return cat

    def test_startup_skips_animation_sequences(self):
        # 独立进程，避免其他测试已访问 FRAMES 导致误判。
        subprocess.run([sys.executable, "-B", "-c", """
import sys, widget
from PyQt5.QtWidgets import QApplication
from memocat.editor import make_icon
app = QApplication([])
cat = widget.BallWidget(None)
cat.grab()
make_icon()
assert "memocat.art.animations" not in sys.modules
assert "memocat.art.eat" not in sys.modules
assert "head_0" in widget.FRAMES and "eat_0" in widget.FRAMES
"""], check=True, cwd=Path(__file__).resolve().parents[1])

    def test_head_and_full_body(self):
        self.assertFalse(self.cat._head_pix.isNull())
        self.assertFalse(self.cat.grab().isNull())
        self.assertFalse(editor.make_icon().isNull())
        self.cat._head_pix = type(self.cat._head_pix)()
        self.assertFalse(self.cat.grab().isNull())
        self.cat._head_mode = False
        for state in ("sit", "lick", "cry", "laugh", "yawn", "eat", "yarn", "sleep", "lie"):
            self.cat.state = state
            key, _ = self.cat._pick_frame()
            self.assertIn(key, widget.FRAMES)
            self.assertFalse(self.cat.grab().isNull())
        self.assertIn("head_0", widget.FRAMES)

    def test_edit_pin_reopen(self):
        self.cat.show()
        QTest.mouseClick(self.cat, Qt.LeftButton)
        QTest.qWait(self.app.doubleClickInterval() + 60)
        self.assertTrue(self.cat._msg)
        self.assertEqual(self.cat._interaction, "pet")
        QTest.mouseDClick(self.cat, Qt.LeftButton)
        window = editor.EditorWindow.instance()
        self.addCleanup(window.close)
        self.assertTrue(window.isVisible())

        def fill():
            dialog = self.app.activeModalWidget()
            dialog.e_title.setText("核对库存")
            QTest.mouseClick(dialog.findChild(QPushButton, "primary"), Qt.LeftButton)

        QTimer.singleShot(0, fill)
        QTest.mouseClick(window.findChild(QPushButton, "primary"), Qt.LeftButton)
        window.close()
        editor.open_editor()
        item = store.read_doc()["items"][0]
        self.assertEqual(item["title"], "核对库存")
        self.assertEqual(self.cat._interaction, "added")
        self.panel.popup_at(self.cat)
        self.assertTrue(self.panel.isVisible())
        self.panel._toggle_pin(item["id"])
        self.assertTrue(store.read_doc()["items"][0]["pinned"])
        window._toggle_pin(item["id"])
        self.assertFalse(store.read_doc()["items"][0]["pinned"])
        window._set_done(item["id"], True)
        self.assertTrue(store.read_doc()["items"][0]["done"])

    def test_stale_pin_does_not_rotate_backups(self):
        store.write_doc({"items": []})
        self.panel._toggle_pin("removed")
        self.assertFalse((self.root / "memos.json.bak1").exists())

    def choose_menu(self, text):
        def select():
            menu = self.app.activePopupWidget()
            if menu is not None:
                for action in menu.actions():
                    if action.text() == text:
                        menu.setActiveAction(action)
                        QTest.keyClick(menu, Qt.Key_Return)
                        return
                menu.close()
        QTimer.singleShot(60, select)

    def test_head_note_menu_and_priority(self):
        store.write_doc({"items": [{"id": "a", "title": "第一条", "pinned": True},
                                   {"id": "b", "title": "第二条" * 12}]})
        self.cat.show()
        self.cat.move(self.app.primaryScreen().availableGeometry().topLeft())
        note = self.cat.head_note
        window = editor.EditorWindow()
        self.addCleanup(window.close)
        window.show()
        self.choose_menu("挂在猫头上")
        window._row_menu("a")
        self.assertTrue(note.isVisible())
        self.assertEqual(note.iid, "a")
        self.assertGreater(note.y(), self.cat.y())
        self.panel.popup_at(self.cat)
        self.assertFalse(note.isVisible())
        self.choose_menu("挂在猫头上")
        self.panel._row_menu("b")
        self.panel.hide()
        self.assertEqual(note.iid, "b")
        self.assertIn("第二条" * 12, note.label.toolTip())
        self.assertTrue(self.app.primaryScreen().availableGeometry().contains(note.geometry()))
        first, second = store.read_doc()["items"]
        self.assertTrue(first["pinned"])
        self.assertNotIn("onHead", first)
        self.assertTrue(second["onHead"])
        with patch.object(note, "edit") as edit:
            note.label.click()
            edit.assert_called_once_with("b")
        self.cat._feed()
        self.assertFalse(note.isVisible())
        self.cat.show_message("到期", reminder=True)
        self.assertFalse(note.isVisible())
        self.cat._clear_message()
        self.assertTrue(note.isVisible())
        self.cat.hide_pet()
        self.assertFalse(note.isVisible())
        self.cat.show_pet()
        self.assertTrue(note.isVisible())
        note.remove()
        self.assertFalse(note.isVisible())
        self.assertEqual(len(store.read_doc()["items"]), 2)

    def test_head_note_completion_and_deletion(self):
        store.write_doc({"items": [{"id": "a", "title": "甲", "onHead": True}]})
        self.cat.show_pet()
        self.assertTrue(self.cat.head_note.isVisible())
        editor.completion().apply("a", True)
        self.assertFalse(self.cat.head_note.isVisible())
        editor.completion().apply("a", False)
        self.assertNotIn("onHead", store.read_doc()["items"][0])
        store.set_on_head("a", True)
        self.cat._refresh_badge()
        self.assertTrue(self.cat.head_note.isVisible())
        store.write_doc({"items": []})
        self.cat._refresh_badge()
        self.assertFalse(self.cat.head_note.isVisible())

    def test_due_card_actions(self):
        import time
        from PyQt5.QtWidgets import QSystemTrayIcon
        from memocat.app import ReminderService

        store.write_doc({"items": [{"id": key, "title": key, "remindAt": 100}
                                   for key in ("甲", "乙")]})
        tray = QSystemTrayIcon()
        service = ReminderService(tray, self.cat)
        card = service.card
        self.addCleanup(card.close)
        with patch.object(tray, "showMessage"), patch.object(QApplication, "beep"):
            service.check()
            service.check()
        self.assertTrue(card.isVisible())
        self.assertEqual(len(card.items), 2)
        card.next.click()
        self.assertEqual(card.title.text(), "乙")
        card.done.click()
        card.done.click()
        self.assertFalse(store.read_doc()["items"][0].get("done"))
        self.assertTrue(store.read_doc()["items"][1]["done"])
        self.assertEqual(card.title.text(), "甲")
        start = int(time.time() * 1000)
        self.choose_menu("10 分钟后")
        card.later.click()
        self.assertFalse(card.isVisible())
        saved = store.read_doc()["items"][0]
        self.assertFalse(saved["notified"])
        self.assertTrue(start + 600000 <= saved["remindAt"] <= int(time.time() * 1000) + 600000)
        self.assertFalse(store.due_reminders(saved["remindAt"] - 1))
        self.assertEqual(store.due_reminders(saved["remindAt"])[0]["id"], "甲")
        self.assertFalse(store.due_reminders(saved["remindAt"]))

    def test_due_card_failed_write_and_external_change(self):
        from memocat.reminders import ReminderCard
        store.write_doc({"items": [{"id": "a", "title": "甲", "remindAt": 100}]})
        card = ReminderCard(self.cat, editor.completion())
        self.addCleanup(card.close)
        card.present(store.due_reminders(200))
        with patch.object(store.os, "replace", side_effect=OSError), \
                patch.object(editor.QMessageBox, "warning") as warn:
            card.done.click()
            warn.assert_called_once()
        self.assertTrue(card.isVisible())
        self.assertFalse(store.read_doc()["items"][0].get("done"))
        store.write_doc({"items": [{"id": "a", "title": "甲", "remindAt": 999}]})
        with patch.object(editor.QMessageBox, "warning") as warn:
            card.done.click()
            warn.assert_called_once()
        self.assertFalse(card.isVisible())
        self.assertEqual(store.read_doc()["items"][0]["remindAt"], 999)

    def test_due_card_close_and_custom_time(self):
        from memocat.reminders import ReminderCard
        from memocat.style import ReminderEdit
        from PyQt5.QtCore import QDateTime, QTime
        store.write_doc({"items": [{"id": "a", "title": "甲", "remindAt": 100}]})
        card = ReminderCard(self.cat, editor.completion())
        self.addCleanup(card.close)
        card.present(store.due_reminders(200))
        card.close()
        self.assertFalse(store.read_doc()["items"][0].get("done"))
        target = QDateTime.currentDateTime().addDays(2)
        target.setTime(QTime(15, 30))
        def custom():
            dialog = self.app.activeModalWidget()
            if dialog is not None:
                dialog.findChild(ReminderEdit).setDateTime(target)
                dialog.accept()
        self.choose_menu("稍后提醒…")
        QTimer.singleShot(140, lambda: self.choose_menu("自定义时间…"))
        QTimer.singleShot(320, custom)
        self.panel._row_menu("a")
        item = store.read_doc()["items"][0]
        self.assertEqual(item["remindAt"], target.toMSecsSinceEpoch())
        self.assertFalse(item["notified"])

    def test_reminders_without_editor_and_after_close(self):
        from PyQt5.QtWidgets import QSystemTrayIcon
        from memocat.app import ReminderService

        tray = QSystemTrayIcon()
        service = ReminderService(tray, self.cat)
        with patch.object(editor.EditorWindow, "_inst", None), \
                patch.object(tray, "showMessage") as send, patch.object(QApplication, "beep"):
            store.write_doc({"items": [{"id": title, "title": title, "remindAt": 123}
                                       for title in ("甲", "乙")]})
            service.check()
            service.check()
            self.assertIsNone(editor.EditorWindow._inst)
            send.assert_called_once()
            self.assertIn("甲、乙", send.call_args.args)
            self.assertIn("2 条", self.cat._msg)
            window = editor.EditorWindow.instance()
            window.show()
            store.write_doc({"items": [{"id": "c", "title": "丙", "remindAt": 123}]})
            service.check()
            self.assertIn("丙", window.tip_lbl.toolTip())
            window.search.setText("不匹配")
            window.f_time.setCurrentIndex(3)
            tray.messageClicked.emit()
            self.assertEqual(window.search.text(), "")
            self.assertEqual(window.f_time.currentIndex(), 0)
            self.assertEqual(window.list_lay.itemAt(0).widget().objectName(), "memo")
            window.close()
            store.write_doc({"items": [{"id": "d", "title": "丁", "remindAt": 123}]})
            service.check()
            self.assertEqual(send.call_count, 3)
            self.assertFalse(window.isVisible())

    def test_calico_outline(self):
        from memocat.head import expression

        # 确认稿等宽 360 px 时耳根、颊部、下巴的左右边界，允许抗锯齿误差。
        face = expression(0, False, 360).toImage()
        self.assertEqual(face.height(), 343)
        for y, left, right in ((60, 20, 338), (114, 26, 333), (125, 20, 339),
                               (205, 0, 358), (260, 9, 349), (300, 35, 324),
                               (320, 63, 295)):
            row = [x for x in range(360) if face.pixelColor(x, y).alpha() >= 128]
            self.assertAlmostEqual(row[0], left, delta=2)
            self.assertAlmostEqual(row[-1], right, delta=2)

        # 眼睛区域以外的像素（包括毛斑、腮红和透明边缘）必须一致。
        for fraction, happy in ((.5, False), (1, False), (1, True)):
            other = expression(fraction, happy, 360).toImage()
            for rect in ((0, 0, 360, 106), (0, 272, 360, 71), (0, 106, 37, 166),
                         (163, 106, 31, 166), (320, 106, 40, 166)):
                self.assertEqual(face.copy(*rect), other.copy(*rect))

    def test_calico_expressions(self):
        from memocat.head import expression

        def frame(fraction, happy=False):
            return expression(fraction, happy, 360).toImage()

        opened, half, rest, smile = frame(0), frame(.5), frame(1), frame(1, True)
        for x in (100, 257):
            # 大小高光在瞳孔内，半闭眼时随上眼睑下移。
            for image, y in ((opened, 156), (half, 197)):
                self.assertLess(image.pixelColor(x, y - 2).lightness(), 100)
                for dx, dy in ((-16, 0), (2, 4)):
                    self.assertGreater(image.pixelColor(x + dx, y + dy).lightness(), 240)
            # 上眼区露出毛斑，下眼区恢复脸颊，不能残留椭圆眼圈。
            for image in (half, rest, smile):
                self.assertLess(image.pixelColor(x, 124).lightness(), 190)
                self.assertEqual(image.pixelColor(x, 268), rest.pixelColor(x, 268))
                self.assertGreater(image.pixelColor(x, 268).lightness(), 200)
            self.assertLess(rest.pixelColor(x, 227).lightness(), 90)
            self.assertLess(smile.pixelColor(x, 178).lightness(), 90)
            self.assertGreater(rest.pixelColor(x, 178).lightness(), 200)
            self.assertGreater(smile.pixelColor(x, 227).lightness(), 200)
        self.assertEqual(frame(.89), rest)
        self.assertEqual(frame(0, True), opened)

    def test_idle_gaze_ears_sleep_and_wake(self):
        from memocat.idle import HeadIdle, REST_AFTER
        from memocat.head import expression

        idle = HeadIdle(0)
        left = idle.sample(.1, (-300, -200), False)
        self.assertLess(left.gaze[0], 0)
        self.assertLess(left.gaze[1], 0)
        for i in range(20):
            frame = idle.sample(2 + .05 * i, (-300, -200), False)
        self.assertEqual(frame.gaze, (0, 0))
        self.assertGreater(idle.sample(3, (300, 0), False).gaze[0], 0)
        ear = idle.sample(idle.next_ear + .16, (300, 0), False)
        self.assertEqual(sum(ear.ear), 4)
        self.assertNotEqual(ear.angle, 0)
        face = expression(0, False, 360).toImage()
        turned = expression(0, False, 360, (12, 0)).toImage()
        self.assertGreater(turned.pixelColor(96, 156).lightness(), 240)
        self.assertLess(face.pixelColor(96, 156).lightness(), 100)
        for side in ((4, 0), (0, 4), (3, 3)):
            moved = expression(0, False, 360, ear=side).toImage()
            self.assertNotEqual(face, moved)
            self.assertEqual(face.copy(0, 116, 360, 227), moved.copy(0, 116, 360, 227))
        self.assertAlmostEqual(idle.sample(REST_AFTER + .9, (300, 0), False).closed, .5)
        asleep = idle.sample(REST_AFTER + 3, (300, 0), False)
        self.assertTrue(asleep.asleep)
        self.assertEqual(asleep.gaze, (0, 0))
        self.assertNotEqual(asleep.drop, idle.sample(REST_AFTER + 4, (300, 0), False).drop)
        self.assertFalse(idle.sample(REST_AFTER + 5, (60, 0), False).asleep)
        self.assertEqual(idle.sample(REST_AFTER + 5.3, (60, 0), False).closed, 0)

    def test_sleep_respects_quiet_reminder_and_visibility(self):
        from memocat.idle import REST_AFTER
        self.cat.show()
        self.cat.hovered = False
        with patch("memocat.pet.QCursor.pos", return_value=QPoint(-900, -900)):
            self.cat._idle.active -= REST_AFTER + 4
            self.cat._sample_idle()
            self.assertTrue(self.cat._idle.frame.asleep)
            self.cat.show_message("到期", reminder=True)
            self.assertFalse(self.cat._idle.frame.asleep)
            self.cat.set_quiet(True)
            self.assertEqual(self.cat._msg, "到期")
            self.assertFalse(self.cat._idle_timer.isActive())
            self.cat.set_quiet(False)
            self.assertTrue(self.cat._idle_timer.isActive())
            self.cat.hide_pet()
            self.assertFalse(self.cat._idle_timer.isActive())
            self.cat.show_pet()
            self.assertTrue(self.cat._idle_timer.isActive())

    def test_success_feedback_coalesces_and_yields_to_reminders(self):
        store.write_doc({"items": [{"id": "a"}, {"id": "b", "urgency": 0}, {"id": "c"}]})
        self.cat.show()
        signal = editor.completion()
        signal.apply("a", True)
        signal.apply("a", False)
        self.assertFalse(self.cat._feedback_timer.isActive())
        signal.apply("missing", True)
        self.assertFalse(self.cat._feedback_timer.isActive())
        with patch.object(self.cat, "_interact", wraps=self.cat._interact) as react:
            signal.apply("a", True)
            signal.apply("b", True)
            QTest.qWait(550)
            react.assert_called_once_with("urgent")
            signal.apply("c", True)
            QTest.qWait(550)
            self.assertEqual(self.cat._interaction, "clear")
            self.cat.show_message("到期", reminder=True)
            self.assertIsNone(self.cat._interaction)
            self.assertEqual(self.cat._msg, "到期")
            self.cat._clear_message()
            self.cat.set_quiet(True)
            signal.apply("a", False)
            signal.apply("a", True)
            self.assertFalse(self.cat._feedback_timer.isActive())
            self.assertEqual(react.call_count, 2)

    def test_idle_blink_and_badge(self):
        self.assertFalse(self.cat._anim.isActive())
        self.cat._blink_timer.stop()
        self.cat._start_blink()
        self.assertTrue(self.cat._anim.isActive())
        QTest.qWait(430)
        self.assertFalse(self.cat._anim.isActive())
        self.assertTrue(self.cat._blink_timer.isActive())
        store.write_doc({"items": [{"urgency": 3}, {"urgency": 0}, {"done": True}]})
        self.cat._refresh_badge()
        self.assertEqual(self.cat._urgent, 2)
        self.cat.show_message("消息")
        self.cat._message_timer.start(10)
        QTest.qWait(60)
        self.assertFalse(self.cat._msg)

    def test_web_rejects_unversioned_stale_and_conflicting_saves(self):
        from contextlib import closing
        from http.client import HTTPConnection
        from threading import Thread
        from memocat.server import Handler, _Server
        store.write_doc({"items": [{"id": "a", "title": "本机"}]})
        with _Server(("127.0.0.1", 0), Handler) as server:
            def request(tag=None, method="POST"):
                headers = {"If-Match": tag} if tag else {}
                with closing(HTTPConnection(*server.server_address, timeout=5)) as client:
                    client.request(method, "/api/memos", b'{"items":[]}' if method == "POST" else None, headers)
                    response = client.getresponse()
                    response.read()
                    return response.status, response.getheader("ETag")

            worker = Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                status, first = request(method="GET")
                self.assertEqual(status, 200)
                self.assertEqual(request()[0], 428)
                store.toggle_pin("a")
                self.assertEqual(request(first)[0], 412)
                _, fresh = request(method="GET")
                copy = self.root / "memos (1).json"
                copy.write_bytes(Path(store.DATA).read_bytes())
                self.assertEqual(request(fresh)[0], 409)
                self.assertTrue(store.read_doc()["items"][0]["pinned"])
                copy.unlink()
                self.assertEqual(request(fresh)[0], 200)
                self.assertEqual(store.read_doc()["items"], [])
            finally:
                server.shutdown()
                worker.join()

    def test_conflicting_ports_skip_http_only(self):
        from memocat import app
        with patch.object(app, "_Server", side_effect=OSError) as bind, \
                patch.object(app, "open_editor") as op:
            self.assertIsNone(app.start_server())
            self.assertEqual(bind.call_count, len(app.PORT_CANDS))
            op.assert_not_called()

    def test_corrupt_file_is_visible_and_recovers(self):
        data = self.root / "memos.json"
        data.write_text("{bad")
        self.panel.refresh()
        self.assertEqual(self.panel.count_lbl.text(), "读取失败")
        window = editor.EditorWindow.instance()
        window.refresh()
        self.assertIn("暂停写入", window.tip_lbl.text())
        data.write_text('{"items":[]}')
        window.refresh()
        self.assertIn("0 条待办", window.stat_lbl.text())

    def test_edit_keeps_reminders_delivered_while_dialog_is_open(self):
        store.write_doc({"items": [{"id": "x", "title": "修改前",
                                    "remindAt": 1700000000000, "notified": False}]})
        window = editor.EditorWindow.instance()
        self.addCleanup(window.close)

        def edit():
            dialog = self.app.activeModalWidget()
            store.due_reminders(1700000000000)
            dialog.e_title.setText("修改后")
            dialog.accept()

        QTimer.singleShot(0, edit)
        window._edit("x")
        saved = store.read_doc()["items"][0]
        self.assertEqual(saved["title"], "修改后")
        self.assertTrue(saved["notified"])
        self.assertEqual(store.due_reminders(1700000000000), [])

    def test_double_click_cancels_both_releases(self):
        self.cat.show()
        with patch("memocat.pet.open_editor") as opened:
            QTest.mouseClick(self.cat, Qt.LeftButton)
            QTest.mouseDClick(self.cat, Qt.LeftButton)
            QTest.mouseRelease(self.cat, Qt.LeftButton)
            QTest.qWait(self.app.doubleClickInterval() + 60)
            opened.assert_called_once()
            self.assertFalse(self.cat._msg)

    def test_drag_drops_outside_head_and_release(self):
        self.cat.show()
        self.cat._play_yarn()
        center = self.cat.rect().center()
        initial = self.cat.pos()
        QTest.mousePress(self.cat, Qt.LeftButton, pos=center)
        delta = QPoint(30, 30)
        event = QMouseEvent(QEvent.MouseMove, center + delta,
                            self.cat.mapToGlobal(center + delta), Qt.NoButton,
                            Qt.LeftButton, Qt.NoModifier)
        self.app.sendEvent(self.cat, event)
        self.assertEqual(self.cat.pos(), initial + delta)
        self.assertTrue(self.cat.dragging)
        self.assertIsNone(self.cat._interaction)
        self.assertFalse(self.cat._msg)
        image = self.cat.grab().toImage()
        blue = [x / image.devicePixelRatio() for x in range(image.width())
                for y in range(image.height())
                if image.pixelColor(x, y).blue() - image.pixelColor(x, y).red() > 60]
        self.assertTrue(any(x < 28 for x in blue))
        self.assertTrue(any(x > 84 for x in blue))
        self.assertFalse(any(28 <= x < 84 for x in blue))
        QTest.mouseRelease(self.cat, Qt.LeftButton)
        self.assertFalse(self.cat.dragging)
        self.assertFalse(self.cat._click_timer.isActive())

    def test_head_actions_leave_body_timer_idle(self):
        from memocat.interaction import LINES
        for action, kind in ((self.cat._feed, "eat"), (self.cat._play_yarn, "yarn")):
            action()
            self.assertIn(self.cat._msg, LINES[kind])
            self.assertFalse(self.cat._act_timer.isActive())
        self.cat._finish_interaction()
        self.cat._head_mode = False
        self.cat._feed()
        self.assertEqual(self.cat.state, "eat")
        self.assertTrue(self.cat._act_timer.isActive())
        self.cat._play_yarn()
        self.assertEqual(self.cat.state, "yarn")

    def test_panel_refresh_at_deadline_and_after_error(self):
        store.write_doc({"items": [{"id": "x", "title": "核对", "remindAt": 200000}]})
        with patch("memocat.panel.time.time", return_value=100):
            self.panel.refresh()
            first = self.panel.list_lay.itemAt(0).widget()
            self.panel.refresh()
            self.assertIs(first, self.panel.list_lay.itemAt(0).widget())
        with patch("memocat.panel.time.time", return_value=201):
            self.panel.refresh()
            self.assertIsNot(first, self.panel.list_lay.itemAt(0).widget())
            with patch.object(panel, "read_doc", side_effect=store.DataError("读取失败")):
                self.panel.refresh()
                self.assertEqual(self.panel.count_lbl.text(), "读取失败")
            self.panel.refresh()
            self.assertEqual(self.panel.count_lbl.text(), "1 条待办")

    def test_panel_fits_content_and_stays_on_screen(self):
        screen = self.app.primaryScreen().availableGeometry()
        self.cat.move(screen.bottomRight() - self.cat.rect().bottomRight())
        self.panel._hide_done = False
        self.panel.popup_at(self.cat)
        self.app.processEvents()
        empty = self.panel.height()
        rows = [{"id": str(i), "title": "核对项目时间", "done": i > 0} for i in range(32)]
        store.write_doc({"items": rows[:3]})
        self.panel.refresh()
        self.app.processEvents()
        short = self.panel.height()
        self.assertGreater(short, empty)
        rows[0]["title"] *= 8
        store.write_doc({"items": rows[:3]})
        self.panel.refresh()
        self.app.processEvents()
        self.assertGreater(self.panel.height(), short)
        self.assertEqual(self.panel.scroll.verticalScrollBar().maximum(), 0)
        store.write_doc({"items": rows})
        self.panel.refresh()
        self.app.processEvents()
        self.assertGreater(self.panel.scroll.verticalScrollBar().maximum(), 0)
        self.assertLessEqual(self.panel.height(), panel.PANEL_H + 2 * panel.NOTE_PAD)
        self.assertTrue(screen.contains(self.panel.geometry()))
        self.panel._hide_done = True
        self.panel.refresh()
        self.app.processEvents()
        self.assertEqual(self.panel.scroll.verticalScrollBar().maximum(), 0)
        self.cat.move(screen.topLeft())
        self.panel.popup_at(self.cat)
        self.assertTrue(screen.contains(self.panel.geometry()))
        self.assertGreater(self.panel.y(), self.cat.y())

    def test_message_ink_has_horizontal_padding(self):
        for text in ("小猫陪你看备忘录~", "开饭啦！", "毛线球！", "123 条备忘到期"):
            self.cat.show_message(text)
            image = self.cat.grab().toImage()
            ratio = image.devicePixelRatio()
            ink = [x for x in range(image.width()) for y in range(int(19 * ratio))
                   if image.pixelColor(x, y).alpha() > 200 and image.pixelColor(x, y).red() < 150]
            self.assertGreater(min(ink), 2 * ratio)
            self.assertLess(max(ink), image.width() - 2 * ratio)

    def test_segmented_controls_and_reminder_round_trip(self):
        dialog = editor.ItemDialog(["工作", "生活"])
        self.addCleanup(dialog.accept)
        dialog.show()
        self.assertEqual(dialog.e_u.currentIndex(), 3)
        for i in range(4):
            QTest.mouseClick(dialog.e_u.group.button(i), Qt.LeftButton)
            self.assertEqual(dialog.e_u.currentIndex(), i)
        QTest.mouseClick(dialog.e_u.group.button(1), Qt.LeftButton)
        QTest.mouseClick(dialog.e_rm_on, Qt.LeftButton)
        self.assertTrue(dialog.e_rm.isEnabled())
        dialog.e_note.setPlainText("第一行\n第二行")
        item = dialog.apply({"items": []})
        self.assertEqual(item["urgency"], 1)
        self.assertEqual(item["note"], "第一行\n第二行")
        reopened = editor.ItemDialog(["工作", "生活"], item)
        self.addCleanup(reopened.accept)
        self.assertTrue(reopened.e_rm_on.isChecked())
        self.assertEqual(reopened.e_u.currentIndex(), 1)
        reopened.e_rm_on.click()
        self.assertIsNone(reopened.apply({})["remindAt"])

    def test_quick_input_round_trip(self):
        from datetime import datetime, timedelta
        store.write_doc({"cats": ["生活", "其他"], "items": []})
        window = editor.EditorWindow()
        self.addCleanup(window.close)
        window.show()
        self.cat.show()
        self.panel.popup_at(self.cat)
        field = self.panel.quick
        self.panel.activateWindow()
        QTest.qWait(50)
        QTest.mouseClick(field, Qt.LeftButton)
        field.setText("明天下午3点开会")
        self.panel.schedule_hide()
        QTest.qWait(400)
        self.assertTrue(self.panel.isVisible())
        self.assertTrue(self.panel.hint.isVisible())
        QTest.keyClick(field, Qt.Key_Return)
        item = store.read_doc()["items"][0]
        self.assertEqual((item["cat"], item["urgency"], item["title"]), ("生活", 2, "开会"))
        tomorrow = (datetime.now() + timedelta(days=1)).replace(hour=15, minute=0, second=0, microsecond=0)
        self.assertEqual(item["remindAt"], int(tomorrow.timestamp() * 1000))
        self.assertFalse(item["notified"])
        self.assertFalse(field.text())
        self.assertEqual(window.stat_lbl.text(), "1 条待办 · 0 条完成")
        self.assertEqual(self.cat._urgent, 1)
        self.assertEqual(self.cat._interaction, "added")
        field.setText("10分钟后喝水")
        self.panel.hint.click()
        QTest.keyClick(field, Qt.Key_Return)
        second = store.read_doc()["items"][1]
        self.assertEqual(second["title"], "10分钟后喝水")
        self.assertIsNone(second["remindAt"])
        field.setText("   ")
        QTest.keyClick(field, Qt.Key_Return)
        self.assertEqual(len(store.read_doc()["items"]), 2)

    def test_quick_input_failure_preserves_draft(self):
        self.panel.popup_at(self.cat)
        field = self.panel.quick
        field.setText("半小时后取快递")
        with patch.object(store.os, "replace", side_effect=OSError), \
                patch.object(editor.QMessageBox, "warning") as warn:
            QTest.keyClick(field, Qt.Key_Return)
            warn.assert_called_once()
        self.assertEqual(field.text(), "半小时后取快递")
        self.assertFalse(self.cat._interaction)
        self.panel.hide()
        self.panel.popup_at(self.cat)
        self.assertEqual(field.text(), "半小时后取快递")
        self.assertTrue(self.panel.hint.isVisible())

    def test_new_item_time_preview(self):
        dialog = editor.ItemDialog(["工作"])
        self.addCleanup(dialog.accept)
        dialog.show()
        dialog.e_title.setText("明早9点交报告")
        self.assertTrue(dialog.e_rm_on.isChecked())
        self.assertEqual(dialog.e_rm.dateTime().time().hour(), 9)
        self.assertEqual(dialog.apply({"items": []})["title"], "交报告")
        dialog.hint.click()
        self.assertFalse(dialog.e_rm_on.isChecked())
        self.assertEqual(dialog.apply({"items": []})["title"], "明早9点交报告")
        dialog.e_title.setText("明天下午3点开会")
        dialog.e_rm.setDateTime(dialog.e_rm.dateTime().addSecs(3600))
        manual = dialog.e_rm.dateTime()
        dialog.e_title.setText("明天下午5点调整会议")
        self.assertEqual(dialog.e_rm.dateTime(), manual)
        item = dialog.apply({"items": []})
        self.assertEqual(item["remindAt"], manual.toMSecsSinceEpoch())
        existing = editor.ItemDialog(["工作"], item)
        self.addCleanup(existing.accept)
        existing.e_title.setText("10分钟后喝水")
        self.assertEqual(existing.apply({})["remindAt"], item["remindAt"])
        self.assertEqual(existing.e_rm.dateTime(), manual)

    def test_search_and_time_filter(self):
        import time
        now = int(time.time() * 1000)
        store.write_doc({"cats": ["生活", "工作"], "items": [
            {"id": "1", "title": "开会", "note": "MemoCat", "cat": "工作", "remindAt": now - 60000},
            {"id": "2", "title": "MemoCat 部署", "cat": "生活", "remindAt": now + 86400000},
            {"id": "3", "title": "无提醒", "cat": "工作"},
            {"id": "4", "title": "开会", "done": True, "remindAt": now - 60000}]})
        window = editor.EditorWindow()
        self.addCleanup(window.close)
        window.show()
        def count():
            return window.list_lay.count() - 1
        window.search.setText("memocat")
        self.assertEqual(count(), 2)
        window.f_cat.setCurrentText("工作")
        window.f_time.setCurrentIndex(2)
        self.assertEqual(count(), 1)
        window.clear_filters()
        self.assertEqual(count(), 3)
        window.f_time.setCurrentIndex(3)
        self.assertEqual(count(), 1)
        window.f_state.setCurrentIndex(2)
        window.f_time.setCurrentIndex(2)
        self.assertEqual(count(), 1)
        window.clear_filters()
        self.assertFalse(window.search.text())
        self.assertEqual(window.f_state.currentIndex(), 0)
        self.assertEqual(count(), 3)

    def test_editor_filter_and_icon_actions(self):
        store.write_doc({"items": [{"id": "one", "title": "核对"}]})
        window = editor.EditorWindow()
        self.addCleanup(window.close)
        window.show()

        def action(name):
            self.app.processEvents()
            row = window.list_lay.itemAt(0).widget()
            button = row.findChild(QPushButton, name)
            self.assertTrue(button.accessibleName())
            self.assertFalse(button.icon().isNull())
            QTest.mouseClick(button, Qt.LeftButton)

        action("pin")
        self.assertTrue(store.read_doc()["items"][0]["pinned"])
        action("done")
        self.assertTrue(store.read_doc()["items"][0]["done"])
        QTest.mouseClick(window.f_state.group.button(1), Qt.LeftButton)
        action("done")
        self.assertFalse(store.read_doc()["items"][0]["done"])
        QTest.mouseClick(window.f_state.group.button(2), Qt.LeftButton)
        action("pin")
        self.assertFalse(store.read_doc()["items"][0]["pinned"])

    def test_window_shortcuts(self):
        from PyQt5.QtCore import QSettings
        from memocat.placement import Placement
        from memocat.settings import PetSettings

        self.cat.show()
        prefs = QSettings(str(self.root / "keys.ini"), QSettings.IniFormat)
        settings = PetSettings(Placement(self.cat, prefs), self.cat.show)
        window = editor.EditorWindow()
        for widget in (window, settings, editor.ItemDialog(["工作"])):
            self.addCleanup(widget.close)
            for key, modifier in ((Qt.Key_W, Qt.ControlModifier), (Qt.Key_Escape, Qt.NoModifier)):
                widget.show()
                self.activate(widget)
                QTest.keyClick(widget.focusWidget() or widget, key, modifier)
                self.assertFalse(widget.isVisible(), widget.windowTitle())
                self.assertTrue(self.cat.isVisible())

    def test_new_save_shortcuts(self):
        window = editor.EditorWindow()
        self.addCleanup(window.close)
        window.show()
        self.activate(window)

        def fill():
            dialog = self.app.activeModalWidget()
            if isinstance(dialog, editor.ItemDialog):
                dialog.e_title.setText("快捷记录")
                if self.wine:
                    self.app.setActiveWindow(dialog)
                dialog.e_note.setFocus()
                dialog.e_note.setPlainText("第一行\n第二行")
                QTest.keyClick(dialog.e_note, Qt.Key_S, Qt.ControlModifier)
                if dialog.isVisible():
                    dialog.done(0)

        QTimer.singleShot(50, fill)
        QTest.keyClick(window, Qt.Key_N, Qt.ControlModifier)
        self.assertTrue(window.isVisible())
        items = store.read_doc()["items"]
        self.assertEqual([(i["title"], i["note"]) for i in items], [("快捷记录", "第一行\n第二行")])

    def test_unsaved_close_shortcuts(self):
        from PyQt5.QtWidgets import QMessageBox
        dialog = editor.ItemDialog(["工作"], {"title": "原内容"})
        self.addCleanup(dialog.accept)
        dialog.show()
        self.activate(dialog, dialog.e_title)
        dialog.e_title.setText("草稿")
        choices = []
        def choose(text):
            box = self.app.activeModalWidget()
            if isinstance(box, QMessageBox):
                choices.append(box.defaultButton().text())
                if text:
                    next(b for b in box.buttons() if b.text() == text).click()
                else:
                    QTest.keyClick(box, Qt.Key_Escape)

        QTimer.singleShot(35, lambda: choose(None))
        QTest.keyClick(dialog.e_title, Qt.Key_W, Qt.ControlModifier)
        self.assertTrue(dialog.isVisible())
        self.assertEqual(dialog.e_title.text(), "草稿")
        for close in (dialog.close, next(b for b in dialog.findChildren(QPushButton)
                                         if b.text() == "取消").click):
            QTimer.singleShot(35, lambda: choose("继续编辑"))
            close()
            self.assertTrue(dialog.isVisible())
        QTest.qWait(35)
        QTimer.singleShot(35, lambda: choose("放弃更改"))
        QTest.keyClick(dialog.e_title, Qt.Key_Escape)
        self.assertFalse(dialog.isVisible())
        self.assertEqual(choices, ["继续编辑"] * 4)
        self.assertEqual(dialog.result(), dialog.Rejected)

    def test_delete_dialog_requires_explicit_confirmation(self):
        from PyQt5.QtWidgets import QMessageBox
        store.write_doc({"items": [{"id": "sample", "title": "1111"}]})
        window = editor.EditorWindow()
        self.addCleanup(window.close)

        def choose(choice):
            box = self.app.activeModalWidget()
            if isinstance(choice, str):
                button = next(b for b in box.buttons() if b.text() == choice)
                QTest.mouseClick(button, Qt.LeftButton)
            else:
                QTest.keyClick(box, choice)

        for choice in ("取消", Qt.Key_Escape, Qt.Key_Return, "删除"):
            QTimer.singleShot(30, lambda c=choice: choose(c))
            window._del("sample", "1111")
            self.assertEqual(len(store.read_doc()["items"]), 0 if choice == "删除" else 1)

    def test_position_saved_on_release_only(self):
        from PyQt5.QtCore import QSettings
        from memocat.placement import Placement

        path = str(self.root / "position.ini")
        settings = QSettings(path, QSettings.IniFormat)
        placement = Placement(self.cat, settings)
        self.cat.show()
        center = self.cat.rect().center()
        QTest.mousePress(self.cat, Qt.LeftButton, pos=center)
        target = self.app.primaryScreen().availableGeometry().topLeft() + QPoint(65, 100)
        self.app.sendEvent(self.cat, QMouseEvent(QEvent.MouseMove, center,
                           target + center, Qt.NoButton, Qt.LeftButton, Qt.NoModifier))
        self.assertFalse(settings.contains("catPosition"))
        QTest.mouseRelease(self.cat, Qt.LeftButton, pos=center)
        settings.sync()
        self.assertTrue(settings.contains("catPosition"))
        other = self.create_cat()
        Placement(other, QSettings(path, QSettings.IniFormat))
        self.assertEqual(other.pos(), target)
        self.cat.move(-9999, -9999)
        placement.remember()
        self.assertTrue(any(s.availableGeometry().contains(self.cat.frameGeometry())
                            for s in self.app.screens()))

    def test_display_removed_resized_and_reconnected(self):
        from unittest.mock import Mock
        from PyQt5.QtCore import QRect
        from memocat.placement import saved_position, restore_point

        primary, second = Mock(), Mock()
        primary.serialNumber.return_value = "a"
        second.serialNumber.return_value = "b"
        primary.availableGeometry.return_value = QRect(0, 30, 1113, 717)
        second.availableGeometry.return_value = QRect(-1513, 0, 1513, 917)
        primary.geometry = primary.availableGeometry
        second.geometry = second.availableGeometry
        size = self.cat.size()
        saved = saved_position(second, QPoint(-813, 400), size)
        self.assertEqual(restore_point(saved, [primary], primary, size), QPoint(500, 330))
        second.availableGeometry.return_value = QRect(1113, 0, 913, 517)
        self.assertEqual(restore_point(saved, [primary, second], primary, size),
                         QPoint(1513, 200))
        second.availableGeometry = Mock(return_value=QRect(1113, 30, 913, 390))
        self.assertEqual(restore_point(saved, [primary, second], primary, size),
                         QPoint(1513, 200))
        self.assertEqual(restore_point(["broken"], [primary], primary, size), QPoint(989, 630))

    def test_sync_conflict_dialog(self):
        from PyQt5.QtCore import QSettings
        from PyQt5.QtWidgets import QMessageBox
        from memocat import settings
        from memocat.placement import Placement
        store.write_doc({"items": [{"id": "old", "title": "本机"}]})
        copy = self.root / "memos (1).json"
        copy.write_bytes(b'{"items":[{"id":"new","title":"other"}]}')
        window = settings.PetSettings(Placement(self.cat, QSettings(
            str(self.root / "sync.ini"), QSettings.IniFormat)), self.cat.show)
        self.addCleanup(window.close)
        window.open_settings()
        self.assertEqual(window.restore_folder.text(), "处理冲突")
        self.assertFalse(window.change_folder.isEnabled())

        def choose(use):
            box = self.app.activeModalWidget()
            if use:
                next(b for b in box.buttons() if b.text() == "采用副本").click()
            else:
                box.defaultButton().click()
        with patch.object(QMessageBox, "information"):
            QTimer.singleShot(45, lambda: choose(False))
            window.restore_folder.click()
            self.assertTrue(copy.exists())
            self.assertEqual(store.read_doc()["items"][0]["id"], "old")
            QTimer.singleShot(45, lambda: choose(True))
            window.restore_folder.click()
        self.assertTrue(window.change_folder.isEnabled())
        self.assertEqual(store.read_doc()["items"][0]["id"], "new")
        self.assertTrue(list((self.root / "MemoCat-Backups").glob("conflict-*.json")))

    def test_remote_edit_during_delete_or_edit(self):
        store.write_doc({"items": [{"id": "a", "title": "初稿"}]})
        window = editor.EditorWindow()
        self.addCleanup(window.close)

        def remote(*args):
            store.write_doc({"items": [{"id": "a", "title": "外部修改"}]})
            return True
        with patch.object(editor, "confirm_discard", side_effect=remote), \
                patch.object(editor.QMessageBox, "warning") as warning:
            window._del("a", "初稿")
            warning.assert_called_once()
        self.assertEqual(store.read_doc()["items"][0]["title"], "外部修改")

        draft = []
        def inspect():
            dialog = self.app.activeModalWidget()
            draft.append(dialog.e_title.text())
            dialog.done(0)
        def change():
            dialog = self.app.activeModalWidget()
            dialog.e_title.setText("本机草稿")
            store.write_doc({"items": [{"id": "a", "title": "再次修改"}]})
            dialog.accept()
        with patch.object(editor.QMessageBox, "warning", side_effect=lambda *a: QTimer.singleShot(45, inspect)):
            QTimer.singleShot(45, change)
            window._edit("a")
        self.assertEqual(draft, ["本机草稿"])
        self.assertEqual(store.read_doc()["items"][0]["title"], "再次修改")

    def test_backup_dialog(self):
        from PyQt5.QtCore import QSettings
        from memocat import backup, settings
        from memocat.placement import Placement
        store.write_doc({"items": [{"id": "a", "title": "初稿"}]})
        window = settings.PetSettings(Placement(self.cat, QSettings(
            str(self.root / "prefs.ini"), QSettings.IniFormat)), self.cat.show)
        self.addCleanup(window.close)
        dialog = settings.BackupDialog(window)
        self.addCleanup(dialog.close)
        dialog.show()
        dialog.save.click()
        manual = next(backup.directory().glob("manual-*.json"))
        store.write_doc({"items": [{"id": "b", "title": "新版本"}]})
        dialog.refresh()
        for index in range(dialog.versions.count()):
            if dialog.versions.item(index).data(Qt.UserRole) == str(manual):
                dialog.versions.setCurrentRow(index)
        self.assertTrue(dialog.restore.isEnabled())

        def choose(confirm):
            box = self.app.activeModalWidget()
            if confirm:
                next(b for b in box.buttons() if b.text() == "确认恢复").click()
            else:
                box.defaultButton().click()

        QTimer.singleShot(50, lambda: choose(False))
        dialog.restore.click()
        self.assertEqual(store.read_doc()["items"][0]["title"], "新版本")
        QTimer.singleShot(50, lambda: choose(True))
        dialog.restore.click()
        self.assertEqual(store.read_doc()["items"][0]["title"], "初稿")
        self.assertTrue(list(backup.directory().glob("before-*.json")))

    def test_storage_settings(self):
        from PyQt5.QtCore import QSettings
        from PyQt5.QtWidgets import QMessageBox
        from memocat import location, settings
        from memocat.placement import Placement

        target = self.root / "小猫 备忘"
        target.mkdir()
        prefs = QSettings(str(self.root / "storage.ini"), QSettings.IniFormat)
        with patch.object(location, "DEFAULT", self.root), patch.object(store, "custom_directory", False), \
                patch.object(settings.QFileDialog, "getExistingDirectory", return_value=str(target)), \
                patch.object(settings.QDesktopServices, "openUrl", return_value=True) as opened, \
                patch.object(QMessageBox, "information"):
            store.write_doc({"items": [{"id": "a", "title": "保留"}]})
            dialog = settings.PetSettings(Placement(self.cat, prefs), self.cat.show)
            self.addCleanup(dialog.close)
            dialog.open_settings()
            self.assertFalse(dialog.restore_folder.isEnabled())

            def click(button, confirm):
                def choose():
                    box = self.app.activeModalWidget()
                    if isinstance(box, QMessageBox):
                        if confirm:
                            next(b for b in box.buttons() if b.text() == "复制并切换").click()
                        else:
                            box.defaultButton().click()
                QTimer.singleShot(50, choose)
                button.click()

            click(dialog.change_folder, False)
            self.assertFalse(list(target.iterdir()))
            click(dialog.change_folder, True)
            self.assertTrue(dialog.restore_folder.isEnabled())
            dialog.reset()
            self.assertEqual(location.current(), target.resolve())
            dialog.open_folder.click()
            self.assertEqual(Path(opened.call_args.args[0].toLocalFile()), target.resolve())
            click(dialog.restore_folder, True)
            self.assertFalse(dialog.restore_folder.isEnabled())
            self.assertEqual(location.current(), self.root)
            self.assertEqual(store.read_doc()["items"][0]["title"], "保留")

    def test_settings_sizes_and_persistence(self):
        from PyQt5.QtCore import QSettings
        from memocat.placement import Placement
        from memocat.settings import PetSettings
        from memocat.config import CAT_W, CAT_H

        path = str(self.root / "cat.ini")
        prefs = QSettings(path, QSettings.IniFormat)
        prefs.setValue("catSize", "invalid")
        place = Placement(self.cat, prefs)
        dialog = PetSettings(place, self.cat.show)
        self.addCleanup(dialog.close)
        self.cat.show()
        dialog.open_settings()
        self.assertEqual(dialog.sizes.currentIndex(), 1)
        self.cat.move(100, 100)
        place.remember()
        original = prefs.value("catPosition")
        for index, scale in enumerate((.75, 1, 1.25, 1.5)):
            QTest.mouseClick(dialog.sizes.group.button(index), Qt.LeftButton)
            self.assertEqual(self.cat.width(), round(CAT_W * scale))
            self.assertEqual(self.cat.height(), round(CAT_H * scale))
            self.assertEqual(prefs.value("catPosition"), original)
            self.assertFalse(self.cat.grab().isNull())
        QTest.mouseClick(dialog.quiet, Qt.LeftButton)
        dialog.close()
        prefs.sync()
        other = self.create_cat()
        restored = PetSettings(Placement(other, QSettings(path, QSettings.IniFormat)), other.show)
        self.addCleanup(restored.close)
        self.assertTrue(other.quiet)
        self.assertEqual(other.size(), self.cat.size())
        restored.reset()
        self.assertFalse(other.quiet)
        self.assertEqual(other.width(), CAT_W)
        self.assertEqual(prefs.value("catPosition"), original)
        self.assertFalse(Path(store.DATA).exists())

    def test_quiet_retains_actions_and_due_notifications(self):
        from PyQt5.QtWidgets import QSystemTrayIcon
        from memocat.app import ReminderService

        self.cat._feed()
        self.assertTrue(self.cat._msg)
        self.cat.set_quiet(True)
        for action in ("pet", "eat", "yarn"):
            self.cat._interact(action)
            self.assertEqual(self.cat._interaction, action)
            self.assertFalse(self.cat._msg)
        tray = QSystemTrayIcon()
        service = ReminderService(tray, self.cat)
        store.write_doc({"items": [{"id": "a", "remindAt": 1}]})
        with patch.object(tray, "showMessage") as send, patch.object(QApplication, "beep") as beep:
            service.check()
            send.assert_called_once()
            beep.assert_called_once()
        self.cat.set_quiet(False)
        self.cat.set_quiet(True)
        self.assertIn("1 条", self.cat._msg)
        self.assertTrue(self.cat._reminder)

    def test_locate_hidden_and_repeat_launch(self):
        from PyQt5.QtCore import QSettings
        from PyQt5.QtWidgets import QSystemTrayIcon, QMenu
        from memocat.app import PetVisibility, instance_guard
        from memocat.placement import Placement
        from memocat.settings import PetSettings
        from PyQt5.QtGui import QCursor

        tray, menu = QSystemTrayIcon(), QMenu()
        place = Placement(self.cat, QSettings(str(self.root / "loc.ini"), QSettings.IniFormat))
        visibility = PetVisibility(self.cat, tray, menu)
        dialog = PetSettings(place, visibility.reveal)
        self.addCleanup(dialog.close)
        self.cat.show()
        with patch.object(visibility, "available", return_value=True):
            visibility.toggle()
            self.assertFalse(self.cat.isVisible())
            dialog.locate()
            self.assertTrue(self.cat.isVisible())
            self.assertEqual(visibility.action.text(), "隐藏小猫")
            screen = QApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
            self.assertEqual(self.cat.frameGeometry().center(), screen.availableGeometry().center())
            visibility.toggle()
            name = "MemoCatTest-" + self.root.name
            calls = []
            def connect(web):
                return instance_guard(web, lambda: calls.append("web"), visibility.reveal, name)
            guard = connect(False)
            self.assertIsNotNone(guard)
            self.addCleanup(guard.close)
            self.assertIsNone(connect(True))
            QTest.qWait(50)
            self.assertEqual(calls, ["web"])
            self.assertFalse(self.cat.isVisible())
            self.assertIsNone(connect(False))
            QTest.qWait(50)
            self.assertTrue(self.cat.isVisible())
            self.assertEqual(calls, ["web"])

    def test_hide_restore_and_reminders(self):
        from PyQt5.QtWidgets import QSystemTrayIcon, QMenu
        from memocat.app import PetVisibility, ReminderService

        self.cat.show()
        self.panel.popup_at(self.cat)
        tray, menu = QSystemTrayIcon(), QMenu()
        with patch.object(tray, "isVisible", return_value=True), \
                patch.object(tray, "isSystemTrayAvailable", return_value=True) as available, \
                patch.object(tray, "showMessage") as send, patch.object(QApplication, "beep"):
            visibility = PetVisibility(self.cat, tray, menu)
            service = ReminderService(tray, self.cat)
            self.cat._start_blink()
            self.cat.visibility_action.trigger()
            self.assertFalse(self.cat.isVisible())
            self.assertFalse(self.panel.isVisible())
            self.assertFalse(self.cat._anim.isActive())
            self.assertFalse(self.cat._blink_timer.isActive())
            self.assertFalse(self.cat._badge_timer.isActive())
            self.assertEqual(menu.actions()[0].text(), "显示小猫")
            store.write_doc({"items": [{"id": "a", "remindAt": 1}]})
            service.check()
            send.assert_called_once()
            self.assertFalse(self.cat.isVisible())
            menu.actions()[0].trigger()
            self.assertTrue(self.cat.isVisible())
            self.assertEqual(self.cat._urgent, 1)
            self.assertTrue(self.cat._blink_timer.isActive())
            self.assertTrue(self.cat._badge_timer.isActive())
            visibility.toggle()
            available.return_value = False
            visibility.check_tray()
            self.assertTrue(self.cat.isVisible())
            self.assertFalse(visibility.action.isEnabled())
            visibility.toggle()
            self.assertTrue(self.cat.isVisible())

    def test_badge_color_tracks_time_and_priority_without_count_change(self):
        store.write_doc({"items": [{"urgency": 0, "done": True},
                                   {"urgency": 1, "remindAt": 200000}]})
        with patch("memocat.pet.time.time", return_value=100):
            self.cat._refresh_badge()
            normal = self.cat.grab().toImage()
            self.assertFalse(self.cat._attention)
        with patch("memocat.pet.time.time", return_value=200):
            self.cat._refresh_badge()
            self.assertTrue(self.cat._attention)
            self.assertNotEqual(self.cat.grab().toImage(), normal)
        store.write_doc({"items": [{"urgency": 0}]})
        self.cat._refresh_badge()
        self.assertTrue(self.cat._attention)
        store.write_doc({"items": [{"urgency": 3}]})
        self.cat._refresh_badge()
        self.assertEqual(self.cat.grab().toImage(), normal)
        images = []
        for count in (99, 100, 101):
            store.write_doc({"items": [{}] * count})
            self.cat._refresh_badge()
            self.assertEqual(self.cat._urgent, count)
            images.append(self.cat.grab().toImage())
        self.assertNotEqual(images[0], images[1])
        self.assertEqual(images[1], images[2])

    def test_interactions_replace_and_return_to_idle(self):
        from memocat.interaction import DURATION
        self.cat.show()
        origin = self.cat.pos()
        self.cat._start_blink()
        for kind, duration in DURATION.items():
            self.cat._interact(kind)
            first = self.cat._msg
            self.cat._interact(kind)
            self.assertNotEqual(first, self.cat._msg)
            self.assertIsNone(self.cat._blink_t0)
            self.assertTrue(self.cat._anim.isActive())
            self.assertFalse(self.cat._blink_timer.isActive())
            start = self.cat._interaction_start
            frames = []
            for fraction in (.35, .65, 1.01):
                with patch("memocat.pet.time.monotonic", return_value=start + duration * fraction):
                    self.cat._tick()
                    frames.append(self.cat.grab().toImage())
            self.assertNotEqual(frames[0], frames[1])
            self.assertNotEqual(frames[0], frames[2])
            self.assertEqual(self.cat.pos(), origin)
            self.assertIsNone(self.cat._interaction)
            self.assertFalse(self.cat._anim.isActive())
            self.assertTrue(self.cat._blink_timer.isActive())

    def test_reminder_interrupts_and_protects_bubble(self):
        from PyQt5.QtWidgets import QSystemTrayIcon
        from memocat.app import ReminderService
        tray = QSystemTrayIcon()
        service = ReminderService(tray, self.cat)
        self.cat._feed()
        self.cat._play_yarn()
        self.assertEqual(self.cat._interaction, "yarn")
        self.cat._click_timer.start(100)
        store.write_doc({"items": [{"id": "a", "remindAt": 1}]})
        with patch.object(tray, "showMessage"), patch.object(QApplication, "beep"):
            service.check()
        self.assertFalse(self.cat._click_timer.isActive())
        for kind in ("pet", "eat", "yarn"):
            self.cat._interact(kind)
            self.assertIsNone(self.cat._interaction)
            self.assertEqual(self.cat._msg, "1 条备忘到期")
        self.cat._message_timer.start(10)
        QTest.qWait(60)
        self.cat._feed()
        self.assertEqual(self.cat._interaction, "eat")
        self.cat.hide_pet()
        self.assertFalse(self.cat._anim.isActive())
        self.assertFalse(self.cat._blink_timer.isActive())
        self.cat.show_pet()
        self.assertIsNone(self.cat._interaction)
        self.assertFalse(self.cat._msg)

    def quick_button(self, row=0):
        self.app.processEvents()
        return self.panel.list_lay.itemAt(row).widget().findChild(QPushButton, "quickDone")

    def test_panel_completion_syncs_editor_badge_and_reminders(self):
        store.write_doc({"items": [{"id": "a", "title": "核对", "remindAt": 100,
                                    "pinned": True, "notified": False, "note": "保留"}]})
        window = editor.EditorWindow()
        self.addCleanup(window.close)
        window.show()
        self.cat.show()
        self.cat._refresh_badge()
        self.panel._hide_done = False
        self.panel.popup_at(self.cat)
        row = self.panel.list_lay.itemAt(0).widget()
        QTest.mouseClick(row, Qt.LeftButton)
        self.assertFalse(store.read_doc()["items"][0].get("done"))
        QTest.mouseClick(self.quick_button(), Qt.LeftButton)
        saved = store.read_doc()["items"][0]
        self.assertTrue(saved["done"] and saved["notified"] and saved["pinned"])
        self.assertEqual(saved["note"], "保留")
        self.assertEqual(self.cat._urgent, 0)
        self.assertEqual(window.stat_lbl.text(), "0 条待办 · 1 条完成")
        self.assertEqual(self.quick_button().toolTip(), "撤销完成")
        QTest.mouseClick(self.quick_button(), Qt.LeftButton)
        self.assertEqual(store.due_reminders(200), [])
        self.assertEqual(self.cat._urgent, 1)
        self.assertEqual(window.stat_lbl.text(), "1 条待办 · 0 条完成")
        self.app.processEvents()
        button = window.list_lay.itemAt(0).widget().findChild(QPushButton, "done")
        QTest.mouseClick(button, Qt.LeftButton)
        self.assertTrue(self.quick_button().property("completed"))
        self.assertEqual(self.panel.count_lbl.text(), "0 条待办")
        self.assertEqual(self.cat._urgent, 0)

    def test_panel_quick_done_keeps_position_and_avoids_double_click(self):
        store.write_doc({"items": [{"id": str(i), "title": str(i)} for i in range(4)]})
        self.panel._hide_done = True
        self.panel.popup_at(self.cat)
        start = self.panel.geometry()
        QTest.mouseClick(self.quick_button(), Qt.LeftButton)
        next_button = self.quick_button()
        QTest.mouseDClick(next_button, Qt.LeftButton)
        QTest.mouseRelease(next_button, Qt.LeftButton)
        self.assertEqual(self.panel.count_lbl.text(), "3 条待办")
        for i in range(1, 4):
            b = self.quick_button()
            self.assertEqual(self.panel.geometry(), start)
            self.assertEqual(b.accessibleName(), f"标记完成：{i}")
            QTest.mouseClick(b, Qt.LeftButton)
        self.app.processEvents()
        self.assertEqual(self.panel.count_lbl.text(), "0 条待办")
        self.assertEqual(self.panel.scroll.verticalScrollBar().maximum(), 0)
        self.assertTrue(all(i["done"] for i in store.read_doc()["items"]))

    def test_panel_failed_save_leaves_state_unchanged(self):
        store.write_doc({"items": [{"id": "a", "title": "原文"}]})
        self.cat._refresh_badge()
        self.panel.popup_at(self.cat)
        before = (self.root / "memos.json").read_bytes()
        with patch.object(store.os, "replace", side_effect=OSError), \
                patch.object(editor.QMessageBox, "warning") as warn:
            QTest.mouseClick(self.quick_button(), Qt.LeftButton)
            warn.assert_called_once()
        self.assertEqual(before, (self.root / "memos.json").read_bytes())
        self.assertEqual(self.cat._urgent, 1)
        self.assertFalse(self.quick_button().property("completed"))
        QTest.mouseClick(self.quick_button(), Qt.LeftButton)
        self.assertTrue(store.read_doc()["items"][0]["done"])

    def test_stale_panel_completion_never_reverses_newer_state(self):
        store.write_doc({"items": [{"id": "a", "title": "甲"}]})
        self.panel._hide_done = False
        self.panel.popup_at(self.cat)
        button = self.quick_button()
        store.write_doc({"items": [{"id": "a", "title": "乙", "done": True}]})
        with patch.object(store, "_write") as write:
            QTest.mouseClick(button, Qt.LeftButton)
            write.assert_not_called()
        button = self.quick_button()
        self.assertEqual(button.accessibleName(), "撤销完成：乙")
        store.write_doc({"items": []})
        with patch.object(store, "_write") as write:
            QTest.mouseClick(button, Qt.LeftButton)
            write.assert_not_called()
        self.assertEqual(store.read_doc()["items"], [])
