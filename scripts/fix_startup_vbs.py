# -*- coding: utf-8 -*-
"""修复 Startup vbs 语法错误（上版 Python 转义 \\\" 写进 vbs 变成非法语法）。
新版：单行直接启动 exe（用户已加白火绒，无需看门狗嵌套）。"""
import os

STARTUP = (r"C:\Users\admincvft\AppData\Roaming\Microsoft\Windows"
           r"\Start Menu\Programs\Startup" + "\\突发备忘录小猫.vbs")
APP = r"C:\Users\admincvft\AppData\Local\MemoCat\猫咪备忘录.exe"

# VBS 字符串内的引号用两个连续引号 "" 转义
txt = (
    "' memo cat autostart —— 开机启动新版小猫（MemoCat）\n"
    'Set ws = CreateObject("WScript.Shell")\n'
    'ws.Run ""' + APP + '"", 1, False'
)
# 修正：上面 ""APP"" 拼接会丢内层引号，直接显式构造
txt = (
    "' memo cat autostart —— 开机启动新版小猫（MemoCat）\n"
    'Set ws = CreateObject("WScript.Shell")\n'
    'ws.Run "' + '""' + APP + '""' + '", 1, False'
)

with open(STARTUP, "w", encoding="utf-16") as fh:
    fh.write(txt)
print("Startup vbs 已重写（语法修正版）")
print("--- 内容预览 ---")
print(txt)

# 验证：重新读出，确认行 3 是合法的 ws.Run 语句
raw = open(STARTUP, "rb").read()
back = raw.decode("utf-16")
lines = back.split("\n")
assert 'ws.Run "' in lines[2] and '\\"' not in back, "仍有非法转义"
print("验证通过：无非法转义，行 3 =", lines[2][:80])
