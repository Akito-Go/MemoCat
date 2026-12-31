# -*- coding: utf-8 -*-
"""彻底清猫：杀看门狗+旧源码猫 -> 启动新 exe -> 验证。"""
import subprocess
import time

def kill(names):
    for n in names:
        subprocess.run(["taskkill", "/F", "/IM", n],
                       capture_output=True)

kill(["pythonw.exe", "猫咪备忘录.exe"])
time.sleep(1)
# 再杀一轮（看门狗可能拉起新的）
kill(["pythonw.exe"])
time.sleep(1)

# 启动新 exe
NEW = r"C:\Users\admincvft\AppData\Local\MemoCat\猫咪备忘录.exe"
subprocess.Popen([NEW], close_fds=True)
time.sleep(3)

# 验证进程
r = subprocess.run(["tasklist", "/FO", "CSV"], capture_output=True)
txt = r.stdout.decode("gbk", errors="replace")
cats = [l for l in txt.splitlines() if "备忘" in l]
pws = [l for l in txt.splitlines() if "pythonw" in l]
print("猫 exe 进程:", len(cats), "只")
for c in cats:
    print(" ", c)
print("pythonw 残留:", len(pws), "只")
