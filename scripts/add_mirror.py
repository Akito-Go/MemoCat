# -*- coding: utf-8 -*-
"""store.py 加跨盘镜像：每次保存同步一份到 D 盘项目目录。"""
MIRROR = r"D:\workbuddy产出成果\MemoCat-main\memos_mirror.json"

src = open(r"D:\workbuddy产出成果\MemoCat-main\src\memocat\store.py",
           encoding="utf-8").read()

old = '''    tmp = DATA + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tmp, DATA)'''
new = '''    tmp = DATA + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tmp, DATA)
    # 跨盘镜像：同步一份到项目目录（C 盘误删/损坏时 D 盘有底）
    try:
        mirror = MIRROR_PATH
        with open(mirror, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
    except Exception:
        log("mirror write failed")'''
assert old in src, "write_doc 未匹配"
src = src.replace(old, new, 1)

# MIRROR_PATH 常量放 config 引入之后
old2 = "from .config import DATA, LOG"
assert old2 in src
src = src.replace(old2, old2 + '\n\nMIRROR_PATH = r"' + MIRROR + '"', 1)

import ast
ast.parse(src)
open(r"D:\workbuddy产出成果\MemoCat-main\src\memocat\store.py",
     "w", encoding="utf-8", newline="\n").write(src)
print("跨盘镜像已加，语法 OK")
