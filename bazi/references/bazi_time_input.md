# 八字时间输入：农历转换与真太阳时（816 批）

> 本文是 `bazi/scripts/lunar_calendar.py`／`bazi/scripts/true_solar.py` 与
> `bazi/data/lunar/` 数据件的接口说明；机器判据是 `bazi/dev_tools/check_time_input.py`
> 与 `data/rules/layer_contract.json` 的 `time_input` 嵌套键面。

## 历法口径与顺序

1. **历法转换**：农历输入先由 `lunar_calendar.py` 的内嵌年表换算成民用公历日期；
2. **四态归一**：换算后的公历日期进入既有四态时间归一（分钟／时辰／时段／未知）；
3. **真太阳时校正（可选）**：只有显式 `--true-sun` 才在民用时刻之上做经度与均时差校正；
   缺省路径一律按民用时间排盘，不静默校正。

## 农历年表（`data/lunar/lunar_table.json`）

- 表内按月编码每月位长（大月 30 天／小月 29 天）、闰月位、闰月日数与各年春节公历月日；
  转换只做表驱动累加，不含象数判断。
- 支持范围：农历 **1901-01-01 … 2099-12-31**；2100 年及以后不在在册范围，超出一律 rc=2，
  不猜测、不外延。
- 表编码取自 MIT 许可的 cnlunar 0.2.5 在册年表；底层对照香港天文台公历农历对照表。
  归属、版权、来源 URL、取表日期与校验口径见 `data/lunar/ATTRIBUTION.md`；
  MIT 许可证全文见 `data/lunar/LICENSE-cnlunar-MIT`。
- 闰月必须由用户显式给出 `--leap`：该年该月存在闰月而未给标志时，入口拒绝（rc=2），
  不猜平月或闰月；`--leap` 标在非闰月同样 rc=2。

## 真太阳时（NOAA 截断公式）

- 标准经线 ＝ 民用标准时偏移（小时）× 15°；经度差分钟 ＝ 4 ×（经度 − 标准经线）；
  均时差 EoT（分钟，apparent − mean）＝ 9.87·sin(2B) − 7.53·cos(B) − 1.5·sin(B)，
  B ＝ 360/365 ×（年积日 − 81）。
- 地方平时 ＝ 民用时间 ＋ 经度差；真太阳时 ＝ 地方平时 ＋ EoT。
- 近似误差量级：截断公式对每日 EoT 的典型偏差约 ±0.5 分钟；锚点校验门限 ±1.5 分钟。
  公式来源：NOAA Solar Position Calculator（`true_solar.py` 的 `SOURCE_URL`）。
- 标准经线 ＝ **标准时偏移**（不含 DST）× 15°；`true_sun.standard_offset_min` 透出该偏移分钟数。
- 已知时分时，真太阳时推算跨民用日会给 `true_sun_day_crossed` 警告。日界与夜子时口径保持原规则。经度与标准经线偏离超过 120 分钟时给 `true_sun_meridian_mismatch` 提示核对。
- 仅知时辰时，逐分钟核对整个输入区间两端的校正结果，子时查同日首尾两段。若当地日期或时支有多种可能，返回 `pending_supplement` 和候选，请补充时分。未知分钟的分布没有预设，不能按时段长度估算个人概率。

## IANA 时区与历史 DST（时间边界正确性批；双轴口径 2026-11-25）

- `--tz <IANA 时区名>`（例 `Asia/Shanghai`、`America/New_York`）：本地民用钟面经 zoneinfo
  求历史 utcoffset／dst，**拆双轴**后入干支：
  - **instant 轴**（UTC 物理瞬间，`time_base.instant_utc`；折回北京墙钟
    `time_base.instant_beijing_datetime`）：年柱／月柱／交节判定／大运起运岁／流年窗锚。
    节气表恒为北京 naive，比较前先把出生瞬间折到同一物理时间轴，不得把北京时间节气表
    直接与海外本地民用钟面比。
  - **local 轴**（出生地当地标准时＝民用钟面扣 DST，`time_base.local_standard_datetime`）：
    日柱／时柱；真太阳时只在 local 轴上校正。
  - `birth.datetime` 回显用户输入钟面＋tz，不回显折算后的北京时间。
- `time_input.time_base` 记录 `tz`／`utcoffset_min`／`dst_min`／`standard_offset_min`／
  `instant_utc`／`local_standard_datetime`／`instant_beijing_datetime`。DST 生效时发
  `dst_normalized`（注明已回拨分钟数），柱位按标准时定。
- `--tz` 与 `--utc-offset` 不得同时给出（rc=2）；偏移由 IANA 历史规则确定。
- `--utc-offset` 语义为**标准时偏移（不含夏令时 DST）**，东经为正、西经为负。
  中国 1986-05-04…1991-09-15 夏令时窗口内仍给偏移 8 时，只发 `dst_review_cn` 复核警告，
  不改柱。
- **农历海外归属**：农历日按中国民用日（北京日历）解释；折算瞬间后若出生地本地日与中国
  民用日跨日，发 `lunar_date_base_mismatch`，并在 `lunar.birth_local_date` 给本地日；
  日／时柱按本地日、年／月柱按物理瞬间，不静默按北京套海外本地生日。
- 随包 pure-python `tzdata` 2026.6（Apache-2.0；IANA 时区数据库 public domain），
  归属见 `data/runtime_tz/ATTRIBUTION.md`；离线可用，不回写系统时区设置。

## 交节分柱口径（时间边界正确性批）

- 默认 `boundary="instant"`：年柱边界＝立春交节瞬间，月柱边界＝十二月「节」交节瞬间，
  `t < instant` 取前一年／月。`--boundary day`（交节日整日切换）**无古籍明文**，属软件惯例；
  显式选用时发 `boundary_day_no_source` 警告。
- 节气时刻表 `data/solar_terms/solar_terms_table.json`：1900–2100 北京整秒，主源 sxtwl；
  表外年份回退 Meeus 截断式，标 `approx_meeus`（±15 分钟）并发
  `solar_term_precision_approx`，该边界按不确定处理。归属与许可见同目录 README／ATTRIBUTION；
  sxtwl 许可原文 `LICENSE-sxtwl.txt`、lunar-python 许可原文 `LICENSE-lunar-python.txt`
  随表分发于同目录。
- 四态歧义：交节瞬间落在出生时刻不确定窗口内（minute ±1 分钟；branch 时辰两小时窗；
  unknown 当日全天；approx ±15 分钟）时，`calendar_policy.boundary_certainty=ambiguous`，
  `boundary_ambiguities` 列 before／after 两候选；已确定的柱不置空，analyze 层依赖年／月柱的
  派生字段置不可用并写 `undetermined_reason`，不在两候选间静默取一边。

## 边界与诚实标注

- 未知时辰不因农历转换或真太阳时校正伪造时柱；时柱及依赖时柱的字段不产出。
- 具名时区和显式固定偏移都把物理瞬间折为北京标准时比较交节。当地真太阳时只用于日柱与时柱，不平移节气表。
- 仓内分数仍是古籍案例对齐分，不代表现实预测命中率；医疗、法律、投资与重大决策以专业意见为准。
