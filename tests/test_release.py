import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from scripts.make_release_zip import build_release
from scripts.build_windows import EXE, PROBE, main, publish, stage


class ReleaseTests(unittest.TestCase):
    def test_zip_includes_animation_sources_but_no_personal_data(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            sources = ["widget.py", "scripts/Dockerfile.windows", "scripts/build_windows.py",
                       "assets/使用说明.txt", "assets/web/index.html",
                       "src/memocat/__init__.py", "src/memocat/__main__.py",
                       "src/memocat/assets/head_calico.png", "src/memocat/art/animations.py",
                       "src/memocat/art/__init__.py", "src/memocat/art/yarn.py"]
            private = ["memos.json", "memos.json.bak1", "memos_mirror.json", ".env",
                       "src/memocat/memos.json", "widget.log", "dist/old.zip"]
            for name in sources + private + ["dist/猫咪备忘录.exe"]:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(name, encoding="utf-8")
            output = build_release(root)
            with ZipFile(output) as archive:
                self.assertIsNone(archive.testzip())
                self.assertCountEqual(archive.namelist(), ["猫咪备忘录.exe", "使用说明.txt"] +
                                      ["MemoCat-main/" + name for name in sources])
            original = output.read_bytes()
            (root / "dist/猫咪备忘录.exe").unlink()
            with self.assertRaises(FileNotFoundError):
                build_release(root)
            self.assertEqual(output.read_bytes(), original)

    def test_windows_build_stages_source_only(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            work = root / "work"
            inputs = ["widget.py", "scripts/build_exe.py", "src/memocat/head.py",
                      "src/memocat/art/front.py", "src/memocat/assets/head_calico.png",
                      "tests/windows_checks.py", "tests/test_app.py", "tests/test_store.py",
                      "tests/test_timing.py"]
            for name in inputs + ["memos.json", "widget.log", "src/memocat/memos.json",
                                  "dist/old.exe", "tests/private.py", "checks.passed", ".env", "build/old.spec"]:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"local")
            stage(root, work)
            self.assertCountEqual([f.relative_to(work).as_posix() for f in work.rglob("*")
                                   if f.is_file()], inputs)

    @patch("scripts.build_windows.shutil.which", return_value="docker")
    @patch("scripts.build_windows.prepare_image", return_value="test-image")
    @patch("scripts.build_windows.subprocess.run")
    def test_windows_tests_only_and_failed_checks_never_publish(self, run, image, which):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder)
            (output / EXE).write_bytes(b"old")
            args = ["build_windows.py", "--output", folder]
            ok = subprocess.CompletedProcess([], 0)
            run.side_effect = [ok, ok, ok, subprocess.CalledProcessError(124, "timeout")]
            with patch("sys.argv", args + ["--test-only"]):
                main()
            self.assertEqual(run.call_count, 2)
            command = run.call_args.args[0]
            self.assertIn("tests/windows_checks.py", command[-1])
            self.assertNotIn("build_exe.py", command[-1])
            with patch("sys.argv", args), self.assertRaisesRegex(SystemExit, "未发布"):
                main()
            self.assertEqual(run.call_count, 4)
            self.assertEqual((output / EXE).read_bytes(), b"old")

    def test_windows_publishes_only_exe_after_clean_startup(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            work = root / "work"
            output = root / "dist"
            output.mkdir()
            (work / "dist").mkdir(parents=True)
            (work / "dist/MemoCat.exe").write_bytes(b"new")
            original = json.dumps({"items": [PROBE]}).encode()
            saved = json.dumps({"items": [dict(PROBE, notified=True)]}).encode()
            checks = {"memos.json": saved, "memos_mirror.json": saved, "memos.json.bak1": original}
            for name, data in checks.items():
                (work / "dist" / name).write_bytes(data)
            (output / EXE).write_bytes(b"old")
            log = work / "dist/widget.log"
            ok = "cat shown\nstarted via PyQt5\n"
            for failure in ("cat shown", ok + "EXCEPT", "FATAL"):
                log.write_text(failure, encoding="utf-8")
                with self.assertRaises(RuntimeError):
                    publish(work, output)
                self.assertEqual((output / EXE).read_bytes(), b"old")
            log.write_text(ok, encoding="utf-8")
            for name, data in checks.items():
                with self.subTest(name=name):
                    path = work / "dist" / name
                    path.write_bytes(original if data == saved else saved)
                    with self.assertRaises(RuntimeError):
                        publish(work, output)
                    self.assertEqual((output / EXE).read_bytes(), b"old")
                    path.write_bytes(data)
            publish(work, output)
            self.assertEqual(list(output.iterdir()), [output / EXE])
            self.assertEqual((output / EXE).read_bytes(), b"new")
