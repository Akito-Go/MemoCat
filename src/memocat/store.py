# -*- coding: utf-8 -*-
"""备忘录读写。memos.json 与程序分开，升级覆盖程序时不动数据。"""
from datetime import datetime
import json
import os
import shutil
import time
from threading import RLock

from .config import DATA, LOG, MIRROR_PATH


# 桌面和 HTTP 线程共享主文件、临时文件和备份序列。
lock = RLock()
custom_directory = False
location_error = ""


class DataError(OSError):
    """存档不可读或不可安全写入。"""


def reminder_ms(value):
    if value is None or value == "":
        return None
    if isinstance(value, str):
        value = value.strip()
        if value.isdecimal():
            return int(value)
        if value.endswith("Z"):
            value = value[:-1] + "+00:00"
        return round(datetime.fromisoformat(value).timestamp() * 1000)
    if type(value) not in (int, float):
        raise ValueError("无效的提醒时间")
    return int(value)


def normalize(doc):
    if not isinstance(doc, dict) or not isinstance(doc.get("items"), list):
        raise ValueError("缺少备忘列表")
    displayed = False
    for item in doc["items"]:
        if not isinstance(item, dict):
            raise ValueError("备忘格式异常")
        # 网页也会提交完成状态，统一移除已完成或重复的常驻标记。
        if item.get("onHead"):
            if displayed or item.get("done") or not item.get("id"):
                item.pop("onHead")
            else:
                displayed = True
        if "remindAt" in item:
            item["remindAt"] = reminder_ms(item["remindAt"])
            if item["remindAt"] is not None:
                try:
                    datetime.fromtimestamp(item["remindAt"] / 1000)
                except OSError as exc:
                    raise ValueError("提醒时间超出范围") from exc
        if "urgency" in item:
            item["urgency"] = int(item["urgency"])
            if not 0 <= item["urgency"] <= 3:
                raise ValueError("重要度超出范围")
    if "cats" in doc and not isinstance(doc["cats"], list):
        raise ValueError("分类格式异常")
    if not doc.get("cats"):
        doc["cats"] = ["工作", "财务记账", "生活", "小说创作", "其他"]
    return doc


def find_item(doc, iid):
    return next((x for x in doc["items"] if x.get("id") == iid), None)


def pin_key(item):
    return (not item.get("pinned"), item.get("urgency", 3),
            item["remindAt"] if item.get("remindAt") is not None else float("inf"))


def set_on_head(iid, enabled):
    with lock:
        doc = read_doc()
        item = find_item(doc, iid)
        if not item or item.get("done") or bool(item.get("onHead")) == enabled:
            return
        for row in doc["items"]:
            row.pop("onHead", None)
        if enabled:
            item["onHead"] = True
        write_doc(doc)


def same_reminder(item, expected):
    return (item is not None and not item.get("done") and
            all(item.get(k) == expected.get(k) for k in ("id", "created", "title", "remindAt")))


def snooze(expected, when_ms):
    with lock:
        doc = read_doc()
        item = find_item(doc, expected["id"])
        if not same_reminder(item, expected):
            raise DataError("这条提醒已发生变化，请重新查看。")
        now = int(time.time() * 1000)
        if item.get("remindAt") is None or item["remindAt"] > now or when_ms <= now:
            raise DataError("请为已到期的备忘选择未来的提醒时间。")
        item.update(remindAt=when_ms, notified=False)
        write_doc(doc)


def set_done(iid, done, expected=None):
    """在最新存档上应用明确的目标状态，过期操作不反转状态或轮转备份。"""
    with lock:
        doc = read_doc()
        item = find_item(doc, iid)
        if expected is not None and not same_reminder(item, expected):
            raise DataError("这条提醒已发生变化，请重新查看。")
        if item is None or bool(item.get("done")) == done:
            return False
        item["done"] = done
        if done:
            item["notified"] = True
        # 撤销完成沿用原来的通知记录，重新设置提醒时间时才重置。
        write_doc(doc)
        return True


def toggle_pin(iid):
    with lock:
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
    with lock:
        if location_error:
            raise DataError(location_error)
        try:
            with open(DATA, "r", encoding="utf-8-sig") as f:
                return normalize(json.load(f))
        except FileNotFoundError:
            if custom_directory:
                raise DataError("自定义目录或备忘文件不可用，已暂停写入。请重新连接或还原原文件。")
            # 仅首次启动可创建空表，已有备份时不能用空表覆盖恢复线索。
            backups = [f"{DATA}.bak{i}" for i in range(1, 6)]
            if not any(os.path.lexists(path) for path in (DATA, DATA + ".tmp", MIRROR_PATH, *backups)):
                return normalize({"items": []})
            raise DataError("主文件缺失，请检查 memos.json 和备份后重试。")
        except (OSError, ValueError, TypeError, OverflowError, RecursionError) as exc:
            raise DataError("无法读取 memos.json，已暂停写入。请检查文件或备份。") from exc


def due_reminders(now_ms):
    with lock:
        doc = read_doc()
        due = [i for i in doc["items"] if not i.get("done") and not i.get("notified")
               and i.get("remindAt") is not None and i["remindAt"] <= now_ms]
        if due:
            for item in due:
                item["notified"] = True
            write_doc(doc)
        return due


def write_doc(d):
    with lock:
        # 即使网页或编辑窗口已持有旧副本，也必须再次确认磁盘文件可读。
        read_doc()
        normalize(d)
        try:
            _write(d)
        except OSError as exc:
            raise DataError("备忘未保存，请检查存储空间和写入权限。") from exc


def _write(d):
    tmp = DATA + ".tmp"
    encoded = json.dumps(d, ensure_ascii=False, indent=1, allow_nan=False).encode("utf-8")
    with open(tmp, "wb") as f:
        f.write(encoded)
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
    sync_copies(encoded)


def sync_copies(encoded):
    from . import backup
    backup.automatic(encoded)
    # 镜像不可用时，已保存的主文件仍然有效。
    try:
        with open(MIRROR_PATH, "wb") as f:
            f.write(encoded)
    except Exception:
        log("mirror write failed")
