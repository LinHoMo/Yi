# 六爻·四段契约 API 速查（`chart` → `analyze` → `narrate` → `render`）

> 本文件是六爻侧四段 CLI 与输出键面的速查契约，判据本体是根 `CONTRACT.md`；
> 注册面口径见 `references/liuyao_school_profiles.md`，机械注册表为
> `data/rules/schools.json` 与 `data/rules/divergences.json`。

> **记号约定**：`code`／`value` 等单引号词是**占位符**（调用方替换为实值，不要照抄字面量）；反引号只用于契约键与命令行参数名；枚举值用加粗，如 **coin**。

## 目录

- [通用约定](#通用约定)
- [chart](#chart)
- [analyze](#analyze)
- [narrate](#narrate)
- [render](#render)
- [命令示例](#命令示例)
- [边界与纪律](#边界与纪律)

## 通用约定

- **四段单向流动**：`chart`（装卦排盘）→ `analyze`（结构化推演）→ `narrate`（正文叙述）→ `render`（简答、Markdown 与 HTML呈现）；下游只读上游 JSON，不回改。
- **机械运算归代码**：起卦、装卦、世应、六亲、六神、旬空、旺衰、动变、应期由代码完成；象数解读交叙述层。
- 所有 JSON 中文 UTF-8、缩进 2；`-o` 缺省时打印 stdout。
- 失败退出码：参数解析错误沿用 argparse 默认；口径选择拒绝为 **rc=2**（见 analyze 段）。

## chart

输入起卦参数 → chart JSON（装卦排盘层，不产出吉凶断语）：

| 参数 | 取值 | 说明 |
|------|------|------|
| `--mode` | **coin**／**time**／**number**／**manual** | 起卦方式；缺省 **coin** |
| `--question` | 字符串 | 求测问题（一卦一事，换角度请另起一卦） |
| `--datetime` | `"YYYY-MM-DD HH:MM"` | 时间起卦指定时间 |
| `--numbers` | `"a,b,c"` | 仅 number 模式，三个正整数 |
| `--yao` | `"v1,...,v6"` | 仅 manual 模式，从初爻到上爻六个值，各为 6、7、8 或 9 |
| `--seed` | 整数 | 仅 coin 模式，固定种子可复现爻值 |
| `--longitude` | 数值 | 可选经度；仅记录，**未做真太阳时校正**；未给 `--tz`／`--utc-offset` 时按 Asia/Shanghai 标准时解释（`time_basis=assumed_asia_shanghai`，notice=`assumed_tz_cn`） |
| `--tz` | IANA 名（如 `Asia/Shanghai`、`America/New_York`） | 起卦时刻所在时区；按历史规则扣 DST 回拨标准时。年／月柱／月建按物理瞬间轴（折北京墙钟与节气表比较），日／时柱按当地标准时轴。与 `--utc-offset` 二选一，同给拒绝 rc=2 |
| `--utc-offset` | 整数分钟（东经为正） | 标准时偏移（**不含 DST**）；与 `--tz` 二选一 |
| `--hour` | 0–23 | 手动指定小时，覆盖 `--datetime` |
| `--distinguish-zi-hour` / `--zi-hour-type` | 开关／**early**／**late** | 夜子时／早子时区分 |
| `--boundary` | **instant**／**day** | 交节分柱口径：**instant**（默认，年柱＝立春交节瞬间、月柱＝十二月「节」交节瞬间，占卦时刻 hour/minute 真实参与判定）／**day**（交节日整日切换，无古籍明文、属软件惯例，analyze 发 **boundary_day_no_source**） |
| `-o` | 路径 | chart JSON（缺省 stdout） |

## analyze

输入 chart JSON → `chart_summary` + `thinking_chain` + `conclusion`，另带口径元数据块 `profile`：

| 参数 | 类型 | 说明 |
|------|------|------|
| chart_json | 路径 | chart 段输出 JSON（位置参数；缺省跑演示兜底） |
| `-o` | 路径 | analyze JSON（缺省 stdout） |
| `--no-judgment` | 开关 | 不产出结论里的判定块（`conclusion.judgment` 整个不出现） |
| `--profile` | 字符串 | 流派口径 id，取值须在注册面 `data/rules/schools.json` 内；缺省取 default_profile |

`profile` 块字段：

| 字段 | 取值 | 说明 |
|------|------|------|
| `id` | 注册面 profile id | 本次选用口径的 canonical id |
| `source` | **default**／**explicit** | **default**：未传 `--profile`，取注册面默认口径；**explicit**：显式 `--profile` 选用 |
| `implemented` | 布尔 | 该口径注册状态是否为 implemented |
| `decisions` | divergence id 列表 | 该 profile 在 `schools.json` 的 `decisions` 关联的分歧 id |

拒绝口径（**rc=2**，stderr 可读，不回落默认、不混用、不产出 analyze JSON）：`--profile` 给未登记 id；
已登记但未实现（**registered**）的口径被显式选用——提示「该口径尚未实现，不能选用」，列出其
registered 状态与书证 ref；注册面缺失、默认口径不唯一或 default_profile 与 is_default 不一致。

`--profile` 只影响 analyze 段；`chart`／`narrate`／`render` 的既有调用方式、旗标与 rc 语义不变，
render 简答、Markdown 与 HTML 只读同一份 analyze JSON、不受影响。

### 按问题核对分析结果

| 要核对什么 | 读取位置 | 使用方法 |
|---|---|---|
| 本人或代占对象 | `thinking_chain.step2_use_god_identification.selected_use_god` | 以实际选中的爻位核对 `original_hexagram.yao_lines[]`，同支的另一爻不能替它动变。 |
| 交节与日期 | `calendar_policy.boundary_ambiguities`、`divination_time.month_stem_branch` | 先看有无边界候选，不能把不确定的月建写成已定。 |
| 方向和分歧 | `thinking_chain.step5_synthesis.verdict`、`conclusion.judgment` | 前者是综合判断，后者按题类复核。先看复核是否适用，再解释不同意见。 |
| 分项与改判 | `thinking_chain.step5_synthesis.factor_contributions[]`、`thinking_chain.step5_synthesis.score_before_overrides`、`thinking_chain.step5_synthesis.verdict_change` | 分项合计核对改判前得分，发生改判时说明生效的依据。 |
| 日期与月份 | `thinking_chain.step5_synthesis.timing.candidates_all[]`、`thinking_chain.step5_synthesis.yingqi_dates.dates[]` | 这些是分析明细。答复用结论中的应期窗口，不能从明细另挑期外日期。 |
| 追问卦理 | `advanced_analysis.advance_retreat`、`advanced_analysis.clash_harmony`、`advanced_analysis.hidden_spirit_analysis`、`advanced_analysis.six_spirit_analysis` | 对应进退、冲合、伏神与六神。只解释与所问对象有关的关系。 |

### 元数据面：`warnings`／`rule_set_version`／`lineage`（808 批）

analyze 顶层另带三个工程元数据键（chart 段不加；不进评分面、不构成推演结论）：

| 键 | 类型 | 说明 |
|------|------|------|
| `warnings` | 数组 | 结构化告警；无告警给 `[]`，不用 `null` 冒充"无"。元素四字段：**code**（稳定码，取自本科 `data/rules/warnings.json` 注册表，未登记的码不得出现）、**severity**（**info**／**notice**／**caution** 三档，是表述强度、非吉凶断语）、**message**（一句话说明，缺省取注册表含义）、**evidence**（指向受影响块／键，无定位依据给 `null`） |
| `rule_set_version` | 字符串 | `<科>.rules@<hash12>`：**引擎实际消费的规则面**逐文件 sha256 再哈希前 12 位——`data/rules/**/*.json` ＋ `rules/registry.json`（规则仲裁层 cap／verdict_overrides 册）。哈希和包内规则均排除 expected 前缀的评测门槛及封卷登记。清单真源＝`scripts/lineage.py` 的 `RULE_GLOBS`；可复现，同一输入两次运行逐字节相同。**口径已扩面，新旧值不可比**（全局审计批次） |
| `lineage` | 块 | 三键：`engine_revision`（随包读取构建提交和脏净标记，科名固定，缺元数据字段时发版本未知告警。源码运行取 git HEAD 短哈希；引擎源码面有未提交改动时加 `-dirty`，源码面＝`lineage.ENGINE_PATHS`；取不到或脏净判不了记 `unknown:<原因>` 并发 `ENGINE_REVISION_UNKNOWN` 告警）、`rule_set_version`（与顶层同值）、`sources_revision`（`data/sources` 清单哈希 `<科>.sources@<hash12>`，未随包附底本标注 `<科>.sources@not-shipped`；取不到记 `unknown:<原因>` 并发 `SOURCES_REVISION_UNKNOWN` 告警） |

### 交节边界与不确定度（`calendar_policy`）

chart 段顶层 `calendar_policy` 块（输入回显类元数据，不进断语层）：

| 字段 | 取值 | 说明 |
|------|------|------|
| `boundary` | **instant**／**day** | 本盘实际采用的交节分柱口径 |
| `instant_caliber` | 同 `boundary` | 口径回显（与八字 `time_base` 同形） |
| `anchor_uncertainty` | **minute**／**branch**／**date**／**unknown** | 锚点时间确定度：精确到分钟／仅知时辰／仅知日期／完全未知（**unknown** 与 **date** 同窗：当日全天） |
| `boundary_certainty` | **certain**／**ambiguous** | **ambiguous**＝交节瞬间落在锚点不确定窗内，年柱／月建归属两可 |
| `boundary_ambiguities` | 数组 | 歧义条目（字段见下）；无歧义给 `[]` |
| `moment` | 块 | 内核交节元数据：`month_of_jie`／`month_jie_instant`／`li_chun_instant`／`day_of_jie`／`near_midnight`／`solar_term_precision`／`solar_term_warning`。`*_instant` 为北京时间 naive 秒级 `YYYY-MM-DD HH:MM:SS`，与归属判断共用同一秒精度对象，不回解析分钟串。`solar_term_precision` 取值域仅 **table**／**approx_meeus**（表外年份才回退 Meeus 并挂 `solar_term_precision_approx`）；`day` 口径与 `instant` 口径报出的交节瞬间取自同一张表、同值，`day` 只把归属比较换成日期整日，不另算时刻 |

歧义条目字段：`kind`（**year**／**month**）、`fields`、`term`（所据之节名）、`instant`（交节瞬间，北京时间 naive 秒级）、`precision`（**table**／**approx_meeus**）、`window`（命中的不确定窗标签）、`reason`、`candidates`（**before**／**after** 两候选干支）。确定的柱（如日柱）不置空；本层不跑全套候选盘派生（与八字同口径），只给候选年／月建与说明，不得声称已按候选各推完整盘。

### 时区口径（`divination_time` 内层时间块）

`divination_time` 在四柱干支之外回写时区归一信息（输入回显类元数据，不进断语层）：

| 字段 | 取值 | 说明 |
|------|------|------|
| `time_basis` | **assumed_asia_shanghai**／**local_civilian+tz**／**local_standard_offset** | 缺省按上海标准时解释；`--tz` 走民用钟面＋IANA 归一；`--utc-offset` 走固定标准时偏移 |
| `time_base` | 块 | `tz`（IANA 名或 null）、`utcoffset_min`、`dst_min`（回拨分钟，0＝无 DST）、`standard_offset_min`、`instant_utc`（物理瞬间 naive UTC 秒级）、`local_standard_datetime`（出生地标准时 naive）、`instant_beijing_datetime`（同一瞬间折北京墙钟）；钟面落在 DST 切换处时另挂 `dst_fold`（`kind`=repeated／nonexistent、`chosen_fold`=0、`candidates` 两候选，各带 utcoffset_min／dst_min／local_standard_datetime／instant_utc），无歧义不产该块 |
| `notice` | 数组 | 口径标记码：`assumed_tz_cn`（缺省）、`dst_normalized`（DST 已回拨）、`dst_wall_ambiguous`（钟面落在 DST 切换处，重复或不存在）；农历输入不接入六爻 |

双轴口径：**instant 轴**（`instant_utc`→北京墙钟）定年柱／月柱／月建／交节判定；**local 轴**（`local_standard_datetime`）定日柱／时柱。两轴均缺省时回退旧单轴入参，默认路径柱位零漂移。

**告警码**（注册表 `data/rules/warnings.json`）：

| code | severity | 触发 | 含义 |
|------|------|------|------|
| **boundary_day_no_source** | notice | `--boundary day` 显式选用 | 交节日整日切换口径无古籍明文，属排盘软件惯例，非天文精确口径 |
| **JIEQI_MONTH_AMBIGUOUS** | notice | `boundary_certainty=ambiguous` | 交节瞬间落在占卦时刻不确定窗内，月建或年柱归属存在两候选；候选见 `boundary_ambiguities`，未在候选间静默取一边 |
| **solar_term_precision_approx** | 内核透传 | 表外年份回退 Meeus | 交节时刻为截断式近似（±15 分钟），边界归属按不确定处理 |
| **assumed_tz_cn** | notice | 未给 `--tz`／`--utc-offset` | 起卦时刻按 Asia/Shanghai 标准时解释；跨时区占卦须显式给时区口径（此码只登记在 divination_time 块的 notice 标记，不逐盘进顶层 `warnings`） |
| **dst_normalized** | notice | `--tz` 归一且 `dst_min>0` | 当地历史夏令时已回拨为标准时；日／时柱按标准时定，年／月柱按物理瞬间轴 |
| **dst_wall_ambiguous** | caution | `--tz` 归一且钟面落在 DST 切换处 | 该本地钟面重复出现两次（repeated）或在当地不存在（nonexistent）；柱位仍按第一次出现（fold=0），两候选见 `divination_time.time_base.dst_fold`，请复核实际时刻 |

**各要素粒度与依据（如实登记，不充作底本立法依据）**：

- **年柱／月建**：默认按交节瞬间分柱；底本（《卜筮正宗》《增删卜易》）只立「十二节—月支」对应条文，未写交节按时刻／时辰／整日，亦无日界子初／子正条文；`day` 整日切换是仓库自登记的软件惯例，不是六爻传统流派书证。
- **日辰**：JDN 取模；默认夜子（23:00–23:59）属当日，`late`（23 点换日）须显式 `--zi-hour-type late`。底本无子初／子正立法条文，默认口径与 `late` 派开关均为仓库自登记实现。
- **旬空**：随日柱；**六神**：随日干；**时柱**：日干＋时辰五鼠遁，分钟只用于呈现、不参与推演。

## narrate

输入 analyze JSON → 正文叙述（narrate 段，唯一交付正文）：

| 参数 | 类型 | 说明 |
|------|------|------|
| analyze_json | 路径 | analyze 段输出 JSON（位置参数；缺省跑演示兜底） |
| `-o` | 路径 | 写出解读文本（缺省 stdout） |

## render

输入 analyze JSON，按原问题输出简答、Markdown 或 HTML 报告。呈现层不改推演结论。

| 参数 | 类型 | 说明 |
|------|------|------|
| analyze_json | 路径 | analyze 段输出 JSON（位置参数；缺省跑演示兜底） |
| `-f` | **md**／**html** | 输出格式；缺省 **md** |
| `-o` | 路径 | 报告文件（缺省 stdout） |
| `--print-brief` | 开关 | 与 `-o` 合用，另在终端输出本次简答 |

题意、时间或地点取自 `thinking_chain.step2_use_god_identification.question_context`。有 `use_god_policy` 时先厘清对象。应期按 `conclusion.应期窗口` 的候选顺序读取，明确时限（如本周、下下周、月底/月末、季度、N 天内/月内、周几前、元旦/国庆前）先过滤再取前三个日期。农历节日（春节／除夕／元宵／端午／七夕／中元／中秋／重阳／腊八）由 `data/lunar/lunar_table.json` 换算成公历日期后进入窗口，清明由节气表换算；换算失败（已过去或超年表）时只说“期限待换算”，不猜日期。只剩整月线索时读候选月，月级判断不产生某月十五日的日级断语。题类复核未适用时不另断成败。

**呈现口径（全局审计批次）**：

- 两路都新增「口径与告警」节，显示版本血缘三键与顶层告警数组（只搬运，不重算）。
- HTML 为单文件、内联样式、无脚本、无外部请求；带 **lang** 与 **viewport** meta。
- 卦盘出两版：宽屏并排（viewBox 700×240），≤720px 改用上下叠放版（viewBox 340×470），
  由 CSS media 切换；两版都带 **role=img** 与 **title／desc**，desc 逐爻给文字等价。
- 次要文字色对 paper/sheet/card/附录/浅金五种底色对比度均 ≥4.88:1（WCAG AA 小字需 4.5）。
- L3 运行区入口可用 `workspace/bin/yi.py` 加 --fmt html 直接出网页报告；
  八字 render 只出 md，给 --fmt html 按 rc=2 拒绝。

## 命令示例

| 段 | 命令 |
|------|------|
| chart | `python liuyao/scripts/chart.py --mode coin --seed 42 --question "占事业" -o /tmp/chart.json` |
| analyze | `python liuyao/scripts/analyze.py /tmp/chart.json -o /tmp/analyze.json` |
| analyze（显式口径） | `python liuyao/scripts/analyze.py /tmp/chart.json --profile liuyao.profile.zengshan_yelhe -o /tmp/analyze.json` |
| narrate | `python liuyao/scripts/narrate.py /tmp/analyze.json -o /tmp/narrate.txt` |
| render | `python liuyao/scripts/render.py /tmp/analyze.json -f md -o /tmp/report.md` |

## 边界与纪律

- 本文件不收录吉凶断语；断语与正文模板在 `data/` 与叙述层。
- 仓库内分数一律是古籍案例对齐分，衡量引擎输出与古籍案例要点的吻合度，**不代表现实预测命中率**；医疗、法律、投资、重大决策以专业意见为准。
- 一卦一事：同一问题不重复占卜；换用神、换层面、比较两人等实质角度，应另起一卦。
- 注册为 **registered** 的口径当前引擎未实现，CLI 拒绝选用；登记不等于已支持，不得在叙述层当作已宣传方法。
- **时间输入口径**：六爻只按公历起卦时刻（`--datetime` `"YYYY-MM-DD HH:MM"` 或 `--hour`）起卦，**不做农历换算、不做真太阳时校正**；`--longitude` 仅记录、不参与推算。海外占卦用 `--tz`／`--utc-offset` 归一（见上「时区口径」）；农历↔公历转换与真太阳时校正是八字排四柱专用能力（见 `bazi/references/bazi_time_input.md`）；两科零耦合，六爻不复制该模块。年柱／月建默认按交节瞬间分柱（见上「交节边界与不确定度」）；时辰边界争议用 `--hour` 覆盖，子时口径用 `--zi-hour-type`／`--distinguish-zi-hour` 显式声明。
