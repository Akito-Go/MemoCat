# MemoCat 开发指导

MemoCat 用一个 PyQt5 进程管理桌面三花猫、悬停面板、原生编辑器和到期提醒。所有入口共用本地 `memos.json`。默认只运行桌面应用，传入 `--web` 可启用本机网页编辑器。

```text
python widget.py 或 猫咪备忘录.app / .exe
  ↓
单实例守卫（本机套接字 MemoCatWidget）
  ↓
桌面小猫（--web 可选启用本地 HTTP）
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

等价入口是 `PYTHONPATH=src python -m memocat`。首次启动时小猫出现在屏幕右下角，之后恢复上次拖动的位置，`widget.log` 里有 `cat shown` 和 `started via PyQt5`。重复启动时，第二个进程通知已有实例显示小猫后退出。传入 `--web` 时只请求开启网页。

改完界面后用源码启动看，不要先打包。打包只在要交出 `dist/` 里的安装包时做。

## 2. 用户从哪里进来

日常入口是 `widget.py`。没被打包时，它把 `src/` 插进导入路径，再调用 `memocat.app.run`。打包后没有源码树，PyInstaller 直接带上 `memocat` 包。

| 入口 | 行为与代码位置 |
|---|---|
| 悬停面板 | `panel.py` 根据备忘数量调整高度，支持快速记录、完成与撤销、显隐完成项。面板与编辑器共用 `reminders.py` 的条目右键菜单。 |
| 猫头互动 | `pet.py` 处理单击摸头、右键喂食和玩毛线球。`idle.py` 管理视线、动耳、歪头和空闲休息。`interaction.py` 管理动作进度、道具、气泡和完成反馈。拖动中断互动，到期提醒优先。 |
| 位置与显隐 | `placement.py` 记录拖动位置并处理屏幕变化。`app.py` 的 `PetVisibility` 管理隐藏和托盘恢复。重启默认显示。 |
| 编辑器 | 双击、右键、托盘和面板的「打开编辑器」共用 `editor.py` 的 `open_editor()`。 |
| 快速记录与搜索 | `timing.py` 解析标题开头的时间并筛选提醒。`editor.py` 的 `TimeHint` 仅供新建弹窗和快速记录共用，手动选时优先。搜索匹配标题和备注。 |
| 常驻与提醒 | `reminders.py` 的 `HeadNote` 展示一条未完成备忘，面板、互动和提醒优先。`ReminderCard` 合并到期事项，可逐条完成或延后。 |
| 角标 | `pet.py` 统计全部未完成事项，超过 99 条显示 `99+`。紧急或到期待办触发红色角标。 |

`settings.py` 提供猫头大小、安静模式和找回小猫。大小、安静模式、位置和面板的「隐藏完成」偏好由 `QSettings("MemoCat", "widget")` 保存，备忘内容由 `store.py` 管理。

## 3. 谁保存备忘

`src/memocat/store.py` 读写 `memos.json`。写入先落独立的 `memos.json.tmp-*.tmp`，回读核对后再替换原文件。只有首次运行且没有备份痕迹时才初始化空列表。文件损坏、无法访问或主文件缺失但已有备份时，阻止保存并提示检查原件。

双击打开的是进程里的 Qt 窗口，不再调用浏览器。仅指定 `--web` 时启动本地 HTTP，用来提供 `assets/web/index.html` 和 `/api/memos`。四个端口从 `18765` 试到 `18768`，必须独占绑定。Windows 上如果打开地址复用，两个程序会抢同一个端口。四个端口都失败时，仅停用本轮 HTTP 服务。桌面小猫、原生编辑器与提醒继续运行。

提醒由应用启动时的 `ReminderService` 负责，启动时补查一次，之后每 30 秒检查一次。读入 ISO 8601 和毫秒时间戳时统一按毫秒处理，单纯读取不改写文件。桌面与网页共用存档锁，网页携带读取时的 ETag 保存，过期时返回 412。

`onHead` 标记常驻备忘，独立于列表置顶的 `pinned`。完成或删除时清除展示。通过 `store.snooze()` 延后时，在锁内核对当前记录和原提醒，更新 `remindAt` 并重置 `notified`。关闭卡片不改变待办。点击系统通知时清空筛选，显示未完成事项。

主要代码：

```text
src/memocat/store.py
src/memocat/server.py
src/memocat/config.py
assets/web/index.html
```

## 4. 数据放在哪

不同运行方式的默认目录如下。

- 源码运行：项目根目录的 `memos.json`、`widget.log`
- Windows 安装包：exe 旁边。`scripts/install.py` 另把 `index.html` 复制到同一层
- macOS 安装包：`~/Library/Application Support/MemoCat`。页面打进 .app，不跟备忘放一起

启动时由 `location.load()` 读取默认目录中的 `.memocat-location.json`，进入桌面或网页服务前生效。当前数据路径以 `store.DATA` 和 `store.MIRROR_PATH` 为准，日志和网页不迁移。所有读写和 `location.move_to()` 共享 `store.lock`。

核对切换路径时使用独立临时目录。覆盖中文路径、已有目标、默认目录被改动、断开的自定义目录及恢复默认路径。缺失自定义主文件时禁止创建空表。路径记录和 `MemoCat-before-restore-*` 归档属于本地数据，不进 Git 或安装包。

`backup.py` 在主文件成功保存后额外写入独立版本。仅在配置过的专用目录中轮转 5 份自动版本，手动和恢复前副本不轮转。显式恢复先核对预览和当前内容，保护原件后才原子替换主文件。普通保存仍然遵守损坏保护。测试用临时目录隔离路径配置和备份，不要将 `.memocat-backup.json` 或 `MemoCat-Backups*` 加入发行包。

`conflicts.py` 检测常见同步副本，并用 `QLockFile` 协调共享文件系统写入。不要把这个锁当成跨云盘的分布式锁。桌面修改须保留 `read_doc()` 返回的原始版本，网页整表写入须携带 `If-Match`。测试缺失版本、过期版本和副本阻断时分别检查 HTTP 428、412、409。恢复和迁移也必须核对副本。通过显式确认处理冲突，不自动合并或删除副本。

自定义目录中每个安装的写入历史按随机标识分开轮转。不要跨设备同步默认目录中的 `.memocat-device.json`。用两个隔离默认目录和同一个临时数据目录验证，禁止用用户存档模拟冲突。

升级只覆盖程序。已有的 `memos.json` 不要覆盖。数据、日志、轮转备份、镜像和 `dist/`、`build/` 都不进 git。

## 5. 改界面时不要踩的坑

编辑器投影用 `QRectF`。`paintEvent` 里创建的 `QPainter` 必须在结束时 `end()`。漏导入或中途异常，会让窗口绘制把整个进程打崩，表现就是双击猫之后马上退出。面板里同样的投影已经导入了 `QRectF`，改的时候两边一起看。

### 猫头、表情和图标

`src/memocat/head.py` 按 360 × 343 的设计稿绘制三花猫。`_face()` 缓存底图和耳朵姿态，动耳只重绘耳根以上的局部。`_eye()` 绘制眼睑和随视线移动的瞳孔、高光。睁眼和半闭眼保留双点高光，自然闭眼为下弯弧线，开心闭眼为上扬弧线。闭眼时应露出连续毛斑和腮红，避免用纯色椭圆遮盖眼区。

- 桌面猫用 `expression()` 渲染眨眼和互动。编辑器、弹窗和托盘用 `open_head()` 取睁眼帧。
- `scripts/build_exe.py` 和 `scripts/build_mac.py` 分别从 `head_image()` 生成 `build/app.ico` 和 `build/mac-*/AppIcon.icns`。修改仓库里的静态图标不会改变已打包的程序。
- 修改猫头后，核对四种表情的耳根、脸颊、下巴和眼区外像素，并检查桌面小尺寸、编辑器、弹窗与托盘。

同步 README 和完整源码包的图标时，在项目根目录安装 PyQt5、Pillow 后执行以下命令。两份静态文件都从程序的睁眼帧导出。

```bash
python -c "from scripts.build_exe import make_ico; from shutil import copyfile; copyfile(make_ico(), 'assets/app.ico')"
python -c "import sys; sys.path.insert(0, 'src'); from PyQt5.QtWidgets import QApplication; from memocat.head import open_head; app = QApplication([]); sys.exit(0 if open_head().save('assets/logo.png') else 1)"
```

### 历史动画与像素回退

像素帧在 `src/memocat/art/`。`widget.py` 仍导出 `PALETTE`、`CW`、`CH`、`FRAME_SIT`、`FRAMES`、`BallWidget`，因为打包和预览脚本还从这里拿。预览时钟要改 `memocat.pet.time`，只改 `widget.time` 不会让猫的动画停在你指定的时刻。

```bash
python scripts/render_previews.py
```

输出会覆盖 `assets/preview/` 下的历史 GIF。预览脚本单独启用全身模式，请在临时副本中运行。

源码访问 `FRAMES` 或渲染全身动作时才载入 `art/animations.py`。Windows 和 Mac 桌面构建均排除该模块，保留像素猫头回退。将来恢复全身模式时同时移除两个构建脚本中的对应排除项。

`scripts/launch_cat.vbs` 是带 BOM 的 UTF-16 LE。用普通 UTF-8 保存会让 Windows 脚本宿主直接报错。

## 6. 怎样打包

产品名跟安装包一致：`猫咪备忘录.exe`、`猫咪备忘录.dmg`，磁盘映像里是 `猫咪备忘录.app`。包标识是 `com.memocat.desktop`。

Mac 打包使用独立的 `build/mac-*` 目录。应用签名和 DMG 校验通过并发布成功后只清理本次目录，失败时按控制台输出的路径排查。不要连带删除其他构建或 Windows 试打包文件。交付前将 `assets/使用说明.txt` 复制到 `dist/`。完整包脚本直接读取同一份原稿和 `dist/` 下的 exe。新增源码或资源目录时，核对 `scripts/make_release_zip.py` 的收集范围。

从 Mac 构建 Windows x64 包时，启动 Docker Desktop 后执行 `python3 scripts/build_windows.py`。输入包含本地未提交改动，先核对 Git 状态。仅测试打包时用 `--output build/windows-check`。脚本在临时目录中运行 Windows 版 `scripts/build_exe.py --wine`，用英文名避开 Wine 的中文路径问题，发布时恢复中文名。工具镜像由 `scripts/Dockerfile.windows` 和脚本内的依赖版本确定。不要把仓库、用户数据或凭据挂进容器。

在 Windows 上原生构建可直接使用下列命令。最后一步会安装程序并设置开机启动，仅在需要安装时执行。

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

## 7. Windows 包验收

1. 核对 x64 GUI 程序、猫头图标、Qt 平台插件、设置、空闲动作、时间识别、提醒等模块和启动日志。Windows 打包只输出 exe，完整源码 ZIP 由 `scripts/make_release_zip.py` 单独生成。
2. 将 exe 放入 Windows 可写的测试目录，启动后检查 `widget.log` 中的 `cat shown`、`started via PyQt5`，确认没有 `EXCEPT` 或 `FATAL`。
3. 检查悬停、拖动、双击打开编辑器和托盘操作。新建测试备忘，关闭并重开，核对保存内容、失败保护和备份轮转。
4. 验证 Ctrl+N、Ctrl+S、Ctrl+F、Ctrl+W 和 Esc，检查快速记录、时间预览、组合筛选、猫头常驻、卡片延后和重启补提醒。安静模式保留到期提醒。
5. 安装版另用 `scripts/install.py` 验证快捷方式、开机启动及升级保留 `%LOCALAPPDATA%\MemoCat` 下的原有数据。原生桌面验收与 Wine 无桌面回归分别记录。

## 8. 建议从哪读

1. `widget.py`：启动入口只有一层转发。
2. `src/memocat/app.py`：单实例、端口、猫和托盘怎样一起起来。
3. `src/memocat/config.py`：数据最终写到哪。
4. `src/memocat/pet.py`：大头模式、拖拽和打开编辑器。
5. `src/memocat/editor.py`：备忘怎样改和怎样画。

## 9. 回归检查

- 在项目根目录执行 `PYTHONPATH=src python -m unittest discover -s tests -v`。打包后还要打开对应安装包并检查 `widget.log`。
- 在 Mac 上用 `python3 scripts/build_windows.py --test-only` 单独执行 Windows 回归。正式跨平台构建也会运行同一批用例。测试清单在 `tests/windows_checks.py`，新增依赖时同步更新 `stage()` 的文件清单。
- Windows 测试使用 Qt 的 `windows` 插件。Qt 5.15.2 的 Windows 消息框需要原生窗口接口，勿改用 `offscreen`。仅在 Wine 容器或离屏测试中模拟激活，原生桌面需等待实际焦点。
- Wine 回归预留 120 秒供容器首次初始化和测试，超时、必要用例跳过或缺少完成标记均中止打包。EXE 只在临时目录内处理到期测试数据，核对原始备份、提醒状态和镜像后再发布。不要将测试数据复制到交付目录。
- 现有 exe 尚未在 Windows 实机验证。
