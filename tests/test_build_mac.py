"""用临时构建产物检查发布顺序和清理范围，不需要 macOS 工具。"""
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts import build_mac


class MacBuildTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.build = self.root / "build"
        self.dmg = self.root / "dist" / (build_mac.APP_NAME + ".dmg")
        self.dmg.parent.mkdir()
        self.dmg.write_bytes(b"old")
        self.fail_at = None
        self.steps = []
        for context in (patch.object(build_mac, "ROOT", str(self.root)),
                        patch.object(build_mac, "make_icns", return_value="icon.icns"),
                        patch.object(build_mac.subprocess, "run", side_effect=self.run_tool)):
            context.start()
            self.addCleanup(context.stop)

    def run_tool(self, cmd, **kwargs):
        self.assertEqual(self.dmg.read_bytes(), b"old")
        step = "PyInstaller" if "PyInstaller" in cmd else cmd[1]
        self.steps.append(step)
        code = int(self.fail_at == step)
        if code and kwargs.get("check"):
            raise subprocess.CalledProcessError(code, cmd)
        if not code and step == "PyInstaller":
            (Path(cmd[cmd.index("--distpath") + 1]) / (build_mac.APP_NAME + ".app")).mkdir(parents=True)
        if step == "create":
            Path(cmd[-1]).write_bytes(b"new")
        return subprocess.CompletedProcess(cmd, code)

    def test_success_removes_empty_build(self):
        build_mac.main()
        self.assertEqual(self.steps, ["PyInstaller", "--verify", "create", "verify"])
        self.assertEqual(self.dmg.read_bytes(), b"new")
        self.assertFalse(self.build.exists())

    def test_failures_preserved_even_after_later_success(self):
        other = self.build / "windows-check" / "test.exe"
        other.parent.mkdir(parents=True)
        other.write_bytes(b"keep")
        for count, step in enumerate(("PyInstaller", "--verify", "create", "verify"), 1):
            with self.subTest(step=step):
                self.fail_at = step
                with self.assertRaises((SystemExit, subprocess.CalledProcessError)):
                    build_mac.main()
                self.assertEqual(self.dmg.read_bytes(), b"old")
                self.assertEqual(len(list(self.build.glob("mac-*"))), count)
        before = set(self.build.rglob("*"))
        self.fail_at = None
        build_mac.main()
        self.assertEqual(set(self.build.rglob("*")), before)
        self.assertEqual(other.read_bytes(), b"keep")
