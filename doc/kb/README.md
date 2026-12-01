# chinese-calendar 知识库

> 本仓库是开源库 [LKI/chinese-calendar](https://github.com/LKI/chinese-calendar) 的内部 fork（GitHub：`iFrankWu/chinese-calendar`，默认分支 `master`）。
> 它把**国务院办公厅每年发布的节假日安排**编码成 Python 数据，提供「某天是否工作日 / 是否节假日 / 是否调休」判定，并附带二十四节气计算。
> 内部用途：作为 A 股「交易日」近似判定的数据源，被 lpc_core / lpc-app / lpc-stock 的运行与回测链路依赖（详见分册 2）。
>
> **代码基线**：`master` @ `413209f`（2025-11-13，「Merge branch 'LKI:master' into master」，即同步了上游 1.11.0：支持 2026 年节假日）。
> 包版本 `chinese_calendar.__version__ = 1.11.0`；数据覆盖 **2004–2026 年**。本知识库位于 `doc/kb/`。

## 1. 分册导航

| 分册 | 文件 | 覆盖内容 | 什么时候看 |
| --- | --- | --- | --- |
| 总索引 | 本文件 | fork 现状、升级流程、消费方总览、待确认汇总 | 第一次进入，或要做年度升级 |
| 1 数据与 API | [01-data-api.md](./01-data-api.md) | 公开 API 语义、数据结构与生成机制、节气计算、版本发布与测试、fork 数据分叉坑 | 改数据、查某天判定依据、跑测试 |
| 2 消费方与边界 | [02-consumers.md](./02-consumers.md) | 各系统消费点清单、内部「交易日」口径、与交易所日历（TradeCal）的偏差、安装形态 | 改交易日逻辑、排查「这天到底开不开盘」 |

## 2. fork 现状（先弄清楚你在跟谁打交道）

- 上游由 Lirian Su（LKI）维护，**数据权威来源是国务院公告**（`scripts/data.py` 每年 docstring 带公告原文和链接；2006–2026 为 gov.cn，2004/2005 引 Wikisource/百度知道）；上游经验是每年 11 月前后随次年公告发新版（CHANGELOG：1.11.0 于 2025-11-04 支持 2026）。
- 本 fork 自己的提交只有 3 个 + 一次上游合并（`git log --no-merges` 按作者可复核）：
  | 提交 | 日期 | 内容 |
  | --- | --- | --- |
  | `b648ca3` | 2024-02-09 | **手工往 `constants.py` 加一行** `2024-02-09: 春节`——因为当天 A 股休市但不在国务院 2024 放假名单里（提交说明「2024年2月9日A股不开盘」） |
  | `6f1accb` | 2024-04-27 | README 加本地安装说明（`pip install .`），只动 README |
  | `2de68af` | 2024-12-31 | README 加升级后验证用例说明（2024-02-09 A 股不开盘），只动 README |
- ⚠️ `b648ca3` 只改了**生成产物** `constants.py`，没同步改生成器 `scripts/data.py`（其 `_2024` 仍是官方口径 `rest(2,10).to(2,17)`）。实测后果：`tests/test_generation.py`（重新生成并比对字节）在本 fork **必红**；重新生成数据会把 2/9 补丁冲掉。详见分册 1 §5。
- 同步方式：直接 merge 上游 `LKI:master`（413209f）。除上表差异外，代码与上游 1.11.0 一致。

## 3. 消费方总览（细节见分册 2）

```text
                    chinese_calendar（本库，import 名 chinese_calendar）
                          is_holiday / is_workday / get_holiday_detail ...
                                     ▲
        ┌────────────────────────────┼─────────────────────────────┐
  lpc_core（共享库）            lpc-app（期货 CTA）              lpc-stock（股票）
  vnpy.trader.date_util        lpc_cta/stock/util.py、          requirements/setup 声明依赖；
  DateUtil.is_trade_day        lpc_cta/stock/common_util.py      install.sh 两个 PyPI 名都装；
  lpc/stock/util.py            （同名 is_trade_day 拷贝）        lpc_stock/test/chinese_calendar_test.py
  lpc/stock/common_util.py     run_once/sync_main_continuous.py  做跨春节下一交易日回归
  （CommonUtil/Util.is_trade_day、  的下一交易日与节前夜盘规则，
   get_next_tradedays 等，被        注释明言「不查交易日历库」
   lpc-stock 运行时直接使用）   backtest/axle_trade_count_analysis
```

## 4. 年度升级流程（老规矩，五步）

1. 每年 11 月前后，国务院发布次年放假安排 → 上游 LKI 发新版（关注 upstream release）。
2. 本 fork `git merge LKI:master`（保留 fork 的 README 定制；数据冲突以**上游+2/9 类交易所实况补丁**为准逐个核对）。
3. 升 `chinese_calendar/__init__.py` 的 `__version__`（唯一版本源，setup.py / bumpversion 都读它）。
4. 目标机器本地安装：`cd chinese-calendar && pip install .`（fork 未发布 PyPI；README 口径）。
5. 验证：跑 `tests/`；再看 lpc-stock 的 `lpc_stock/test/chinese_calendar_test.py`（断言跨春节下一交易日 `2024-02-08 → 2024-02-19`；注意该用例现在传 `vt_symbol=None`，与现行签名冲突，见分册 2 §2 告警）。

## 5. 【待确认】汇总

1. 线上各机器实际装的是哪份：PyPI 上游包（`chinesecalendar` 或 `chinese_calendar` 两个名都指向上游）还是本 fork 本地 `pip install .`？三处 `requirements.txt` 全部不锁版本，漂移风险无法从仓库判断。
2. `lpc-stock/install.sh` 同时 `pip install chinese_calendar` 与 `pip install -U chinesecalendar`（两个 PyPI 发行名、同一个 import 包名）——保留哪个、要不要锁版本、要不要改私有源/直接装 fork。
3. fork 的 2/9 手工补丁要不要回填 `scripts/data.py`（修红 `test_generation`），还是改走「交易所日历数据覆盖层」的正式方案？
4. lpc_core 内并存的 `TradeCal`（tushare 交易所日历）与 chinese_calendar 两套交易日口径，哪些链路必须以哪个为准（当前运行链路事实用 chinese_calendar，见分册 2）。
5. 硬事实：数据上限 2026 年，2027-01-01 起所有判定函数直接抛 `NotImplementedError`。**上游已发 1.12.1（2026-11-05，支持到 2027，要求 Python≥3.10）**，升级窗口已开；需要确认的是升级动作由谁、何时做（跨年 cron / 常驻进程都在射程内），以及第 3 步 2/9 补丁是否继续手工打。
