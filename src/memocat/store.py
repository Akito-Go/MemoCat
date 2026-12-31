# -*- coding: utf-8 -*-
"""备忘录读写。memos.json 与程序分开，升级覆盖程序时不动数据。"""
import json
import os
import shutil
import time

from .config import DATA, LOG

MIRROR_PATH = os.path.join(os.path.dirname(DATA), "memos_mirror.json")
if os.name == "nt":
    MIRROR_PATH = r"D:\workbuddy产出成果\MemoCat-main\memos_mirror.json"


def log(msg):
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(time.strftime("[%Y-%m-%d %H:%M:%S] ") + str(msg) + "\n")
    except Exception:
        pass


def read_doc():
    try:
        with open(DATA, "r", encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, dict):
            d.setdefault("items", [])
            if not isinstance(d.get("cats"), list) or not d["cats"]:
                d["cats"] = ["工作", "财务记账", "生活", "小说创作", "其他"]
            return d
    except Exception:
        pass
    return {"items": [], "cats": ["工作", "财务记账", "生活", "小说创作", "其他"]}

def write_doc(d):
    tmp = DATA + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    # 替换成功前保留主文件，另存最近 5 份快照。
    try:
        if os.path.isfile(DATA) and os.path.getsize(DATA) > 0:
            for i in range(5, 1, -1):
                previous = "%s.bak%d" % (DATA, i - 1)
                if os.path.exists(previous):
                    os.replace(previous, "%s.bak%d" % (DATA, i))
            shutil.copyfile(DATA, DATA + ".bak1")
    except OSError:
        log("backup rotate failed")
    os.replace(tmp, DATA)
    # Windows 沿用原跨盘镜像，其他平台与主文件放在同一目录。
    try:
        mirror = MIRROR_PATH
        with open(mirror, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
    except Exception:
        log("mirror write failed")
