# -*- coding: utf-8 -*-
"""改造旧 vbs 启动器：指向新 exe（%LOCALAPPDATA%\\MemoCat），保持 UTF-16LE。"""
desktop_vbs = r"C:\Users\admincvft\Desktop\备忘录小猫.vbs"
startup_vbs = (r"C:\Users\admincvft\AppData\Roaming\Microsoft\Windows"
               r"\Start Menu\Programs\Startup" + "\\突发备忘录小猫.vbs")
APP = r"C:\Users\admincvft\AppData\Local\MemoCat\猫咪备忘录.exe"

desktop_txt = (
    "' 备忘录小猫启动器 —— 双击即可启动新版小猫（MemoCat）\n"
    "' 可反复双击，已在运行则只提示、不会重复启动\n"
    "Option Explicit\n"
    "Dim ws, wmi, app, procs, catOn\n"
    'Set ws  = CreateObject("WScript.Shell")\n'
    'Set wmi = GetObject("winmgmts:\\\\.\\root\\cimv2")\n'
    'app = "' + APP + '"\n'
    "catOn = False\n"
    'For Each procs In wmi.InstancesOf("Win32_Process")\n'
    '    If InStr(procs.CommandLine, "MemoCat") > 0 And InStr(procs.CommandLine, "猫咪备忘录.exe") > 0 Then\n'
    "        catOn = True\n"
    "    End If\n"
    "Next\n"
    "If catOn Then\n"
    '    MsgBox "小猫已经在桌面上啦~", 64, "备忘录小猫"\n'
    "Else\n"
    '    ws.Run """" & app & """", 1, False\n'
    "End If"
)

startup_txt = (
    "' memo cat autostart on logon —— 启动新版小猫（MemoCat 安装版）\n"
    'Set ws = CreateObject("WScript.Shell")\n'
    'ws.Run """' + APP + '""", 1, False'
)

for p, txt in ((desktop_vbs, desktop_txt), (startup_vbs, startup_txt)):
    with open(p, "w", encoding="utf-16") as fh:   # utf-16 自动带 BOM
        fh.write(txt)
    print("改写:", p)
print("完成：两个入口现在都启动新 exe（%LOCALAPPDATA%\\MemoCat）")
