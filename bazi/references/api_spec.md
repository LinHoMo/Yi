# 八字科 API

> **这篇解决什么**：四段契约（chart→analyze→narrate→render）之间**能传什么、不能传什么**的字段级答案。
> 条文与 `SKILL.md` 描述一致，机器判据是 `dev_tools/check_layer_contract.py`（`check.py` 的 `[28]` 小节）
> 与 `data/rules/layer_contract.json`；改层界＝同批改三处（CONTRACT.md ＋ JSON ＋ CHANGELOG）。
> 输出只有机械因子与推演标签，**无命运断言**。

> **记号约定**：反引号只用于契约键／字段名、命令与旗标；取值、枚举、视图名、警告码、
> 类型名一律用粗体或普通文字（例如 **solar**、**hour_unknown**、**summary**），不写反引号。

> **附底本**：`data/sources/ditian_sui_chanwei_dz.dz.txt`（《滴天髓闡微》——本文「从格分级」
> 口径的出处）。本文是接口速查，不载逐字引文与行号锚；该底本仅作口径来源标注，不构成引文回验承诺。

## chart

| 参数 | 类型 | 说明 |
|------|------|------|
| `--datetime` | 字符串 | 出生公历 `YYYY-MM-DD HH:MM`（精确时刻；与 `--date` 互斥） |
| `--date` | 字符串 | 出生日期公历 `YYYY-MM-DD`（时辰未知时只给日期；与 `--datetime` 互斥） |
| `--hour-branch` | 字符串 | 时辰（十二支之一：子／丑／…／亥），须与 `--date` 同给 |
| `--period` | 字符串 | 大致时段：凌晨／上午／下午／晚上；跨多个时辰，**待补参**，不产唯一盘 |
| `--calendar` | 字符串 | **solar**（默认）／**lunar**；**lunar** 须配 `--lunar`，闰月另给 `--leap` |
| `--lunar` | 字符串 | 农历日期 `YYYY-M-D`（仅 `--calendar lunar`）；先换算成民用公历日期再归一 |
| `--leap` | 布尔 | 标记 `--lunar` 所指为闰月；该年该月有闰月而未给标志 → rc=2（歧义不猜） |
| `--true-sun` | 布尔 | 显式启用真太阳时校正；须同时给 `--longitude` 与 `--utc-offset` 或 `--tz`；缺省仍用民用时间 |
| `--utc-offset` | 数值 | **标准时偏移**（小时，东经为正，不含夏令时 DST）；仅 `--true-sun` 时使用 |
| `--tz` | 字符串 | IANA 时区名（例 `Asia/Shanghai`、`America/New_York`）；按历史规则扣除 DST 后归一到标准时；不得与 `--utc-offset` 同给 |
| `--boundary` | 枚举 | **instant**（默认，按交节瞬间分柱）／**day**（交节日整日切换，无古籍明文、软件惯例，发 **boundary_day_no_source**） |
| `--gender` | 字符串 | 男/女（大运顺逆） |
| `--longitude` | 数值 | 可选经度；仅 `--true-sun` 路径参与真太阳时校正；缺开关时仅记录、不校正 |
| `-o` | 路径 | chart JSON |

互斥与拒绝口径：`--datetime` 与 `--date`／`--hour-branch`／`--period` 不得同给（rc=2）；
`--date` + `--period` 返回结构化「待补参」JSON（`requires_confirmation` 为 **true**，列候选时支），
退出码 2，不产唯一盘；农历模式再给 `--datetime`、`--lunar`／`--leap` 脱离农历模式、
`--utc-offset` 脱离 `--true-sun`、`--tz` 与 `--utc-offset` 同给、真太阳时缺经度或偏移、经度／偏移越界，一律 rc=2 且不落盘。
既不传 `--datetime` 也不传 `--date` 时 rc=2 并给出入参提示，不回落到当前时刻，也不静默走未知路径。

输出：`pillars`（四柱干支/纳音/天干十神）、`factors`（藏干十神）、`shensha`、
`ming_shen_gong`、`xunkong`，以及顶层 `input_status`（见下）。时辰未知时 `pillars`／`factors`
只含年月日，`ming_shen_gong={}`，`birth.datetime` 只到日期，**不填 12:00／当前时刻／占位时柱**。

## `input_status` 结构（chart 装配，analyze 透传）

| 字段 | 取值 | 说明 |
|------|------|------|
| `date_calendar` | **solar**／**lunar** | 输入历法；默认 **solar** |
| `time_precision` | **minute**／**branch**／**unknown** | 精确时刻／时辰／日期（时辰未知） |
| `hour_branch` | 支名或 **null** | 已知时辰时的时支；**unknown** 为 **null** |
| `representative_time` | `"HH:MM"` 或 **null** | branch 路径为冻结代表时刻中点；**unknown** 为 **null** |
| `birth_date` | `"YYYY-MM-DD"` | 出生日期；无公历可溯时为空串 |
| `requires_confirmation` | 布尔 | 待补参（时段跨时辰）时为 **true** |
| `candidates` | 支名列表 | 待补参候选时支；其余路径为空表 |
| `warnings[]` | `{code, severity, message, affected_fields, allow_continue}` | 结构化警告（码表见下） |
| `assumptions[]` | `{key, text, impact}` | 已采用的口径假设（如子时 same-day） |
| `limits[]` | 警告码集合 | 触发缩限段的限制码；精确无警告路径为空表 |
| `unavailable_outputs[]` | 键名列表 | 仅 analyze 追加：**unknown** 路径列出被缩限的产物；精确／时辰路径为空表 |

### 十二支代表时刻（branch 路径冻结表）

| 时支 | 代表时刻 | 时支 | 代表时刻 |
|------|----------|------|----------|
| 子 | 00:00 | 午 | 12:00 |
| 丑 | 02:00 | 未 | 14:00 |
| 寅 | 04:00 | 申 | 16:00 |
| 卯 | 06:00 | 酉 | 18:00 |
| 辰 | 08:00 | 戌 | 20:00 |
| 巳 | 10:00 | 亥 | 22:00 |

各取该时辰两小时窗口的中点。子时取 **00:00** 而非 23:xx：本仓日界为 day、子时口径为
same-day（23:00 后仍作当日），23:xx 已属当日晚段；代表时刻取窗口中点 00:00，避免把跨日
交界的 23:xx 误当出生时刻。

### 警告码表（本阶段有真实产出路径的码）

| 码 | 等级 | 触发路径 | 含义 |
|----|------|----------|------|
| **hour_unknown** | high | `--date` 单独给 | 时辰未知：时柱及依赖时柱的命宫、身宫、强弱、喜用不产出 |
| **time_approximate** | medium | `--hour-branch`／`--period` | 仅知时辰：按代表时刻中点推算，起运等精确时刻相关结果为近似 |
| **zi_policy_explicit** | low | 全部产出路径 | 子时口径显式采用 same-day（23:00 后仍作当日） |
| **location_unapplied** | low | 给了 `--longitude` 且未开 `--true-sun` | 经度仅记录，未做真太阳时校正 |
| **limited_reading** | high | **unknown** | 存在高等级输入限制，仅在年月日可读范围内缩限解读 |
| **boundary_near** | medium | 内核报 **near_midnight** 时 | 时刻接近交节／日界，边界归属可能随精确时刻翻转 |
| **boundary_day_no_source** | medium | `--boundary day` 显式选用 | 整日切换口径无古籍明文，属排盘软件惯例，非天文精确口径 |
| **solar_term_precision_approx** | medium | 表外年份回退 Meeus | 交节时刻为截断式近似（±15 分钟），边界归属按不确定处理 |

> 农历／公历混用冲突由 `--calendar` 互斥口径在入参层拒绝；`time_input.warnings` 登记
> **true_sun_day_crossed**（真太阳时跨民用日）、**true_sun_no_time**（时辰未知无可校正时刻）、
> **true_sun_meridian_mismatch**（经度与标准经线偏离 >120 分钟）、**dst_normalized**
> （历史夏令时已回拨为标准时，注明回拨分钟数）、**dst_wall_ambiguous**（钟面落在 DST
> 切换处：重复出现两次或在当地不存在；柱位仍按第一次出现，两候选见 `time_base.dst_fold`）
> 与 **dst_review_cn**（落在中国 1986–1991
> 夏令时窗口，给定偏移未扣 DST，需复核；不改柱）。

### 交节边界与不确定度（`calendar_policy`）

- `boundary`：**instant**（默认）／**day**；`instant_caliber` 记实际采用口径。
- `boundary_certainty`：**certain**／**ambiguous**；**ambiguous** 时 `boundary_ambiguities` 逐条给出
  `kind`（**year**／**month**）、`fields`、`term`、`instant`、`precision`（**table**／**approx_meeus**）、
  `window`、`reason`、`candidates`（**before**／**after** 两候选干支）。
- analyze 层在歧义时把依赖年／月柱的派生字段置不可用，写 `conclusion.undetermined_reason`，
  `conclusion.candidates` 透传两候选；确定的柱不置空，禁止在候选间静默取一边。

### 四态能力矩阵

| 能力 | minute（精确时刻） | branch（时辰） | unknown（日期） | 待补参（时段） |
|------|---|---|---|---|
| 时柱 | 产出 | 按代表时刻产出（近似） | 不产出 | 不产出 |
| 命宫／身宫 | 产出 | 产出（近似口径） | 不可用 | 不产出 |
| 强弱／格局／喜用 | 产出 | 产出（近似口径） | 不产出，`strength` 记为不可用（**available** 为 **false**，**reason** 为 **hour_unknown**） | 不产出 |
| 大运／流年 | 产出 | 产出（起运岁近似） | 不产出 | 不产出 |
| 状态 | `limits=[]` | `limits=[**time_approximate**]` | `limits=[**hour_unknown**, **limited_reading**]` | `requires_confirmation` 为 **true**，rc=2 |

## analyze

输入 chart JSON → `chart_summary` + `conclusion`，另带口径元数据块 `profile`：

| 参数 | 类型 | 说明 |
|------|------|------|
| chart_json | 路径 | chart 段输出 JSON（位置参数；缺省跑内置样例兜底） |
| `-o` | 路径 | analyze JSON（缺省打印 stdout） |
| `--year` | 整数 | 单查该年立春至次年立春的流年及流月。需要公历出生锚点。可识别原问指向的单一年份（含四位中文数字、全角数字及年底/上半年/季度等年内时段写法），明确的公历年与参数冲突时报错。问具体月份/半年/季度时，简答按内核节令表列出所问公历月的月干支，交节前后以具体日期为准。问春节/元宵/端午/中秋等农历节日时，简答按 `data/lunar/lunar_table.json` 给出该节日的公历日期（清明按节气表），并说明流年仍以立春为界。去年、今年、明年、后年以运行地公历年为基准，复现时以显式参数为准。多年份或“某年以前/以后/从某年开始”这类区间逐年指定。 |
| `--profile` | 字符串 | 流派口径 id，取值须在注册面 `data/rules/schools.json` 内；缺省取 default_profile |

`profile` 块字段：

| 字段 | 取值 | 说明 |
|------|------|------|
| `id` | 注册面 profile id | 本次选用口径的 canonical id |
| `source` | **default**／**explicit** | **default**：未传 `--profile`，取注册面默认口径；**explicit**：显式 `--profile` 选用 |
| `implemented` | 布尔 | 该口径注册状态是否为 implemented |
| `decisions` | divergence id 列表 | 该 profile 在 `schools.json` 的 `decisions` 关联的分歧 id |

拒绝口径（rc=2，stderr 可读，不回落默认、不混用、不产出 analyze JSON）：`--profile` 给未登记 id；
已登记但未实现（**registered**）的口径被显式选用——提示「该口径尚未实现，不能选用」，列出其
registered 状态与书证 ref；注册面缺失、默认口径不唯一或 default_profile 与 is_default 不一致。

### 元数据面：`warnings`／`rule_set_version`／`lineage`（808 批）

analyze 顶层另带三个工程元数据键（chart 段不加；不进评分面、不构成推演结论）：

| 键 | 类型 | 说明 |
|------|------|------|
| `warnings` | 数组 | 结构化告警；无告警给 `[]`，不用 `null` 冒充"无"。元素四字段：**code**（稳定码，取自本科 `data/rules/warnings.json` 注册表，未登记的码不得出现）、**severity**（**info**／**notice**／**caution** 三档，是表述强度、非吉凶断语）、**message**（一句话说明，缺省取注册表含义）、**evidence**（指向受影响块／键，无定位依据给 `null`） |
| `rule_set_version` | 字符串 | `<科>.rules@<hash12>`：**引擎实际消费的规则面**逐文件 sha256 再哈希前 12 位——`data/rules/**/*.json` ＋ `data/*.json`（顶层判词／叙述模板／取象表）。哈希和包内规则均排除 expected 前缀的评测门槛及格名见证案例和案例豁免。清单真源＝`scripts/lineage.py` 的 `RULE_GLOBS`；可复现，同一输入两次运行逐字节相同。**口径已扩面，新旧值不可比**（全局审计批次） |
| `lineage` | 块 | 三键：`engine_revision`（随包读取构建提交和脏净标记，科名固定，缺元数据字段时发版本未知告警。源码运行取 git HEAD 短哈希；引擎源码面有未提交改动时加 `-dirty`，源码面＝`lineage.ENGINE_PATHS`；取不到或脏净判不了记 `unknown:<原因>` 并发 `ENGINE_REVISION_UNKNOWN` 告警）、`rule_set_version`（与顶层同值）、`sources_revision`（`data/sources` 清单哈希 `<科>.sources@<hash12>`，未随包附底本标注 `<科>.sources@not-shipped`；取不到记 `unknown:<原因>` 并发 `SOURCES_REVISION_UNKNOWN` 告警） |

- `strength` / `strength_score` / `pattern` / `useful_gods` / `taboo_gods`
- `dayun`：8 步（干支、起止岁、**运干十神**、`approximate`）
  - `start_age` 按年保留一位小数，`start_age_years_decimal` 保留四位。`start_age_months` 和 `start_age_days` 分别为整年后的整月、整月后的余日。按三日一岁、一时辰十日折算，整月按公历推进，余量按每月三十日折算。
  - `start_datetime` 是折算交运时刻（北京时，精确到分钟）。每步从首次交运时刻推进十个公历年。纯四柱缺公历锚点时，默认口径只给运序，起止岁、折算年月日和交运日期均为 `null`，流年为空数组。
- `dayun_liunian` 只列与该流年有交集的运段。年中换运有两条，不在已排运段内或缺日期则留空。
- `liunian` 按指定年列一行，未指定时从出生所属干支年起列十二行。指定年时 `liu_yue` 也按该年年干起寅月。
  - `year`＝**归属公历年（按立春切）**：条目干支所属干支年对应的民用公历年；年号锚点与干支步进统一在同一干支年区间（以立春交节 instant 为界，立春前出生者归属上一公历年）。条目内 `year` 与 `ganzhi` 同锚，不允许互相矛盾。
- `verdicts[]`：机械标签，各带 `basis`
- `方向` 恒为空；`应期` 恒为空
- 透传 chart 的 `input_status`，追加 `unavailable_outputs`；unknown 路径不跑强弱／格局／大运推演

## narrate / render

报告先回答原问题，再按所问内容列依据。交节不确定时并列候选，缺时柱时只读三柱。医疗、法律、投资及重大决策以专业意见为准。配合 `-o` 使用 `--print-brief` 可同时将简答写到终端。

### 报告视图

不传 `--view` 时按原问生成报告。需要完整因子正文可运行 `scripts/narrate.py`。专项视图可选 **summary**、**evidence**、**audit**、**time**，另有分档展示 **default** 和 **full**。
各视图只读同一份 analyze JSON，不调 analyze、不二次计算、不新增吉凶断语。

| 视图 | 要素 | 面向 |
|---|---|---|
| **summary** | 输入质量（精度／警告／限制）→ 核心结构（强弱档／格局／喜用／大运骨架）→ 关键依据（每条带来源标注）→ 边界提醒；先结论后依据 | 普通读者 |
| **evidence** | 四柱、藏干十神、强弱评分、格局与成败、调候、大运、流年、神煞、书源依据，逐项标「来源」 | 希望理解依据的读者 |
| **audit** | 输入假设、warnings 逐条（码／等级／受影响字段／说明）、引文位置、字段来源归类、版本信息（schema／契约 batch）、因输入不确定而不可给的结论 | 复核与开发 |
| **time** | 输入历法／闰月、农历转换结果、时间基准（民用／真太阳时）、时区／标准经线／经度差／均时差／真太阳时、跨日警告、支持范围与来源 | 复核时间口径 |

**四类来源标注口径**：`书源原句`（带《书名》与行号／原文引文）、`引擎映射`（内核／规则表机械推算）、
`解释`（概述改写、结构标签、口径旁证）、`未知`（缺失／不可用）。标注由既有 basis 文案确定性归类，
不另造读数；unknown 盘对应项标「未知／不可用」，不出强弱结论。

命令示例：

| 视图 | 命令 |
|---|---|
| 默认报告（不变） | `python bazi/scripts/render.py /tmp/analyze.json` |
| 摘要视图 | `python bazi/scripts/render.py /tmp/analyze.json --view summary` |
| 证据视图 | `python bazi/scripts/render.py /tmp/analyze.json --view evidence` |
| 审计视图 | `python bazi/scripts/render.py /tmp/analyze.json --view audit` |
| 时间口径视图 | `python bazi/scripts/render.py /tmp/analyze.json --view time` |

## 边界

不产出命运断言；从格已按《滴天髓》分级判（真从/假从/从旺/从强/从气/从势，
`from_kind`／`from_type`），只有灰区例保留 `tentative_special` 标注；起运岁标注 approximate。

## 时区双轴口径（`--tz`）

- **instant 轴**（UTC 物理瞬间）：年柱／月柱／交节判定／大运起运岁／流年窗锚；
- **local 轴**（出生地标准时，扣 DST）：日柱／时柱；真太阳时只在 local 轴校正。
- `birth.datetime` 回显用户钟面＋tz；`time_base` 记 `tz`／`utcoffset_min`／`dst_min`／
  `standard_offset_min`／`instant_utc`／`local_standard_datetime`／`instant_beijing_datetime`。
- **DST 切换处的钟面歧义**：给定钟面重复出现两次（`kind=repeated`）或在当地不存在
  （`kind=nonexistent`）时，`time_base` 另挂 `dst_fold`（`chosen_fold=0` ＋ `candidates`
  两候选，各带 `utcoffset_min`／`dst_min`／`local_standard_datetime`／`instant_utc`），
  并发 `dst_wall_ambiguous`；柱位仍按第一次出现取值，不静默取一边。无歧义不产该块。
- 农历日按中国民用日解释；出生地本地日跨日时发 `lunar_date_base_mismatch` 并给本地日。
- 详细口径见 `references/bazi_time_input.md` 与根 `CONTRACT.md` §四-sexies／§四-ter。

## 命令示例（自仓库根执行）

| 段 | 命令 |
|---|---|
| chart（精确） | `python bazi/scripts/chart.py --datetime "1990-05-20 12:00" --gender 男 -o /tmp/chart.json` |
| chart（时辰） | `python bazi/scripts/chart.py --date "1990-05-20" --hour-branch 午 --gender 男 -o /tmp/chart.json` |
| chart（未知时辰） | `python bazi/scripts/chart.py --date "1990-05-20" --gender 男 -o /tmp/chart.json` |
| analyze | `python bazi/scripts/analyze.py /tmp/chart.json -o /tmp/analyze.json` |
| analyze（显式口径） | `python bazi/scripts/analyze.py /tmp/chart.json --profile bazi.profile.engine_default -o /tmp/analyze.json` |
| narrate | `python bazi/scripts/narrate.py /tmp/analyze.json` |
| render（默认） | `python bazi/scripts/render.py /tmp/analyze.json` |
| render（视图） | `python bazi/scripts/render.py /tmp/analyze.json --view summary|evidence|audit|time` |

不带 `-o` 时各段把结果打到 stdout。回归指纹复现：`python bazi/dev_tools/golden.py verify`。

## 四段职责（判据本体见根 `CONTRACT.md`）

| 段 | 只出 | 不许出 |
|---|---|---|
| chart | 四柱、藏干、纳音、神煞、旬空、命身宫 | 吉凶措辞、格局、喜用 |
| analyze | 强弱、格局、喜忌、大运流年、机械标签 | 成段人话、案例类比 |
| narrate | 因子正文、引文、象层素材、边界声明 | 新结论、内部量化暴露 |
| render | Markdown/HTML 报告骨架与免责提示 | 改写 analyze 的任何键 |

机械结论一律由 Python 产出，LLM 不得心算（AGENTS.md §一.1）；解析失败须如实报「排盘异常」，不得手动替代。

## 数据真源（改文案改这里，不改 py）

- 格局顺逆与引文：`bazi/data/verdicts.json`；调候引文：`bazi/data/tiaohou_quotes.json`
- 十神取象／作用：`bazi/data/liushen_image.json`、`bazi/data/shi_shen_actions.json`
- 纳音性质名：`bazi/data/nayin_quxiang.json`；象层映射与出处：`bazi/data/xiang_layer.json`
- 交付边界声明：`bazi/data/narrative_templates.json`（539 批从 `narrate.py` 原样外置，措辞未改、输出不变）

## 隐私与最少必要原则

- 排盘只采集最少必要信息：出生日期（＋可选时刻／时辰）、性别、可选经度；
  不采集姓名、身份证、联系方式等身份信息。
- 经度仅在显式 `--true-sun` 路径参与真太阳时校正；缺开关时仅作记录字段，不据此反推地理位置。
- `input_status` 只承载排盘口径与输入限制，不写入任何身份标识。

## 报告视图与后续阶段（如实表述）

- 阶段 B（789 批）交付 **JSON 输入状态 + narrate/render 缩限段**；阶段 C（790 批）已交付
  同一 analyze JSON 的 **summary**／**evidence**／**audit** 三视图（见上节）。
- 农历（**lunar**）输入与真太阳时校正已于 816 批交付（显式开关、离线年表、NOAA 截断公式）；
  时区口径：`--tz <IANA>` 经 zoneinfo 解析历史规则、扣除 DST 后归一到标准时；`--utc-offset` 只表示
  标准时偏移（不含 DST），给定时不再做历史 DST 推断。门户页、交互式编排、按警告分级的可视化
  展示仍属后续立项，本批**未实现**，文档与输出不宣称其已完成。

## 口径

仓内一切分数都是**古籍案例对齐分**（引擎输出与古籍案例要点的吻合度，回归审计用），
不是现实命中率；现实侧样本为零。医疗、法律、投资与重大决策请以专业意见为准。

---

## 相关文档

- 同科其他判据：
  - [bazi_shishen_terminology](bazi_shishen_terminology.md)
  - [bazi_nayin_shiyi](bazi_nayin_shiyi.md)
  - [bazi_yue_shi_ge](bazi_yue_shi_ge.md)
  - [bazi_tiaohou](bazi_tiaohou.md)
  - [bazi_liuqin_gongwei](bazi_liuqin_gongwei.md)
  - [bazi_jibing_tizhi](bazi_jibing_tizhi.md)
  - [bazi_qianshi_yanpan](bazi_qianshi_yanpan.md)

> 本文为八字模块接口速查，非预测内容；能力读数与口径以 `CAPABILITY.md` 为准，引用时连同 commit 一起引用。
