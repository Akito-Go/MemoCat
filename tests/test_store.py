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


class BackupTests(unittest.TestCase):
    def setUp(self):
        from memocat import backup, location
        self.backup = backup
        self.location = location
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.folder = self.root / "独立 备份"
        self.folder.mkdir()
        self.main = self.root / "memos.json"
        self.mirror = self.root / "memos_mirror.json"
        for context in (patch.object(location, "DEFAULT", self.root),
                        patch.multiple(backup, custom=None, warning=""),
                        patch.multiple(store, DATA=str(self.main), MIRROR_PATH=str(self.mirror),
                                       LOG=str(self.root / "widget.log"), custom_directory=False,
                                       location_error="")):
            context.start()
            self.addCleanup(context.stop)
        self.save(1)

    def save(self, n):
        store.write_doc({"items": [{"id": "a", "title": f"备忘{n}", "note": "说明",
                                    "remindAt": 2000000000000, "done": True}],
                         "cats": ["工作"], "n": n})

    def test_independent_versions_restart_and_reset(self):
        b = self.backup
        other = self.folder / "memos.json"
        other.write_bytes(b"other")
        b.configure(self.folder)
        folder = b.directory()
        self.assertEqual(folder.parent, self.folder)
        manual = b.manual()
        b.custom = None
        b.load()
        self.assertEqual(b.directory(), folder)
        for n in range(2, 10):
            self.save(n)
        self.assertEqual(sorted(json.loads(p.read_bytes())["n"] for p in folder.glob("auto-*.json")),
                         [5, 6, 7, 8, 9])
        self.assertEqual(len(list(self.root.glob("memos.json.bak*"))), 5)
        self.assertIn(manual, [p for _, p in b.history()])
        b.configure(None)
        b.load()
        self.assertIsNone(b.custom)
        self.assertEqual(json.loads(manual.read_bytes())["n"], 1)
        self.assertEqual(other.read_bytes(), b"other")

    def test_restore_and_undo(self):
        b = self.backup
        first = b.manual()
        self.assertNotEqual(first, b.manual())
        self.save(2)
        changed = self.main.read_bytes()
        undo = b.restore(first, *b.preview(first)[1:])
        self.assertEqual(undo.read_bytes(), changed)
        self.assertEqual(store.read_doc()["n"], 1)
        self.assertEqual(store.read_doc()["cats"], ["工作"])
        self.assertEqual(self.main.read_bytes(), self.mirror.read_bytes())
        b.restore(undo, *b.preview(undo)[1:])
        self.assertEqual(changed, self.main.read_bytes())

    def test_invalid_or_changed_files_block_restore(self):
        b = self.backup
        source = b.manual()
        _, data, original = b.preview(source)
        self.save(2)
        current = self.main.read_bytes()
        with self.assertRaises(store.DataError):
            b.restore(source, data, original)
        source.write_bytes(current)
        with self.assertRaises(store.DataError):
            b.restore(source, data, current)
        for content in (b"bad", b"{}", b'{"items":[{}]}', b'{"items":[{"id":"a"},{"id":"a"}]}',
                        b'{"items":[{"id":"a","remindAt":"invalid"}]}'):
            source.write_bytes(content)
            with self.assertRaises(store.DataError):
                b.preview(source)
        self.assertEqual(current, self.main.read_bytes())

    def test_corrupt_primary_preserved_on_explicit_recovery(self):
        b = self.backup
        prior = b.manual()
        self.save(2)
        mirror = self.mirror.read_bytes()
        self.main.write_bytes(b"damaged")
        with self.assertRaises(store.DataError):
            b.manual()
        saved = b.restore(prior, *b.preview(prior)[1:])
        self.assertEqual(saved.read_bytes(), b"damaged")
        self.assertIn(mirror, [f.read_bytes() for f in b.directory().glob("before-mirror-*.json")])
        self.assertEqual(store.read_doc()["n"], 1)

    def test_offline_backups_and_failed_restore(self):
        b = self.backup
        manual = b.manual()
        b.configure(self.folder)
        offline = self.root / "offline"
        b.directory().rename(offline)
        self.save(2)
        self.assertTrue(b.warning)
        self.assertEqual(store.read_doc()["n"], 2)
        with self.assertRaises(OSError):
            b.restore(manual, *b.preview(manual)[1:])
        offline.rename(b.directory())
        replace = os.replace

        def fail_primary(src, dst):
            if Path(dst) == self.main:
                raise OSError("主文件被占用")
            replace(src, dst)

        with patch("os.replace", side_effect=fail_primary), self.assertRaises(OSError):
            b.restore(manual, *b.preview(manual)[1:])
        self.assertTrue(list(b.directory().glob("before-*.json")))
        self.assertEqual(store.read_doc()["n"], 2)
        self.assertEqual(self.main.read_bytes(), self.mirror.read_bytes())
        self.assertFalse(list(self.root.glob("memos.json.tmp-*")))

    def test_failed_backup_write_cleans_temporary_files(self):
        b = self.backup
        prior = b.manual()
        self.save(2)
        with patch("os.fsync", side_effect=OSError("disk full")), self.assertRaises(OSError):
            b.restore(prior, *b.preview(prior)[1:])
        self.assertEqual(list(b.directory().iterdir()), [prior])
        self.assertEqual(store.read_doc()["n"], 2)

    def test_independent_backup_after_data_move(self):
        b = self.backup
        b.configure(self.folder)
        independent = b.directory()
        other = self.root / "新路径"
        other.mkdir()
        self.location.move_to(other)
        self.save(3)
        self.location.load()
        b.load()
        self.assertEqual(b.directory(), independent)
        self.assertEqual(store.read_doc()["n"], 3)
        self.assertEqual(json.loads(self.main.read_bytes())["n"], 1)
        old = other / "memos.json.bak1"
        b.restore(old, *b.preview(old)[1:])
        self.assertEqual(store.read_doc()["n"], 1)
        self.assertIn(3, [json.loads(p.read_bytes())["n"] for p in independent.glob("before-*.json")])


class ConflictTests(unittest.TestCase):
    def setUp(self):
        from memocat import backup, location, conflicts
        self.backup, self.location, self.conflicts = backup, location, conflicts
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.main = self.root / "memos.json"
        self.copy = self.root / "memos (笔记本的冲突副本).json"
        self.remote = '{"items":[{"id":"b","title":"远程"}]}'.encode()
        for context in (patch.object(location, "DEFAULT", self.root),
                        patch.multiple(backup, custom=None, warning=""),
                        patch.multiple(store, DATA=str(self.main), LOG=str(self.root / "widget.log"),
                                       MIRROR_PATH=str(self.root / "memos_mirror.json"),
                                       custom_directory=False, location_error="")):
            context.start()
            self.addCleanup(context.stop)
        store.write_doc({"items": [{"id": "a", "title": "本机", "remindAt": 1000}]})
        self.original = self.main.read_bytes()

    def test_stale_document_after_refresh_and_mid_write(self):
        stale = store.read_doc()
        self.main.write_bytes(self.remote)
        store.read_doc()
        with self.assertRaises(store.Conflict):
            store.write_doc(stale)
        self.assertFalse(list(self.root.glob("*.bak*")))
        self.main.write_bytes(self.original)
        with self.conflicts.writer(self.root):
            with self.assertRaises(store.Conflict):
                store.write_doc(stale)
        self.assertEqual(self.main.read_bytes(), self.original)

        def change(path):
            if list(self.root.glob("memos.json.tmp-*")):
                self.main.write_bytes(self.remote)
        with patch.object(self.conflicts, "check", side_effect=change):
            with self.assertRaises(store.Conflict):
                store.write_doc(stale)
        self.assertEqual(self.main.read_bytes(), self.remote)
        self.assertFalse(list(self.root.glob("memos.json.tmp-*")))

    def test_copy_names_and_non_conflicts(self):
        for name in ("memos.json.bak1", "memos_mirror (conflicted copy).json",
                     "memos.json.tmp", "memos-2026-10-23.json", "notes (1).json"):
            (self.root / name).touch()
        self.assertFalse(self.conflicts.copies(self.root))
        names = ["memos (1).json", "memos (Mac's conflicted copy 2026-02-01).json",
                 "memos.sync-conflict-20261231-012000-ABCD.json", "memos-DESKTOP-123.json",
                 self.copy.name]
        for name in names:
            (self.root / name).touch()
        self.assertCountEqual([p.name for p in self.conflicts.copies(self.root)], names)

    def test_conflict_blocks_mutations_until_archived(self):
        manual = self.backup.manual()
        self.copy.write_bytes(self.remote)
        folder = self.root / "next"
        folder.mkdir()
        for operation in (lambda: store.set_done("a", True), lambda: store.due_reminders(2000),
                          lambda: self.location.move_to(folder),
                          lambda: self.backup.restore(manual, *self.backup.preview(manual)[1:])):
            with self.assertRaises(store.Conflict):
                operation()
        self.assertEqual(self.main.read_bytes(), self.original)
        self.assertEqual(self.copy.read_bytes(), self.remote)
        archived = self.backup.resolve(self.copy, self.remote, self.original, False)
        self.assertEqual(archived.read_bytes(), self.remote)
        self.assertIn(archived, [p for _, p in self.backup.history()])
        self.assertEqual(store.due_reminders(2000)[0]["id"], "a")

    def test_choose_copy_protects_original_and_checks_both_versions(self):
        self.copy.write_bytes(self.remote)
        for selected, main in ((b"changed", self.original), (self.remote, b"changed")):
            with self.assertRaises(store.DataError):
                self.backup.resolve(self.copy, selected, main, True)
        with patch.object(self.backup, "_snapshot", side_effect=OSError), self.assertRaises(OSError):
            self.backup.resolve(self.copy, self.remote, self.original, True)
        self.assertEqual(self.main.read_bytes(), self.original)
        self.assertEqual(self.copy.read_bytes(), self.remote)
        archive = self.backup.resolve(self.copy, self.remote, self.original, True)
        self.assertEqual(archive.read_bytes(), self.remote)
        self.assertEqual(store.read_doc()["items"][0]["id"], "b")
        self.assertIn(self.original, [p.read_bytes() for p in archive.parent.glob("before-*.json")])

    def test_two_devices_keep_separate_versions(self):
        shared = self.root / "云盘"
        shared.mkdir()
        self.location.move_to(shared)
        store.set_done("a", True)
        other = self.root / "computer2"
        other.mkdir()
        with patch.object(self.location, "DEFAULT", other):
            for i in range(8):
                store.write_doc({"items": [], "n": i})
        versions = list((shared / "MemoCat-Backups").glob("device-*.json"))
        self.assertEqual(len(versions), 6)
        self.assertEqual(sorted(json.loads(p.read_bytes()).get("n", -1) for p in versions),
                         [-1, 3, 4, 5, 6, 7])

    def test_connect_only_new_device_after_confirming_exact_data(self):
        folder = self.root / "云盘"
        folder.mkdir()
        main = folder / "memos.json"
        main.write_bytes(self.remote)
        self.assertIsNone(self.location.existing(folder))
        with self.assertRaises(store.DataError):
            self.location.connect(folder, self.remote)
        other = self.root / "新设备"
        other.mkdir()
        with patch.object(self.location, "DEFAULT", other):
            self.location.load()
            raw, count = self.location.existing(folder)
            self.assertEqual(count, 1)
            main.write_bytes(self.original)
            with self.assertRaises(store.DataError):
                self.location.connect(folder, raw)
            main.write_bytes(self.remote)
            self.location.connect(folder, raw)
            self.location.load()
            self.assertEqual(self.location.current(), folder)
            self.assertEqual(main.read_bytes(), self.remote)
            self.assertEqual(self.main.read_bytes(), self.original)
            self.assertEqual(store.read_doc()["items"][0]["title"], "远程")

    def test_multiple_conflicts_never_choose_an_arbitrary_winner(self):
        self.copy.write_bytes(self.remote)
        second = self.root / "memos (2).json"
        second.write_bytes(self.original)
        with self.assertRaises(store.DataError):
            self.backup.resolve(self.copy, self.remote, self.original, True)
        self.assertEqual(self.main.read_bytes(), self.original)
        self.backup.resolve(second, self.original, self.original, False)
        with self.assertRaises(store.Conflict):
            store.toggle_pin("a")
        self.backup.resolve(self.copy, self.remote, self.original, True)
        self.assertEqual(len(list(self.backup.directory().glob("conflict-*.json"))), 2)

    def test_interrupted_first_save_blocks_initialization(self):
        self.main.unlink()
        Path(store.MIRROR_PATH).unlink()
        pending = self.root / "memos.json.tmp-other.tmp"
        pending.write_bytes(self.original)
        with self.assertRaises(store.DataError):
            store.write_doc({"items": []})
        self.assertEqual(pending.read_bytes(), self.original)
        self.assertFalse(self.main.exists())
