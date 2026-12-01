# 分册 2 · 消费方与边界

> 消费点均在 `/home/ubuntu/multica_workspace/` 各仓源码核对；行号以 2026-12 检出的工作区为准，可能随提交漂移，以符号名为准查找。

## 1. 内部「交易日」口径（最重要的一个函数）

全系统共用同一段逻辑（lpc_core 三处 + lpc-app 一处拷贝，实现完全相同）：

```python
# lpc_core/lpc/stock/common_util.py CommonUtil.is_trade_day（Util.is_trade_day、
# lpc-app lpc_cta/stock/common_util.py 同款）
if is_holiday(start) or start.weekday() == 5 or start.weekday() == 6:
    return False
return True
```

即 **交易日 = 周一~周五 且 非法定节假日**（`is_holiday` 已含普通周末，weekday 判断是显式冗余）。两个推论（均已实测）：

- **调休上班的周六不是交易日**：如 2026-10-10（国庆补班周六）`is_workday=True` 但 `weekday()==5` → `is_trade_day=False`。与 A 股「调休周末不开盘」一致，口径正确。
- 2024-02-09（除夕）在本 fork 数据里是节假日 → 非交易日，与 A 股实际休市一致。这条是 fork 存在的原因（总索引 §2），也有回归用例守着（§4）。

## 2. 消费点清单

### lpc_core（被 lpc-stock / lpc-app 运行时 import 的共享库）

| 位置 | 内容 |
| --- | --- |
| `vnpy/trader/date_util.py` | `from chinese_calendar import is_holiday`；`DateUtil.is_trade_day()` 同款判定， vnpy 层的交易日入口 |
| `lpc/stock/common_util.py` | `CommonUtil.is_trade_day`；`get_week_last_trade_day / get_month_last_trade_day` 直接以 `is_trade_day` 步进，`get_next_tradedays / get_pre_tradedays` 经 `_should_skip_trade_day`（同款核心判定 + 传股票 vt_symbol 时额外跳过全日停牌日） |
| `lpc/stock/util.py` | `Util.is_trade_day` 同款；旁边 `is_trade_day_v1` 是**查交易日历库（DB）的旧实现，已整体注释掉**——口径切换到 chinese_calendar 的历史痕迹 |
| `lpc/stock/cta_util.py` | K 线时间锚定全套（`get_next_tradetime / get_pre_tradetime / round_to_near_cycle / 夜盘归属` 等）经 `_next_tradedays/_pre_tradedays` → `CommonUtil`，最终落在本库口径上；带 `lru_cache` |

### lpc-app（期货 CTA）

| 位置 | 内容 |
| --- | --- |
| `lpc_cta/stock/common_util.py` | `is_trade_day` 同款完整拷贝（lpc-app 侧唯一一份；与 lpc_core 双份维护，改动要同步） |
| `lpc_cta/stock/util.py` | 只 import `is_holiday`：`_trade_days`（:296）内联同款谓词生成日期列表；`is_trade_day_v1`（:315）委托 **本文件并不存在的 `Util.is_trade_day`**——真调用即 `AttributeError`（潜在坑；现存调用点 :1167/:1170/:1238 全被注释，暂时踩不到） |
| `lpc_cta/run_once/sync_main_continuous.py` | `_next_trade_date_strictly_after`（:1536）docstring 明言「**只用 CommonUtil.is_trade_day（chinese_calendar），不查交易日历库**；最多向后看 40 天，覆盖春节长假」；`_night_evening_open` 节前夜盘规则（法定节假日前最后一个工作日晚不开夜盘、周五且下周一开则开）建立在其上 |
| `lpc_cta/backtest/axle_trade_count_analysis.py` | `_is_holiday` 辅助函数（:175）函数内 import `is_holiday`，`except Exception → False`（库不可用/越界年份时一律当非节假日）——回测统计脚本的宽容降级，消费链路里独有 |

### lpc-stock（股票）

- 依赖声明：`requirements.txt` 与 `setup.py install_requires` 均列 `chinese-calendar`（**不锁版本**）。
- `install.sh`：`pip install chinese_calendar` 与 `pip install -U chinesecalendar` **两个发行名都装**（上游双名发布，见分册 1 §5；装出来的 import 包同名）。实际运行时经 lpc_core 的 `vnpy.trader.*` / `lpc.stock.*` 间接使用。
- 回归测试：`lpc_stock/test/chinese_calendar_test.py::test_20240209_no_trade` 断言 `Util.get_next_tradetime('2024-02-08') == 2024-02-19`（跨 2/9 除夕～2/17 春节、2/18 补班周日，下一交易日 2/19）。⚠️ 但该用例现在传 `vt_symbol=None`，而 `cta_util.get_next_tradetime` 开头就对 `vt_symbol is None` 抛 `ValueError`——用例大概率已经跑不过，「有回归守着」名存实亡。【待确认：修用例还是废弃】。fork README 写的路径 `lpc/test/chinese_calendar_test.py` 也过时了，以仓库现路径为准。

## 3. 与交易所日历（TradeCal）的边界

lpc_core 里并存第二套机制：`vnpy/trader/trade_calendar.py TradeCal` —— 从 tushare `trade_cal` 拉交易所官方日历（类里硬编码了 tushare token——暴露事实，值不录；lpc_core 尚无 `doc/kb`，此暴露项未在任何知识库挂账，本册补记为待确认项），首次访问走网络后进程内缓存。**chinese_calendar 是本地查表近似，TradeCal 才是交易所权威**；当前运行链路（§1/§2）事实以 chinese_calendar 为准，`is_trade_day_v1`（DB 日历版）注释退役。

近似与权威的已知偏差（口径盲区，不是 bug）：

| 类型 | 例 | 后果 |
| --- | --- | --- |
| 交易所临时休市（非国务院假日） | **2022-11-30 全国哀悼日，A 股全天休市（公开事实；本库及消费方仓库内该日均无任何标记）**，实测 `is_workday=True` → `is_trade_day=True` | 哀悼日当天策略会照常跑「交易日」逻辑。库本身无法承载这类日期，只能靠上游收录或交易所日历兜底 |
| 除夕补丁类 | 2024-02-09 官方名单无、A 股休市 | 本 fork 用手工数据解决（也造成分册 1 §5 的分叉坑） |
| 调休上班周六 | 2026-10-10 等 | 无偏差：weekday 判断已排除 |

结论：**回测/资金流等必须精确的判定，宁可再对一次 TradeCal/交易所日历**；chinese_calendar 适合「无网络、批量、日历级」的判定。两者以谁为准尚未收口（总索引待确认 4）。

## 4. 升级后的验证清单（合并到消费侧）

1. `python -c "from chinese_calendar import is_workday, __version__; print(__version__)"` 确认装的是预期版本。
2. 跑本仓 `tests/`（注意 `test_generation` 在当前 fork 必红，属已知）。
3. 跑 `lpc-stock/lpc_stock/test/chinese_calendar_test.py`。
4. 手工边界：新年首个工作日、春节收假首日、最近一个调休周六（`is_workday=True 且 is_trade_day=False`）。
5. 若消费机器可能跨零点常驻：确认升级发生在旧年 12 月 31 日之前（`_validate_date` 的年份闸门，分册 1 §1）。
6. 若选择直接升上游 **1.12.1**（2026-11-05，已支持 2027）：确认运行环境 Python ≥3.10（1.12.x 起 `requires_python>=3.10`）；同时 2/9 补丁会被覆盖——要么继续手工打（fork 路线），要么接受 2024-02-09 判定翻回 True 并同步处理依赖它的口径。

## 5. 风险备忘

- 版本漂移：requirements 不锁版本 + 双发行名 + fork 不上 PyPI ⇒ 各机器版本是否一致，仓库层面不可证（总索引待确认 1/2）。
- 双份拷贝：lpc-app 与 lpc_core 各有一份 `is_trade_day`，未来改口径要同时动手，否则股票/期货两侧口径劈叉。
- 上游断供风险：上游靠维护者个人跟踪国务院公告；若停更，内部需要自己扩 `scripts/data.py`（届时先把 2/9 类补丁回填，避免生成时冲掉）。
