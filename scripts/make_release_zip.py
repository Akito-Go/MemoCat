# -*- coding: utf-8 -*-
"""MemoCat 完整打包：代码+动画+exe，排除备忘录个人数据与开发垃圾文件。"""
import os
import zipfile

ROOT = r'D:\workbuddy产出成果\MemoCat-main'
OUT = r'D:\workbuddy产出成果\MemoCat_完整打包_20261231.zip'

EXCLUDE_DIRS = {'.git', 'build', 'dist', '__pycache__', '.workbuddy'}
EXCLUDE_FILES = {'memos.json', 'memos_mirror.json', 'widget.log', 'memos.json.tmp'}

def skip_file(name):
    if name in EXCLUDE_FILES or name.startswith('memos.json.bak'):
        return True
    if name.startswith('_') and not name.endswith('.py'):            # 调试临时图
        return True
    if name.startswith('preview_'):     # 预览图
        return True
    if name.startswith('crop_') or name.startswith('hd_') or name.startswith('frame0_'):
        return True
    if name.endswith('.pyc'):
        return True
    return False

count = 0
total = 0
with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    # 1) exe 放最顶层
    exe = os.path.join(ROOT, 'dist', '猫咪备忘录.exe')
    z.write(exe, '猫咪备忘录.exe')
    count += 1
    total += os.path.getsize(exe)

    # 2) 使用说明
    readme = """MemoCat 备忘录小猫 - 使用说明
====================================

【快速运行】
双击"猫咪备忘录.exe"即可，无需安装 Python。
备忘录数据自动生成在 exe 旁边的 memos.json（本包不含个人数据）。

【功能】
- 悬停猫头：弹出备忘录面板浏览待办
- 双击猫头：打开编辑器
- 右键猫头：喂食、玩毛线球、退出
- 拖拽猫头：移动位置
- 大头模式：桌面显示三花猫头（每 2-5.5 秒眨眼一次），动作已封存
- 紧急待办角标显示在猫头右上角

【开机自启】
方法一：把 scripts/launch_cat.vbs 的快捷方式放进
        shell:startup 文件夹（资源管理器地址栏输入 shell:startup 回车）
方法二：以管理员运行 scripts/install.py 或 install_watchdog.py

【源码运行】
需要 Python 3 + PyQt5：
    pip install PyQt5
    python widget.py
或 PYTHONPATH=src python -m memocat

【目录说明】
- 猫咪备忘录.exe  免安装主程序
- src/            源码（含动画帧数据、贴图资源）
- scripts/        打包/安装/素材处理等工具脚本
- assets/         图标等资源
- archive/        历史素材归档

【注意】
- 升级 exe 时不要覆盖 memos.json（备忘录数据）
- 界面风格：牛皮纸暖棕黄
"""
    z.writestr('使用说明.txt', readme)
    count += 1

    # 3) 项目文件（排除规则）
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [dn for dn in dirnames if dn not in EXCLUDE_DIRS and not dn.startswith('MemoCat_完整打包_')]
        for fn in filenames:
            if skip_file(fn):
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, ROOT)
            z.write(full, os.path.join('MemoCat-main', rel))
            count += 1
            total += os.path.getsize(full)

print('打包文件数:', count)
print('原始体积: %.1f MB' % (total / 1048576))
print('压缩包: %s (%.1f MB)' % (OUT, os.path.getsize(OUT) / 1048576))
