"""以临时数据验证主文件、镜像、备份与共用排序规则。"""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from memocat import config, store


class StoreTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.data = self.root / "memos.json"
        self.mirror = self.root / "memos_mirror.json"
        paths = patch.multiple(store, DATA=str(self.data), MIRROR_PATH=str(self.mirror),
                               LOG=str(self.root / "widget.log"))
        paths.start()
        self.addCleanup(paths.stop)

    def test_backups_and_mirror(self):
        for i in range(7):
            store.write_doc({"items": [], "n": i})
        copies = sorted(self.root.glob("memos.json.bak*"))
        self.assertEqual([json.loads(p.read_bytes())["n"] for p in copies], [5, 4, 3, 2, 1])
        self.assertEqual(self.data.read_bytes(), self.mirror.read_bytes())

    def test_failed_replace_keeps_primary(self):
        store.write_doc({"items": [], "n": 1})
        with patch("memocat.store.os.replace", side_effect=OSError), self.assertRaises(OSError):
            store.write_doc({"items": [], "n": 2})
        self.assertEqual(store.read_doc()["n"], 1)

    def test_unavailable_mirror_does_not_block_save(self):
        with patch.dict(os.environ, MEMOCAT_MIRROR_DIR=str(self.root / "offline")):
            mirror = config.mirror_path(self.root)
        self.assertEqual(Path(mirror), self.root / "offline" / self.mirror.name)
        with patch.object(store, "MIRROR_PATH", mirror):
            store.write_doc({"items": [], "cats": ["工作"]})
        self.assertEqual(store.read_doc()["cats"], ["工作"])

    def test_order_by_pin_urgency_and_reminder(self):
        items = [{"id": "a", "urgency": 1}, {"id": "b", "urgency": 2},
                 {"id": "c", "pinned": True, "urgency": 3},
                 {"id": "d", "urgency": 1, "remindAt": 1700000000000}]
        self.assertEqual([i["id"] for i in sorted(items, key=store.pin_key)], list("cdab"))
