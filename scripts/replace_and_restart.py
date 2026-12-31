# -*- coding: utf-8 -*-
"""静止猫头更新：杀看门狗+猫 -> 安装新exe -> 重启 -> 验证。"""
import subprocess
import time
import shutil
import os

def kill(names):
    for n in names:
        subprocess.run(["taskkill", "/F", "/IM", n], capture_output=True)

APP = os.path.expandvars(r"%LOCALAPPDATA%\MemoCat")
EXE = os.path.join(APP, "猫咪备忘录.exe")
SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "dist", "猫咪备忘录.exe")

# 杀看门狗 + 猫，两轮防复活
kill(["wscript.exe", "猫咪备忘录.exe", "pythonw.exe"])
time.sleep(1.5)
kill(["wscript.exe", "猫咪备忘录.exe", "pythonw.exe"])
time.sleep(2)

# 安装：复制新 exe（memos.json 等数据文件一律不动）
shutil.copy2(SRC, EXE)
print("已安装新 exe:", EXE, os.path.getsize(EXE), "bytes")

# 重启猫（不动看门狗，保持原有自启体系）
subprocess.Popen([EXE], close_fds=True)
time.sleep(3)

r = subprocess.run(["tasklist", "/FO", "CSV"], capture_output=True)
txt = r.stdout.decode("gbk", errors="replace")
cats = [l for l in txt.splitlines() if "备忘" in l]
print("猫 exe 进程:", len(cats), "只")
for c in cats:
    print(" ", c)
