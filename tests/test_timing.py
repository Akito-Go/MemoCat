"""时间识别和筛选使用固定的本地时间，覆盖跨日和时间边界。"""
from datetime import datetime, timedelta
import unittest

from memocat.timing import read_time, matches_time


class TimingTests(unittest.TestCase):
    now = datetime(2026, 12, 31, 10, 25)  # 周四

    def test_explicit_times(self):
        for text, title, when in [
            ("10分钟后喝水", "喝水", self.now + timedelta(minutes=10)),
            ("半小时后取快递", "取快递", self.now + timedelta(minutes=30)),
            ("两小时后看锅", "看锅", self.now + timedelta(hours=2)),
            ("下午3点开会", "开会", datetime(2026, 12, 31, 15)),
            ("明早9点交报告", "交报告", datetime(2027, 1, 1, 9)),
            ("明天 下午 3 点开会", "开会", datetime(2027, 1, 1, 15)),
            ("周五下午5点发周报", "发周报", datetime(2027, 1, 1, 17)),
            ("下周一上午九点一刻，开会", "开会", datetime(2027, 1, 4, 9, 15)),
            ("明天下午三点半开会", "开会", datetime(2027, 1, 1, 15, 30)),
            ("2027年1月5日 15:05 买礼物", "买礼物", datetime(2027, 1, 5, 15, 5)),
        ]:
            with self.subTest(text=text):
                result = read_time(text, self.now)
                self.assertEqual((result.title, result.when), (title, when))

    def test_unknown_or_past_keeps_original(self):
        for text in ("1月5日买礼物", "3点开会", "今天早上8点交报告", "今天25:00开会",
                     "明天15:70开会", "2月30日14:00开会", "明天15:00到16:00开会",
                     "明天早上9点或10点开会", "明早9点", "0分钟后喝水", "明晚12点睡觉", "明天下午三点左右出门"):
            with self.subTest(text=text):
                parsed = read_time(text, self.now)
                self.assertEqual(parsed.title, text)
                self.assertIsNone(parsed.when)
                self.assertTrue(parsed.warning)
        self.assertFalse(read_time("整理下午3点的会议记录", self.now).warning)

    def test_time_filters(self):
        for dt, done, expected in [
            (None, False, [0]), (self.now, True, [0, 1]),
            (self.now - timedelta(seconds=1), False, [0, 1, 2]),
            (self.now - timedelta(days=1), False, [0, 2]),
            (self.now - timedelta(days=1), True, [0]),
            (self.now + timedelta(hours=1), False, [0, 1, 3]),
            (self.now + timedelta(days=6), False, [0, 3]),
            (self.now + timedelta(days=7), False, [0, 3]),
            (self.now + timedelta(days=7, seconds=1), False, [0]),
        ]:
            item = {"remindAt": int(dt.timestamp() * 1000) if dt else None, "done": done}
            self.assertEqual([i for i in range(4) if matches_time(item, i, self.now)], expected)
