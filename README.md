<p align="center">
  <img src="assets/logo.png?v=693cdd4a" alt="猫咪备忘录三花猫头像" width="160">
</p>

# 猫咪备忘录

一只陪你记事的桌面三花猫。悬停查看待办，双击打开编辑器。备忘和提醒保存在本机，支持 Windows 和 macOS。

## 运行

需要 Python 3.9 以上和 PyQt5。

```bash
pip install PyQt5
python widget.py
```

也可以 `PYTHONPATH=src python -m memocat`。再次运行启动命令会唤出已有的小猫，不会创建第二只。

开发、打包和验收约定见 [AGENTS.md](AGENTS.md)。

## 操作

| 操作 | 效果 |
|---|---|
| 悬停 | 展开备忘面板。点空心圆完成待办，点绿色勾撤销。若已隐藏完成项，先点「显示完成」。右键条目可置顶或取消置顶。 |
| 单击 | 摸摸猫头，小猫开心地闭眼回弹，飘出爱心。 |
| 双击 | 打开编辑器，新建或修改备忘。 |
| 右键 | 打开编辑器、喂食、玩毛线球、打开「小猫设置」或退出。系统托盘可用时还能隐藏小猫。 |
| 拖动 | 松开后记住位置。显示器断开时临时回到主屏，重新接入后恢复原位置，期间再次拖动会更新记录。 |
| 托盘 | 打开编辑器、打开设置、隐藏或显示小猫、找回小猫、退出。隐藏期间提醒和编辑器仍可用，重启后默认显示。 |

小猫会跟着鼠标轻轻转动眼睛，偶尔动耳朵、歪头。鼠标离开小猫和面板约 75 秒后，小猫会慢慢闭眼休息。鼠标靠近就会醒来，悬停照常查看备忘。

在桌面编辑器新建备忘后，小猫会点头。通过悬停面板或编辑器完成待办时，小猫会开心闭眼、飘出星星。连续完成会合并庆祝，到期提醒优先。

摸头和喂食时会开心闭眼，玩毛线球时会跟着小球轻轻歪头。三种互动配有随机气泡，拖动可中断动作，到期提醒优先显示。旧版全身动画保留在项目中，默认不播放。

### 快速记录与搜索

- 悬停面板底部可直接输入备忘，按回车或点「记下」保存。默认使用分类列表第一项和「一般」重要度。输入中移开鼠标不会收起面板。按 Esc 收起后，本次运行内再次悬停可以继续写。
- 快速记录和新建弹窗都能在本机识别标题开头的时间，例如「10分钟后喝水」「明早9点交报告」「周五下午5点发周报」。保存前可查看日期和时刻，确认后只把事项文字存入标题。点提示上的 × 可取消识别并保留原文。
- 时间不明确或已过时按原文记录，不自动设置提醒。新建时手动调整提醒后，以手动选择为准。编辑已有备忘不会自动识别。
- 主编辑器可按标题或备注搜索，并与分类、完成状态和提醒时间组合筛选。「今天提醒」按本地日期计算，「已逾期」只包含到时仍未完成的事项，「未来七天」从当前时刻向后计算。无提醒的备忘可在「全部时间」中查看。「清除筛选」回到全部分类的未完成列表。

### 桌面快捷键

| 操作 | macOS | Windows |
|---|---|---|
| 关闭当前编辑器、备忘弹窗或小猫设置 | ⌘W 或 Esc | Ctrl+W 或 Esc |
| 在主编辑器中搜索 | ⌘F | Ctrl+F |
| 在主编辑器中新建备忘 | ⌘N | Ctrl+N |
| 在新建或编辑弹窗中保存备忘 | ⌘S | Ctrl+S |

关闭窗口后桌面猫继续运行。备忘有未保存的更改时，默认继续编辑，选择「放弃更改」才会丢弃草稿。

### 小猫设置

- 猫头大小可选迷你（75%）、标准（100%）、较大（125%）和大号（150%）。面板与编辑器大小不变。
- 安静模式暂停视线跟随、自动休息、动耳歪头和备忘反馈，收起普通互动气泡，眨眼、摸头、喂食、玩毛线球及到期提醒照常。
- 「找回小猫」会显示小猫并记住鼠标所在屏幕的中央位置。大小和安静模式自动保存，「恢复默认」只重置这两项。

## 待办与提醒

猫头角标统计全部未完成事项。普通待办显示暖橙色，有紧急或已到期的待办时显示红色。超过 99 条显示 `99+`，悬停面板仍显示实际数量。

应用启动时检查错过的提醒，之后每 30 秒检查一次，无需打开编辑器。多条同时到期会合并提示，点击系统通知可查看未完成事项。系统通知是否展示取决于系统权限。

## 可选的网页编辑器

如需网页编辑器，运行 `python widget.py --web` 或 `PYTHONPATH=src python -m memocat --web`。Mac 安装后可用 `open -n "/Applications/猫咪备忘录.app" --args --web`。已有新版小猫时会交给它开启网页，退出后恢复默认关闭。地址见 `widget.log`，从 `http://127.0.0.1:18765` 起顺延。四个候选端口都被占用时，网页暂时不可用，桌面功能正常。网页如提示内容已在其他窗口更新，请先保留未保存的输入，再刷新页面。

## 数据

`memos.json` 和 `widget.log` 不进 git。

- 源码运行：放在项目根目录
- Windows 安装包：放在 exe 旁边
- macOS 磁盘映像：放在 `~/Library/Application Support/MemoCat`

升级程序不会覆盖备忘。保存时保留最近五份备份，默认在数据目录同步 `memos_mirror.json`。Windows 上已有的旧版跨盘镜像会继续更新。要指定其他位置，可将环境变量 `MEMOCAT_MIRROR_DIR` 设为已存在且可写的目录。

如果存档损坏或暂时不可读，程序会暂停写入。请先退出应用并复制保留原文件、镜像和 `memos.json.bak1` 至 `memos.json.bak5`，再核对文件权限和备份内容。程序不会自动用空列表或备份覆盖损坏的文件。

## 打包

`dist/` 只放构建产物，不进 git。Windows 生成 `猫咪备忘录.exe`，macOS 生成 `猫咪备忘录.dmg`。`build/` 是打包中间目录，也可以删，下次打包会再生。

### 在 Mac 上生成 Windows x64 EXE

安装并启动 Docker Desktop，确认引擎已就绪。使用带 pip 的 Python 3.12，在项目根目录运行以下命令。

```bash
python3 scripts/build_windows.py
```

- 仅生成 `dist/猫咪备忘录.exe`。将 exe 放在可写目录后双击运行。如需启用网页编辑器，请将 `assets/web/index.html` 复制到 exe 旁边。
- 输入是当前工作区的源码，包括未提交的改动。要试打包并保留正式产物，可运行 `python3 scripts/build_windows.py --output build/windows-check`。
- 首次运行从 NuGet、pip 软件源和 Debian 获取构建工具，需要联网。Apple 芯片 Mac 需能运行 `linux/amd64` 容器。工具镜像保存在本机，后续复用。需要重新下载 Windows 工具时加 `--refresh`。
- 脚本在断网容器里用 Wine 运行 Windows Python 和 PyInstaller，验证 x64 程序、图标、Qt 插件和启动日志，通过后更新 EXE。Mac 的 DMG 保持不变。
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

### 单独生成完整源码包

在项目根目录运行 `python scripts/make_release_zip.py`，可将现有 Windows exe、使用说明、源码和完整动画素材打入 `dist/MemoCat_完整打包_YYYYMMDD.zip`。脚本不重新构建 exe，同日重跑会替换当天的 ZIP。

## 目录

| 路径 | 内容 |
|---|---|
| `widget.py` | 启动入口 |
| `src/memocat/` | 小猫、面板、编辑器、本地 HTTP、像素帧 |
| `assets/web/index.html` | 网页编辑器 |
| [src/memocat/head.py](src/memocat/head.py) | 三花猫脸型、四种表情和应用图标的绘制源 |
| [assets/logo.png](assets/logo.png) | README 顶部的透明猫头 |
| [assets/app.ico](assets/app.ico) | 与 Windows 构建图标同源的多尺寸 ICO，随完整源码包分发 |
| `assets/preview/` | 旧版全身动画预览 |
| `assets/使用说明.txt` | 发布用说明原稿，交付时复制到 `dist/` |
| `scripts/` | 打包、安装、预览和 Windows 启动脚本 |
| `dist/` | 构建产物（`猫咪备忘录.exe` / `猫咪备忘录.dmg`），不进 git |
| `build/` | 打包中间文件，不进 git，可删 |
| `tests/` | 数据保存、桌面交互和打包回归测试 |
| `AGENTS.md` | 后续开发约定 |
