<p align="center">
  <img src="assets/logo.png" alt="MemoCat" width="160">
</p>

# MemoCat

桌面宠物备忘录。一只三花猫贴在桌面上：悬停浏览待办，双击打开编辑器，数据写在旁边的 `memos.json`。

## 运行

需要 Python 3 和 PyQt5。

```bash
pip install PyQt5
python widget.py
```

也可以 `PYTHONPATH=src python -m memocat`。已经有一只猫在跑时，再次启动会直接退出。

## 操作

- 悬停：弹出备忘录面板
- 单击：开始或停止闲逛
- 双击：打开编辑器
- 右键：喂食、玩毛线球、退出
- 拖拽：挣扎

## 数据

`memos.json` 和 `widget.log` 跟程序放在一起：源码运行时在项目根目录，打包后在 exe 旁边。这两个文件不进 git，升级程序不会覆盖备忘。

## Windows 打包与安装

```bash
pip install PyQt5 Pillow pywin32 pyinstaller
python scripts/build_exe.py
python scripts/install.py
```

`scripts/build_exe.py` 生成 `dist/猫咪备忘录.exe`。`scripts/install.py` 把它装到 `%LOCALAPPDATA%\MemoCat`，并创建桌面快捷方式和开机自启。Windows 上也可以双击 `scripts/launch_cat.vbs`。

## 目录

| 路径 | 内容 |
|---|---|
| `widget.py` | 启动入口 |
| `src/memocat/` | 小猫、面板、编辑器、本地 HTTP、像素帧 |
| `assets/web/index.html` | 网页编辑器 |
| `assets/app.ico` | 软件图标 |
| `assets/preview/` | 动作预览 |
| `scripts/` | 打包、安装、预览和 Windows 启动脚本 |
| `archive/` | 旧的开发脚本和截图，不要再跑 |
