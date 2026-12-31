# -*- coding: utf-8 -*-
"""启动看门狗（wscript 常驻）并验证拉猫。"""
import subprocess
import time
import os

WD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "watchdog_memocat.vbs")

def kill(names):
    for n in names:
        subprocess.run(["taskkill", "/F", "/IM", n], capture_output=True)

kill(["pythonw.exe", "猫咪备忘录.exe", "wscript.exe"])
time.sleep(1)

# 起看门狗（隐藏窗口）
subprocess.Popen(["wscript.exe", WD], close_fds=True)
print("看门狗已启动，等待它拉起猫（10 秒周期）...")
time.sleep(13)

r = subprocess.run(["tasklist", "/FO", "CSV"], capture_output=True)
txt = r.stdout.decode("gbk", errors="replace")
cats = [l for l in txt.splitlines() if "备忘" in l]
wds = [l for l in txt.splitlines() if "wscript" in l.lower()]
print("猫 exe: %d 只 | wscript 看门狗: %d 只" % (len(cats), len(wds)))
for c in cats:
    print(" ", c[:100])

# 二次验证：杀猫看门狗是否拉起（守护有效性测试）
print("\n--- 守护测试：杀猫，看门狗应在 10 秒内拉起 ---")
kill(["猫咪备忘录.exe"])
time.sleep(14)
r = subprocess.run(["tasklist", "/FO", "CSV"], capture_output=True)
txt = r.stdout.decode("gbk", errors="replace")
cats = [l for l in txt.splitlines() if "备忘" in l]
print("杀猫 14 秒后猫 exe:", len(cats), "只", "→ 看门狗拉起成功" if cats else "→ 看门狗未拉起（异常）")
