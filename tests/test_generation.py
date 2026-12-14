# -*- coding: utf-8 -*-
"""常量文件重新生成的一致性测试。

上游原版做法是"重新生成后对比 constants.py 文件字节"，在 fork 里有两个问题：
1. 重新生成会把手工补丁（2024-02-09）从文件里静默冲掉，测试本身就是一次破坏性写入；
2. 补丁必然导致字节不一致，测试在 fork 上恒红。

本版本改为：生成到内存比对、finally 恢复原文、允许的差异以补丁清单显式登记。
清单之外出现任何差异（无论丢失还是多余）都会失败。
"""
from __future__ import absolute_import, unicode_literals

import datetime
import importlib.util
import unittest

from chinese_calendar.constants import Holiday, holidays, in_lieu_days, workdays
from chinese_calendar.scripts import _get_constants_file_path, generate_constants

# fork 手工维护、重新生成不会带上的节假日条目。
# 2024-02-09 A股休市，fork 按节假日处理；上游数据里不存在该条目。
FORK_PATCHED_HOLIDAYS = {
    datetime.date(year=2024, month=2, day=9): Holiday.spring_festival.value,
}


def _load_constants(file_path):
    """把生成出来的 constants.py 按路径加载成模块，供逐字典比对

    :param file_path: constants.py 的路径（生成结果已写入该文件）
    :rtype: 带 holidays / workdays / in_lieu_days 三个 dict 的模块
    """
    spec = importlib.util.spec_from_file_location("regenerated_constants", file_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class GenerationTests(unittest.TestCase):
    def test_generate_constants(self):
        file_path = _get_constants_file_path()
        # 1. 先备份 fork 版原文，测试无论如何结束都要恢复，避免生成动作洗掉手工补丁
        with open(file_path, "rb") as f:
            original = f.read()
        # 2. 重新生成并加载结果（生成器直接写源文件，所以比对必须包在 try 里）
        try:
            generate_constants()
            regenerated = _load_constants(file_path)
        finally:
            with open(file_path, "wb") as f:
                f.write(original)
        # 3. 生成结果应等于 fork 数据去掉登记在册的手工补丁；workdays/in_lieu 无补丁，须完全一致
        expected_holidays = {k: v for k, v in holidays.items() if k not in FORK_PATCHED_HOLIDAYS}
        self.assertEqual(regenerated.holidays, expected_holidays)
        self.assertEqual(regenerated.workdays, workdays)
        self.assertEqual(regenerated.in_lieu_days, in_lieu_days)
        # 4. 补丁必须仍存在于 fork 数据里，且文件恢复原样（生成器写的就是源文件）
        for date, holiday_name in FORK_PATCHED_HOLIDAYS.items():
            self.assertEqual(holidays.get(date), holiday_name)
        with open(file_path, "rb") as f:
            self.assertEqual(f.read(), original)
