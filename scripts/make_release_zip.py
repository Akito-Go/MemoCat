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
    z.write(os.path.join(ROOT, 'assets', '使用说明.txt'), '使用说明.txt')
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
