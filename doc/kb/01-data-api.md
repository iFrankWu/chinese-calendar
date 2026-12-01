# 分册 1 · 数据与 API

> 核对入口：`chinese_calendar/__init__.py`、`utils.py`、`constants.py`、`solar_terms.py`、`scripts/data.py`。版本 1.11.0。

## 1. 公开 API（`chinese_calendar/__init__.py` 的 `__all__`）

| API | 语义 | 备注 |
| --- | --- | --- |
| `is_workday(date)` | 是否上班日 | `date in workdays`（调休上班）**或**（周一~周五 且 不在 `holidays`）；接受 `datetime`（自动 `.date()`） |
| `is_holiday(date)` | 是否放假 | 就是 `not is_workday(date)`——**普通周末也是 True** |
| `is_in_lieu(date)` | 是否「因法定节假日而调休」的日子 | `date in in_lieu_days` |
| `get_holiday_detail(date)` | `(是否节假日, 节日名或 None)` | 实测返回 value 字符串如 `(False, 'Spring Festival')`（调休上班日）；非节日返回 `(False, None)`，普通周六 `(True, None)`。第二项不是枚举对象，比对用 `calendar.Holiday.xxx.value` |
| `get_dates / get_holidays / get_workdays(start, end, include_weekends=…)` | 区间取日期/放假日/上班日 | `get_holidays`、`get_workdays` 支持剔除普通周末 |
| `find_workday(delta_days=0, date=None)` | 从锚点找第 N 个上班日 | `0`=今天或其后第一个上班日，`-1`=往前 |
| `get_solar_terms(start, end)` | 区间内二十四节气 | 返回 `[(date, 节气名)]` |
| 数据对象 `holidays / workdays / in_lieu_days / Holiday` | 直接暴露的原始数据 | 见 §2 |

**入参校验（`utils._validate_date`）**：类型必须是 `date/datetime`；年份必须在 `holidays` 键的 min/max 之间（当前 **2004–2026**），否则抛 `NotImplementedError("no available data for year …")`。这就是 2027 年 1 月 1 日全体炸响的引信。

## 2. 数据结构（`constants.py`，文件头注明 generated）

- `holidays: dict[date, Holiday]` — 放假日 → 所属节日；当前 622 条。
- `workdays: dict[date, Holiday]` — **调休上班**的周末 → 为它补班/它为它让路的节日；150 条。
- `in_lieu_days: dict[date, Holiday]` — 调休放假日，151 条（`in` 判定行为同 set）。
- `Holiday(Enum)`：`(英文名, 中文名, 法定天数)`，如 `spring_festival = "Spring Festival", "春节", 3`。
- 数据是**扁平三路字典**，判定全 O(1) 查表，无网络、无 IO。

## 3. 数据生成机制（年度数据从哪来）

`scripts/data.py` 用 `Arrangement` DSL 逐年誊写国务院公告（每个 `_YYYY` 函数的 docstring 保留公告原文 + 原文链接；2006–2026 为 gov.cn，2004 引 Wikisource、2005 引百度知道）：

```python
self.year_at(2026) \
    .nyd().rest(1, 1).to(1, 3).work(1, 4).in_lieu(1, 2) \
    .sf().rest(2, 15).to(2, 23).work(2, 14).work(2, 28).in_lieu(2, 20).in_lieu(2, 23) \
    .tsd().rest(4, 4).to(4, 6) \
    .ld().rest(5, 1).to(5, 5).work(5, 9).in_lieu(5, 5) \
    .dbf().rest(6, 19).to(6, 21) \
    .maf().rest(9, 25).to(9, 27) \
    ...
```

- 节日用缩写选择器：`nyd` 元旦 / `sf` 春节 / `tsd` 清明 / `ld` 劳动节 / `dbf` 端午 / `maf` 中秋 / `nd` 国庆，另有历史性的 `afd`（2015 反法西斯战争胜利 70 周年）（`Holiday` 枚举的缩写）。
- `rest(m,d)` 含当日；`.to(m,d)` 把区间一直填到 **d 当天（闭区间）**——2026-01-03（周六）、2024-02-17 等连休日实际都在 holidays 里，周末被覆盖也照写；`work(...)` 进 `workdays`；`in_lieu(...)` 进 `in_lieu_days`。
- 生成：`python chinese_calendar/scripts/__init__.py`（`make fmt` 会自动执行），把三路字典渲染成 `constants.py` 全文。
- **正确性闸门**：`tests/test_generation.py` 重新生成并与仓库内 `constants.py` 比字节——上游靠它保证「产物==脚本==公告」。本 fork 因手工补丁（§5）该测试必红。
- `make test` = flake8 + isort/black 检查 + pytest；CI（`.github/workflows/build.yml`）Python 3.8–3.12 矩阵，3.10 跑全量 `make test`。
- 上游动态（2026-12 查证 PyPI）：上游已发 **1.12.1**（2026-11-05，数据支持到 **2027**，且从 1.12.x 起 `requires_python>=3.10`），本 fork 基线（1.11.0）已落后——2027 年一跨，未升级环境全体判定函数抛 `NotImplementedError`，升级窗口已经开始计时；升级时注意消费方 Python 版本是否 ≥3.10。

## 4. 二十四节气（`solar_terms.py` + `get_solar_terms`）

- 非查表：`get_solar_terms(start, end)` 用**通式寿星公式 `[Y×D+C]-L`**（Y=年后两位，D=0.2422，L=Y/4，小寒/大寒/立春/雨水用 (Y-1)/4），**按月推进**逐月算该月各节气（`SOLAR_TERMS_MONTH`），世纪常数表 `SOLAR_TERMS_C_NUMS` 按 2000 年前后取 C（2000 年的小寒/大寒/立春/雨水特例用 20 世纪值），再叠加世纪修正表 `SOLAR_TERMS_DELTA`。24 节气枚举带中英文名。
- 年份闸门独立于节假日数据：**start/end 年份须在 1900–2100**，否则 `NotImplementedError("only year between [1900, 2100] supported")`——2027 年节假日判定炸了也不影响节气还能算。
- 公式法近似（docstring 只链接了公式出处，未声明精度），不是权威万年历；用于节气的策略如需精确值请自行抽查。

## 5. 版本、发布与 fork 的数据分叉坑（本仓库最重要的两条）

**版本与发布**：
- `chinese_calendar/__init__.py.__version__` 是唯一版本源；`setup.py` 的 `name="chinesecalendar"`、版本 import 自它；`setup.cfg` bumpversion 只管这一个文件，tag=版本号。
- `make release`：`sdist bdist_wheel`（universal wheel）→ 先用 `chinesecalendar` 名打包，再 `sed 's/chinesecalendar/chinese_calendar/g' setup.py` 用 **`chinese_calendar` 名再打一份**，两份一起 `twine upload`——所以 PyPI 上 `chinesecalendar` 与 `chinese_calendar` 两个发行名都是上游在发。
- `.github/workflows/release.yml`：推 tag 即由 CI 发布。**本 fork 没有上游 PyPI 凭据，严禁在 fork 上手动跑 `make release`/推 tag**（一旦有凭据就是覆盖上游官方包的路径）。fork 的交付方式只有「merge 上游 + 机器本地 `pip install .`」。

**数据分叉坑（实测复核，2025-11 基线）**：
- `b648ca3` 往 `constants.py` 手加 `2024-02-09: 春节`（A 股除夕休市，官方放假名单没有这天），但 `scripts/data.py::_2024` 保持官方口径 `rest(2,10).to(2,17)`。
- 后果 1：`tests/test_generation.py` 在本 fork **失败**（实测断言差异就是 `day=9` 这一行）；fork 仓库的 Actions 大概率未开启【待确认，本地无法查证 GitHub 设置】，所以没人看见。
- 后果 2：任何人执行 `make fmt` / 重新生成都**静默冲掉 2/9 补丁**，`is_trade_day(2024-02-09)` 会翻回 True，lpc-stock 的跨春节回归（分册 2 §4）随即失败。
- 补充事实：本库**没有**任何正向断言守着 2/9（`tests/test_basics.py` 只有 49 行，不含该日期；三个 fork 提交除 `b648ca3` 外都只动了 README）。补丁的唯一「守门人」是 fork README 里的验证说明和 lpc-stock 那个疑似失效的用例（分册 2 §2）。
- 处置建议（未定，总索引待确认 3）：要么把补丁回填进 `_2024` 脚本（数据即代码，红转绿）；要么接受分叉并在 README 立字据。

## 6. 已知事实速查（实测，2025-11 基线）

| 断言 | 实测结果 |
| --- | --- |
| 数据范围 | 2004–2026（年份区间；库内最晚放假日为 2026-10-07） |
| `is_workday(2024-02-09)`（除夕，A股休市） | `False`（fork 补丁生效中） |
| `is_workday(2026-10-10)`（国庆调休周六上班） | `True` |
| `is_in_lieu(2026-02-20)` | `True` |
| 数据量 | holidays 622 / workdays 150 / in_lieu_days 151 |
| 越界年份 | `is_workday(2027-01-04)` → `NotImplementedError` |
