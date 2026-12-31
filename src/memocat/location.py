"""切换备忘目录。路径记录始终留在原来的默认目录，日志和网页不迁移。"""
import hashlib
import json
import os
from pathlib import Path
import tempfile

from . import config, conflicts, store
from .store import DataError

DEFAULT = Path(config.BASE)
POINTER = ".memocat-location.json"
MAIN = "memos.json"
MIRROR = "memos_mirror.json"
FILES = (MAIN, *(f"{MAIN}.bak{i}" for i in range(1, 6)), MIRROR)


def current():
    return Path(store.DATA).parent


def _record():
    path = DEFAULT / POINTER
    if path.is_symlink():
        raise ValueError
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    if (not isinstance(data, dict) or not isinstance(data.get("directory"), str)
            or not Path(data["directory"]).is_absolute() or "\0" in data["directory"]
            or not isinstance(data.get("original"), dict)):
        raise ValueError
    return data


def _select(directory, custom):
    store.DATA = str(directory / MAIN)
    store.MIRROR_PATH = config.mirror_path(str(directory))
    store.custom_directory = custom
    store.location_error = ""


def load():
    with store.lock:
        try:
            record = _record()
            _select(Path(record["directory"]) if record else DEFAULT, bool(record))
        except (OSError, ValueError, RecursionError):
            store.location_error = "存储位置配置不可读，已暂停读写。请检查默认目录中的 " + POINTER


def _fixed_mirror(directory):
    # 用户明确指定的镜像始终在原处更新，即使它恰好位于默认目录。
    return bool(os.environ.get("MEMOCAT_MIRROR_DIR")) and Path(
        config.mirror_path(str(directory))) == directory / MIRROR


def _snapshot(directory):
    if any(directory.glob("memos.json.tmp-*.tmp")):
        raise DataError("发现未完成的保存，请保留临时文件并检查后再切换。")
    result = {}
    for name in (*FILES, MAIN + ".tmp"):
        if name == MIRROR and _fixed_mirror(directory):
            continue
        path = directory / name
        try:
            path.lstat()
        except FileNotFoundError:
            continue
        if name.endswith(".tmp") or path.is_symlink() or not path.is_file():
            raise DataError(f"请先检查未完成的保存或异常文件：{path}")
        result[name] = path.read_bytes()
    return result


def _hashes(files):
    return {name: hashlib.sha256(content).hexdigest() for name, content in files.items()}


def _save_record(directory, original):
    target = DEFAULT / POINTER
    if directory == DEFAULT:
        target.unlink()
        return
    save_config(target, {"directory": str(directory), "original": original})


def save_config(target, data):
    pending = tempfile.NamedTemporaryFile(dir=DEFAULT, delete=False, prefix=target.name)
    try:
        with pending as f:
            f.write(json.dumps(data).encode())
            f.flush()
            os.fsync(f.fileno())
        os.replace(pending.name, target)
    except OSError:
        Path(pending.name).unlink(missing_ok=True)
        raise


def existing(folder):
    """仅从未落盘的新设备可直接接入已同步的目录，不能把本地空表写过去。"""
    from . import backup
    with store.lock:
        target = Path(folder).resolve(strict=True)
        if (store.custom_directory or target.samefile(DEFAULT) or not (target / MAIN).is_file()
                or _snapshot(DEFAULT) or _record() is not None):
            return None
        store.read_doc()
        conflicts.check(target)
        if os.path.lexists(target / POINTER):
            raise DataError("请选择云盘数据目录，不要接入另一台设备的程序目录。")
        data = _snapshot(target).get(MAIN)
        if data is None:
            raise DataError("备忘文件已变化，请重新选择。")
        return data, len(backup.decode(data)["items"])


def connect(folder, selected):
    with store.lock:
        target = Path(folder).resolve(strict=True)
        if target.samefile(DEFAULT):
            raise DataError("请选择已同步的备忘目录。")
        with conflicts.writer(DEFAULT), conflicts.writer(target):
            version = existing(target)
            if version is None or version[0] != selected:
                raise DataError("目录内容已变化，请重新核对。")
            _save_record(target, {})
            _select(target, True)


def move_to(folder):
    """复制并核对后再切换。与网页保存、桌面编辑和到期提醒共用同一把锁。"""
    with store.lock:
        try:
            target = Path(folder).resolve(strict=True)
            if target.samefile(current()):
                return
            with conflicts.writer(current()), conflicts.writer(target):
                return _move(target)
        except DataError:
            raise
        except (OSError, ValueError, RuntimeError) as exc:
            raise DataError("未切换存储位置，请检查目录权限、连接和可用空间。") from exc


def _move(target):
    source = current()
    if not target.is_dir():
        raise DataError("请选择可用的文件夹。")
    restoring = target.samefile(DEFAULT)
    if restoring:
        target = DEFAULT
    elif os.path.lexists(target / POINTER):
        raise DataError("此目录已有其他存储位置配置，请选择空文件夹。")

    files = _snapshot(source)
    doc = store.read_doc()
    record = _record()
    if bool(record) != store.custom_directory or (record and Path(record["directory"]) != source):
        raise DataError("存储位置配置已改变，请重启小猫后重试。")
    previous = _snapshot(target)
    if previous and (not restoring or not record or _hashes(previous) != record["original"]):
        raise DataError("目标目录已有备忘或备份，无法安全覆盖。请先另存这些文件或选择空目录。")

    original = record["original"] if record else _hashes(files)
    copies = files.copy()
    # 从未保存过的用户也需要一份可辨认的主文件，以便区分空存档和断开的磁盘。
    if MAIN not in copies:
        copies[MAIN] = json.dumps(doc, ensure_ascii=False).encode()
    if not _fixed_mirror(target) and Path(config.mirror_path(str(target))) == target / MIRROR:
        copies.setdefault(MIRROR, copies[MAIN])
    else:
        copies.pop(MIRROR, None)

    created = []
    archive = None
    try:
        if previous:
            archive = Path(tempfile.mkdtemp(prefix="MemoCat-before-restore-", dir=target))
            for name in previous:
                (target / name).rename(archive / name)
        for name, content in copies.items():
            path = target / name
            with path.open("xb") as f:
                created.append(path)
                f.write(content)
                f.flush()
                os.fsync(f.fileno())
        if _snapshot(target) != copies or _snapshot(source) != files:
            raise DataError("文件核对不一致，已停止切换。请检查是否有其他程序正在修改备忘。")
        if _record() != record:
            raise DataError("存储位置配置已改变，请重启小猫后重试。")
        conflicts.check(source)
        conflicts.check(target)
        _save_record(target, original)
    except Exception:
        for path in created:
            if path.is_file() and not path.is_symlink() and copies[path.name].startswith(path.read_bytes()):
                path.unlink()
        if archive:
            for path in archive.iterdir():
                if not os.path.lexists(target / path.name):
                    path.rename(target / path.name)
            archive.rmdir()
        raise
    _select(target, not restoring)
    return archive
