# -*- coding: utf-8 -*-
"""备忘录读写。memos.json 与程序分开，升级覆盖程序时不动数据。"""
import json
import os
import time

from .config import DATA, LOG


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
    os.replace(tmp, DATA)
