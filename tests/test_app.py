"""在离屏 Qt 窗口中验证桌面操作，所有写入使用临时目录。"""
import os
import subprocess
import sys
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication

import widget
from memocat import editor, panel, store


class DesktopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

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
        self.cat = widget.BallWidget(self.panel)
        self.addCleanup(self.panel.close)
        self.addCleanup(self.cat.close)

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
        self.assertTrue(self.cat._msg)
        QTest.mouseDClick(self.cat, Qt.LeftButton)
        window = editor.EditorWindow.instance()
        self.addCleanup(window.close)
        self.assertTrue(window.isVisible())

        def fill():
            dialog = self.app.activeModalWidget()
            dialog.e_title.setText("核对库存")
            dialog.accept()

        QTimer.singleShot(0, fill)
        window._add()
        window.close()
        editor.open_editor()
        item = store.read_doc()["items"][0]
        self.assertEqual(item["title"], "核对库存")
        self.panel.popup_at(self.cat)
        self.assertTrue(self.panel.isVisible())
        self.panel._toggle_pin(item["id"])
        self.assertTrue(store.read_doc()["items"][0]["pinned"])
        window._toggle_pin(item["id"])
        self.assertFalse(store.read_doc()["items"][0]["pinned"])
        window._toggle_done(item["id"])
        self.assertTrue(store.read_doc()["items"][0]["done"])

    def test_stale_pin_does_not_rotate_backups(self):
        store.write_doc({"items": []})
        self.panel._toggle_pin("removed")
        self.assertFalse((self.root / "memos.json.bak1").exists())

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
            window.close()
            store.write_doc({"items": [{"id": "d", "title": "丁", "remindAt": 123}]})
            service.check()
            self.assertEqual(send.call_count, 3)
            self.assertFalse(window.isVisible())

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
