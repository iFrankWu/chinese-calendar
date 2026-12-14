# chinese-calendar 知识库

> 本仓库是开源库 [LKI/chinese-calendar](https://github.com/LKI/chinese-calendar) 的内部 fork（GitHub：`iFrankWu/chinese-calendar`，默认分支 `main`）。
> 它把**国务院办公厅每年发布的节假日安排**编码成 Python 数据，提供「某天是否工作日 / 是否节假日 / 是否调休」判定，并附带二十四节气计算。
> 内部用途：作为 A 股「交易日」近似判定的数据源，被 lpc_core / lpc-app / lpc-stock 的运行与回测链路依赖（详见分册 2）。
>
> **代码基线**：`main` @ `4e4aeaf`（2026-12-01，「docs+ci: 支持年份到 2027；CI 增加 Python 3.7 冒烟 job」；`58a0a7c` 合入 2027 数据、`4865314` 把版本升到 1.12.0）。
> 包版本 `chinese_calendar.__version__ = 1.12.0`；数据覆盖 **2004–2027 年**。本知识库位于 `doc/kb/`（首次落地）。

## 1. 分册导航

| 分册 | 文件 | 覆盖内容 | 什么时候看 |
| --- | --- | --- | --- |
| 总索引 | 本文件 | fork 现状、升级流程、消费方总览、待确认汇总 | 第一次进入，或要做年度升级 |
| 1 数据与 API | [01-data-api.md](./01-data-api.md) | 公开 API 语义、数据结构与生成机制、节气计算、版本发布与测试、fork 数据分叉坑 | 改数据、查某天判定依据、跑测试 |
| 2 消费方与边界 | [02-consumers.md](./02-consumers.md) | 各系统消费点清单、内部「交易日」口径、与交易所日历（TradeCal）的偏差、安装形态 | 改交易日逻辑、排查「这天到底开不开盘」 |

## 2. fork 现状（先弄清楚你在跟谁打交道）

- 上游由 Lirian Su（LKI）维护，**数据权威来源是国务院公告**（`scripts/data.py` 每年 docstring 带公告原文和链接；2006–2027 为 gov.cn，2004/2005 引 Wikisource/百度知道）；上游经验是每年 11 月前后随次年公告发新版（CHANGELOG：1.11.0 于 2025-11-04 支持 2026；上游 1.12.1 于 2026-11-05 支持 2027，本 fork 1.12.0 于 2026-12-01 同步该数据）。
- 本 fork 自己的提交共 7 个 + 一次上游合并（`git log --no-merges` 按作者可复核）：
  | 提交 | 日期 | 内容 |
  | --- | --- | --- |
  | `b648ca3` | 2024-02-09 | **手工往 `constants.py` 加一行** `2024-02-09: 春节`——因为当天 A 股休市但不在国务院 2024 放假名单里（提交说明「2024年2月9日A股不开盘」） |
  | `6f1accb` | 2024-04-27 | README 加本地安装说明（`pip install .`），只动 README |
  | `2de68af` | 2024-12-31 | README 加升级后验证用例说明（2024-02-09 A 股不开盘），只动 README |
  | `58a0a7c` | 2026-12-01 | `scripts/data.py` 增加 `_2027`（国务院 2027 放假安排） |
  | `4865314` | 2026-12-01 | `__version__` 1.11.0 → 1.12.0，`setup.py` 显式 `python_requires>=3.7` |
  | `8433bcc` | 2026-12-01 | `tests/test_generation.py` 改 fork 安全比对，补 2027 与 2/9 补丁回归 |
  | `4e4aeaf` | 2026-12-01 | CI 增加 Python 3.7 冒烟 job；CHANGELOG/README 年份口径更新 |
- ⚠️ `b648ca3` 只改了**生成产物** `constants.py`，没同步改生成器 `scripts/data.py`（其 `_2024` 仍是官方口径 `rest(2,10).to(2,17)`）。`tests/test_generation.py` 已在 `8433bcc` 改为 fork 安全比对：重新生成后**剔除 2/9 补丁再比对**，并在 `finally` 恢复补丁、断言补丁仍在——当前测试**是绿的**；但直接 `make fmt`/重新生成仍会静默冲掉 2/9 补丁。详见分册 1 §5。
- 同步方式：直接 merge 上游 `LKI:master`（`413209f`，1.11.0）；2026-12-01 的 4 个提交把基线推到「基于上游 1.12.x + 保留 fork 补丁与 2027 数据 + 本 fork 版本 1.12.0 + fork-safe 测试」。

## 3. 消费方总览（细节见分册 2）

```text
                    chinese_calendar（本库，import 名 chinese_calendar）
                          is_holiday / is_workday / get_holiday_detail ...
                                     ▲
        ┌────────────────────────────┼─────────────────────────────┐
  lpc_core（共享库）            lpc-app（期货 CTA）              lpc-stock（股票）
  vnpy.trader.date_util        lpc_cta/stock/util.py、          requirements/setup 声明依赖；
  DateUtil.is_trade_day        lpc_cta/stock/common_util.py      install.sh 两个 PyPI 名都装；
  lpc/stock/util.py            （同名 is_trade_day 拷贝）        跨春节回归（旧用例已不在 main）
  lpc/stock/common_util.py     run_once/sync_main_continuous.py  需手工验证 2024-02-08 → 2024-02-19
  （CommonUtil/Util.is_trade_day、  的下一交易日与节前夜盘规则，
   get_next_tradedays 等，被        注释明言「不查交易日历库」
   lpc-stock 运行时直接使用）   backtest/axle_trade_count_analysis
```

## 4. 年度升级流程（老规矩，五步）

1. 每年 11 月前后，国务院发布次年放假安排 → 上游 LKI 发新版（关注 upstream release）。
2. 本 fork `git merge LKI:master`（保留 fork 的 README 定制；数据冲突以**上游+2/9 类交易所实况补丁**为准逐个核对）。
3. 升 `chinese_calendar/__init__.py` 的 `__version__`（唯一版本源，setup.py / bumpversion 都读它）。
4. 目标机器本地安装：`cd chinese-calendar && pip install .`（fork 未发布 PyPI；README 口径）。
5. 验证：跑 `tests/`（当前全绿）；跨春节回归改为手工验 `get_next_tradetime('2024-02-08') == 2024-02-19`——`lpc_stock/test/chinese_calendar_test.py` 在当前 main 已不存在（见分册 2 §2）。

## 5. 【待确认】汇总

1. 线上各机器实际装的是哪份：PyPI 上游包（`chinesecalendar` 或 `chinese_calendar` 两个名都指向上游）还是本 fork 本地 `pip install .`？三处 `requirements.txt` 全部不锁版本（`lpc-stock/requirements-test.txt` 另钉 `chinesecalendar==1.12.0`，仅测试环境），漂移风险无法从仓库判断。
2. `lpc-stock/install.sh` 同时 `pip install chinese_calendar` 与 `pip install -U chinesecalendar`（两个 PyPI 发行名、同一个 import 包名）——保留哪个、要不要锁版本、要不要改私有源/直接装 fork。
3. fork 的 2/9 手工补丁要不要回填 `scripts/data.py`（当前 `test_generation` 已绿，靠 fork-safe 比对；回填后产物==脚本==公告），还是改走「交易所日历数据覆盖层」的正式方案？
4. lpc_core 内并存的 `TradeCal`（tushare 交易所日历）与 chinese_calendar 两套交易日口径，哪些链路必须以哪个为准（当前运行链路事实用 chinese_calendar，见分册 2）。
5. 数据上限已是 **2027 年**（`is_workday(2027-01-04)` 实测可用），**2028-01-01 起**才会抛 `NotImplementedError`。上游 1.12.1（2026-11-05，支持 2027、要求 Python≥3.10）与本 fork 1.12.0（支持 Python≥3.7）数据面相当、打包/版本门槛不同；需要确认的是下一年度升级由谁、何时做（跨年 cron / 常驻进程都在射程内），以及 2/9 补丁是否继续手工打。
6. lpc_core `vnpy/trader/trade_calendar.py` 硬编码了 tushare token（值不录）——要不要迁到配置/环境变量？lpc_core 尚无 `doc/kb`，本项暂挂此处（分册 2 §3）。
