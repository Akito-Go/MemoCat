# -*- coding: utf-8 -*-
"""排查桌面猫入口：快捷方式目标、开机自启、exe 位置、运行中进程。"""
import os
import glob

desktop = os.path.join(os.environ["USERPROFILE"], "Desktop")
print("=== 桌面文件 ===")
for f in os.listdir(desktop):
    print(" ", f)

print("=== 快捷方式目标 ===")
import win32com.client
shell = win32com.client.Dispatch("WScript.Shell")
for f in glob.glob(desktop + "/*.lnk"):
    sc = shell.CreateShortCut(f)
    print(" ", os.path.basename(f), "->", sc.Targetpath, "| 参数:", sc.Arguments)

startup = os.path.join(os.environ["APPDATA"],
                       r"Microsoft\Windows\Start Menu\Programs\Startup")
print("=== 开机自启 ===")
for f in os.listdir(startup):
    tgt = ""
    if f.endswith(".lnk"):
        sc = shell.CreateShortCut(os.path.join(startup, f))
        tgt = sc.Targetpath
    print(" ", f, "->", tgt)

print("=== 猫 exe 位置与大小 ===")
for pat in (r"C:\Users\admincvft\AppData\Local\MemoCat\*.exe",
            r"E:\workbuddy\2026-09-08-09-46-43\突发备忘录\dist\*.exe",
            r"D:\workbuddy产出成果\MemoCat-main\dist\*.exe"):
    for p in glob.glob(pat):
        print(" ", p, "%.1fMB" % (os.path.getsize(p) / 1048576))
