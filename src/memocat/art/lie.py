# -*- coding: utf-8 -*-
"""趴下休息帧。"""
from .palette import CW, CH

#      参考图原生像素块 4px、约 48 格宽 —— 老画布 25 格时分辨率腰斩，怎么画都"不像猫"；
#      现在 50 格终于能 1:1 对上，耳朵 / 闭眼线 / 白脸 / 尾巴 / 背上条纹这些细节才留得住。
#      A 帧贴底放；B 帧整体上移 1 行 = 呼吸。
_LIE_ROWS = [
    "..............KKKKK...............................",
    ".................KK...............................",
    "..........KKK...KKK...............................",
    ".........KKKK...KP................................",
    "...........PK.KKKKK...............................",
    "....KKKK...K......................................",
    "....KKKK..KKK..........KKKKKKKKKK.................",
    "......KK.KKKK.........KKKKKKKKKKK.................",
    ".....KK.............KKKKOKKKKKKKKKKK..............",
    "....KKKK.........KKKOOOOOOOOOKKKKKKKKK............",
    "...............KKKKOOKOOOOOOOOKKKKKKKKKK..........",
    "..............KKKKKOKKKOOOOOOOKKKKKKKKKK..........",
    ".............KKKKKKOOOOOOOOOOOKKKKKKKKKKK.........",
    "...........KKKKKKKKOOOOOOKOOOOKKKKKKOOOOKKK.......",
    ".......KKKKKKKKKKKKKKKKKKOOOOKKKKKKOOOOOOKKK......",
    "......KKKKKKKKKKKKKKKKKKKKKKKKKKKKOKOOOOOKKK......",
    "KKKKKKKKKKKKKKKKKKKKKKKKOKKKKKKKKKKOOOOOOKKK......",
    "OOKKKKKKKKKKKKKKKKKKKKKOOKKKKKKKKKKKOOOOOKKKK.....",
    ".OKKKKKKKKKKKKKKKKKKKOOOKKKKKKKKKOOOOOOOOKKKKK....",
    "..OOKKKKKKKKKKKKKKKKKKOKKKKKKKKOOKKOOOOOKKKKKKK...",
    "...OKKKKKKKKKKKKKKKKKKKKKKKKKKKOOKOOOKOKKKKOKKKK..",
    "....KKKKKKKKKKKKKKKKKKKKKKKKKKOOOOOOOOKKKOOOKKKKK.",
    "....KKKKKKKKKKKKKKKKKKKKKKKKKKKOOOOOOKKKOOKKKKKKK.",
    "...KKKKKKKKKKKKKKKKKKKKKKKKKKKKOOOOOOKKKOKKKKKKKKK",
    "...KKKKKKKKKKKKKKKKKKKKKKKKKKKKKKOOOOOOOOKKKKKKKKK",
    "...KKKKKWWWKWWWKKKKKKKKKKKKKKKKKKKKKKOKKKKKKKKKKKK",
    ".KKWOKKKKKKWKWWKKKKKKKWWOKKKKKKKKKKKKKKKKKKKKKKKKK",
    ".KKWOKKKKOKOKOOKKKKKKWWOOOKKKKKKKKKKKKKKKKKKKKKKKK",
    ".KKWOOKKOOOOOOKKKKKKWWOOOOOKKKKKKKKKKKKKKKKKKKKKK.",
    "...KKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKKK..",
    "............................KKKKKKKKKKKKKKKKKK....",
    "..........................KKKKKKKKKKKKKKKKKK......",
    "..........................KKKKKKKKKKKKKKKKKK......",
    "..........................KKKKKKK.................",
    "............................KKK...................",
]
FRAME_LIE = ["." * CW] * (CH - len(_LIE_ROWS)) + list(_LIE_ROWS)
FRAME_LIE_B = ["." * CW] + FRAME_LIE[:-1]      # 整体上移 1 行 = 呼吸起伏
