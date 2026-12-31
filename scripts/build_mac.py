# -*- coding: utf-8 -*-
"""把桌面猫打包成 macOS 磁盘映像。

产物：dist/猫咪备忘录.dmg（里面是 猫咪备忘录.app，可拖进「应用程序」）
备忘和日志在 ~/Library/Application Support/MemoCat，不放进 .app。

用法：python scripts/build_mac.py
"""
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
PY = sys.executable
APP_NAME = "猫咪备忘录"


def make_icns(work):
    """直接使用桌面猫的睁眼帧，避免旧图标和桌面形象不一致。"""
    from PyQt5.QtCore import Qt
    from PyQt5.QtGui import QImage, QPainter

    sys.path.insert(0, SRC)
    from memocat.head import head_image

    head = head_image()
    side = head.width()
    canvas = QImage(side, side, QImage.Format_ARGB32_Premultiplied)
    canvas.fill(Qt.transparent)
    painter = QPainter(canvas)
    painter.drawImage(0, (side - head.height()) // 2, head)
    painter.end()

    iconset = os.path.join(work, "AppIcon.iconset")
    os.makedirs(iconset)
    specs = [
        (16, "icon_16x16.png"),
        (32, "icon_16x16@2x.png"),
        (32, "icon_32x32.png"),
        (64, "icon_32x32@2x.png"),
        (128, "icon_128x128.png"),
        (256, "icon_128x128@2x.png"),
        (256, "icon_256x256.png"),
        (512, "icon_256x256@2x.png"),
        (512, "icon_512x512.png"),
        (1024, "icon_512x512@2x.png"),
    ]
    for size, name in specs:
        if not canvas.scaledToWidth(size, Qt.SmoothTransformation).save(os.path.join(iconset, name)):
            sys.exit(f"图标写入失败：{name}")
    icns = os.path.join(work, "AppIcon.icns")
    r = subprocess.run(["iconutil", "-c", "icns", iconset, "-o", icns])
    if r.returncode != 0 or not os.path.exists(icns):
        sys.exit("图标生成失败")
    print("图标:", icns)
    return icns


def build_app(work, icns):
    app_dist = os.path.join(work, "mac-app")
    html = os.path.join(ROOT, "assets", "web", "index.html")
    cmd = [
        PY, "-m", "PyInstaller",
        "--windowed", "--noconfirm", "--clean",
        "--icon", icns, "--name", APP_NAME,
        "--osx-bundle-identifier", "com.memocat.desktop",
        "--distpath", app_dist,
        "--workpath", os.path.join(work, "mac-work"),
        "--specpath", work,
        "--paths", SRC,
        "--add-data", html + os.pathsep + ".",
        "--add-data", os.path.join(SRC, "memocat", "assets") + os.pathsep + "memocat/assets",
        "--hidden-import", "PyQt5.QtNetwork",
        "--exclude-module", "memocat.art.animations",  # 桌面版只使用猫头和静态图标
        os.path.join(ROOT, "widget.py"),
    ]
    print(">>", " ".join(cmd))
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode != 0:
        sys.exit("打包失败")
    app = os.path.join(app_dist, APP_NAME + ".app")
    if not os.path.isdir(app):
        sys.exit(f"未生成应用：{app}")
    return app


def make_dmg(work, app):
    stage = os.path.join(work, "dmg-stage")
    os.makedirs(stage)
    staged_app = os.path.join(stage, APP_NAME + ".app")
    shutil.copytree(app, staged_app, symlinks=True)
    subprocess.run(["codesign", "--verify", "--deep", "--strict", staged_app], check=True)
    applications = os.path.join(stage, "Applications")
    os.symlink("/Applications", applications)

    os.makedirs(os.path.join(ROOT, "dist"), exist_ok=True)
    dmg = os.path.join(ROOT, "dist", APP_NAME + ".dmg")
    pending = os.path.join(work, APP_NAME + ".dmg")
    cmd = [
        "hdiutil", "create",
        "-volname", APP_NAME,
        "-srcfolder", stage,
        "-ov", "-format", "UDZO",
        pending,
    ]
    print(">>", " ".join(cmd))
    r = subprocess.run(cmd)
    if r.returncode != 0:
        sys.exit("DMG 生成失败")
    subprocess.run(["hdiutil", "verify", pending], check=True)
    os.replace(pending, dmg)
    return dmg


def main():
    # 独立目录防止清理到旧失败现场、并行构建或 Windows 试打包产物。
    build = os.path.join(ROOT, "build")
    os.makedirs(build, exist_ok=True)
    work = tempfile.mkdtemp(prefix="mac-", dir=build)
    print("本次构建目录（失败时保留）:", work, flush=True)
    app = build_app(work, make_icns(work))
    dmg = make_dmg(work, app)
    try:
        shutil.rmtree(work)
    except OSError as exc:
        print(f"安装包已生成，中间文件清理未完成：{exc}", file=sys.stderr)
    else:
        try:
            os.rmdir(build)  # 仅空目录可删除
        except OSError:
            pass
    print("打包完成:", dmg, "%.1f MB" % (os.path.getsize(dmg) / 1048576))


if __name__ == "__main__":
    if sys.platform != "darwin":
        sys.exit("这个脚本只在 macOS 上生成 DMG")
    main()
