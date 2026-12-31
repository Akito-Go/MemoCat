# -*- coding: utf-8 -*-
"""运行路径与界面常量。数据文件不落在包目录里。"""
import os
import sys

if getattr(sys, "frozen", False) and sys.platform == "darwin":
    # .app 里的可执行文件在 Contents/MacOS，备忘不能写进包内，否则升级会丢
    ROOT = os.path.join(os.path.expanduser("~"), "Library", "Application Support", "MemoCat")
    os.makedirs(ROOT, exist_ok=True)
    BASE = ROOT
    _bundle = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(sys.executable)))
    INDEX_HTML = os.path.join(_bundle, "index.html")
elif getattr(sys, "frozen", False):
    # Windows：数据落在 exe 旁边，页面由安装脚本复制到同一层
    ROOT = os.path.dirname(os.path.abspath(sys.executable))
    BASE = ROOT
    INDEX_HTML = os.path.join(BASE, "index.html")
else:
    # src/memocat/config.py -> 项目根目录
    ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    BASE = ROOT
    INDEX_HTML = os.path.join(ROOT, "assets", "web", "index.html")


def mirror_path(base):
    directory = os.environ.get("MEMOCAT_MIRROR_DIR")
    if directory:
        return os.path.join(os.path.abspath(os.path.expanduser(directory)), "memos_mirror.json")
    if os.name == "nt":
        # 只延续旧版已在使用的跨盘镜像，其他机器不向旧开发目录写入。
        legacy = r"D:\workbuddy产出成果\MemoCat-main\memos_mirror.json"
        if os.path.isfile(legacy):
            return legacy
    return os.path.join(base, "memos_mirror.json")


MIRROR_PATH = mirror_path(BASE)
DATA = os.path.join(BASE, "memos.json")
LOG = os.path.join(BASE, "widget.log")
HOST = "127.0.0.1"
# Windows 上 SO_REUSEADDR 允许两个程序同时绑定同一端口、连接归谁不确定，
# 于是"打开编辑"有时会打开成别的应用。改用不常见的高位端口，并留几个备选，
# 启动时取第一个能独占绑定的。
PORT_CANDS = [18765, 18766, 18767, 18768]

CAT_W, CAT_H = 113, 117
PANEL_W, PANEL_H = 352, 440
# 便利贴纸面四周留给投影的透明边距（窗口 = 纸面 + 2*NOTE_PAD）
NOTE_PAD = 14
U_NAMES = ["紧急", "重要", "一般", "可延后"]
U_COLORS = ["#dc2626", "#ea580c", "#0f766e", "#6b7280"]


def asset_path(name):
    """定位打包内 / 源码目录下的资源文件。"""
    bundle = getattr(sys, "_MEIPASS", None)
    if bundle:
        cand = os.path.join(bundle, "memocat", "assets", name)
        if os.path.exists(cand):
            return cand
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(here, "assets", name)
