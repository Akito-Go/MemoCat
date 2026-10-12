# -*- coding: utf-8 -*-
"""突发备忘录 · 桌面宠物小猫。

运行: python widget.py
再次运行会直接退出（单实例），不会叠两只猫。

实现按职责拆在 memocat 包里。本文件只保留启动入口，以及打包 / 预览脚本
仍在用的几个名字（PALETTE、CW、CH、FRAME_SIT、BallWidget）。
"""
from memocat.art import PALETTE, CW, CH, FRAME_SIT, FRAMES
from memocat.pet import BallWidget

__all__ = ["PALETTE", "CW", "CH", "FRAME_SIT", "FRAMES", "BallWidget", "main"]


def main():
    from memocat.app import run
    run()


if __name__ == "__main__":
    main()
