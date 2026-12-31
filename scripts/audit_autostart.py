# -*- coding: utf-8 -*-
"""全面排查开机自启通道：vbs 内容 / 注册表 Run / 计划任务 / 当前进程。"""
import os
import subprocess
import win32com.client

print("=== 1. Startup 文件夹 ===")
startup = os.path.join(os.environ["APPDATA"],
                       r"Microsoft\Windows\Start Menu\Programs\Startup")
shell = win32com.client.Dispatch("WScript.Shell")
for f in os.listdir(startup):
    p = os.path.join(startup, f)
    tgt = ""
    if f.endswith(".lnk"):
        tgt = shell.CreateShortCut(p).Targetpath
    elif f.endswith(".vbs"):
        raw = open(p, "rb").read()
        try:
            tgt = raw.decode("utf-16")
        except Exception:
            tgt = raw.decode("gbk", errors="replace")
        tgt = tgt[:150].replace("\n", " | ")
    print(" [%s] %s\n    %s" % (f, "lnk" if f.endswith(".lnk") else "vbs", tgt))

print("\n=== 2. 注册表 Run 键（HKCU + HKLM）===")
for hive, path in (("HKCU", r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run"),
                   ("HKLM", r"HKLM\Software\Microsoft\Windows\CurrentVersion\Run")):
    r = subprocess.run(["reg", "query", path], capture_output=True)
    txt = r.stdout.decode("gbk", errors="replace")
    for ln in txt.splitlines():
        ln = ln.strip()
        if ln and not ln.startswith("HKEY") and "完成" not in ln:
            print(" [%s] %s" % (hive, ln))

print("\n=== 3. 计划任务中的猫 ===")
r = subprocess.run(["schtasks", "/query", "/FO", "CSV"], capture_output=True)
txt = r.stdout.decode("gbk", errors="replace")
for ln in txt.splitlines():
    if ("猫" in ln or "备忘" in ln or "memocat" in ln.lower()
            or "widget" in ln.lower() or "watchdog" in ln.lower()):
        print(" ", ln[:160])

print("\n=== 4. 当前猫进程 ===")
r = subprocess.run(["tasklist", "/FO", "CSV"], capture_output=True)
txt = r.stdout.decode("gbk", errors="replace")
found = False
for ln in txt.splitlines():
    if ("备忘" in ln or "pythonw" in ln.lower() or "wscript" in ln.lower()):
        print(" ", ln)
        found = True
if not found:
    print(" (无)")
