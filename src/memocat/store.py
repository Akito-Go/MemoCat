# -*- coding: utf-8 -*-
"""备忘录读写。memos.json 与程序分开，升级覆盖程序时不动数据。"""
import json
import os
import shutil
import time

from .config import DATA, LOG, MIRROR_PATH


def find_item(doc, iid):
    return next((x for x in doc["items"] if x.get("id") == iid), None)


def pin_key(item):
    return (not item.get("pinned"), item.get("urgency", 3),
            str(item.get("remindAt") or "9"))


def toggle_pin(iid):
    doc = read_doc()
    item = find_item(doc, iid)
    if item is None:
        return False
    item["pinned"] = not item.get("pinned")
    write_doc(doc)
    return True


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
    # 镜像不可用时，已保存的主文件仍然有效。
    try:
        with open(MIRROR_PATH, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
    except Exception:
        log("mirror write failed")
