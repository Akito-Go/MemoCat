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
