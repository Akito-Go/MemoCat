# -*- coding: utf-8 -*-
"""闲逛重采：源帧 24-42 全帧不抽样（18 帧 @24fps）+ L/R 镜像，丝滑化。"""
import os
import sys

sys.path.insert(0, r"D:\workbuddy产出成果\MemoCat-main\scripts")
# 复用 resample_hd 的管线函数
import importlib.util
spec = importlib.util.spec_from_file_location(
    "rh", r"D:\workbuddy产出成果\MemoCat-main\scripts\resample_hd.py")
# resample_hd 顶层会执行全量采样，不能直接 import——改用函数复制：
# 直接内联管线（与 resample_hd 相同的函数）
exec(open(r"D:\workbuddy产出成果\MemoCat-main\scripts\resample_hd.py",
          encoding="utf-8").read().split('print("加载绿幕 MP4')[0])

OUT_JSON = r"D:\workbuddy产出成果\MemoCat-main\_resample_frames.json"
data = json.load(open(OUT_JSON, encoding="utf-8"))

path = os.path.join(OUT_DIR, "px_stroll_green.mp4")
frames = load_frames(path, step=1)
seg = frames[24:42]                       # 18 帧全取（0.75s 行走段）
bbs, bgs = bboxes_and_bg(seg)
max_w = max(b[2] - b[0] for b in bbs)
max_h = max(b[3] - b[1] for b in bbs)
win_w, win_h = max_w + 50, max_h + 50
left = []
for f, bb, is_bg in zip(seg, bbs, bgs):
    g = sample_fixed_window(f, is_bg, bb, win_w, win_h)
    left.append(clean_grid(g))
right = [[row[::-1] for row in g] for g in left]
data["strollL"] = left
data["strollR"] = right
json.dump(data, open(OUT_JSON, "w"))
print("闲逛重采完成: %d 帧/侧（24fps 全帧，乒乓循环用）" % len(left))
