"""桌面猫头的空闲动作。只使用相对位置和单调时钟，不记录鼠标轨迹。"""
import math
import random
from typing import NamedTuple

from .interaction import ease


REST_AFTER = 75  # 沿用原有小猫的休息间隔（秒）。


class IdleFrame(NamedTuple):
    gaze: tuple = (0, 0)
    ear: tuple = (0, 0)
    angle: float = 0.
    drop: float = 0.
    closed: float = 0.
    asleep: bool = False


class HeadIdle:
    def __init__(self, now):
        self.reset(now)

    def reset(self, now):
        self.active = now
        self.moved = now
        self.previous = None
        self.next_ear = now + random.uniform(14, 28)
        self.side = random.choice((-1, 1))
        self.wake_start = now
        self.waking = 0.
        self.frame = IdleFrame()

    def wake(self, now):
        closed = self.frame.closed
        self.reset(now)
        self.waking = closed

    def sample(self, now, offset, hovering):
        # offset 为鼠标到猫头中心的逻辑像素距离。
        distance = math.hypot(*offset)
        if self.previous != offset:
            self.moved = now
            self.previous = offset
        if hovering or distance < 96:
            if now - self.active >= REST_AFTER:
                self.wake(now)
            self.active = now
        age = now - self.active
        if age >= REST_AFTER:
            t = age - REST_AFTER
            closed = ease(t, 0, 1.8)
            self.frame = IdleFrame(drop=closed * (2 + math.sin(t * 1.8)),
                                   closed=closed, asleep=t >= 1.8)
            return self.frame

        # 鼠标静止后回正；限制瞳孔偏移，避免碰到眼眶。
        dx, dy = offset
        focus = (1 - ease(now - self.moved, .7, 1.6)) / max(100., distance)
        target = (12 * dx * focus, 10 * dy * focus)
        gaze = tuple(round(a + (b - a) * .4) if abs(b - a) > 1.25 else round(b)
                     for a, b in zip(self.frame.gaze, target))
        t = now - self.next_ear
        ear, angle = 0, 0.
        if t >= 1.4:
            self.next_ear = now + random.uniform(14, 28)
            self.side = random.choice((-1, 1))
        elif t >= 0:
            ear = self.side * round(4 * (ease(t, 0, .16) - ease(t, .16, .46)))
            angle = self.side * 4 * (ease(t, 0, .45) - ease(t, .75, 1.4))
        opening = self.waking * (1 - ease(now - self.wake_start, 0, .28))
        if opening:
            angle = 2 * math.sin(math.pi * opening)
        self.frame = IdleFrame(gaze, (max(0, -ear), max(0, ear)), angle, 2 * opening, opening)
        return self.frame
