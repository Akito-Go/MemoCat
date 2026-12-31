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


class LocationTests(unittest.TestCase):
    def setUp(self):
        from memocat import location
        self.location = location
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.default = Path(temp.name).resolve()
        self.target = self.default / "小猫 存档"
        self.target.mkdir()
        for context in (patch.object(location, "DEFAULT", self.default),
                        patch.multiple(store, DATA="", MIRROR_PATH="", custom_directory=False,
                                       LOG=str(self.default / "widget.log"), location_error=""),
                        patch.dict(os.environ, MEMOCAT_MIRROR_DIR="")):
            context.start()
            self.addCleanup(context.stop)
        location.load()

    def test_move_restart_and_restore(self):
        for n in range(7):
            store.write_doc({"items": [{"title": "保留", "id": "a"}], "n": n})
        original = {p.name: p.read_bytes() for p in self.default.glob("memos*")}
        self.location.move_to(self.target)
        self.assertEqual(original, {p.name: p.read_bytes() for p in self.target.iterdir()})
        store.write_doc({"items": [], "n": 8})
        self.assertEqual(original, {p.name: p.read_bytes() for p in self.default.glob("memos*")})
        store.DATA = "invalid"
        self.location.load()
        self.assertEqual(store.read_doc()["n"], 8)
        second = self.default / "second"
        second.mkdir()
        self.location.move_to(second)
        archive = self.location.move_to(self.default)
        self.assertEqual(original, {p.name: p.read_bytes() for p in archive.iterdir()})
        self.location.load()
        self.assertEqual(self.location.current(), self.default)
        self.assertEqual(store.read_doc()["n"], 8)
        self.assertEqual((second / "memos.json").read_bytes(), Path(store.DATA).read_bytes())

    def test_conflicts_and_modified_original(self):
        store.write_doc({"items": [], "n": 2})
        for name in (*self.location.FILES, "memos.json.tmp", self.location.POINTER):
            path = self.target / name
            path.write_bytes(b"other")
            with self.assertRaises(store.DataError):
                self.location.move_to(self.target)
            self.assertEqual(path.read_bytes(), b"other")
            path.unlink()
        self.location.move_to(self.target)
        original = self.default / "memos.json"
        original.write_bytes(b"other")
        with self.assertRaises(store.DataError):
            self.location.move_to(self.default)
        self.assertEqual(original.read_bytes(), b"other")
        self.assertEqual(store.read_doc()["n"], 2)

    def test_unavailable_directory_and_missing_data_never_reset(self):
        self.location.move_to(self.target)
        self.assertEqual(store.read_doc()["items"], [])
        moved = self.default / "disconnected"
        self.target.rename(moved)
        for _ in range(2):
            self.location.load()
            with self.assertRaises(store.DataError):
                store.read_doc()
            with self.assertRaises(store.DataError):
                store.write_doc({"items": []})
            self.target.mkdir(exist_ok=True)
            self.assertFalse(Path(store.DATA).exists())
        self.target.rmdir()
        moved.rename(self.target)
        self.assertEqual(store.read_doc()["items"], [])

    def test_failed_commit_rolls_back_both_directions(self):
        store.write_doc({"items": [], "n": 1})
        with patch.object(self.location, "_save_record", side_effect=OSError):
            with self.assertRaises(store.DataError):
                self.location.move_to(self.target)
        self.assertFalse(list(self.target.iterdir()))
        self.assertEqual(store.read_doc()["n"], 1)
        self.location.move_to(self.target)
        store.write_doc({"items": [], "n": 2})
        with patch.object(self.location, "_save_record", side_effect=OSError):
            with self.assertRaises(store.DataError):
                self.location.move_to(self.default)
        self.location.load()
        self.assertEqual(store.read_doc()["n"], 2)
        self.assertEqual(json.loads((self.default / "memos.json").read_bytes())["n"], 1)

    def test_invalid_location_record_blocks_writes(self):
        (self.default / self.location.POINTER).write_text("{}", encoding="utf-8")
        self.location.load()
        with self.assertRaises(store.DataError):
            store.write_doc({"items": []})
        self.assertFalse(Path(store.DATA).exists())

    def test_external_mirror_stays_in_place(self):
        mirror = self.default / "mirror"
        mirror.mkdir()
        os.environ["MEMOCAT_MIRROR_DIR"] = str(mirror)
        self.location.load()
        store.write_doc({"items": []})
        self.location.move_to(self.target)
        store.write_doc({"items": [], "n": 9})
        self.assertEqual(json.loads((mirror / "memos_mirror.json").read_bytes())["n"], 9)
        self.assertFalse((self.target / "memos_mirror.json").exists())

    def test_fixed_mirror_in_default_directory_survives_restore(self):
        os.environ["MEMOCAT_MIRROR_DIR"] = str(self.default)
        self.location.load()
        store.write_doc({"items": [], "n": 5})
        self.location.move_to(self.target)
        store.write_doc({"items": [], "n": 6})
        self.location.move_to(self.default)
        self.assertEqual(store.read_doc()["n"], 6)
        self.assertEqual(Path(store.MIRROR_PATH).read_bytes(), Path(store.DATA).read_bytes())

    def test_interrupted_copy_and_invalid_source(self):
        store.write_doc({"items": [], "n": 1})
        with patch("os.fsync", side_effect=OSError("disk full")), self.assertRaises(store.DataError):
            self.location.move_to(self.target)
        self.assertFalse(list(self.target.iterdir()))
        self.assertEqual(store.read_doc()["n"], 1)
        Path(store.DATA).write_bytes(b"damaged")
        with self.assertRaises(store.DataError):
            self.location.move_to(self.target)
        self.assertFalse(list(self.target.iterdir()))
        self.assertEqual(Path(store.DATA).read_bytes(), b"damaged")
