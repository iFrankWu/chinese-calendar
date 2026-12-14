# -*- coding: utf-8 -*-
"""2027 年节假日数据校验。

数据同步自上游 1.12.1，依据国办发明电〔2026〕10号：
元旦 1/1-1/3；春节 2/5-2/13（1/31、2/14 补班，2/11-2/12 调休）；清明 4/3-4/5；
劳动节 5/1-5/5（5/8 补班，5/5 调休）；端午 6/9；中秋 9/15；
国庆 10/1-10/7（9/26、10/9 补班，10/6-10/7 调休）。
同时锁住两件事：年份闸门延伸到 2027，以及 fork 的 2024-02-09 补丁不能被同步冲掉。
"""
from __future__ import absolute_import, unicode_literals

import datetime
import unittest

from chinese_calendar import Holiday, get_holiday_detail, is_holiday, is_in_lieu, is_workday

D = datetime.date


class Year2027Tests(unittest.TestCase):
    def test_new_years_day(self):
        # 元旦：1月1日（周五）至3日（周日）放假
        for day in (1, 2, 3):
            self.assertTrue(is_holiday(D(2027, 1, day)))
            self.assertEqual(get_holiday_detail(D(2027, 1, day)), (True, Holiday.new_years_day.value))
        self.assertTrue(is_workday(D(2027, 1, 4)))  # 1月4日周一上班

    def test_spring_festival(self):
        # 春节：2月5日（除夕）至13日放假调休，共9天
        for day in range(5, 14):
            self.assertTrue(is_holiday(D(2027, 2, day)))
            self.assertEqual(get_holiday_detail(D(2027, 2, day))[1], Holiday.spring_festival.value)
        # 1月31日、2月14日两个周日补班
        for date in (D(2027, 1, 31), D(2027, 2, 14)):
            self.assertEqual(date.weekday(), 6)
            self.assertTrue(is_workday(date))
            self.assertEqual(get_holiday_detail(date), (False, Holiday.spring_festival.value))
        # 2月11、12日是法定调休
        self.assertTrue(is_in_lieu(D(2027, 2, 11)))
        self.assertTrue(is_in_lieu(D(2027, 2, 12)))
        self.assertFalse(is_in_lieu(D(2027, 2, 9)))

    def test_tomb_sweeping_day(self):
        # 清明：4月3日（周六）至5日（周一）放假
        for day in (3, 4, 5):
            self.assertTrue(is_holiday(D(2027, 4, day)))
            self.assertEqual(get_holiday_detail(D(2027, 4, day))[1], Holiday.tomb_sweeping_day.value)
        self.assertTrue(is_workday(D(2027, 4, 6)))
        self.assertFalse(is_in_lieu(D(2027, 4, 5)))  # 无调休

    def test_labour_day(self):
        # 劳动节：5月1日（周六）至5日放假调休，5月8日（周六）上班
        for day in range(1, 6):
            self.assertTrue(is_holiday(D(2027, 5, day)))
            self.assertEqual(get_holiday_detail(D(2027, 5, day))[1], Holiday.labour_day.value)
        self.assertEqual(D(2027, 5, 8).weekday(), 5)
        self.assertTrue(is_workday(D(2027, 5, 8)))
        self.assertTrue(is_in_lieu(D(2027, 5, 5)))

    def test_dragon_boat_festival(self):
        # 端午：6月9日（周三）放假1天，前后照常上班
        self.assertTrue(is_holiday(D(2027, 6, 9)))
        self.assertEqual(get_holiday_detail(D(2027, 6, 9)), (True, Holiday.dragon_boat_festival.value))
        self.assertTrue(is_workday(D(2027, 6, 8)))
        self.assertTrue(is_workday(D(2027, 6, 10)))

    def test_mid_autumn_festival(self):
        # 中秋：9月15日（周三）放假1天
        self.assertTrue(is_holiday(D(2027, 9, 15)))
        self.assertEqual(get_holiday_detail(D(2027, 9, 15)), (True, Holiday.mid_autumn_festival.value))
        self.assertTrue(is_workday(D(2027, 9, 14)))
        self.assertTrue(is_workday(D(2027, 9, 16)))

    def test_national_day(self):
        # 国庆：10月1日（周五）至7日放假调休，9月26日、10月9日两个周末补班
        for day in range(1, 8):
            self.assertTrue(is_holiday(D(2027, 10, day)))
            self.assertEqual(get_holiday_detail(D(2027, 10, day))[1], Holiday.national_day.value)
        self.assertEqual(D(2027, 9, 26).weekday(), 6)
        self.assertEqual(D(2027, 10, 9).weekday(), 5)
        self.assertTrue(is_workday(D(2027, 9, 26)))
        self.assertTrue(is_workday(D(2027, 10, 9)))
        self.assertTrue(is_in_lieu(D(2027, 10, 6)))
        self.assertTrue(is_in_lieu(D(2027, 10, 7)))

    def test_year_gate(self):
        # 数据边界扩到 2027：年内在闸门内，2028 与 2003 仍然拒绝
        self.assertTrue(is_workday(D(2027, 12, 31)))  # 12月31日是周五
        with self.assertRaises(NotImplementedError):
            is_holiday(D(2028, 1, 1))
        with self.assertRaises(NotImplementedError):
            is_workday(D(2003, 12, 31))

    def test_fork_patch_2024_02_09_kept(self):
        # 同步 2027 数据不得冲掉 fork 补丁：2024-02-09 A股休市，按节假日处理
        self.assertTrue(is_holiday(D(2024, 2, 9)))
        self.assertFalse(is_workday(D(2024, 2, 9)))
        self.assertEqual(get_holiday_detail(D(2024, 2, 9)), (True, Holiday.spring_festival.value))
