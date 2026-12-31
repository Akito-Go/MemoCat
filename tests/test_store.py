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

    def test_snooze_protects_newer_actions(self):
        item = {"id": "a", "title": "甲", "remindAt": 10, "notified": True}
        with patch.object(store.time, "time", return_value=100):
            for rows in ([], [dict(item, done=True)], [dict(item, remindAt=50000)],
                         [dict(item, title="新标题")]):
                store.write_doc({"items": rows})
                before = self.data.read_bytes()
                with self.assertRaises(store.DataError):
                    store.snooze(item, 200000)
                with self.assertRaises(store.DataError):
                    store.set_done("a", True, expected=item)
                self.assertEqual(before, self.data.read_bytes())
            store.write_doc({"items": [item]})
            before = self.data.read_bytes()
            with self.assertRaises(store.DataError):
                store.snooze(item, 99999)
            with patch.object(store.os, "replace", side_effect=OSError), self.assertRaises(store.DataError):
                store.snooze(item, 200000)
            self.assertEqual(before, self.data.read_bytes())
            store.snooze(item, 200000)
            self.assertEqual(self.data.read_bytes(), self.mirror.read_bytes())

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

    def test_damaged_archive_blocks_read_and_stale_save(self):
        store.write_doc({"items": [{"id": "a"}]})
        stale = store.read_doc()
        for data in (b"{oops", b"{}", b'{"items":[null]}', b'{"items":"bad"}',
                     b'{"items":[{"remindAt":"invalid"}]}', b"\xff"):
            with self.subTest(data=data):
                self.data.write_bytes(data)
                before = {p: p.read_bytes() for p in self.root.iterdir()}
                with self.assertRaises(store.DataError):
                    store.read_doc()
                with self.assertRaises(store.DataError):
                    store.write_doc(stale)
                self.assertEqual({p: p.read_bytes() for p in self.root.iterdir()}, before)

    def test_read_permission_failure_preserves_original(self):
        store.write_doc({"items": [{"id": "a"}]})
        before = self.data.read_bytes()
        with patch("builtins.open", side_effect=PermissionError):
            with self.assertRaises(store.DataError):
                store.write_doc({"items": []})
        self.assertEqual(self.data.read_bytes(), before)

    def test_missing_file_with_backup_is_not_first_launch(self):
        self.assertEqual(store.read_doc()["items"], [])
        (self.root / "memos.json.bak3").write_text('{"items":[]}')
        with self.assertRaises(store.DataError):
            store.write_doc({"items": []})
        self.assertFalse(self.data.exists())

    def test_mixed_reminders_and_single_batch(self):
        when = 1704067200000
        items = [{"id": "a", "remindAt": "2024-01-01T00:00:00.000Z"},
                 {"id": "b", "remindAt": "2024-01-01T08:00:00+08:00"},
                 {"id": "c", "remindAt": str(when - 1)},
                 {"id": "d", "remindAt": when + 1},
                 {"id": "e", "remindAt": when, "done": True},
                 {"id": "f", "remindAt": when, "notified": True},
                 {"id": "g", "remindAt": None}]
        original = json.dumps({"items": items}).encode()
        self.data.write_bytes(original)
        self.assertEqual(store.read_doc()["items"][0]["remindAt"], when)
        self.assertEqual(self.data.read_bytes(), original)
        self.assertEqual([i["id"] for i in store.due_reminders(when)], ["a", "b", "c"])
        self.assertEqual(store.due_reminders(when), [])
        self.assertEqual((self.root / "memos.json.bak1").read_bytes(), original)
        self.assertFalse((self.root / "memos.json.bak2").exists())
        self.assertEqual([i["id"] for i in store.due_reminders(when + 1)], ["d"])

    def test_failed_reminder_write_retries(self):
        store.write_doc({"items": [{"id": "a", "remindAt": 123}]})
        with patch("memocat.store.os.replace", side_effect=OSError):
            with self.assertRaises(store.DataError):
                store.due_reminders(123)
        self.assertEqual(len(store.due_reminders(123)), 1)
