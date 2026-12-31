# MemoCat 开发指导（2026-12-31）

桌面上一只三花猫，用来看和改本地备忘。它不是网页应用，也不是只要一个窗口：猫、备忘面板、原生编辑器、一份 `memos.json` 绑在同一个进程里。

可以把它想成一只守着记事本的猫：人碰猫，猫才把本子拿出来。

```text
python widget.py 或 猫咪备忘录.app / .exe
  ↓
单实例守卫（本机套接字 MemoCatWidget）
  ↓
本地 HTTP（127.0.0.1:18765 起）+ 桌面小猫
  ↓
悬停看面板，双击开原生编辑器
  ↓
memos.json
```

## 1. 最快怎样改完并看到猫

需要 Python 3.9 以上和 PyQt5。在仓库根目录：

```bash
pip install PyQt5
python widget.py
```

等价入口是 `PYTHONPATH=src python -m memocat`。成功时屏幕右下角出现小猫，`widget.log` 里有 `cat shown` 和 `started via PyQt5`。已经有一只猫时，第二次启动会马上退出，这是预期行为。

改完界面后用源码启动看，不要先打包。打包只在要交出 `dist/` 里的安装包时做。

## 2. 用户从哪里进来

日常入口是 `widget.py`。没被打包时，它把 `src/` 插进导入路径，再调用 `memocat.app.run`。打包后没有源码树，PyInstaller 直接带上 `memocat` 包。

小猫在 `src/memocat/pet.py`：

- 悬停：弹出备忘面板
- 单击：显示陪伴提示
- 拖拽：移动猫头
- 双击或右键「打开编辑器」：打开原生编辑器
- 右键还可以喂食、玩毛线球、退出

托盘菜单和面板上的「打开编辑器」走同一条 `open_editor()`。

主要代码：

```text
widget.py
src/memocat/app.py
src/memocat/pet.py
src/memocat/panel.py
src/memocat/editor.py
```

## 3. 谁保存备忘

`src/memocat/store.py` 读写 `memos.json`。写入先落 `memos.json.tmp`，再替换原文件。只有首次运行且没有备份痕迹时才初始化空列表。文件损坏、无法访问或主文件缺失但已有备份时，阻止保存并提示检查原件。

双击打开的是进程里的 Qt 窗口，不再调用浏览器。本地 HTTP 仍会启动，用来提供 `assets/web/index.html` 和 `/api/memos`。四个端口从 `18765` 试到 `18768`，必须独占绑定。Windows 上如果打开地址复用，两个程序会抢同一个端口。四个端口都失败时，仅停用本轮 HTTP 服务。桌面小猫、原生编辑器与提醒继续运行。

提醒由应用启动时的 `ReminderService` 负责，启动时补查一次，之后每 30 秒检查一次。读入 ISO 8601 和毫秒时间戳时统一按毫秒处理，单纯读取不改写文件。桌面与网页共用存档锁，网页携带读取时的 ETag 保存，过期时返回 412。

主要代码：

```text
src/memocat/store.py
src/memocat/server.py
src/memocat/config.py
assets/web/index.html
```

## 4. 数据放在哪

三处位置不要混：

- 源码运行：项目根目录的 `memos.json`、`widget.log`
- Windows 安装包：exe 旁边。`scripts/install.py` 另把 `index.html` 复制到同一层
- macOS 安装包：`~/Library/Application Support/MemoCat`。页面打进 .app，不跟备忘放一起

升级只覆盖程序。已有的 `memos.json` 不要覆盖。数据、日志、轮转备份、镜像和 `dist/`、`build/` 都不进 git。

## 5. 改界面时不要踩的坑

编辑器投影用 `QRectF`。`paintEvent` 里创建的 `QPainter` 必须在结束时 `end()`。漏导入或中途异常，会让窗口绘制把整个进程打崩，表现就是双击猫之后马上退出。面板里同样的投影已经导入了 `QRectF`，改的时候两边一起看。

像素帧在 `src/memocat/art/`。`widget.py` 仍导出 `PALETTE`、`CW`、`CH`、`FRAME_SIT`、`FRAMES`、`BallWidget`，因为打包和预览脚本还从这里拿。预览时钟要改 `memocat.pet.time`，只改 `widget.time` 不会让猫的动画停在你指定的时刻。

```bash
python scripts/render_previews.py
```

输出会覆盖 `assets/preview/` 下的历史 GIF。预览脚本单独启用全身模式，请在临时副本中运行。

当前默认使用 `src/memocat/assets/head_calico.png`。图标使用静态坐姿，源码访问 `FRAMES` 或渲染全身动作时才载入 `art/animations.py`。Windows 和 Mac 桌面构建均排除该模块，保留像素猫头回退。将来恢复全身模式时同时移除两个构建脚本中的对应排除项。

`scripts/launch_cat.vbs` 和 `scripts/watchdog.vbs` 是带 BOM 的 UTF-16 LE。用普通 UTF-8 保存会让 Windows 脚本宿主直接报错。

## 6. 怎样打包

产品名跟安装包一致：`猫咪备忘录.exe`、`猫咪备忘录.dmg`，磁盘映像里是 `猫咪备忘录.app`。包标识是 `com.memocat.desktop`。

`build/` 只放 PyInstaller 的中间文件和图标缓存，可以删，下次打包会再生。交付前将 `assets/使用说明.txt` 复制到 `dist/`。完整包脚本直接读取同一份原稿和 `dist/` 下的 exe。新增源码或资源目录时，核对 `scripts/make_release_zip.py` 的收集范围。

Windows 必须在 Windows 上打包。脚本会拉 `win32timezone`，安装步骤还依赖 `pywin32`。macOS 不能打出这份 exe。

```bash
pip install PyQt5 Pillow pywin32 pyinstaller
python scripts/build_exe.py
python scripts/install.py
```

macOS：

```bash
pip install PyQt5 Pillow pyinstaller
python scripts/build_mac.py
```

项目路径里有中文时，打包用的 Python 环境要放在纯英文路径，例如 `/tmp/memocat-venv`。放在仓库旁的 `.venv` 时，PyInstaller 会找不到 Qt 插件。

Windows 安装包还没跟上当前源码。重打步骤在下一节。macOS 的 `dist/猫咪备忘录.dmg` 已包含编辑器绘制修复。

## 7. 待办：在 Windows 上重打 exe

现有 exe 来自 2026-12-31 完整包，未包含后续的本地保存修复。重打后核对保存失败时原文件仍在，并验证备份轮转和编辑器重开。

1. 核对待构建的本地提交和工作区，确认已包含保存修复。
2. 若仓库路径含中文，把打包用的 Python 环境放在纯英文路径，再装依赖：`pip install PyQt5 Pillow pywin32 pyinstaller`。
3. 在仓库根目录执行 `python scripts/build_exe.py`。产物是 `dist/猫咪备忘录.exe`。
4. 执行 `python scripts/install.py`。它把 exe 和 `assets/web/index.html` 复制到 `%LOCALAPPDATA%\MemoCat`，并建桌面快捷方式和开机自启。目标里已有的 `memos.json` 不会被覆盖。
5. 双击小猫，编辑器应留下且进程不退出。`%LOCALAPPDATA%\MemoCat\widget.log` 里应有 `editor opened via native window`，不应再出现 `NameError: name 'QRectF' is not defined`。

macOS 打不出这份 exe，不要在 Mac 上跑 `scripts/build_exe.py` 来交差。

## 8. 建议从哪读

1. `widget.py`：启动入口只有一层转发。
2. `src/memocat/app.py`：单实例、端口、猫和托盘怎样一起起来。
3. `src/memocat/config.py`：数据最终写到哪。
4. `src/memocat/pet.py`：大头模式、拖拽和打开编辑器。
5. `src/memocat/editor.py`：备忘怎样改和怎样画。

## 9. 还没确认的问题

- 在项目根目录执行 `PYTHONPATH=src python -m unittest discover -s tests -v`。打包后还要打开对应安装包并检查 `widget.log`。
- 现有 exe 尚未在 Windows 实机验证。
