"""保留旧版食物和爱心像素素材。全身动画帧已包含这些效果。"""
from PyQt5.QtGui import QColor

FOOD_PX = 6

# 小鱼（朝左，银蓝色，带鳍尾）
_SP_FISH = [
    "...ddd......",
    ".ddffddd....",
    "dflfffffdd..",
    "dfeffffftttd",
    ".ddffffftttd",
    "...dddd.dd..",
    "............",
]
PAL_FISH = {
    "d": QColor("#3d6f8e"),   # 描边
    "f": QColor("#8fc9e8"),   # 鱼身
    "l": QColor("#dcf2ff"),   # 高光
    "t": QColor("#6aa9cd"),   # 尾鳍
    "e": QColor("#22323f"),   # 鱼眼
}

# 猫粮碗（堆着小颗粒）
_SP_BOWL = [
    "............",
    "..kKk..Kk...",
    ".kKkKkkKkK..",
    "dddddddddddd",
    "dCCcccccccdd",
    ".dcccccccdd.",
    "..dddddddd..",
]
PAL_BOWL = {
    "d": QColor("#3f6683"),   # 碗沿描边
    "c": QColor("#6fa8c9"),   # 碗身
    "C": QColor("#a9d3e8"),   # 碗身高光
    "k": QColor("#b5763c"),   # 猫粮颗粒
    "K": QColor("#8a5326"),   # 颗粒暗部
}

# 鸡腿（左肉右骨）
_SP_CHICK = [
    "..ddd.......",
    ".dmmmd......",
    "dmmlmmd.....",
    "dmmmmmd.....",
    ".dmmmdddd...",
    "..dddbbbbd..",
    "......bb....",
]
PAL_CHICK = {
    "d": QColor("#8a5a2b"),   # 描边
    "m": QColor("#d99a4e"),   # 肉
    "l": QColor("#f0c37c"),   # 焦香高光
    "b": QColor("#f6f1e0"),   # 骨头
}

FOOD_SPRITES = {
    "fish": (_SP_FISH, PAL_FISH),
    "bowl": (_SP_BOWL, PAL_BOWL),
    "chicken": (_SP_CHICK, PAL_CHICK),
}

# 爱心粒子（吃完满足时飘起）
_SP_HEART = [
    ".dd.dd.",
    "dppdppd",
    "dpppppd",
    ".dpppd.",
    "..dpd..",
    "...d...",
]
PAL_HEART = {"d": QColor("#d4547a"), "p": QColor("#f488ac")}
