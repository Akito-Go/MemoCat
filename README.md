<p align="center">
  <img src="assets/logo.png" alt="MemoCat" width="160">
</p>

# MemoCat

桌面宠物备忘录。一只三花猫贴在桌面上：悬停浏览待办，双击打开编辑器，数据写在旁边的 `memos.json`。

## 运行

需要 Python 3.9 以上和 PyQt5。

```bash
pip install PyQt5
python widget.py
```

也可以 `PYTHONPATH=src python -m memocat`。已经有一只猫在跑时，再次启动会直接退出。

改代码、打包和数据位置的约定写在 `AGENTS.md`。

## 操作

- 悬停：弹出备忘录面板。点条目右侧空心圆标记完成，点绿色勾选撤销完成。已隐藏完成项时先点「显示完成」。右键仍可置顶或取消置顶。
- 单击：摸摸猫头，小猫闭眼回弹，飘出爱心
- 双击：打开编辑器
- 右键：打开编辑器、喂食、玩毛线球、隐藏小猫、退出
- 拖拽：松开后记住位置，重启时恢复。显示器断开时临时回到主屏，重新接入后恢复原位置，期间再次拖拽会更新记录。
- 隐藏：系统托盘可用时可以从右键或托盘菜单隐藏小猫，通过托盘「显示小猫」恢复。隐藏期间提醒和编辑器仍可用，重启后默认显示。

当前使用大头模式，猫头会眨眼。右键喂食时小猫点头吃鱼，玩毛线球时猫头跟随滚动的小球轻轻侧倾。三种互动配有随机气泡，拖拽可中断动作，到期提醒优先显示。旧版全身动画不自动播放。

猫头角标统计全部未完成事项。普通待办显示暖橙色，有紧急或已到期的待办时显示红色。超过 99 条显示 `99+`，悬停面板仍显示实际数量。

应用启动时检查错过的提醒，之后每 30 秒检查一次，无需打开编辑器。多条同时到期会合并提示，点击系统通知可查看未完成事项。系统通知是否展示取决于系统权限。

如需网页编辑器，运行 `python widget.py --web` 或 `PYTHONPATH=src python -m memocat --web`。Mac 安装后可用 `open -n "/Applications/猫咪备忘录.app" --args --web`。已有新版小猫时会交给它开启网页，退出后恢复默认关闭。地址见 `widget.log`，从 `http://127.0.0.1:18765` 起顺延。四个候选端口都被占用时，网页暂时不可用，桌面功能正常。网页如提示内容已在其他窗口更新，请先保留未保存的输入，再刷新页面。

## 数据

`memos.json` 和 `widget.log` 不进 git。

- 源码运行：放在项目根目录
- Windows 安装包：放在 exe 旁边
- macOS 磁盘映像：放在 `~/Library/Application Support/MemoCat`

升级程序不会覆盖备忘。保存时保留最近五份备份，默认在数据目录同步 `memos_mirror.json`。Windows 上已有的旧版跨盘镜像会继续更新。要指定其他位置，可将环境变量 `MEMOCAT_MIRROR_DIR` 设为已存在且可写的目录。

如果存档损坏或暂时不可读，程序会暂停写入。请先退出应用并复制保留原文件、镜像和 `memos.json.bak1` 至 `memos.json.bak5`，再核对文件权限和备份内容。程序不会自动用空列表或备份覆盖损坏的文件。

## 打包

`dist/` 只放构建产物，不进 git。两边的安装包同名：Windows 是 `猫咪备忘录.exe`，macOS 是 `猫咪备忘录.dmg`。`build/` 是打包中间目录，也可以删，下次打包会再生。

### 在 Mac 上生成 Windows x64 EXE

安装并启动 Docker Desktop，确认引擎已就绪。使用带 pip 的 Python 3.12，在项目根目录运行以下命令。

```bash
python3 scripts/build_windows.py
```

- 仅生成 `dist/猫咪备忘录.exe`。将 exe 放在可写目录后双击运行。如需启用网页编辑器，请将 `assets/web/index.html` 复制到 exe 旁边。
- 输入是当前工作区的源码，包括未提交的改动。要试打包并保留正式产物，可运行 `python3 scripts/build_windows.py --output build/windows-check`。
- 首次运行从 NuGet、pip 软件源和 Debian 获取构建工具，需要联网。Apple 芯片 Mac 需能运行 `linux/amd64` 容器。工具镜像保存在本机，后续复用。需要重新下载 Windows 工具时加 `--refresh`。
- 脚本在断网容器里用 Wine 运行 Windows Python 和 PyInstaller，检查 x64 程序、图标、Qt 插件和启动日志，检查通过后更新 EXE。Mac 的 DMG 保持不变。
- Wine 仅做离屏启动检查。发布前仍需按 `AGENTS.md` 第 7 节在 Windows 实机验证交互和保存。

### 在 Windows 上生成 exe 和安装

```bash
pip install PyQt5 Pillow pywin32 pyinstaller
python scripts/build_exe.py
python scripts/install.py
```

`scripts/build_exe.py` 生成 `dist/猫咪备忘录.exe`。`scripts/install.py` 把它装到 `%LOCALAPPDATA%\MemoCat`，并创建桌面快捷方式和开机自启。`scripts/launch_cat.vbs` 启动的是 Python 源码，数据位置与安装版不同。

### 在 Mac 上生成 DMG

```bash
pip install PyQt5 Pillow pyinstaller
python scripts/build_mac.py
```

`scripts/build_mac.py` 生成 `dist/猫咪备忘录.dmg`。打开后把 `猫咪备忘录.app` 拖进「应用程序」。网页编辑器打进 .app，备忘仍在用户目录。项目路径含中文时，打包用的 Python 环境要放在纯英文路径下，否则 PyInstaller 找不到 Qt 插件。

在项目根目录运行 `python scripts/make_release_zip.py`，可将现有 Windows exe、使用说明、源码和完整动画素材打入 `dist/MemoCat_完整打包_YYYYMMDD.zip`。脚本不重新构建 exe，同日重跑会替换当天的 ZIP。

## 目录

| 路径 | 内容 |
|---|---|
| `widget.py` | 启动入口 |
| `src/memocat/` | 小猫、面板、编辑器、本地 HTTP、像素帧 |
| `assets/web/index.html` | 网页编辑器 |
| `assets/app.ico` | 软件图标 |
| `assets/preview/` | 旧版全身动画预览 |
| `assets/使用说明.txt` | 发布用说明原稿，交付时复制到 `dist/` |
| `scripts/` | 打包、安装、预览和 Windows 启动脚本 |
| `dist/` | 构建产物（`猫咪备忘录.exe` / `猫咪备忘录.dmg`），不进 git |
| `build/` | 打包中间文件，不进 git，可删 |
| `tests/` | 数据保存、桌面交互和打包回归测试 |
| `AGENTS.md` | 后续开发约定 |
