# -*- coding: utf-8 -*-
"""只查状态，不动任何进程。"""
import subprocess

r = subprocess.run(["tasklist", "/FO", "CSV"], capture_output=True)
txt = r.stdout.decode("gbk", errors="replace")
cats = [l for l in txt.splitlines() if "备忘" in l]
ws = [l for l in txt.splitlines() if "wscript" in l.lower()]
print("猫 exe 进程:", len(cats))
for c in cats:
    print(" ", c)
print("wscript:", len(ws))
