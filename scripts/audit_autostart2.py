# -*- coding: utf-8 -*-
"""注册表 Run 键 + 计划任务 + 进程排查（winreg 版，绕开 reg.exe）。"""
import subprocess

print("=== 注册表 Run 键 ===")
import winreg
for hive_name, hive in (("HKCU", winreg.HKEY_CURRENT_USER),
                        ("HKLM", winreg.HKEY_LOCAL_MACHINE)):
    try:
        key = winreg.OpenKey(hive, r"Software\Microsoft\Windows\CurrentVersion\Run")
        i = 0
        while True:
            try:
                name, val, _ = winreg.EnumValue(key, i)
                print(" [%s] %s = %s" % (hive_name, name, val))
                i += 1
            except OSError:
                break
    except OSError as e:
        print(" [%s] 读取失败: %s" % (hive_name, e))

print("\n=== 计划任务中的猫 ===")
r = subprocess.run(["schtasks", "/query", "/FO", "CSV"], capture_output=True)
txt = r.stdout.decode("gbk", errors="replace")
hits = 0
for ln in txt.splitlines():
    low = ln.lower()
    if ("猫" in ln or "备忘" in ln or "memocat" in low
            or "widget" in low or "watchdog" in low or "vbs" in low):
        print(" ", ln[:180])
        hits += 1
if not hits:
    print(" (无猫相关计划任务)")

print("\n=== 当前猫进程 ===")
r = subprocess.run(["tasklist", "/FO", "CSV"], capture_output=True)
txt = r.stdout.decode("gbk", errors="replace")
found = False
for ln in txt.splitlines():
    if ("备忘" in ln or "pythonw" in ln.lower() or "wscript" in ln.lower()):
        print(" ", ln)
        found = True
if not found:
    print(" (当前无猫进程)")
