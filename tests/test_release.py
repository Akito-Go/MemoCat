from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

from scripts.make_release_zip import build_release
from scripts.build_windows import EXE, publish, stage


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
                      "src/memocat/art/front.py", "src/memocat/assets/head_calico.png"]
            for name in inputs + ["memos.json", "widget.log", "src/memocat/memos.json",
                                  "dist/old.exe", ".env", "build/old.spec"]:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"local")
            stage(root, work)
            self.assertCountEqual([f.relative_to(work).as_posix() for f in work.rglob("*")
                                   if f.is_file()], inputs)

    def test_windows_publishes_only_exe_after_clean_startup(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            work = root / "work"
            output = root / "dist"
            output.mkdir()
            (work / "dist").mkdir(parents=True)
            (work / "dist/MemoCat.exe").write_bytes(b"new")
            (work / "dist/memos.json").write_bytes(b"private")
            (output / EXE).write_bytes(b"old")
            log = work / "dist/widget.log"
            ok = "cat shown\nstarted via PyQt5\n"
            for failure in ("cat shown", ok + "EXCEPT", "FATAL"):
                log.write_text(failure, encoding="utf-8")
                with self.assertRaises(RuntimeError):
                    publish(work, output)
                self.assertEqual((output / EXE).read_bytes(), b"old")
            log.write_text(ok, encoding="utf-8")
            publish(work, output)
            self.assertEqual(list(output.iterdir()), [output / EXE])
            self.assertEqual((output / EXE).read_bytes(), b"new")
