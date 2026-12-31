from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

from scripts.make_release_zip import build_release


class ReleaseTests(unittest.TestCase):
    def test_zip_includes_animation_sources_but_no_personal_data(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            sources = ["widget.py", "assets/使用说明.txt", "assets/web/index.html",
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
