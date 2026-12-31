# -*- coding: utf-8 -*-
"""把桌面猫打包成独立 exe。

产物：dist/猫咪备忘录.exe（单文件、无控制台、猫图标）
数据与程序分离：memos.json / index.html / widget.log 运行时都在 exe 旁边，
打包时不打进 exe（升级 exe 不动用户数据）。

用法：python scripts/build_exe.py
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
PY = sys.executable

# ---------- 1. 用新猫头贴图生成图标 ----------
def make_ico():
    from PIL import Image
    from PyQt5.QtGui import QImage
    sys.path.insert(0, SRC)
    from memocat.head import head_image

    # 与桌面猫和 Mac 应用图标使用同一帧，不覆盖仓库里的历史素材。
    frame = head_image().convertToFormat(QImage.Format_RGBA8888)
    im = Image.frombytes("RGBA", (frame.width(), frame.height()),
                         frame.constBits().asstring(frame.sizeInBytes()))
    os.makedirs(os.path.join(ROOT, "build"), exist_ok=True)
    ico_path = os.path.join(ROOT, "build", "app.ico")
    im.save(ico_path, sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print("图标:", ico_path)
    return ico_path

# ---------- 2. PyInstaller 打包 ----------
def build(ico_path, name="猫咪备忘录"):
    cmd = [
        PY, "-m", "PyInstaller",
        "--onefile", "--windowed", "--clean", "--noconfirm",
        "--name", name,
        "--icon", ico_path,
        "--distpath", os.path.join(ROOT, "dist"),
        "--workpath", os.path.join(ROOT, "build"),
        "--specpath", os.path.join(ROOT, "build"),
        "--paths", SRC,
        "--add-data", os.path.join(SRC, "memocat", "assets") + ";memocat/assets",
        "--hidden-import", "win32timezone",
        "--exclude-module", "memocat.art.animations",  # 桌面版只使用猫头和静态图标
        os.path.join(ROOT, "widget.py"),
    ]
    print(">>", " ".join(cmd))
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode != 0:
        sys.exit("打包失败")
    exe = os.path.join(ROOT, "dist", name + ".exe")
    assert os.path.exists(exe), exe
    print("打包完成:", exe, "%.1f MB" % (os.path.getsize(exe) / 1048576))
    return exe


def verify_windows_exe(exe):
    from PyInstaller.archive.readers import CArchiveReader
    import pefile

    pe = pefile.PE(exe)
    if (pe.FILE_HEADER.Machine != 0x8664 or pe.OPTIONAL_HEADER.Subsystem != 2
            or pe.OPTIONAL_HEADER.CheckSum != pe.generate_checksum()
            or not any(item.id == 14 for item in pe.DIRECTORY_ENTRY_RESOURCE.entries)):
        sys.exit("Windows x64 GUI 程序、图标或校验和异常")
    archive = CArchiveReader(exe)
    files = {n.replace("\\", "/") for n in archive.toc}
    modules = archive.open_embedded_archive("PYZ.pyz").toc
    required = {"memocat.app", "memocat.store", "memocat.location", "memocat.backup", "memocat.conflicts", "memocat.head", "memocat.settings", "memocat.idle",
                "memocat.interaction", "memocat.panel", "memocat.editor", "memocat.timing",
                "memocat.reminders", "win32timezone"}
    if ("PyQt5/Qt5/plugins/platforms/qwindows.dll" not in files
            or not required <= modules.keys()
            or "memocat.art.animations" in modules):
        sys.exit("Windows 包内模块或 Qt 插件异常")


if __name__ == "__main__":
    if sys.platform != "win32":
        sys.exit("请在 Windows 上构建 exe")
    if sys.argv[1:] == ["--wine"]:
        # Wine 在部分区域设置下无法写入中文 spec，交付时由宿主机恢复中文名。
        exe = build(make_ico(), "MemoCat")
        verify_windows_exe(exe)
    else:
        build(make_ico())
