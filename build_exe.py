# -*- coding: utf-8 -*-
"""把桌面猫打包成独立 exe。

产物：dist/猫咪备忘录.exe（单文件、无控制台、猫图标）
数据与程序分离：memos.json / index.html / widget.log 运行时都在 exe 旁边，
打包时不打进 exe（升级 exe 不动用户数据）。

用法：python build_exe.py
"""
import os
import subprocess
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable

# ---------- 1. 用 sit 帧生成猫图标 ----------
def make_ico():
    from PIL import Image
    sys.path.insert(0, BASE)
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    import widget
    PAL = {k: (v.red(), v.green(), v.blue()) for k, v in widget.PALETTE.items()}
    S = 8                                   # 每格 8px，画布 400x424
    im = Image.new("RGBA", (widget.CW * S, widget.CH * S), (0, 0, 0, 0))
    px = im.load()
    for y, line in enumerate(widget.FRAME_SIT):
        for x, ch in enumerate(line):
            if ch in PAL:
                c = PAL[ch] + (255,)
                for dy in range(S):
                    for dx in range(S):
                        px[x * S + dx, y * S + dy] = c
    # 裁掉四周透明边，图标更饱满
    bbox = im.getbbox()
    im = im.crop(bbox)
    ico_path = os.path.join(BASE, "app.ico")
    im.save(ico_path, sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print("图标:", ico_path)
    return ico_path

# ---------- 2. PyInstaller 打包 ----------
def build(ico_path):
    name = "猫咪备忘录"
    cmd = [
        PY, "-m", "PyInstaller",
        "--onefile", "--windowed", "--clean", "--noconfirm",
        "--name", name,
        "--icon", ico_path,
        "--distpath", os.path.join(BASE, "dist"),
        "--workpath", os.path.join(BASE, "build"),
        "--specpath", os.path.join(BASE, "build"),
        "--hidden-import", "win32timezone",
        "--collect-submodules", "memocat",
        os.path.join(BASE, "widget.py"),
    ]
    print(">>", " ".join(cmd))
    r = subprocess.run(cmd, cwd=BASE)
    if r.returncode != 0:
        sys.exit("打包失败")
    exe = os.path.join(BASE, "dist", name + ".exe")
    assert os.path.exists(exe), exe
    print("打包完成:", exe, "%.1f MB" % (os.path.getsize(exe) / 1048576))

if __name__ == "__main__":
    build(make_ico())
