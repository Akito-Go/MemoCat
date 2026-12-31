# -*- coding: utf-8 -*-
"""猫咪备忘录 · 桌面宠物小猫。

运行: python widget.py
再次运行会唤出已有的小猫，第二个进程随后退出。传入 --web 时仅请求打开网页编辑器。

实现在 src/memocat。本文件只把 src 放进导入路径，并留下打包 / 预览脚本
仍在用的几个名字（PALETTE、CW、CH、FRAME_SIT、BallWidget）。
"""
import sys
from pathlib import Path

if not getattr(sys, "frozen", False):
    sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from memocat.art import PALETTE, CW, CH, FRAME_SIT
from memocat.pet import BallWidget

__all__ = ["PALETTE", "CW", "CH", "FRAME_SIT", "FRAMES", "BallWidget", "main"]


def __getattr__(name):
    if name == "FRAMES":
        from memocat.art import FRAMES
        return FRAMES
    raise AttributeError(name)


def main():
    from memocat.app import run
    run()


if __name__ == "__main__":
    main()
