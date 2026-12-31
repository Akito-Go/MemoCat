# -*- coding: utf-8 -*-
"""删除注册表 Run 里的旧 MemoCat 自启项（指向 E 盘旧 widget.py 的残留）。"""
import winreg
import subprocess
import time

KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
hive = winreg.HKEY_CURRENT_USER

# 1. 确认并删除
key = winreg.OpenKey(hive, KEY, 0, winreg.KEY_SET_VALUE)
try:
    val, typ = winreg.QueryValueEx(key, "MemoCat")
    print("删除前:", val)
except OSError:
    print("MemoCat 项不存在（已清）")
    val = None
if val:
    winreg.DeleteValue(key, "MemoCat")
    print("已删除注册表 Run 里的旧 MemoCat 项")
key.Close()

# 2. 复查
key = winreg.OpenKey(hive, KEY, 0, winreg.KEY_READ)
names = []
i = 0
while True:
    try:
        names.append(winreg.EnumValue(key, i)[0])
        i += 1
    except OSError:
        break
key.Close()
assert "MemoCat" not in names, "删除失败"
print("复查通过，当前 Run 键:", names)

# 3. 杀掉当前在跑的旧猫（pythonw）并启动新 exe
subprocess.run(["taskkill", "/F", "/IM", "pythonw.exe"], capture_output=True)
subprocess.run(["taskkill", "/F", "/IM", "猫咪备忘录.exe"], capture_output=True)
time.sleep(1)
NEW = r"C:\Users\admincvft\AppData\Local\MemoCat\猫咪备忘录.exe"
subprocess.Popen([NEW], close_fds=True)
time.sleep(3)
r = subprocess.run(["tasklist", "/FO", "CSV"], capture_output=True)
txt = r.stdout.decode("gbk", errors="replace")
cats = [l for l in txt.splitlines() if "备忘" in l]
pws = [l for l in txt.splitlines() if "pythonw" in l.lower()]
print("新 exe 猫进程:", len(cats), "只 | pythonw 残留:", len(pws))
for c in cats:
    print(" ", c)
