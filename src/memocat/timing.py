"""本地时间前缀识别及按提醒时间筛选。只接受明确的时间，不补猜缺失的时分。"""
import re
from datetime import datetime, timedelta
from typing import NamedTuple, Optional


class Reading(NamedTuple):
    title: str
    when: Optional[datetime] = None
    warning: str = ""
    prefix: str = ""


_NUM = r"(?:\d{1,3}|[零一二两三四五六七八九十]{1,3})"
_RELATIVE = re.compile(rf"(?:(半)小时|({_NUM})\s*(分钟|分|小时))\s*后")
_DAY = re.compile(r"今天|明天|后天|今(?=早|晚)|明(?=早|晚)|(?:下|本)?(?:周|星期)[一二三四五六日天]|(?:\d{4}年)?\d{1,2}月\d{1,2}[日号]")
_CLOCK = re.compile(
    rf"(?:(凌晨|早上?|上午|中午|下午|晚上?)\s*)?({_NUM})\s*"
    rf"(?:[:：](\d{{2}})|[点时]钟?(半|一刻|三刻|{_NUM}分|\d{{2}})?)")
_ANOTHER = re.compile("|".join((_DAY.pattern, _CLOCK.pattern, _RELATIVE.pattern)))
_DIGITS = "零一二三四五六七八九"


def _number(text):
    if text.isdecimal():
        return int(text)
    text = text.replace("两", "二")
    if "十" in text:
        a, b = text.split("十")
        if len(a) > 1 or len(b) > 1:
            raise ValueError
        return 10 * (_DIGITS.index(a) if a else 1) + (_DIGITS.index(b) if b else 0)
    if len(text) == 2 and text.startswith("零"):
        text = text[1:]
    if len(text) != 1:
        raise ValueError
    return _DIGITS.index(text)


def _date(day, now):
    if "月" in day:
        parts = [int(n) for n in re.findall(r"\d+", day)]
        return datetime(*(parts if len(parts) == 3 else [now.year] + parts))
    if "周" in day or "星期" in day:
        weekday = "一二三四五六日".index(day[-1].replace("天", "日"))
        gap = weekday - now.weekday()
        if day.startswith("下") or (gap < 0 and not day.startswith("本")):
            gap += 7
        return now + timedelta(days=gap)
    return now + timedelta(days={"明": 1, "明天": 1, "后天": 2}.get(day, 0))


def read_time(text, now=None):
    text = text.strip()
    now = now or datetime.now()
    unclear = Reading(text, warning="时间不明确，将按原文保存")
    relative = _RELATIVE.match(text)
    try:
        if relative:
            half, number, unit = relative.groups()
            minutes = 30 if half else _number(number) * (60 if unit == "小时" else 1)
            when = datetime.fromtimestamp(now.timestamp() + minutes * 60)
            end = relative.end()
        else:
            date = _DAY.match(text)
            day = date.group() if date else ""
            clock_text = text[len(day):].lstrip()
            clock = _CLOCK.match(clock_text)
            if not clock:
                return unclear if date else Reading(text)
            period, hour, colon, minute = clock.groups()
            h = _number(hour)
            m = {"半": 30, "一刻": 15, "三刻": 45}.get(minute)
            if m is None:
                m = _number(colon or (minute or "0").rstrip("分"))
            if period:
                if not 1 <= h <= 12 or (h == 12 and period in ("晚上", "晚", "下午")):
                    return unclear
                if period in ("下午", "晚", "晚上", "中午"):
                    if period == "中午" and h not in (12, 1, 2):
                        return unclear
                    h = h % 12 + 12
                elif h == 12:
                    if period != "凌晨":
                        return unclear
                    h = 0
            elif not colon and 1 <= h <= 12:
                return unclear
            when = _date(day, now).replace(hour=h, minute=m, second=0, microsecond=0)
            end = len(text) - len(clock_text) + clock.end()
            if datetime.fromtimestamp(when.timestamp()) != when:
                return unclear
    except (ValueError, OverflowError, OSError):
        return unclear
    rest = text[end:].lstrip(" ，,、:：")
    if not rest or _ANOTHER.search(rest) or re.match(
            r"[\d秒钟刻]|到\d|至\d|[-~～]|[一二三四五六七八九十]+刻|左右|之前|之后|前后", rest):
        return unclear
    if when <= now:
        return Reading(text, warning="时间已过，将按原文保存")
    return Reading(rest, when, prefix=text[:end])


def matches_time(item, index, now):
    if not index:
        return True
    value = item.get("remindAt")
    if value is None:
        return False
    when = datetime.fromtimestamp(value / 1000)
    if index == 1:
        return when.date() == now.date()
    if index == 2:
        return not item.get("done") and when <= now
    return now < when <= now + timedelta(days=7)
