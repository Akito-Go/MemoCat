# -*- coding: utf-8 -*-
"""生成含 Windows exe 和完整源码的 ZIP，不收集本地数据和构建缓存。"""
from datetime import date
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
SOURCE_PATTERNS = (
    ".gitignore", "AGENTS.md", "README.md", "pyproject.toml", "widget.py",
    "src/memocat/*.py", "src/memocat/art/*.py", "src/memocat/assets/*.png",
    "scripts/*.py", "scripts/Dockerfile.windows", "scripts/*.vbs", "tests/*.py",
    "assets/app.ico", "assets/logo.png", "assets/使用说明.txt",
    "assets/web/index.html", "assets/preview/index.html", "assets/preview/*.gif",
)


def build_release(root=ROOT):
    root = root.resolve()
    dist = root / "dist"
    exe = dist / "猫咪备忘录.exe"
    if not exe.is_file() or exe.is_symlink():
        raise FileNotFoundError(f"请先构建 {exe}")
    for name in ("widget.py", "assets/使用说明.txt", "assets/web/index.html",
                 "src/memocat/__init__.py", "src/memocat/__main__.py",
                 "src/memocat/assets/head_calico.png", "src/memocat/art/animations.py"):
        path = root / name
        if not path.is_file() or path.resolve() != path:
            raise FileNotFoundError(path)
    output = dist / f"MemoCat_完整打包_{date.today():%Y%m%d}.zip"
    # 写完再替换，避免失败时截断当天已有的发布包。
    with NamedTemporaryFile(dir=dist, delete=False) as temp:
        partial = Path(temp.name)
    try:
        with ZipFile(partial, "w", ZIP_DEFLATED, compresslevel=6) as archive:
            archive.write(exe, exe.name)
            archive.write(root / "assets" / "使用说明.txt", "使用说明.txt")
            for pattern in SOURCE_PATTERNS:
                for path in sorted(root.glob(pattern)):
                    if path.is_file() and path.resolve() == path:
                        archive.write(path, Path("MemoCat-main") / path.relative_to(root))
        partial.replace(output)
    finally:
        partial.unlink(missing_ok=True)
    return output


if __name__ == "__main__":
    print("压缩包已生成", build_release())
