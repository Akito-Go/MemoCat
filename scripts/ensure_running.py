# -*- coding: utf-8 -*-
"""检查当前猫/看门狗状态，必要时拉起猫exe。"""
import subprocess
import time
import os
import sys

APP = os.path.expandvars(r"%LOCALAPPDATA%\MemoCat")
EXE = os.path.join(APP, "猫咪备忘录.exe")
WD = r"D:\workbuddy产出成果\MemoCat-main\scripts\watchdog_memocat.vbs"

r = subprocess.run(["tasklist", "/FO", "CSV"], capture_output=True)
txt = r.stdout.decode("gbk", errors="replace")
cats = [l for l in txt.splitlines() if "备忘" in l]
ws = [l for l in txt.splitlines() if "wscript" in l.lower()]
print("当前猫进程:", len(cats), "| wscript:", len(ws))

if not cats:
    subprocess.Popen([EXE], close_fds=True)
    print("已拉起猫:", EXE)
    time.sleep(2)
    r = subprocess.run(["tasklist", "/FO", "CSV"], capture_output=True)
    txt = r.stdout.decode("gbk", errors="replace")
    cats = [l for l in txt.splitlines() if "备忘" in l]
    print("拉起后猫进程:", len(cats))
    for c in cats:
        print(" ", c)

if not ws:
    subprocess.Popen(["wscript.exe", WD], close_fds=True)
    print("已拉起看门狗")
    time.sleep(2)
    r = subprocess.run(["tasklist", "/FO", "CSV"], capture_output=True)
    txt = r.stdout.decode("gbk", errors="replace")
    ws = [l for l in txt.splitlines() if "wscript" in l.lower()]
    print("拉起后 wscript:", len(ws))
