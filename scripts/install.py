# -*- coding: utf-8 -*-
"""桌面猫一键安装/升级脚本。

- 安装目录: %LOCALAPPDATA%\\MemoCat
- 复制 exe + index.html；memos.json 只在目标不存在时复制（升级不动数据）
- 创建桌面快捷方式 + 开机自启（shell:startup）
- 重复运行即为升级（覆盖 exe，保留数据）

用法: python scripts/install.py
"""
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "MemoCat")
EXE_NAME = "猫咪备忘录.exe"


def create_shortcut(lnk_path, target, workdir, desc):
    import win32com.client
    ws = win32com.client.Dispatch("WScript.Shell")
    sc = ws.CreateShortCut(lnk_path)
    sc.TargetPath = target
    sc.WorkingDirectory = workdir
    sc.Description = desc
    sc.IconLocation = target
    sc.save()


def main():
    exe_src = os.path.join(ROOT, "dist", EXE_NAME)
    if not os.path.exists(exe_src):
        sys.exit("找不到 %s，请先运行 scripts/build_exe.py 打包" % exe_src)

    os.makedirs(APP, exist_ok=True)

    # 1. 程序与页面（升级时覆盖）
    shutil.copy2(exe_src, os.path.join(APP, EXE_NAME))
    shutil.copy2(os.path.join(ROOT, "assets", "web", "index.html"), os.path.join(APP, "index.html"))

    # 2. 用户数据：只在首次安装迁移，升级绝不覆盖
    dst_data = os.path.join(APP, "memos.json")
    src_data = os.path.join(ROOT, "memos.json")
    if not os.path.exists(dst_data) and os.path.exists(src_data):
        shutil.copy2(src_data, dst_data)
        print("数据已迁移:", dst_data)

    # 3. 快捷方式：桌面 + 开机自启
    exe_dst = os.path.join(APP, EXE_NAME)
    desktop = os.path.join(os.path.expanduser("~"), "Desktop")
    if not os.path.isdir(desktop):        # OneDrive 重定向的桌面
        desktop = os.path.join(os.environ.get("USERPROFILE", "~"), "Desktop")
    create_shortcut(os.path.join(desktop, "猫咪备忘录.lnk"),
                    exe_dst, APP, "桌面猫备忘录")
    startup = os.path.join(os.environ.get("APPDATA", "~"),
                           "Microsoft", "Windows", "Start Menu", "Programs", "Startup")
    os.makedirs(startup, exist_ok=True)
    create_shortcut(os.path.join(startup, "猫咪备忘录.lnk"),
                    exe_dst, APP, "桌面猫备忘录 - 开机自启")

    # 4. 启动
    os.startfile(exe_dst)
    print("安装完成 ->", APP)
    print("桌面快捷方式 + 开机自启已创建，猫已在桌上。")


if __name__ == "__main__":
    main()
