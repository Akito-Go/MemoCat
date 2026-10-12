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

改代码、打包和数据位置的约定写在 `AGENTS.md`。

## 操作

- 悬停：弹出备忘录面板
- 单击：开始或停止闲逛
- 双击：打开编辑器
- 右键：喂食、玩毛线球、退出
- 拖拽：挣扎

## 数据

`memos.json` 和 `widget.log` 不进 git。

- 源码运行：放在项目根目录
- Windows 安装包：放在 exe 旁边
- macOS 磁盘映像：放在 `~/Library/Application Support/MemoCat`

升级程序不会覆盖备忘。

## 打包

`dist/` 只放构建产物，不进 git。两边的安装包同名：Windows 是 `猫咪备忘录.exe`，macOS 是 `猫咪备忘录.dmg`。`build/` 是打包中间目录，也可以删，下次打包会再生。

Windows 的 exe 必须在 Windows 上重新打包，才会带上当前源码。macOS 打不出这份 exe。仓库里现有的 `dist/猫咪备忘录.exe` 早于 `src/` 拆分，和现在的代码不是同一份程序。重打步骤写在 `AGENTS.md` 的「待办：在 Windows 上重打 exe」。

Windows：

```bash
pip install PyQt5 Pillow pywin32 pyinstaller
python scripts/build_exe.py
python scripts/install.py
```

`scripts/build_exe.py` 生成 `dist/猫咪备忘录.exe`。`scripts/install.py` 把它装到 `%LOCALAPPDATA%\MemoCat`，并创建桌面快捷方式和开机自启。也可以双击 `scripts/launch_cat.vbs`。

macOS：

```bash
pip install PyQt5 Pillow pyinstaller
python scripts/build_mac.py
```

`scripts/build_mac.py` 生成 `dist/猫咪备忘录.dmg`。打开后把 `猫咪备忘录.app` 拖进「应用程序」。网页编辑器打进 .app，备忘仍在用户目录。项目路径含中文时，打包用的 Python 环境要放在纯英文路径下，否则 PyInstaller 找不到 Qt 插件。

## 目录

| 路径 | 内容 |
|---|---|
| `widget.py` | 启动入口 |
| `src/memocat/` | 小猫、面板、编辑器、本地 HTTP、像素帧 |
| `assets/web/index.html` | 网页编辑器 |
| `assets/app.ico` | 软件图标 |
| `assets/preview/` | 动作预览 |
| `scripts/` | 打包、安装、预览和 Windows 启动脚本 |
| `dist/` | 构建产物（`猫咪备忘录.exe` / `猫咪备忘录.dmg`），不进 git |
| `build/` | 打包中间文件，不进 git，可删 |
| `AGENTS.md` | 后续开发约定 |
| `archive/` | 旧的开发脚本和截图，不要再跑 |
