# -*- coding: utf-8 -*-
"""装新看门狗：wscript 常驻循环，猫不在就拉起新 exe；含看门狗自身单实例。"""
import os

BASE = r"D:\workbuddy产出成果\MemoCat-main\scripts"
WD = os.path.join(BASE, "watchdog_memocat.vbs")
STARTUP = (r"C:\Users\admincvft\AppData\Roaming\Microsoft\Windows"
           r"\Start Menu\Programs\Startup" + "\\突发备忘录小猫.vbs")
APP = r"C:\Users\admincvft\AppData\Local\MemoCat\猫咪备忘录.exe"

wd_txt = (
    "' MemoCat watchdog —— 每 10 秒检测，猫不在则拉起（守护新版 exe）\n"
    "Option Explicit\n"
    "Dim ws, wmi, app, procs, catOn, wdOn\n"
    'Set ws  = CreateObject("WScript.Shell")\n'
    'Set wmi = GetObject("winmgmts:\\\\.\\root\\cimv2")\n'
    'app = "' + APP + '"\n'
    "' 看门狗自身单实例\n"
    "wdOn = False\n"
    'For Each procs In wmi.InstancesOf("Win32_Process")\n'
    '    If InStr(LCase(procs.CommandLine), "watchdog_memocat") > 0 And InStr(LCase(procs.CommandLine), "wscript") > 0 Then\n'
    "        wdOn = True\n"
    "    End If\n"
    "Next\n"
    "If wdOn Then WScript.Quit\n"
    "Do While True\n"
    "    catOn = False\n"
    '    For Each procs In wmi.InstancesOf("Win32_Process")\n'
    '        If InStr(LCase(procs.CommandLine), "memocat") > 0 And InStr(procs.CommandLine, "猫咪备忘录.exe") > 0 Then\n'
    "            catOn = True\n"
    "        End If\n"
    "    Next\n"
    "    If Not catOn Then\n"
    '        ws.Run """" & app & """", 1, False\n'
    "    End If\n"
    "    WScript.Sleep 10000\n"
    "Loop"
)

startup_txt = (
    "' memo cat autostart —— 先起看门狗，看门狗负责拉起并守护新版小猫\n"
    'Set ws = CreateObject("WScript.Shell")\n'
    'ws.Run "wscript.exe \\"' + WD + '\\"", 0, False'
)

with open(WD, "w", encoding="utf-16") as fh:
    fh.write(wd_txt)
with open(STARTUP, "w", encoding="utf-16") as fh:
    fh.write(startup_txt)
print("看门狗已装:", WD)
print("开机自启已更新:", STARTUP)
