"""同一文件系统上的短时写锁和云盘副本保护。离线设备不能依赖文件锁互斥。"""
from contextlib import contextmanager
from pathlib import Path
import re

from PyQt5.QtCore import QLockFile


class DataError(OSError):
    """存档不可读或不可安全写入。"""


class Conflict(DataError):
    """有另一份数据需要核对。"""


# 常见的冲突副本、编号副本、Syncthing 和电脑名后缀。排除镜像和普通备份。
COPY = re.compile(
    r"^memos(?:\.json)?(?:[ ._（(\[-].*(?:conflict|冲突|衝突|副本|複本).*"
    r"| ?(?:\(\d+\)|（\d+）|\d+)|-(?:desktop|laptop|macbook|imac|pc|win)[-\w. ]*)\.json$",
    re.IGNORECASE)


def copies(directory):
    try:
        return sorted(p for p in Path(directory).iterdir()
                      if not p.name.lower().startswith(("memos_mirror", "memos.json.bak"))
                      and COPY.fullmatch(p.name) and not p.is_dir())
    except OSError as exc:
        raise DataError("无法检查存储目录，请检查磁盘连接和权限。") from exc


def check(directory):
    if copies(directory):
        raise Conflict("发现同步冲突副本，已暂停写入。请在「小猫设置」中处理冲突。")


@contextmanager
def writer(directory, *, resolving=False):
    guard = QLockFile(str(Path(directory) / ".memocat-write.lock"))
    guard.setStaleLockTime(0)
    if not guard.tryLock(0):
        raise Conflict("存档正被占用或目录不可写，请稍后重试。")
    try:
        if not resolving:
            check(directory)
        yield
    finally:
        guard.unlock()
