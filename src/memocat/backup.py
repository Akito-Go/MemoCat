"""独立备份和恢复。与桌面、网页共用存档锁，恢复前后均保留可回退的版本。"""
from datetime import datetime
from contextlib import contextmanager
import json
import os
import re
from pathlib import Path
import tempfile
import uuid

from . import conflicts, location, store
from .store import DataError

POINTER = ".memocat-backup.json"
custom = None
warning = ""
device_warning = ""


def directory():
    return custom or location.current() / "MemoCat-Backups"


def load():
    global custom, warning
    custom, warning = None, ""
    try:
        path = location.DEFAULT / POINTER
        value = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(value, str) or "\0" in value or not Path(value).is_absolute():
            raise ValueError
        if not Path(value).name.startswith("MemoCat-Backups-"):
            raise ValueError
        custom = Path(value)
    except FileNotFoundError:
        return
    except (OSError, ValueError, RecursionError):
        warning = "独立备份配置不可读，请重新选择目录。"


def configure(parent):
    """给每次选择分配专用子目录，避免轮转其他存档或用户自己的文件。"""
    global custom, warning
    with store.lock:
        pointer = location.DEFAULT / POINTER
        if parent is None:
            pointer.unlink(missing_ok=True)
            custom, warning = None, ""
            return
        base = Path(parent).resolve(strict=True)
        if custom and base in (custom, custom.parent) and custom.is_dir():
            return
        folder = Path(tempfile.mkdtemp(dir=base, prefix="MemoCat-Backups-"))
        try:
            location.save_config(pointer, str(folder))
        except OSError:
            folder.rmdir()
            raise
        custom, warning = folder, ""
        try:
            store.read_doc()
            if Path(store.DATA).exists():
                automatic(Path(store.DATA).read_bytes())
        except OSError:
            warning = "当前存档不可读，未生成首次独立备份。"


@contextmanager
def _verified_file(folder, prefix, data):
    pending = tempfile.NamedTemporaryFile(dir=folder, prefix=prefix, suffix=".tmp", delete=False)
    path = Path(pending.name)
    try:
        with pending as out:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
        if path.read_bytes() != data:
            raise DataError("写入核对失败，未替换当前存档。")
        yield path
    finally:
        path.unlink(missing_ok=True)


def _snapshot(kind, data, folder=None):
    folder = folder or directory()
    if folder != custom:
        folder.mkdir(exist_ok=True)
    if folder.is_symlink() or not folder.is_dir():
        raise DataError("备份目录不可用，请检查连接或更改目录。")
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    with _verified_file(folder, f"{kind}-{stamp}-", data) as pending:
        path = pending.with_suffix(".json")
        if os.path.lexists(path):
            raise DataError("备份文件名冲突，请重试。")
        os.replace(pending, path)
        return path


def _retain(folder, kind, encoded):
    newest = _snapshot(kind, encoded, folder)
    older = sorted((p for p in folder.glob(f"{kind}-*.json")
                    if p != newest and p.is_file() and not p.is_symlink()
                    and re.fullmatch(kind + r"-\d{8}-\d{6}-\d{6}-[a-z0-9_]+\.json", p.name)), reverse=True)
    for old in older[4:]:
        old.unlink()


def device_copy(encoded):
    global device_warning
    device_warning = ""
    # 自定义目录可能被云盘整体替换。每个安装只轮转自己创建的版本，不使用硬件标识。
    if not store.custom_directory:
        return
    key = location.DEFAULT / ".memocat-device.json"
    try:
        try:
            token = json.loads(key.read_text(encoding="utf-8"))
        except FileNotFoundError:
            token = uuid.uuid4().hex
            location.save_config(key, token)
        if not isinstance(token, str) or not re.fullmatch("[0-9a-f]{32}", token):
            raise ValueError
        _retain(location.current() / "MemoCat-Backups", "device-" + token, encoded)
    except (OSError, ValueError, RecursionError):
        device_warning = "主存档已保存，但设备版本未生成。请检查目录权限和可用空间。"
        store.log(device_warning)


def automatic(encoded):
    global warning
    if custom is None:
        return
    try:
        _retain(custom, "auto", encoded)
        warning = ""
    except (OSError, ValueError):
        warning = "独立备份未完成，请检查目录。主存档已保存。"
        store.log(warning)


def manual():
    with store.lock:
        doc = store.read_doc()
        path = Path(store.DATA)
        data = path.read_bytes() if path.exists() else json.dumps(doc, ensure_ascii=False).encode()
        return _snapshot("manual", data)


def history():
    with store.lock:
        candidates = [Path(f"{store.DATA}.bak{i}") for i in range(1, 6)]
        candidates.append(Path(store.MIRROR_PATH))
        for folder in {directory(), location.current() / "MemoCat-Backups"}:
            try:
                candidates.extend(p for p in folder.glob("*.json")
                                  if p.name.startswith(("manual-", "before-", "auto-", "conflict-", "device-")))
            except OSError:
                continue
        versions = []
        for path in candidates:
            try:
                if path.is_file() and not path.is_symlink():
                    versions.append((path.stat().st_mtime, path))
            except OSError:
                continue
        return sorted(versions, reverse=True)


def decode(data):
    try:
        doc = store.normalize(json.loads(data.decode("utf-8-sig")))
        ids = set()
        for row in doc["items"]:
            key = row.get("id")
            if not isinstance(key, str) or not key.strip() or key in ids:
                raise ValueError
            ids.add(key)
            if any(not isinstance(row.get(k, ""), str) for k in ("title", "note", "cat")):
                raise ValueError
        if not all(isinstance(c, str) for c in doc["cats"]):
            raise ValueError
        json.dumps(doc, ensure_ascii=False, allow_nan=False).encode()
        return doc
    except (TypeError, ValueError, OverflowError, RecursionError) as exc:
        raise DataError("文件损坏或备忘格式不兼容，无法恢复。") from exc


def _current():
    if store.location_error:
        raise DataError(store.location_error)
    path = Path(store.DATA)
    if path.is_symlink() or not path.parent.is_dir():
        raise DataError("请检查主文件和存储目录。")
    try:
        return path.read_bytes()
    except FileNotFoundError:
        if store.custom_directory:
            raise DataError("自定义主文件缺失，请先检查磁盘连接及原路径。")
        return None


def preview(path):
    with store.lock:
        if path.is_symlink() or not path.is_file() or path.absolute() == Path(store.DATA).absolute():
            raise DataError("请选择有效的备份文件，不能选择当前主文件。")
        data = path.read_bytes()
        return decode(data), data, _current()


def restore(path, selected, original):
    """对话框打开期间不持锁，确认时重新核对两份原始内容。"""
    with store.lock, conflicts.writer(location.current()):
        return _restore(path, selected, original)


def _restore(path, selected, original, resolving=False):
    doc, data, current = preview(path)
    if data != selected or current != original:
        raise DataError("确认期间文件已变化，请重新选择版本。")
    encoded = json.dumps(doc, ensure_ascii=False, indent=1, allow_nan=False).encode()
    saved = _snapshot("before", current) if current is not None else None
    mirror = Path(store.MIRROR_PATH)
    if mirror.is_file():
        prior = mirror.read_bytes()
        if prior != current and prior != data:
            _snapshot("before-mirror", prior)
    target = Path(store.DATA)
    with _verified_file(target.parent, "memos.json.tmp-", encoded) as pending:
        if _current() != current or path.read_bytes() != selected:
            raise DataError("存档核对失败，已取消恢复。")
        if resolving:
            if conflicts.copies(target.parent) != [path]:
                raise DataError("冲突文件已变化，请重试。")
        else:
            conflicts.check(target.parent)
        os.replace(pending, target)
    store.sync_copies(encoded)
    return saved


def resolve(path, selected, original, use_copy):
    """用户明确选择后归档副本。多份冲突逐一核对，最后一份才允许切换主版本。"""
    with store.lock, conflicts.writer(location.current(), resolving=True):
        copies = conflicts.copies(location.current())
        if (path not in copies or path.is_symlink() or path.read_bytes() != selected
                or _current() != original):
            raise DataError("核对期间文件已变化，未处理冲突，请重试。")
        if use_copy and len(copies) != 1:
            raise DataError("还有其他冲突，请先逐一归档。")
        if not use_copy:
            if original is None:
                raise DataError("当前主文件缺失，不能选择保留当前版本。")
            store.read_doc()
        folder = location.current() / "MemoCat-Backups"
        folder.mkdir(exist_ok=True)
        if folder.is_symlink():
            raise DataError("请检查本地备份目录。")
        archive = folder / f"conflict-{datetime.now():%Y%m%d-%H%M%S}-{uuid.uuid4().hex}.json"
        if use_copy:
            _restore(path, selected, original, resolving=True)
        elif original is not None:
            _snapshot("before", original)
        if not use_copy and _current() != original:
            raise DataError("主存档已变化，请重新核对。")
        if path.is_symlink() or path.read_bytes() != selected:
            raise DataError("副本已变化，请重新核对当前存档和副本。")
        path.rename(archive)
        return archive
