"""在构建容器内用 Windows Python 回归关键路径，不依赖宿主机的 Qt。"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "src")]

from test_app import DesktopTests
import test_store
import test_timing


def main():
    # Wine 容器没有窗口管理器。仅在这个入口允许模拟窗口激活。
    DesktopTests.wine = True
    loader = unittest.defaultTestLoader
    suite = unittest.TestSuite([loader.loadTestsFromModule(test_store),
                                loader.loadTestsFromModule(test_timing)])
    for name in ("sync_conflict_dialog", "remote_edit_during_delete_or_edit",
                 "backup_dialog", "storage_settings", "window_shortcuts", "new_save_shortcuts", "unsaved_close_shortcuts",
                 "delete_dialog_requires_explicit_confirmation", "editor_filter_and_icon_actions",
                 "head_note_completion_and_deletion", "panel_completion_syncs_editor_badge_and_reminders",
                 "stale_panel_completion_never_reverses_newer_state", "panel_failed_save_leaves_state_unchanged"):
        suite.addTest(DesktopTests("test_" + name))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful() or result.skipped:
        sys.exit("[失败] Windows 回归存在失败或未执行的必要用例")
    (ROOT / "checks.passed").touch()
    print(f"[通过] Windows Python 回归 {result.testsRun} 项", flush=True)


if __name__ == "__main__":
    main()
