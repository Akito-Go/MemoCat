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

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
PY = sys.executable
APP_NAME = "猫咪备忘录"


def make_icns():
    """从 app.ico 最大一帧做方形 icns。失败则返回空，打包仍继续。"""
    from PIL import Image

    im = Image.open(os.path.join(ROOT, "assets", "app.ico"))
    best = None
    i = 0
    try:
        while True:
            im.seek(i)
            frame = im.convert("RGBA")
            if best is None or frame.size[0] * frame.size[1] > best.size[0] * best.size[1]:
                best = frame
            i += 1
    except EOFError:
        pass
    side = max(best.size)
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    canvas.paste(best, ((side - best.width) // 2, (side - best.height) // 2), best)

    iconset = os.path.join(ROOT, "build", "AppIcon.iconset")
    if os.path.isdir(iconset):
        shutil.rmtree(iconset)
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
        canvas.resize((size, size), Image.Resampling.NEAREST).save(os.path.join(iconset, name))
    icns = os.path.join(ROOT, "build", "AppIcon.icns")
    r = subprocess.run(["iconutil", "-c", "icns", iconset, "-o", icns])
    if r.returncode != 0 or not os.path.exists(icns):
        print("图标生成失败，继续打包（无自定义图标）")
        return ""
    print("图标:", icns)
    return icns


def build_app(icns):
    app_dist = os.path.join(ROOT, "build", "mac-app")
    if os.path.isdir(app_dist):
        shutil.rmtree(app_dist)
    html = os.path.join(ROOT, "assets", "web", "index.html")
    cmd = [
        PY, "-m", "PyInstaller",
        "--windowed", "--noconfirm", "--clean",
        "--name", APP_NAME,
        "--osx-bundle-identifier", "com.memocat.desktop",
        "--distpath", app_dist,
        "--workpath", os.path.join(ROOT, "build", "mac-work"),
        "--specpath", os.path.join(ROOT, "build"),
        "--paths", SRC,
        "--add-data", html + os.pathsep + ".",
        "--add-data", os.path.join(SRC, "memocat", "assets") + os.pathsep + "memocat/assets",
        "--hidden-import", "PyQt5.QtNetwork",
        "--exclude-module", "memocat.art.animations",  # 桌面版只使用猫头和静态图标
        os.path.join(ROOT, "widget.py"),
    ]
    if icns:
        cmd[5:5] = ["--icon", icns]
    print(">>", " ".join(cmd))
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode != 0:
        sys.exit("打包失败")
    app = os.path.join(app_dist, APP_NAME + ".app")
    assert os.path.isdir(app), app
    return app


def make_dmg(app):
    stage = os.path.join(ROOT, "build", "dmg-stage")
    if os.path.isdir(stage):
        shutil.rmtree(stage)
    os.makedirs(stage)
    staged_app = os.path.join(stage, APP_NAME + ".app")
    shutil.copytree(app, staged_app, symlinks=True)
    applications = os.path.join(stage, "Applications")
    if os.path.lexists(applications):
        os.remove(applications)
    os.symlink("/Applications", applications)

    os.makedirs(os.path.join(ROOT, "dist"), exist_ok=True)
    dmg = os.path.join(ROOT, "dist", APP_NAME + ".dmg")
    pending = os.path.join(ROOT, "build", APP_NAME + ".dmg")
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
    os.replace(pending, dmg)
    print("打包完成:", dmg, "%.1f MB" % (os.path.getsize(dmg) / 1048576))
    return dmg


if __name__ == "__main__":
    if sys.platform != "darwin":
        sys.exit("这个脚本只在 macOS 上生成 DMG")
    make_dmg(build_app(make_icns()))
